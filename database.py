
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()


# ---------------- USER TABLE ----------------

class User(db.Model):
    __tablename__ = "user"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)


# ---------------- PRODUCT TABLE ----------------

class Product(db.Model):
    __tablename__ = "product"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    category = db.Column(db.String(100))
    description = db.Column(db.Text)
    image_url = db.Column(db.String(500))

    prices = db.relationship(
        "StorePrice",
        backref="product",
        cascade="all, delete-orphan",
        lazy=True
    )


# ---------------- STORE PRICE TABLE ----------------


class StorePrice(db.Model):
    __tablename__ = "store_price"

    id = db.Column(db.Integer, primary_key=True)

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False
    )

    store_name = db.Column(db.String(100), nullable=False)

    price = db.Column(db.Float, nullable=False)

    currency = db.Column(
        db.String(3),
        nullable=False,
        default="INR"
    )

    product_url = db.Column(db.String(500))

    updated_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# ---------------- PRICE HISTORY TABLE ----------------

class PriceHistory(db.Model):
    __tablename__ = "price_history"

    id = db.Column(db.Integer, primary_key=True)

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False
    )

    price = db.Column(db.Float, nullable=False)

    recorded_at = db.Column(
        db.DateTime,
        default=datetime.utcnow
    )


# ---------------- WISHLIST TABLE ----------------

class Wishlist(db.Model):
    __tablename__ = "wishlist"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False
    )


# ---------------- PRICE ALERT TABLE ----------------

class PriceAlert(db.Model):
    __tablename__ = "price_alert"

    id = db.Column(db.Integer, primary_key=True)

    user_id = db.Column(
        db.Integer,
        db.ForeignKey("user.id"),
        nullable=False
    )

    product_id = db.Column(
        db.Integer,
        db.ForeignKey("product.id"),
        nullable=False
    )

    target_price = db.Column(db.Float, nullable=False)

    is_active = db.Column(
        db.Boolean,
        default=True
    )


class ContactMessage(db.Model):
    __tablename__ = "contact_message"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), nullable=False)
    subject = db.Column(db.String(200), nullable=False)
    message = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

