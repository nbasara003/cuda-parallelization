from flask import Flask, request, jsonify
from flask_jwt_extended import JWTManager, get_jwt, jwt_required
from sqlalchemy import inspect
from configuration import Configuration
from prodavnicaModels import ( database, Product, Category, ProductCategory, 
    Order, OrderItem, STATUS_CREATED, STATUS_PENDING, STATUS_COMPLETE
)
from jwt_wrapper import roleCheck
from datetime import datetime, timezone
import os

app = Flask(__name__)
app.config.from_object(Configuration)
database.init_app(app)
jwt = JWTManager(app)

WITH_BLOCKCHAIN = True
if WITH_BLOCKCHAIN:
    from blockchain_utils import check_adr, set_courier_on_contract, is_paid,deploy,transfer_currency,generate_invoice_transaction

@jwt.unauthorized_loader
def unauthorized_response(err):
    return jsonify({"msg": "Missing Authorization Header"}), 401

@app.route('/search', methods=['GET'])
@roleCheck('customer')
def search():
    name_filter = request.args.get('name', '')
    category_filter = request.args.get('category', '')
    products = (
        database.session.query(Product)
        .join(ProductCategory, ProductCategory.product_id == Product.id)
        .join(Category, Category.id == ProductCategory.category_id)
        .filter(Product.name.contains(name_filter))
        .filter(Category.name.contains(category_filter))
        .distinct().all()
    )
    categories = (
        database.session.query(Category)
        .join(ProductCategory, ProductCategory.category_id == Category.id)
        .join(Product, Product.id == ProductCategory.product_id)
        .filter(Category.name.contains(category_filter))
        .filter(Product.name.contains(name_filter))
        .distinct()
    )
    products_formatted = []
    for p in products:
        cats = []
        for cat in p.categories:
            cats.append(cat.name)
        products_formatted.append(
            {
                "categories": cats,
                "id": p.id,
                "name": p.name,
                "price": p.price
            }
        )
    categories_names = []
    for c in categories:
        categories_names.append(c.name)
    return jsonify({
        "categories": categories_names,
        "products": products_formatted
    }), 200


@app.route('/order', methods=['POST'])
@roleCheck('customer')
def order():
    claims = get_jwt()
    customer_email = claims.get('email')
    data = request.get_json()
    if not data or 'requests' not in data:
        return jsonify({"message": "Field requests is missing."}), 400
    
    requests_list = data['requests']
    for i, item in enumerate(requests_list):
        if 'id' not in item:
            return jsonify({"message": f"Product id is missing for request number {i}."}), 400
        if 'quantity' not in item:
            return jsonify({"message": f"Product quantity is missing for request number {i}."}), 400
        try:
            pid = int(item['id'])
            if pid <= 0:
                raise ValueError
        except (ValueError, TypeError):
            return jsonify({"message": f"Invalid product id for request number {i}."}), 400
        try:
            qty = int(item['quantity'])
            if qty <= 0:
                raise ValueError
        except (ValueError, TypeError):
            return jsonify({"message": f"Invalid product quantity for request number {i}."}), 400
        product = Product.query.filter(Product.id==pid).first()
        if not product:
            return jsonify({"message": f"Invalid product for request number {i}."}), 400

    customer_address = None
    if WITH_BLOCKCHAIN:
        customer_address = data.get('address', None)
        if not customer_address:
            return jsonify({"message": "Field address is missing."}), 400
        if not check_adr(customer_address):
            return jsonify({"message": "Invalid address."}), 400

    total_price = 0.0
    order_items_data = []
    for item in requests_list:
        product = Product.query.filter(Product.id==int(item['id'])).first()
        qty = int(item['quantity'])
        total_price += product.price * qty
        order_items_data.append((product, qty))

    new_order = Order(
        customer_email=customer_email,
        total_price=total_price,
        timestamp_create=datetime.now(timezone.utc)
    )
    database.session.add(new_order)
    database.session.flush()

    for product, qty in order_items_data:
        oi = OrderItem(
            order_id=new_order.id,
            product_id=product.id,
            quantity=qty,
            price_fixed=product.price
        )
        database.session.add(oi)

    if WITH_BLOCKCHAIN:
        wei_amount = int(total_price * 100)
        contract_address = deploy(customer_address, wei_amount)
        new_order.eth_contract_address = contract_address
        new_order.eth_order_address = customer_address


    database.session.commit()
    return jsonify({"id": new_order.id}), 200


@app.route('/status', methods=['GET'])
@roleCheck('customer')
def status():
    claims = get_jwt()
    customer_email = claims.get('email')
    orders = Order.query.filter(Order.customer_email==customer_email).all()
    result = []
    for o in orders:
        products_list = []
        for item in o.items:
            
            p = Product.query.filter(Product.id==item.product_id).first()
            cats = []
            for cat in p.categories:
                cats.append(cat.name)
            products_list.append({
                "categories": cats,
                "name": p.name,
                "price": item.price_fixed,
                "quantity": item.quantity
            })
        result.append({
            "products": products_list,
            "price": o.total_price,
            "status": o.status,
            "timestamp": o.timestamp_create.strftime('%Y-%m-%dT%H:%M:%SZ')
        })

    return jsonify({"orders": result}), 200


@app.route('/delivered', methods=['POST'])
@roleCheck('customer')
def delivered():
    claims = get_jwt()
    customer_email = claims.get('email')
    data = request.get_json()
    if not data or 'id' not in data:
        return jsonify({"message": "Missing order id."}), 400

    try:
        order_id = int(data['id'])
        if order_id <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"message": "Invalid order id."}), 400

    order = Order.query.filter(Order.id==order_id).first()
    if not order or order.customer_email != customer_email:
        return jsonify({"message": "Invalid order id."}), 400
    if order.status == STATUS_CREATED:  
        return jsonify({"message": "Delivery not complete."}), 400
    if order.status == STATUS_COMPLETE:  
        return jsonify({"message": "Invalid order id."}), 400

    if WITH_BLOCKCHAIN:
        transfer_currency(order.eth_contract_address)

    order.status = STATUS_COMPLETE
    database.session.commit()
    return jsonify({}), 200

@app.route('/generate_invoice', methods=['POST'])
@roleCheck('customer')
def invoice():
    claims = get_jwt()
    customer_email = claims.get('email')
    data = request.get_json()

    if not data or 'id' not in data:
        return jsonify({"message": "Missing order id."}), 400
    try:
        order_id = int(data['id'])
        if order_id <= 0:
            raise ValueError
    except (ValueError, TypeError):
        return jsonify({"message": "Invalid order id."}), 400

    order = Order.query.filter(Order.id==order_id, Order.customer_email==customer_email).first()
    if not order:
        return jsonify({"message": "Invalid order id."}), 400

    address = data.get('address', None)
    if address is None:
        return jsonify({"message": "Missing address."}), 400
    if address == '' or not check_adr(address):
        return jsonify({"message": "Invalid address."}), 400

    if is_paid(order.eth_contract_address):
        return jsonify({"message": "Transfer already complete."}), 400

    kolicina = int(order.total_price * 100)
    tx = generate_invoice_transaction(order.eth_contract_address, address, kolicina)
    return jsonify({"invoice": tx}), 200

if __name__ == '__main__':
    database_created = False
    while not database_created:
        try:
            with app.app_context():
                database.create_all()
            database_created = True
        except Exception as e:
            print(f"Database not ready, retrying... Error: {e}")
    HOST = os.getenv("HOST", "0.0.0.0")
    app.run(debug=True, host=HOST, port=5003)
