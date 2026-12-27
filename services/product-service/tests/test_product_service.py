"""Unit tests for the product service. The database is replaced by fakes."""
import pytest

import app as service
from recommendations import similarity, top_pairs

MOUSE = {"id": 1, "name": "Mouse (Black)", "price": 100, "stock": 5, "tags": "office,black"}
LAMP = {"id": 2, "name": "Lamp (Black)", "price": 100, "stock": 5, "tags": "office,black"}
BALL = {"id": 3, "name": "Ball (Red)", "price": 10, "stock": 5, "tags": "sports,red"}


@pytest.fixture
def client():
    return service.app.test_client()


def fake_rows(monkeypatch, *results):
    """Make each database call return the next result."""
    pending = list(results)
    monkeypatch.setattr(service.db, "query", lambda sql, params=(): pending.pop(0))


def test_health(client):
    assert client.get("/health").status_code == 200


def test_ready_fails_without_database(client, monkeypatch):
    def broken(sql, params=()):
        raise RuntimeError("no database")

    monkeypatch.setattr(service.db, "query", broken)
    assert client.get("/ready").status_code == 503


def test_list_products(client, monkeypatch):
    fake_rows(monkeypatch, [MOUSE, LAMP])
    assert len(client.get("/api/products").get_json()) == 2


def test_missing_product_returns_404(client, monkeypatch):
    fake_rows(monkeypatch, [])
    assert client.get("/api/products/99").status_code == 404


def test_reserve_returns_product(client, monkeypatch):
    fake_rows(monkeypatch, [MOUSE])
    reply = client.post("/api/products/1/reserve", json={"quantity": 2})
    assert reply.status_code == 200


def test_reserve_more_than_stock_returns_409(client, monkeypatch):
    fake_rows(monkeypatch, [], [{"id": 1}])
    reply = client.post("/api/products/1/reserve", json={"quantity": 50})
    assert reply.status_code == 409


@pytest.mark.parametrize("quantity", [0, -1, "two", None])
def test_reserve_rejects_bad_quantity(client, quantity):
    reply = client.post("/api/products/1/reserve", json={"quantity": quantity})
    assert reply.status_code == 400


def test_similarity_and_best_pair():
    assert similarity(MOUSE, LAMP) == pytest.approx(1.0)
    assert similarity(MOUSE, BALL) < 0.1
    assert top_pairs([MOUSE, LAMP, BALL], count=1)[0]["second"] == "Lamp (Black)"


def test_cache_avoids_second_calculation(client, monkeypatch):
    fake_rows(monkeypatch, [MOUSE, LAMP])
    monkeypatch.setenv("RECOMMENDATION_CACHE_SECONDS", "30")
    monkeypatch.setitem(service._cache, "data", None)
    first = client.get("/api/recommendations").get_json()
    assert client.get("/api/recommendations").get_json() == first
