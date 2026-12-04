from flask_sqlalchemy import SQLAlchemy

database = SQLAlchemy()

class TokenBank(database.Model):
    __tablename__ = 'token_bank'
    id = database.Column(database.Integer, primary_key=True)
    user = database.Column(database.Integer, database.ForeignKey('users.id'), nullable=False)
    token = database.Column(database.String(1024), nullable=False)

    users = database.relationship("User", back_populates="tokens")

    def __init__(self, user, token):
        self.user = user
        self.token = token
    
    def __repr__(self):
        return self.token
    
class UserRole(database.Model):
    __tablename__ = 'user_roles'
    id = database.Column(database.Integer, primary_key=True)
    user_id = database.Column(database.Integer, database.ForeignKey('users.id'), nullable=False)
    role_id = database.Column(database.Integer, database.ForeignKey('roles.id'), nullable=False)

    def __init__(self, user_id, role_id):
        self.user_id = user_id
        self.role_id = role_id

    def __repr__(self):
        return f'UserRole(User ID: {self.user_id}, Role ID: {self.role_id})'

class User(database.Model):
    __tablename__ = 'users'
    id = database.Column(database.Integer, primary_key=True)
    forename = database.Column(database.String(256), nullable=False)
    surname = database.Column(database.String(256), nullable=False)
    email = database.Column(database.String(256), nullable=False, unique=True)
    password = database.Column(database.String(256), nullable=False)

    tokens = database.relationship("TokenBank", back_populates="users",cascade="all, delete-orphan")
    roles = database.relationship("Role", secondary= UserRole.__table__, back_populates="users")
    

    def __init__(self,forename, surname,email,password):
        self.forename = forename
        self.surname = surname
        self.email = email
        self.password = password
    


    def __repr__(self):
        return f'User({self.forename},{self.surname}, {self.surname}, {self.email})'

#courier ili customer
class Role(database.Model):
    __tablename__ = 'roles'
    id = database.Column(database.Integer, primary_key=True)
    name = database.Column(database.String(256), nullable=False, unique=True)

    users = database.relationship("User", secondary= UserRole.__table__, back_populates="roles")

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return self.name
    
