"""Repositório de pedidos em memória.

Mesma interface do repositório Mongo (Liskov), usado nos testes para validar
a regra de negócio sem depender de um banco real. Devolve cópias para imitar
o comportamento de um banco (objetos não são compartilhados por referência).
"""

from __future__ import annotations

from dataclasses import replace
from threading import Lock

from app.domain.exceptions import OrderNotFound
from app.domain.models import Order, OrderStatus
from app.repositories.base import OrderRepository


class InMemoryOrderRepository(OrderRepository):
    def __init__(self) -> None:
        self._orders: dict[str, Order] = {}
        self._lock = Lock()

    def add(self, order: Order) -> Order:
        with self._lock:
            self._orders[order.id] = replace(order)
        return order

    def get_by_id(self, order_id: str) -> Order:
        with self._lock:
            order = self._orders.get(order_id)
            if order is None:
                raise OrderNotFound(order_id)
            return replace(order)

    def update(self, order: Order) -> Order:
        with self._lock:
            if order.id not in self._orders:
                raise OrderNotFound(order.id)
            self._orders[order.id] = replace(order)
        return order

    def list_all(self, status: OrderStatus | None = None) -> list[Order]:
        with self._lock:
            orders = list(self._orders.values())
        if status is not None:
            orders = [order for order in orders if order.status == status]
        return [replace(order) for order in orders]
