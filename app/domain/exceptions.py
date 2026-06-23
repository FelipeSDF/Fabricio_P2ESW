"""Erros de regra de negócio do domínio de pedidos.

São lançados pelo domínio/serviço e traduzidos para respostas HTTP na borda
(camada de API), mantendo o núcleo independente do framework web.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.domain.models import OrderStatus


class DomainError(Exception):
    """Erro genérico de regra de negócio."""


class OrderNotFound(DomainError):
    def __init__(self, order_id: str) -> None:
        self.order_id = order_id
        super().__init__(f"Pedido {order_id} não encontrado.")


class InvalidStatusTransition(DomainError):
    def __init__(self, current: "OrderStatus", target: "OrderStatus") -> None:
        self.current = current
        self.target = target
        super().__init__(
            f"Transição de status inválida: {current.value} -> {target.value}."
        )
