"""Eventos de domínio publicados quando algo relevante acontece com um pedido.

Generalizar em um único OrderEvent (em vez de um método por tipo de evento)
deixa a publicação aberta para novos eventos sem alterar os publishers nem o
serviço — eles só serializam `to_message()`.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from app.domain.models import Order, OrderStatus


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass(frozen=True)
class OrderEvent:
    type: str
    order_id: str
    data: dict
    occurred_at: str

    @staticmethod
    def created(order: Order) -> "OrderEvent":
        return OrderEvent(
            type="order_created",
            order_id=order.id,
            data={
                "id": order.id,
                "customer_name": order.customer_name,
                "product_name": order.product_name,
                "quantity": order.quantity,
                "status": order.status.value,
            },
            occurred_at=_now_iso(),
        )

    @staticmethod
    def status_changed(order: Order, previous: OrderStatus) -> "OrderEvent":
        return OrderEvent(
            type="order_status_changed",
            order_id=order.id,
            data={
                "id": order.id,
                "previous_status": previous.value,
                "status": order.status.value,
            },
            occurred_at=_now_iso(),
        )

    def to_message(self) -> dict:
        """Representação serializável enviada aos brokers."""
        return {
            "event": self.type,
            "order_id": self.order_id,
            "occurred_at": self.occurred_at,
            "data": self.data,
        }
