"""Entidades de domínio do recurso de pedidos.

Esta camada não conhece banco de dados, HTTP ou brokers de mensageria.
É o núcleo da aplicação e nada aqui depende de detalhes de infraestrutura.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from uuid import uuid4

from app.domain.exceptions import InvalidStatusTransition


class OrderStatus(str, Enum):
    """Status possíveis de um pedido. Todo pedido novo nasce como PENDENTE."""

    PENDENTE = "PENDENTE"
    PROCESSANDO = "PROCESSANDO"
    CONCLUIDO = "CONCLUIDO"
    CANCELADO = "CANCELADO"


# Máquina de estados do pedido: de cada status, para quais é permitido ir.
# Concentrar a regra aqui evita que a transição seja validada solta pela API.
_ALLOWED_TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.PENDENTE: {OrderStatus.PROCESSANDO, OrderStatus.CANCELADO},
    OrderStatus.PROCESSANDO: {OrderStatus.CONCLUIDO, OrderStatus.CANCELADO},
    OrderStatus.CONCLUIDO: set(),
    OrderStatus.CANCELADO: set(),
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


@dataclass
class Order:
    """Pedido do domínio.

    O identificador único é gerado automaticamente (UUID) e o status inicial
    é sempre PENDENTE, conforme a especificação.
    """

    customer_name: str
    product_name: str
    quantity: int
    status: OrderStatus = OrderStatus.PENDENTE
    id: str = field(default_factory=lambda: str(uuid4()))
    created_at: str = field(default_factory=_now_iso)

    def change_status(self, new_status: OrderStatus) -> bool:
        """Aplica uma transição de status validando o ciclo de vida.

        Retorna True se o status mudou, False se já era o mesmo (no-op).
        Lança InvalidStatusTransition se a transição não for permitida.
        """
        if new_status == self.status:
            return False
        if new_status not in _ALLOWED_TRANSITIONS[self.status]:
            raise InvalidStatusTransition(self.status, new_status)
        self.status = new_status
        return True
