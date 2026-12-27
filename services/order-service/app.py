"""Order service: reserves stock in the product service, then saves the order."""
import os

import requests
from flask import Flask, jsonify, request

import db
from metrics import init_metrics

app = Flask(__name__)
init_metrics(app, "order-service")

PRODUCT_URL = os.environ.get("PRODUCT_SERVICE_URL", "http://localhost:5001")


def init_db():
    """Create the table. The lock stops two pods doing it at once."""
    with db.get_pool().connection() as connection:
        connection.execute("SELECT pg_advisory_xact_lock(1002)")
        connection.execute(
            """CREATE TABLE IF NOT EXISTS orders (
                   id SERIAL PRIMARY KEY,
                   customer TEXT NOT NULL,
                   product_id INTEGER NOT NULL,
                   product_name TEXT NOT NULL,
                   quantity INTEGER NOT NULL,
                   total INTEGER NOT NULL,
                   created_at TIMESTAMPTZ NOT NULL DEFAULT now())"""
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


@app.get("/api/orders")
def list_orders():
    """Return the 20 newest orders."""
    return jsonify(
        db.query(
            """SELECT id, customer, product_name, quantity, total
               FROM orders ORDER BY id DESC LIMIT 20"""
        )
    )


@app.post("/api/orders")
def create_order():
    """Check the input, reserve stock and save the order."""
    data = request.get_json(silent=True) or {}
    customer = str(data.get("customer", "")).strip()
    product_id, quantity = data.get("product_id"), data.get("quantity")
    if not customer or len(customer) > 80:
        return jsonify(error="Customer name is required (80 characters at most)"), 400
    if not isinstance(product_id, int) or not isinstance(quantity, int) or not 1 <= quantity <= 100:
        return jsonify(error="Quantity must be between 1 and 100"), 400

    url = f"{PRODUCT_URL}/api/products/{product_id}"
    try:
        reply = requests.post(f"{url}/reserve", json={"quantity": quantity}, timeout=5)
    except requests.RequestException:
        return jsonify(error="Product service is unavailable"), 503
    if reply.status_code != 200:
        message = "Product service error"
        if reply.status_code in (404, 409):
            message = reply.json()["error"]
        return jsonify(error=message), reply.status_code if reply.status_code < 500 else 503

    product = reply.json()
    try:
        rows = db.query(
            """INSERT INTO orders (customer, product_id, product_name, quantity, total)
               VALUES (%s, %s, %s, %s, %s)
               RETURNING id, customer, product_name, quantity, total""",
            (customer, product_id, product["name"], quantity, product["price"] * quantity),
        )
    except Exception:
        # The order was not saved, so give the stock back.
        app.logger.exception("Could not save the order")
        try:
            requests.post(f"{url}/release", json={"quantity": quantity}, timeout=5)
        except requests.RequestException:
            app.logger.exception("Could not release the stock")
        return jsonify(error="Order could not be saved"), 503
    return jsonify(rows[0]), 201
