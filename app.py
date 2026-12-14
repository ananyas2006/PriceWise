
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash
)
from werkzeug.security import generate_password_hash, check_password_hash
from database import db, User, Product, StorePrice, PriceHistory, Wishlist, PriceAlert,ContactMessage
from datetime import datetime
from sqlalchemy import or_
import os

app = Flask(__name__)
app.config["SECRET_KEY"] = "pricewise-change-this-secret-key"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///" + os.path.join(
    app.root_path, "pricewise.db"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db.init_app(app)


def get_categories():
    values = db.session.query(Product.category).distinct().all()
    return sorted({value[0] for value in values if value[0]})


def prepare_product(product):
    offers = StorePrice.query.filter_by(
        product_id=product.id
    ).order_by(StorePrice.price.asc()).all()

    product.lowest_price = offers[0].price if offers else None
    product.currency = offers[0].currency if offers else "INR"
    product.store_count = len(offers)
    return product


def login_required_view():
    if "user_id" not in session:
        flash("Please log in to continue.", "warning")
        return False
    return True


@app.route("/")
def home():
    products = Product.query.order_by(Product.id.desc()).limit(8).all()
    for product in products:
        prepare_product(product)

    return render_template(
        "index.html",
        products=products,
        categories=get_categories()
    )


@app.route("/search")
def search():
    keyword = request.args.get("q", "").strip()

    query = Product.query
    if keyword:
        query = query.filter(
            or_(
                Product.name.ilike(f"%{keyword}%"),
                Product.description.ilike(f"%{keyword}%"),
                Product.category.ilike(f"%{keyword}%")
            )
        )

    products = query.order_by(Product.name.asc()).all()
    for product in products:
        prepare_product(product)

    return render_template(
        "search.html",
        products=products,
        keyword=keyword,
        categories=get_categories()
    )


@app.route("/categories")
def categories():
    category_names = get_categories()
    return render_template(
        "categories.html",
        categories=category_names
    )


@app.route("/category/<string:category_name>")
def category_page(category_name):
    products = Product.query.filter(
        Product.category.ilike(category_name)
    ).all()

    for product in products:
        prepare_product(product)

    return render_template(
        "category.html",
        category_name=category_name,
        products=products,
        categories=get_categories()
    )


@app.route("/products")
def products_page():
    products = Product.query.order_by(Product.name.asc()).all()
    for product in products:
        prepare_product(product)

    return render_template(
        "products.html",
        products=products,
        categories=get_categories()
    )


@app.route("/product/<int:product_id>")
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    prepare_product(product)

    prices = StorePrice.query.filter_by(
        product_id=product.id
    ).order_by(StorePrice.price.asc()).all()

    history = PriceHistory.query.filter_by(
        product_id=product.id
    ).order_by(PriceHistory.recorded_at.asc()).all()

    return render_template(
        "product.html",
        product=product,
        prices=prices,
        history=history
    )


@app.route("/wishlist")
def wishlist():
    if not login_required_view():
        return redirect(url_for("login"))

    saved_items = Wishlist.query.filter_by(
        user_id=session["user_id"]
    ).all()

    products = []
    for item in saved_items:
        product = Product.query.get(item.product_id)
        if product:
            prepare_product(product)
            products.append(product)

    return render_template("wishlist.html", products=products)


@app.route("/wishlist/add/<int:product_id>")
def wishlist_add(product_id):
    if not login_required_view():
        return redirect(url_for("login"))

    Product.query.get_or_404(product_id)

    existing = Wishlist.query.filter_by(
        user_id=session["user_id"],
        product_id=product_id
    ).first()

    if not existing:
        db.session.add(Wishlist(
            user_id=session["user_id"],
            product_id=product_id
        ))
        db.session.commit()
        flash("Product added to your wishlist.", "success")
    else:
        flash("This product is already in your wishlist.", "info")

    return redirect(request.referrer or url_for("products_page"))


@app.route("/wishlist/remove/<int:product_id>")
def remove_from_wishlist(product_id):
    if not login_required_view():
        return redirect(url_for("login"))

    item = Wishlist.query.filter_by(
        user_id=session["user_id"],
        product_id=product_id
    ).first()

    if item:
        db.session.delete(item)
        db.session.commit()
        flash("Product removed from wishlist.", "success")

    return redirect(url_for("wishlist"))


@app.route("/about")
def about():
    return render_template("about.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        if not name or not email or not password:
            flash("Please fill in all fields.", "danger")
            return redirect(url_for("register"))

        if User.query.filter_by(email=email).first():
            flash("This email is already registered.", "danger")
            return redirect(url_for("register"))

        user = User(
            name=name,
            email=email,
            password=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()

        flash("Registration successful. Please log in.", "success")
        return redirect(url_for("login"))

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")

        user = User.query.filter_by(email=email).first()

        if user and check_password_hash(user.password, password):
            session["user_id"] = user.id
            session["user_name"] = user.name
            flash("Welcome back!", "success")
            return redirect(url_for("home"))

        flash("Invalid email or password.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


@app.route("/alert/<int:product_id>", methods=["POST"])
def create_price_alert(product_id):
    if not login_required_view():
        return redirect(url_for("login"))

    target_price = request.form.get("target_price", type=float)
    if target_price is None or target_price <= 0:
        flash("Enter a valid target price.", "danger")
        return redirect(url_for("product_detail", product_id=product_id))

    alert = PriceAlert(
        user_id=session["user_id"],
        product_id=product_id,
        target_price=target_price
    )
    db.session.add(alert)
    db.session.commit()

    flash("Your price alert has been saved.", "success")
    return redirect(url_for("product_detail", product_id=product_id))


with app.app_context():
    db.create_all()

@app.route("/contact", methods=["GET", "POST"])
def contact():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()

        if not all([name, email, subject, message]):
            flash("Please fill in all fields.", "danger")
            return redirect(url_for("contact"))

        if len(name) > 100 or len(email) > 120 or len(subject) > 200:
            flash("One or more fields are too long.", "danger")
            return redirect(url_for("contact"))

        contact_message = ContactMessage(
            name=name,
            email=email,
            subject=subject,
            message=message
        )

        db.session.add(contact_message)
        db.session.commit()

        flash("Thank you! Your message has been submitted successfully.", "success")
        return redirect(url_for("contact"))

    return render_template("contact.html")



if __name__ == "__main__":
    app.run(debug=True)
