"""Schemas Pydantic que descrevem o contrato HTTP da API de pedidos.

Separar o schema (camada de entrada/saída) da entidade de domínio mantém o
domínio livre de detalhes de validação/serialização da web (SRP).
"""

from __future__ import annotations

from pydantic import BaseModel, Field

from app.domain.models import Order, OrderStatus


class CreateOrderRequest(BaseModel):
    """Corpo aceito no cadastro de um pedido."""

    customer_name: str = Field(..., min_length=1, examples=["Maria Silva"])
    product_name: str = Field(..., min_length=1, examples=["Teclado mecânico"])
    quantity: int = Field(..., gt=0, examples=[2])


class UpdateOrderStatusRequest(BaseModel):
    """Corpo aceito na atualização do status de um pedido."""

    status: OrderStatus = Field(..., examples=[OrderStatus.PROCESSANDO])


class OrderResponse(BaseModel):
    """Representação de um pedido devolvida pela API."""

    id: str
    customer_name: str
    product_name: str
    quantity: int
    status: OrderStatus
    created_at: str

    @classmethod
    def from_domain(cls, order: Order) -> "OrderResponse":
        """Converte a entidade de domínio no schema de resposta."""
        return cls(
            id=order.id,
            customer_name=order.customer_name,
            product_name=order.product_name,
            quantity=order.quantity,
            status=order.status,
            created_at=order.created_at,
        )
