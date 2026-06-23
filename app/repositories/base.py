"""Abstração de persistência de pedidos (Dependency Inversion).

O serviço de aplicação depende desta interface, e não de MongoDB diretamente.
Qualquer implementação (Mongo, memória, outro banco) pode ser injetada sem
alterar a regra de negócio (Open/Closed + Liskov).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.models import Order, OrderStatus


class OrderRepository(ABC):
    @abstractmethod
    def add(self, order: Order) -> Order:
        """Persiste um pedido e o devolve."""

    @abstractmethod
    def get_by_id(self, order_id: str) -> Order:
        """Busca um pedido pelo id. Lança OrderNotFound se não existir."""

    @abstractmethod
    def update(self, order: Order) -> Order:
        """Atualiza um pedido existente. Lança OrderNotFound se não existir."""

    @abstractmethod
    def list_all(self, status: OrderStatus | None = None) -> list[Order]:
        """Lista pedidos, opcionalmente filtrando por status."""

    def ping(self) -> bool:
        """Indica se o armazenamento está acessível. Por padrão, True."""
        return True
