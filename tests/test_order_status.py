"""Testes do ciclo de vida do pedido: consulta por id, filtro e transições."""

from __future__ import annotations


def _create(client, **overrides) -> dict:
    payload = {"customer_name": "Ana", "product_name": "Mouse", "quantity": 1}
    payload.update(overrides)
    return client.post("/orders", json=payload).json()


def test_get_order_by_id(client):
    created = _create(client)

    response = client.get(f"/orders/{created['id']}")

    assert response.status_code == 200
    assert response.json()["id"] == created["id"]


def test_get_unknown_order_returns_404(client):
    response = client.get("/orders/inexistente")

    assert response.status_code == 404


def test_update_status_follows_lifecycle(client, publisher):
    order_id = _create(client)["id"]

    response = client.patch(f"/orders/{order_id}/status", json={"status": "PROCESSANDO"})

    assert response.status_code == 200
    assert response.json()["status"] == "PROCESSANDO"
    # Publicou criação e mudança de status.
    assert publisher.types() == ["order_created", "order_status_changed"]
    changed = publisher.published[-1]
    assert changed.data["previous_status"] == "PENDENTE"
    assert changed.data["status"] == "PROCESSANDO"


def test_invalid_transition_returns_409(client):
    order_id = _create(client)["id"]

    # PENDENTE -> CONCLUIDO não é permitido (precisa passar por PROCESSANDO).
    response = client.patch(f"/orders/{order_id}/status", json={"status": "CONCLUIDO"})

    assert response.status_code == 409


def test_update_status_unknown_order_returns_404(client):
    response = client.patch("/orders/inexistente/status", json={"status": "PROCESSANDO"})

    assert response.status_code == 404


def test_invalid_status_value_returns_422(client):
    order_id = _create(client)["id"]

    response = client.patch(f"/orders/{order_id}/status", json={"status": "VOANDO"})

    assert response.status_code == 422


def test_list_orders_filtered_by_status(client):
    pendente = _create(client, customer_name="Ana")["id"]
    em_processo = _create(client, customer_name="João")["id"]
    client.patch(f"/orders/{em_processo}/status", json={"status": "PROCESSANDO"})

    pendentes = client.get("/orders", params={"status": "PROCESSANDO"}).json()

    ids = {order["id"] for order in pendentes}
    assert ids == {em_processo}
    assert pendente not in ids


def test_readiness_ok_with_reachable_storage(client):
    response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json()["status"] == "ready"
