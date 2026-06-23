"""Rotas HTTP do recurso de pedidos.

A camada de API só traduz HTTP <-> serviço: valida o corpo com Pydantic,
chama o OrderService e serializa a resposta. Nenhuma regra de negócio aqui —
erros de domínio sobem como exceções e são tratados por handlers globais.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import get_order_service
from app.domain.models import OrderStatus
from app.schemas.order import (
    CreateOrderRequest,
    OrderResponse,
    UpdateOrderStatusRequest,
)
from app.services.order_service import OrderService

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post(
    "",
    response_model=OrderResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar pedido",
)
def create_order(
    payload: CreateOrderRequest,
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order = service.create_order(payload)
    return OrderResponse.from_domain(order)


@router.get(
    "",
    response_model=list[OrderResponse],
    summary="Listar pedidos",
)
def list_orders(
    status: OrderStatus | None = Query(
        default=None, description="Filtra os pedidos por status."
    ),
    service: OrderService = Depends(get_order_service),
) -> list[OrderResponse]:
    return [OrderResponse.from_domain(order) for order in service.list_orders(status)]


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    summary="Consultar pedido por id",
)
def get_order(
    order_id: str,
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    return OrderResponse.from_domain(service.get_order(order_id))


@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    summary="Atualizar status do pedido",
)
def update_order_status(
    order_id: str,
    payload: UpdateOrderStatusRequest,
    service: OrderService = Depends(get_order_service),
) -> OrderResponse:
    order = service.update_status(order_id, payload.status)
    return OrderResponse.from_domain(order)
