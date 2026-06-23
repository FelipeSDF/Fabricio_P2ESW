"""Provedores de dependência para a camada HTTP.

O serviço é montado uma única vez na composição da aplicação e guardado em
app.state. As rotas o recebem via Depends, e os testes podem sobrescrever este
provedor (dependency_overrides) para injetar um serviço com fakes.
"""

from __future__ import annotations

from fastapi import Request

from app.services.order_service import OrderService


def get_order_service(request: Request) -> OrderService:
    return request.app.state.order_service
