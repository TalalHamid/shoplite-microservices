"""Unit tests for the frontend. The other services are replaced by fakes."""
import pytest
import requests

import app as service

PRODUCTS = [{"id": 1, "name": "Mouse", "price": 100, "stock": 5}]


class FakeReply:
    def __init__(self, status_code, body):
        self.status_code, self.body = status_code, body

    def json(self):
        return self.body


@pytest.fixture
def client():
    return service.app.test_client()


def test_health_shows_version(client, monkeypatch):
    monkeypatch.setenv("APP_VERSION", "7")
    assert client.get("/health").get_json()["version"] == "7"


def test_home_page_lists_products(client, monkeypatch):
    monkeypatch.setattr(service, "fetch", lambda url: PRODUCTS if "limit" in url else [])
    reply = client.get("/")
    assert reply.status_code == 200
    assert b"Mouse" in reply.data


def test_home_page_reports_product_service_down(client, monkeypatch):
    monkeypatch.setattr(service, "fetch", lambda url: None)
    reply = client.get("/")
    assert reply.status_code == 503
    assert b"product service is unavailable" in reply.data


@pytest.mark.parametrize(
    "status, body, page",
    [
        (201, {"id": 4, "product_name": "Mouse"}, "/orders"),
        (409, {"error": "Not enough stock"}, "/"),
    ],
)
def test_order_result_decides_next_page(client, monkeypatch, status, body, page):
    monkeypatch.setattr(service.requests, "post", lambda *a, **k: FakeReply(status, body))
    reply = client.post("/orders", data={"customer": "Ali", "product_id": 1, "quantity": 1})
    assert reply.headers["Location"] == page


def test_order_service_down_shows_message(client, monkeypatch):
    def broken(*args, **kwargs):
        raise requests.ConnectionError()

    monkeypatch.setattr(service.requests, "post", broken)
    monkeypatch.setattr(service, "fetch", lambda url: [])
    reply = client.post("/orders", data={"customer": "Ali"}, follow_redirects=True)
    assert b"order service is unavailable" in reply.data
