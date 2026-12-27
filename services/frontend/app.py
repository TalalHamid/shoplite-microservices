"""Frontend: the web pages. It gets all its data from the other two services."""
import os
import socket

import requests
from flask import Flask, flash, redirect, render_template, request, url_for

from metrics import init_metrics

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "development-only")
init_metrics(app, "frontend")

PRODUCT_URL = os.environ.get("PRODUCT_SERVICE_URL", "http://localhost:5001")
ORDER_URL = os.environ.get("ORDER_SERVICE_URL", "http://localhost:5002")


def fetch(url):
    """Return JSON from another service, or None if it cannot answer."""
    try:
        reply = requests.get(url, timeout=10)
        reply.raise_for_status()
        return reply.json()
    except requests.RequestException:
        app.logger.warning("Request failed: %s", url)
        return None


@app.context_processor
def footer():
    """Show which version and which pod answered."""
    return {"version": os.environ.get("APP_VERSION", "dev"), "pod": socket.gethostname()}


@app.get("/health")
@app.get("/ready", endpoint="ready")
def health():
    """Liveness and readiness: the web server answers."""
    return {"status": "ok", "version": os.environ.get("APP_VERSION", "dev")}


@app.get("/")
def index():
    """Show products, recommendations and the order form."""
    products = fetch(f"{PRODUCT_URL}/api/products?limit=12")
    pairs = fetch(f"{PRODUCT_URL}/api/recommendations")
    status = 200 if products is not None and pairs is not None else 503
    return render_template("index.html", products=products, pairs=pairs or []), status


@app.get("/orders")
def orders():
    """Show recent orders."""
    rows = fetch(f"{ORDER_URL}/api/orders")
    return render_template("orders.html", orders=rows), 200 if rows is not None else 503


@app.post("/orders")
def place_order():
    """Send the form to the order service."""
    payload = {
        "customer": request.form.get("customer", "").strip(),
        "product_id": request.form.get("product_id", type=int),
        "quantity": request.form.get("quantity", type=int),
    }
    try:
        reply = requests.post(f"{ORDER_URL}/api/orders", json=payload, timeout=15)
        body = reply.json()
    except requests.RequestException:
        flash("The order service is unavailable. Please try again.", "error")
        return redirect(url_for("index"))
    if reply.status_code == 201:
        flash(f"Order #{body['id']} placed for {body['product_name']}.", "success")
        return redirect(url_for("orders"))
    flash(body.get("error", "The order failed."), "error")
    return redirect(url_for("index"))
