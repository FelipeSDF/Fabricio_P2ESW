"""Testes da API de pedidos: cadastro e listagem (requisitos mínimos)."""

from __future__ import annotations


def _payload(**overrides):
    base = {"customer_name": "Maria Silva", "product_name": "Teclado", "quantity": 2}
    base.update(overrides)
    return base


def test_create_order_returns_201_with_pending_status(client):
    response = client.post("/orders", json=_payload())

    assert response.status_code == 201
    body = response.json()
    assert body["id"]
    assert body["customer_name"] == "Maria Silva"
    assert body["product_name"] == "Teclado"
    assert body["quantity"] == 2
    # Todo pedido nasce PENDENTE.
    assert body["status"] == "PENDENTE"


def test_create_order_publishes_event(client, publisher):
    client.post("/orders", json=_payload())

    assert publisher.types() == ["order_created"]
    event = publisher.published[0]
    assert event.data["customer_name"] == "Maria Silva"
    assert event.data["status"] == "PENDENTE"


def test_create_order_generates_unique_ids(client):
    first = client.post("/orders", json=_payload()).json()
    second = client.post("/orders", json=_payload()).json()

    assert first["id"] != second["id"]


def test_list_orders_starts_empty(client):
    response = client.get("/orders")

    assert response.status_code == 200
    assert response.json() == []


def test_list_orders_returns_created_orders(client):
    client.post("/orders", json=_payload(customer_name="Ana"))
    client.post("/orders", json=_payload(customer_name="João"))

    response = client.get("/orders")

    assert response.status_code == 200
    names = {order["customer_name"] for order in response.json()}
    assert names == {"Ana", "João"}


def test_create_order_rejects_non_positive_quantity(client):
    response = client.post("/orders", json=_payload(quantity=0))

    assert response.status_code == 422


def test_create_order_rejects_empty_customer_name(client):
    response = client.post("/orders", json=_payload(customer_name=""))

    assert response.status_code == 422
