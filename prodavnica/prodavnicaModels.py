from flask_sqlalchemy import SQLAlchemy

database = SQLAlchemy()

class ProductCategory(database.Model):
    __tablename__ = 'product_categories'
    id = database.Column(database.Integer, primary_key=True)
    product_id = database.Column(database.Integer, database.ForeignKey('products.id'), nullable=False)
    category_id = database.Column(database.Integer, database.ForeignKey('categories.id'), nullable=False)

    def __init__(self, product_id, category_id):
        self.product_id = product_id
        self.category_id = category_id


class Category(database.Model):
    __tablename__ = 'categories'
    id = database.Column(database.Integer, primary_key=True)
    name = database.Column(database.String(256), nullable=False, unique=True)

    products = database.relationship(
        'Product',
        secondary=ProductCategory.__table__,
        back_populates='categories'
    )

    def __init__(self, name):
        self.name = name

    def __repr__(self):
        return self.name


class Product(database.Model):
    __tablename__ = 'products'
    id = database.Column(database.Integer, primary_key=True)
    name = database.Column(database.String(256), nullable=False, unique=True)
    price = database.Column(database.Float, nullable=False)

    categories = database.relationship(
        'Category',
        secondary=ProductCategory.__table__,
        back_populates='products'
    )
    order_items = database.relationship('OrderItem', back_populates='product')

    def __init__(self, name, price):
        self.name = name
        self.price = price

    def __repr__(self):
        return f'Product({self.name}, {self.price})'
    
class OrderItem(database.Model):
    __tablename__ = 'order_items'
    id = database.Column(database.Integer, primary_key=True)
    order_id = database.Column(database.Integer, database.ForeignKey('orders.id'), nullable=False)
    product_id = database.Column(database.Integer, database.ForeignKey('products.id'), nullable=False)
    quantity = database.Column(database.Integer, nullable=False)
    price_fixed = database.Column(database.Float, nullable=False)

    order = database.relationship('Order', back_populates='items')
    product = database.relationship('Product', back_populates='order_items')

    def __init__(self, order_id, product_id, quantity, price_fixed):
        self.order_id = order_id
        self.product_id = product_id
        self.quantity = quantity
        self.price_fixed = price_fixed



STATUS_CREATED = 'CREATED'
STATUS_PENDING = 'PENDING'
STATUS_COMPLETE = 'COMPLETE'
class Order(database.Model):
    __tablename__ = 'orders'
    id = database.Column(database.Integer, primary_key=True)
    customer_email = database.Column(database.String(256), nullable=False)
    courier_email = database.Column(database.String(256), nullable=True)
    total_price = database.Column(database.Float, nullable=False)
    status = database.Column(database.String(64), nullable=False, default=STATUS_CREATED)
    timestamp_create = database.Column(database.DateTime, nullable=False)
    #blokhcain stvari:
    eth_contract_address = database.Column(database.String(256), nullable=True)
    eth_order_address = database.Column(database.String(256), nullable=True)
    eth_pickup_address = database.Column(database.String(256), nullable=True)

    items = database.relationship('OrderItem', back_populates='order', cascade='all, delete-orphan')

    def __init__(self, customer_email, total_price, timestamp_create):
        self.customer_email = customer_email
        self.total_price = total_price
        self.status = STATUS_CREATED
        self.timestamp_create = timestamp_create

    def __repr__(self):
        return f'Order({self.id}, {self.status}, {self.customer_email})'
