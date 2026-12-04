from flask import Flask, Response, request, jsonify
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import and_
from configuration import Configuration
from adminInit import AdminData
from models import Role, User, UserRole, database, TokenBank
from flask_jwt_extended import JWTManager,create_access_token, get_jwt,jwt_required,create_refresh_token
import os
import re
app = Flask(__name__)

#app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///users.db'
app.config.from_object(Configuration)

#database = SQLAlchemy()
database.init_app(app)
#with app.app_context():
 #   database.create_all()

@app.route('/')
def hello_world():
    return 'hello'

EmailPattern = r"[a-zA-Z0-9_.+-]+@(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?\.)+[A-Za-z]{2,}"

jwt = JWTManager(app)

@jwt.unauthorized_loader
def unathorized_responsator(err):
    return jsonify({'msg': 'Missing Authorization Header'}), 401

def registration_validation(new_user,data):
    lenEmail = len(new_user.email)
    lenPassword = len(new_user.password)
    lenForename = len(new_user.forename) 
    lenSurname = len(new_user.surname)
    
    emptyException = False
    emptyExceptionMessage = ""
    if not data or 'forename' not in data or lenForename == 0:
        emptyException = True
        emptyExceptionMessage = "Field forename is missing."
    elif not data or 'surname' not in data or lenSurname == 0:
        emptyException = True
        emptyExceptionMessage = "Field surname is missing."
    elif not data or 'email' not in data or lenEmail == 0:
        emptyException = True
        emptyExceptionMessage = "Field email is missing."
    elif not data or 'password' not in data or lenPassword == 0:
        emptyException = True
        emptyExceptionMessage = "Field password is missing."
    if emptyException:
        return emptyExceptionMessage
    
    
    if not re.fullmatch(EmailPattern, new_user.email):
        return 'Invalid email.'
    
    if lenPassword < 8:
        return 'Invalid password.'

    ExistingUser = 0
    ExistingUser = User.query.filter(User.email==new_user.email).first()
    if ExistingUser:
        return 'Email already exists.'
    
    database.session.add(new_user)
    database.session.commit()
    return None

@app.route('/register_customer', methods=['POST'])
def register_user():
    data = request.get_json()
    new_user = User(
        forename=request.json.get('forename') or '',
        surname=request.json.get('surname') or '',
        email=request.json.get('email') or '',
        password=request.json.get('password') or ''
    )
    validation_message = registration_validation(new_user,data)

    if validation_message:
        return jsonify({'message': validation_message}), 400

    rola = UserRole(user_id=new_user.id, role_id=2)
    database.session.add(rola)
    database.session.commit()  
    return jsonify({'message': 'Customer registered successfully'}), 200

@app.route('/register_courier', methods=['POST'])
def register_courier():
    data = request.get_json()
    new_user = User(
            forename=request.json.get('forename') or '',
            surname=request.json.get('surname') or '',
            email=request.json.get('email') or '',
            password=request.json.get('password') or ''
    )
#   if not data:
#        return jsonify({}),400
    validation_message = registration_validation(new_user,data)

    if validation_message:
        return jsonify({'message': validation_message}), 400

    rola = UserRole(user_id=new_user.id, role_id=1)
    database.session.add(rola)
    database.session.commit()  
    return jsonify({'message': 'Courier registered successfully'}), 200

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    email = request.json.get('email') or ''
    password = request.json.get('password') or ''

    lenemail = len(email)
    lenpassword = len(password)

    if not data or 'email' not in data or lenemail == 0:
        return jsonify({'message': 'Field email is missing.'}), 400
    elif not data or 'password' not in data or lenpassword == 0:
        return jsonify({'message': 'Field password is missing.'}), 400
    
    if not re.fullmatch(EmailPattern, email):
        return jsonify({'message': 'Invalid email.'}), 400

    user = User.query.filter(and_(User.email==email,User.password==password)).first()
    if not user:
        return jsonify({'message': 'Invalid credentials.'}), 400
    
    dictToken ={
        "forename": user.forename,
        "surname": user.surname,
        "email": user.email,
        "roles": [str(role) for role in user.roles]
    }
    accessToken = create_access_token(identity=user.email, additional_claims=dictToken)
    token = TokenBank(user=user.id, token=accessToken)
    database.session.add(token)
    return jsonify({'accessToken': accessToken}), 200

@app.route('/delete', methods=['POST'])
@jwt_required()
def delete_user():
    jwt_claims = get_jwt() or ''
    if not jwt_claims:
        return jsonify({'msg': 'Missing Authorization Header'}), 401
    usr = jwt_claims["email"]
    user = User.query.filter(User.email == usr).first()
    if not user:
        return jsonify({'message': 'Unknown user.'}), 400
    database.session.delete(user)
    database.session.commit()
    
    return jsonify({'message': 'User deleted successfully.'}), 200

@app.route('/users', methods=['GET'])
def get_users():
    usermail = request.json.get('email')
    user = User.query.filter_by(email=usermail).first()
    if user:
        return jsonify({
            'forename': user.forename,
            'surname': user.surname,
            'email': user.email
        }), 200
    else:
        return jsonify({'message': 'User not found'}), 404
if __name__ == '__main__':
    database_created = False
    while not database_created:
        try:
            with app.app_context():
                database.create_all()
                courier = Role.query.filter(Role.name=="courier").first()
                if not courier:
                    courier = Role("courier")
                    database.session.add(courier)
                customer = Role.query.filter(Role.name=="customer").first()
                if not customer:
                    customer = Role("customer")
                    database.session.add(customer)
                owner = Role.query.filter(Role.name=="owner").first()
                if not owner:
                    owner = Role("owner")
                    database.session.add(owner)
                database.session.flush()
                duck = User.query.filter(User.email==AdminData.ADMIN_EMAIL).first()
                if not duck:
                    duck = User(forename=AdminData.ADMIN_FORENAME,surname=AdminData.ADMIN_SURNAME,email=AdminData.ADMIN_EMAIL,password=AdminData.ADMIN_PASSWORD)
                    database.session.add(duck)
                    database.session.flush()
                    owner = Role.query.filter(Role.name=="owner").first()
                    rola = UserRole(user_id=duck.id,role_id=owner.id)
                    database.session.add(rola)
                database.session.commit()
            database_created = True
        except Exception as e:
            print(f"Database not ready, retrying... Error: {e}")
    HOST = os.getenv("HOST","0.0.0.0")
    app.run(debug=True, host=HOST, port=5001)

  