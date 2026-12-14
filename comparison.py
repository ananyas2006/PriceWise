
import sqlite3

DATABASE = "pricewise.db"


def search_products(keyword="", category=""):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    query = """
        SELECT
            Products.id,
            Products.name,
            Products.category,
            Products.description,
            MIN(Offers.price) AS lowest_price
        FROM Products
        LEFT JOIN Offers
        ON Products.id = Offers.product_id
        WHERE Products.name LIKE ?
    """

    params = [f"%{keyword}%"]

    if category:
        query += " AND Products.category = ?"
        params.append(category)

    query += " GROUP BY Products.id"

    cursor.execute(query, params)
    products = cursor.fetchall()
    conn.close()

    return products


def get_product(product_id):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM Products WHERE id = ?",
        (product_id,)
    )

    product = cursor.fetchone()
    conn.close()

    return product


def get_price_history(product_id):
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM Price_History WHERE product_id = ? ORDER BY date",
        (product_id,)
    )

    history = cursor.fetchall()
    conn.close()

    return history


