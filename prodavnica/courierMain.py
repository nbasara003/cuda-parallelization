from flask import Flask, request, jsonify
from flask_jwt_extended import JWTManager, get_jwt
from configuration import Configuration
from prodavnicaModels import (
    database, Order, STATUS_CREATED, STATUS_PENDING, STATUS_COMPLETE
)
from jwt_wrapper import roleCheck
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


@app.route('/orders_to_deliver', methods=['GET'])
@roleCheck('courier')
def ordersDeliver():
    orders = Order.query.filter_by(status=STATUS_CREATED).all()
    result = []
    for o in orders:
        result.append({"id": o.id, "email": o.customer_email})
    return jsonify({"orders": result}), 200


@app.route('/pick_up_order', methods=['POST'])
@roleCheck('courier')
def pickup():
    claims = get_jwt()
    courier_email = claims.get('email')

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
    if not order or order.status != STATUS_CREATED:
        return jsonify({"message": "Invalid order id."}), 400
    
    if WITH_BLOCKCHAIN:
        courier_address = data.get('address', None)
        if not courier_address:
            return jsonify({"message": "Missing address."}), 400
        if not check_adr(courier_address):
            return jsonify({"message": "Invalid address."}), 400
        if not is_paid(order.eth_contract_address):
            return jsonify({"message": "Transfer not complete."}), 400
        set_courier_on_contract(order.eth_contract_address, courier_address) #znaci blockhains utils ima vec owner adresu
        order.eth_pickup_address = courier_address

    order.status = STATUS_PENDING
    order.courier_email = courier_email
    database.session.commit()
    return jsonify({}), 200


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
    app.run(debug=True, host=HOST, port=5004)
