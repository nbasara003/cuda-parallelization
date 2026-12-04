from flask import Flask, request, jsonify
from flask_jwt_extended import JWTManager, jwt_required
from configuration import Configuration
from prodavnicaModels import database, Product, Category, ProductCategory, Order, OrderItem, STATUS_COMPLETE, STATUS_CREATED, STATUS_PENDING
from jwt_wrapper import roleCheck
from sqlalchemy import func, case
import os
import io
import csv

app = Flask(__name__)
app.config.from_object(Configuration)
database.init_app(app)
jwt = JWTManager(app)
@jwt.unauthorized_loader
def unauthorized_response(err):
    return jsonify({"msg": "Missing Authorization Header"}), 401

def parse_val(price_str):
    try:
        price = float(price_str)
        if price <= 0:
            raise ValueError
        return price
    except ValueError:
        return None #greksa 

@app.route('/update', methods=['POST'])
@roleCheck('owner')
def update_productsCSV():
    if 'file' not in request.files:
        return jsonify({"message": "Field file is missing."}), 400

    file = request.files['file']
    content = file.read().decode('utf-8')
    reader = list(csv.reader(io.StringIO(content)))

    parsed = []
    for line_num, row in enumerate(reader):
        if len(row) != 3:
            return jsonify({"message": f"Incorrect number of values on line {line_num}."}), 400
        kategorije, name, price_str = row[0], row[1], row[2]
        price = parse_val(price_str)
        if price is None:
            return jsonify({"message": f"Incorrect price on line {line_num}."}), 400
        parsed.append((kategorije, name, price))

    for kategorije, name, price in parsed:
        existing = Product.query.filter_by(name=name).first()
        if existing:
            return jsonify({"message": f"Product {name} already exists."}), 400
    for kategorije, name, price in parsed:
        product = Product(name=name, price=price)
        database.session.add(product)
        database.session.flush()  

        category_names = []
        categories_split = kategorije.split('|')
        for kat in categories_split:
            category_names.append(kat.strip())
        for kategorija in category_names:
            category = Category.query.filter_by(name=kategorija).first()
            if not category:
                category = Category(name=kategorija)
                database.session.add(category)
                database.session.flush()
            pc = ProductCategory(product_id=product.id, category_id=category.id)
            database.session.add(pc)

    database.session.commit()
    return jsonify({}), 200


@app.route('/product_statistics', methods=['GET'])
@roleCheck('owner')
def productStatistics():
    results = (
        database.session.query(Product.name,func.sum(case((Order.status == STATUS_COMPLETE, OrderItem.quantity),else_=0)).label('sold'),
            (
                func.sum(case((Order.status == STATUS_CREATED, OrderItem.quantity),else_=0)) +
                func.sum(case((Order.status == STATUS_PENDING, OrderItem.quantity),else_=0))
            ).label('waiting'))
        .join(OrderItem, OrderItem.product_id == Product.id)
        .join(Order, Order.id == OrderItem.order_id)
        .group_by(Product.id)
        .having(func.sum(OrderItem.quantity) > 0)
        .all()
    )
    stat = []
    for row in results:
        stat.append({"name": row.name, "sold": int(row.sold), "waiting": int(row.waiting)})
    return jsonify({"statistics": stat}), 200


@app.route('/category_statistics', methods=['GET'])
@roleCheck('owner')
def categoryStatistics():
    results = (
        database.session.query(Category.name,func.coalesce(func.sum(case((Order.status == STATUS_COMPLETE, OrderItem.quantity),else_=0)), 0).label('delivered_count'))
        .outerjoin(ProductCategory, ProductCategory.category_id == Category.id)
        .outerjoin(OrderItem, OrderItem.product_id == ProductCategory.product_id)
        .outerjoin(Order, Order.id == OrderItem.order_id)
        .group_by(Category.id)
        .order_by(func.sum(case((Order.status == STATUS_COMPLETE, OrderItem.quantity),else_=0)).desc(),Category.name.asc())
        .all()
    )
    stat = []
    for row in results:
        stat.append(row.name)
    return jsonify({"statistics": stat}), 200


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
    app.run(debug=True, host=HOST, port=5002)
