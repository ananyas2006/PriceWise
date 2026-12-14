
import os
from datetime import datetime

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from werkzeug.security import (
    generate_password_hash,
    check_password_hash
)
from sqlalchemy import or_

from database import (
    db, User, Product, StorePrice,
    PriceHistory, Wishlist, PriceAlert, ContactMessage
)


# --------------------------------------------------
# CREATE FLASK APPLICATION
# --------------------------------------------------

app = Flask(__name__)


# --------------------------------------------------
# APPLICATION CONFIGURATION
# --------------------------------------------------

app.config["SECRET_KEY"] = os.environ.get(
    "SECRET_KEY",
    "pricewise-local-development-key"
)

database_url = os.environ.get("DATABASE_URL")

if database_url:

    # Convert PostgreSQL URL to psycopg2 format
    if database_url.startswith("postgres://"):
        database_url = database_url.replace(
            "postgres://",
            "postgresql+psycopg2://",
            1
        )

    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace(
            "postgresql://",
            "postgresql+psycopg2://",
            1
        )

    app.config["SQLALCHEMY_DATABASE_URI"] = database_url

else:

    # Local SQLite database
    app.config["SQLALCHEMY_DATABASE_URI"] = (
        "sqlite:///" + os.path.join(
            app.root_path,
            "pricewise.db"
        )
    )


app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {
    "pool_pre_ping": True
}


# --------------------------------------------------
# IMPORTANT: INITIALIZE DATABASE
# --------------------------------------------------

db.init_app(app)


# --------------------------------------------------
# LOWEST PRICE CALCULATION
# --------------------------------------------------

def add_lowest_price(products):

    for product in products:

        available_prices = [
            price.price
            for price in product.prices
            if price.price is not None
        ]

        product.lowest_price = (
            min(available_prices)
            if available_prices
            else None
        )

    return products


# --------------------------------------------------
# HOME PAGE
# --------------------------------------------------

@app.route("/")
def home():

    products = Product.query.order_by(
        Product.id.desc()
    ).all()

    products = add_lowest_price(products)

    categories = db.session.query(
        Product.category
    ).distinct().all()

    categories = [
        category[0]
        for category in categories
        if category[0]
    ]

    return render_template(
        "index.html",
        products=products,
        categories=categories
    )


# --------------------------------------------------
# SEARCH PAGE
# --------------------------------------------------

@app.route("/search")
def search():

    query = request.args.get(
        "q",
        ""
    ).strip()

    products = []

    if query:

        products = Product.query.filter(
            or_(
                Product.name.ilike(f"%{query}%"),
                Product.category.ilike(f"%{query}%"),
                Product.description.ilike(f"%{query}%")
            )
        ).all()

        products = add_lowest_price(products)

    return render_template(
        "search.html",
        products=products,
        query=query
    )


# --------------------------------------------------
# CATEGORIES PAGE
# --------------------------------------------------

@app.route("/categories")
def categories():

    categories_list = db.session.query(
        Product.category
    ).distinct().all()

    categories_list = [
        category[0]
        for category in categories_list
        if category[0]
    ]

    return render_template(
        "categories.html",
        categories=categories_list
    )


# --------------------------------------------------
# SINGLE CATEGORY PAGE
# --------------------------------------------------

@app.route("/category/<string:category_name>")
def category(category_name):

    products = Product.query.filter_by(
        category=category_name
    ).all()

    products = add_lowest_price(products)

    return render_template(
        "category.html",
        products=products,
        category=category_name
    )


# --------------------------------------------------
# ALL PRODUCTS PAGE
# --------------------------------------------------

@app.route("/products")
def products():

    sort = request.args.get(
        "sort",
        "default"
    )

    if sort == "name":

        products_list = Product.query.order_by(
            Product.name.asc()
        ).all()

    else:

        products_list = Product.query.order_by(
            Product.id.desc()
        ).all()

    products_list = add_lowest_price(products_list)

    return render_template(
        "products.html",
        products=products_list
    )


# --------------------------------------------------
# PRODUCT DETAILS PAGE
# --------------------------------------------------

@app.route("/product/<int:product_id>")
def product_detail(product_id):

    product = Product.query.get_or_404(
        product_id
    )

    add_lowest_price([product])

    prices = StorePrice.query.filter_by(
        product_id=product_id
    ).all()

    price_history = PriceHistory.query.filter_by(
        product_id=product_id
    ).order_by(
        PriceHistory.recorded_at.asc()
    ).all()

    return render_template(
        "product.html",
        product=product,
        prices=prices,
        price_history=price_history
    )


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        if not name or not email or not password:

            flash(
                "Please fill in all fields.",
                "error"
            )

            return redirect(
                url_for("register")
            )

        existing_user = User.query.filter_by(
            email=email
        ).first()

        if existing_user:

            flash(
                "Email already registered.",
                "error"
            )

            return redirect(
                url_for("register")
            )

        user = User(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )

        db.session.add(user)
        db.session.commit()

        flash(
            "Registration successful. Please log in.",
            "success"
        )

        return redirect(
            url_for("login")
        )

    return render_template("register.html")


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get(
            "email",
            ""
        ).strip().lower()

        password = request.form.get(
            "password",
            ""
        )

        user = User.query.filter_by(
            email=email
        ).first()

        if user and check_password_hash(
            user.password,
            password
        ):

            session["user_id"] = user.id
            session["user_name"] = user.name

            flash(
                "Login successful.",
                "success"
            )

            return redirect(
                url_for("home")
            )

        flash(
            "Invalid email or password.",
            "error"
        )

    return render_template("login.html")


# --------------------------------------------------
# LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    flash(
        "You have been logged out.",
        "success"
    )

    return redirect(
        url_for("home")
    )


# --------------------------------------------------
# WISHLIST PAGE
# --------------------------------------------------

@app.route("/wishlist")
def wishlist():

    if "user_id" not in session:

        flash(
            "Please log in to view your wishlist.",
            "error"
        )

        return redirect(
            url_for("login")
        )

    wishlist_items = Wishlist.query.filter_by(
        user_id=session["user_id"]
    ).all()

    products_list = []

    for item in wishlist_items:

        product = Product.query.get(
            item.product_id
        )

        if product:
            products_list.append(product)

    products_list = add_lowest_price(
        products_list
    )

    return render_template(
        "wishlist.html",
        products=products_list
    )


# --------------------------------------------------
# ADD TO WISHLIST
# --------------------------------------------------

@app.route("/add-to-wishlist/<int:product_id>")
def add_to_wishlist(product_id):

    if "user_id" not in session:

        flash(
            "Please log in first.",
            "error"
        )

        return redirect(
            url_for("login")
        )

    product = Product.query.get_or_404(
        product_id
    )

    existing_item = Wishlist.query.filter_by(
        user_id=session["user_id"],
        product_id=product_id
    ).first()

    if not existing_item:

        item = Wishlist(
            user_id=session["user_id"],
            product_id=product_id
        )

        db.session.add(item)
        db.session.commit()

        flash(
            "Product added to wishlist.",
            "success"
        )

    else:

        flash(
            "Product is already in your wishlist.",
            "info"
        )

    return redirect(
        request.referrer
        or url_for(
            "product_detail",
            product_id=product.id
        )
    )


# --------------------------------------------------
# REMOVE FROM WISHLIST
# --------------------------------------------------

@app.route("/remove-from-wishlist/<int:product_id>")
def remove_from_wishlist(product_id):

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    item = Wishlist.query.filter_by(
        user_id=session["user_id"],
        product_id=product_id
    ).first()

    if item:

        db.session.delete(item)
        db.session.commit()

        flash(
            "Product removed from wishlist.",
            "success"
        )

    return redirect(
        url_for("wishlist")
    )


# --------------------------------------------------
# PRICE ALERT
# --------------------------------------------------

@app.route(
    "/price-alert/<int:product_id>",
    methods=["POST"]
)
def price_alert(product_id):

    if "user_id" not in session:

        flash(
            "Please log in to set a price alert.",
            "error"
        )

        return redirect(
            url_for("login")
        )

    product = Product.query.get_or_404(
        product_id
    )

    target_price = request.form.get(
        "target_price",
        type=float
    )

    if target_price is None or target_price <= 0:

        flash(
            "Please enter a valid target price.",
            "error"
        )

        return redirect(
            url_for(
                "product_detail",
                product_id=product.id
            )
        )

    alert = PriceAlert(
        user_id=session["user_id"],
        product_id=product_id,
        target_price=target_price,
        is_active=True
    )

    db.session.add(alert)
    db.session.commit()

    flash(
        "Price alert created successfully.",
        "success"
    )

    return redirect(
        url_for(
            "product_detail",
            product_id=product.id
        )
    )


# --------------------------------------------------
# ABOUT PAGE
# --------------------------------------------------

@app.route("/about")
def about():

    return render_template(
        "about.html"
    )


# --------------------------------------------------
# CONTACT PAGE
# --------------------------------------------------

@app.route("/contact", methods=["GET", "POST"])
def contact():

    if request.method == "POST":

        name = request.form.get(
            "name",
            ""
        ).strip()

        email = request.form.get(
            "email",
            ""
        ).strip()

        subject = request.form.get(
            "subject",
            ""
        ).strip()

        message = request.form.get(
            "message",
            ""
        ).strip()

        if not name or not email or not subject or not message:

            flash(
                "Please fill in all fields.",
                "error"
            )

            return redirect(
                url_for("contact")
            )

        contact_message = ContactMessage(
            name=name,
            email=email,
            subject=subject,
            message=message,
            created_at=datetime.utcnow()
        )

        db.session.add(contact_message)
        db.session.commit()

        flash(
            "Your message has been sent successfully.",
            "success"
        )

        return redirect(
            url_for("contact")
        )

    return render_template(
        "contact.html"
    )


# --------------------------------------------------
# CREATE DATABASE TABLES
# --------------------------------------------------

with app.app_context():

    db.create_all()


# --------------------------------------------------
# START APPLICATION
# --------------------------------------------------

if __name__ == "__main__":

    app.run(
        debug=os.environ.get(
            "FLASK_DEBUG",
            "false"
        ).lower() == "true"
    )
