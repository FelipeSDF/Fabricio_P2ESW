"""Composition root da aplicação.

Aqui as implementações concretas (Mongo, Kafka, RabbitMQ) são criadas e
injetadas no OrderService. É o único lugar que conhece a infraestrutura: as
demais camadas dependem apenas de abstrações.

As importações de infraestrutura são feitas dentro das funções de build para
que os testes possam importar este módulo sem exigir kafka/pika/pymongo.
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.api.routes import router as orders_router
from app.config import Settings
from app.domain.exceptions import InvalidStatusTransition, OrderNotFound
from app.messaging.base import OrderEventPublisher
from app.repositories.base import OrderRepository
from app.services.order_service import OrderService

logging.basicConfig(level=logging.INFO)


def _register_exception_handlers(app: FastAPI) -> None:
    """Traduz erros de domínio em respostas HTTP, mantendo as rotas limpas."""

    @app.exception_handler(OrderNotFound)
    async def _handle_not_found(_: Request, exc: OrderNotFound) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_404_NOT_FOUND, content={"detail": str(exc)}
        )

    @app.exception_handler(InvalidStatusTransition)
    async def _handle_invalid_transition(
        _: Request, exc: InvalidStatusTransition
    ) -> JSONResponse:
        return JSONResponse(
            status_code=status.HTTP_409_CONFLICT, content={"detail": str(exc)}
        )


def build_repository(settings: Settings) -> OrderRepository:
    from pymongo import MongoClient

    from app.repositories.mongo import MongoOrderRepository

    client = MongoClient(settings.mongodb_url)
    collection = client[settings.mongodb_database][settings.mongodb_collection]
    return MongoOrderRepository(collection)


def build_event_publisher(settings: Settings) -> OrderEventPublisher:
    from app.messaging.composite import CompositeOrderEventPublisher
    from app.messaging.kafka import KafkaOrderEventPublisher
    from app.messaging.rabbitmq import RabbitMQOrderEventPublisher

    return CompositeOrderEventPublisher(
        [
            RabbitMQOrderEventPublisher(settings.rabbitmq_url, settings.rabbitmq_queue),
            KafkaOrderEventPublisher(
                settings.kafka_bootstrap_servers, settings.kafka_topic
            ),
        ]
    )


def create_app(
    settings: Settings | None = None,
    *,
    order_service: OrderService | None = None,
) -> FastAPI:
    """Cria a aplicação FastAPI.

    Em produção, monta repositório Mongo + publisher composto (Kafka/RabbitMQ).
    Nos testes, recebe um `order_service` pronto (com repositório em memória e
    publisher fake), sem tocar em nenhuma infraestrutura.
    """
    settings = settings or Settings.from_env()
    event_publisher: OrderEventPublisher | None = None

    if order_service is None:
        repository = build_repository(settings)
        event_publisher = build_event_publisher(settings)
        order_service = OrderService(repository, event_publisher)

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        yield
        if event_publisher is not None:
            event_publisher.close()

    app = FastAPI(
        title="API de Pedidos",
        description="Cadastro e consulta de pedidos com MongoDB, RabbitMQ e Kafka.",
        version="1.0.0",
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.order_service = order_service

    _register_exception_handlers(app)
    app.include_router(orders_router)

    @app.get("/health", tags=["health"], summary="Liveness")
    def healthcheck() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/health/ready", tags=["health"], summary="Readiness")
    def readiness() -> JSONResponse:
        # Pronto somente se o armazenamento (MongoDB) responde.
        try:
            ready = order_service.storage_ready()
        except Exception:
            ready = False
        code = status.HTTP_200_OK if ready else status.HTTP_503_SERVICE_UNAVAILABLE
        return JSONResponse(
            status_code=code,
            content={"status": "ready" if ready else "unavailable"},
        )

    return app


# `app` é construído sob demanda (lazy) para que `uvicorn app.main:app` funcione
# sem que a simples importação deste módulo nos testes monte a infraestrutura
# real (Mongo/Kafka/RabbitMQ). Ver PEP 562.
_app: FastAPI | None = None


def __getattr__(name: str) -> FastAPI:
    global _app
    if name == "app":
        if _app is None:
            _app = create_app()
        return _app
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
