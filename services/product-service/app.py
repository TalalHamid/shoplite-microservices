"""Product service: catalogue, stock and recommendations."""
import os
import time

from flask import Flask, jsonify, request

import db
from metrics import init_metrics
from recommendations import top_pairs

app = Flask(__name__)
init_metrics(app, "product-service")

BASE_PRODUCTS = [
    ("Wireless Mouse", 1800, "electronics,office,wireless"),
    ("Mechanical Keyboard", 7500, "electronics,office,gaming"),
    ("USB-C Hub", 4200, "electronics,office,travel"),
    ("Laptop Stand", 3500, "office,metal,desk"),
    ("Desk Lamp", 2600, "office,home,desk"),
    ("Notebook Set", 700, "office,paper,study"),
    ("Water Bottle", 1200, "travel,home,sports"),
    ("Backpack", 5200, "travel,study,sports"),
    ("Bluetooth Speaker", 6400, "electronics,home,wireless"),
    ("Phone Case", 900, "electronics,travel,plastic"),
    ("Coffee Mug", 650, "home,office,ceramic"),
    ("Yoga Mat", 2300, "sports,home,fitness"),
]
COLOURS = ["Black", "White", "Blue", "Red", "Green", "Grey", "Orange", "Pink", "Brown", "Silver"]
_cache = {"expires": 0.0, "data": None}


def init_db():
    """Create and fill the table. The lock stops two pods doing it at once."""
    with db.get_pool().connection() as connection:
        connection.execute("SELECT pg_advisory_xact_lock(1001)")
        connection.execute(
            """CREATE TABLE IF NOT EXISTS products (
                   id SERIAL PRIMARY KEY,
                   name TEXT NOT NULL,
                   price INTEGER NOT NULL,
                   tags TEXT NOT NULL,
                   stock INTEGER NOT NULL CHECK (stock >= 0))"""
        )
        count = connection.execute("SELECT COUNT(*) AS total FROM products").fetchone()
        if count["total"] == 0:
            for index, colour in enumerate(COLOURS):
                for name, price, tags in BASE_PRODUCTS:
                    connection.execute(
                        "INSERT INTO products (name, price, tags, stock) VALUES (%s, %s, %s, %s)",
                        (f"{name} ({colour})", price + index * 25, f"{tags},{colour.lower()}", 1000),
                    )


@app.get("/health")
def health():
    """Liveness: the process is running."""
    return {"status": "ok"}


@app.get("/ready")
def ready():
    """Readiness: the database answers."""
    try:
        db.query("SELECT 1")
    except Exception:  # any database problem means "not ready"
        return {"status": "database unavailable"}, 503
    return {"status": "ready"}


@app.get("/api/products")
def list_products():
    """Return products in ID order."""
    limit = min(max(request.args.get("limit", 12, type=int), 1), 120)
    return jsonify(db.query("SELECT id, name, price, stock FROM products ORDER BY id LIMIT %s", (limit,)))


@app.get("/api/products/<int:product_id>")
def get_product(product_id):
    """Return one product."""
    rows = db.query("SELECT id, name, price, stock FROM products WHERE id = %s", (product_id,))
    return jsonify(rows[0]) if rows else (jsonify(error="Product not found"), 404)


def change_stock(product_id, sign):
    """Add to or take from the stock in one atomic statement."""
    quantity = (request.get_json(silent=True) or {}).get("quantity")
    if not isinstance(quantity, int) or isinstance(quantity, bool) or quantity < 1:
        return jsonify(error="Quantity must be a whole number of 1 or more"), 400
    rows = db.query(
        """UPDATE products SET stock = stock + %s
           WHERE id = %s AND stock + %s >= 0
           RETURNING id, name, price, stock""",
        (sign * quantity, product_id, sign * quantity),
    )
    if rows:
        return jsonify(rows[0])
    if db.query("SELECT id FROM products WHERE id = %s", (product_id,)):
        return jsonify(error="Not enough stock"), 409
    return jsonify(error="Product not found"), 404


@app.post("/api/products/<int:product_id>/reserve")
def reserve(product_id):
    """Take stock for an order."""
    return change_stock(product_id, -1)


@app.post("/api/products/<int:product_id>/release")
def release(product_id):
    """Give stock back when an order could not be saved."""
    return change_stock(product_id, 1)


@app.get("/api/recommendations")
def recommendations():
    """Return the best product pairs.

    Every pair of products is compared, which uses a lot of CPU. Setting
    RECOMMENDATION_CACHE_SECONDS above 0 keeps the answer for that long.
    """
    seconds = float(os.environ.get("RECOMMENDATION_CACHE_SECONDS", "0"))
    if seconds > 0 and _cache["data"] is not None and time.monotonic() < _cache["expires"]:
        return jsonify(_cache["data"])
    data = top_pairs(db.query("SELECT id, name, price, tags FROM products ORDER BY id"))
    if seconds > 0:
        _cache.update(data=data, expires=time.monotonic() + seconds)
    return jsonify(data)
