"""Unit tests for the order service. Database and product service are fakes."""
import pytest
import requests

import app as service

ORDER = {"customer": "Ali", "product_id": 1, "quantity": 2}


class FakeReply:
    def __init__(self, status_code, body):
        self.status_code, self.body = status_code, body

    def json(self):
        return self.body


@pytest.fixture
def client():
    return service.app.test_client()


def fake_product_service(monkeypatch, reply):
    """Record calls to the product service and give a fixed reply."""
    calls = []

    def post(url, json, timeout):
        calls.append(url)
        if isinstance(reply, Exception):
            raise reply
        return reply

    monkeypatch.setattr(service.requests, "post", post)
    return calls


def test_health(client):
    assert client.get("/health").status_code == 200


def test_order_is_saved_with_total(client, monkeypatch):
    fake_product_service(monkeypatch, FakeReply(200, {"name": "Mouse", "price": 100}))
    saved = []

    def query(sql, params=()):
        saved.append(params)
        return [{"id": 1}]

    monkeypatch.setattr(service.db, "query", query)
    assert client.post("/api/orders", json=ORDER).status_code == 201
    assert saved[0] == ("Ali", 1, "Mouse", 2, 200)


@pytest.mark.parametrize(
    "change", [{"customer": " "}, {"quantity": 0}, {"quantity": 101}, {"product_id": None}]
)
def test_bad_input_is_rejected(client, change):
    assert client.post("/api/orders", json={**ORDER, **change}).status_code == 400


def test_out_of_stock_message_is_passed_on(client, monkeypatch):
    fake_product_service(monkeypatch, FakeReply(409, {"error": "Not enough stock"}))
    reply = client.post("/api/orders", json=ORDER)
    assert (reply.status_code, reply.get_json()["error"]) == (409, "Not enough stock")


def test_product_service_down_returns_503(client, monkeypatch):
    fake_product_service(monkeypatch, requests.ConnectionError())
    assert client.post("/api/orders", json=ORDER).status_code == 503


def test_stock_is_released_if_saving_fails(client, monkeypatch):
    calls = fake_product_service(monkeypatch, FakeReply(200, {"name": "Mouse", "price": 100}))

    def broken(sql, params=()):
        raise RuntimeError("no database")

    monkeypatch.setattr(service.db, "query", broken)
    assert client.post("/api/orders", json=ORDER).status_code == 503
    assert calls[-1].endswith("/release")
