"""Fixtures de teste.

Graças à inversão de dependência, os testes montam o OrderService com um
repositório em memória e um publisher que apenas registra os eventos. Assim a
API é exercitada de ponta a ponta sem MongoDB, Kafka ou RabbitMQ.
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.domain.events import OrderEvent
from app.main import create_app
from app.messaging.base import OrderEventPublisher
from app.repositories.memory import InMemoryOrderRepository
from app.services.order_service import OrderService


class RecordingEventPublisher(OrderEventPublisher):
    """Publisher fake que guarda os eventos publicados, para inspeção."""

    def __init__(self) -> None:
        self.published: list[OrderEvent] = []

    def publish(self, event: OrderEvent) -> None:
        self.published.append(event)

    def types(self) -> list[str]:
        return [event.type for event in self.published]


@pytest.fixture
def repository() -> InMemoryOrderRepository:
    return InMemoryOrderRepository()


@pytest.fixture
def publisher() -> RecordingEventPublisher:
    return RecordingEventPublisher()


@pytest.fixture
def client(
    repository: InMemoryOrderRepository,
    publisher: RecordingEventPublisher,
) -> TestClient:
    service = OrderService(repository, publisher)
    app = create_app(order_service=service)
    return TestClient(app)
