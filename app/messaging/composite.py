"""Publicador composto que distribui o evento para vários publishers.

Permite que o serviço publique "uma vez" e o evento chegue ao RabbitMQ e ao
Kafka. Adicionar/remover um destino não exige mudar o serviço (Open/Closed).
"""

from __future__ import annotations

from collections.abc import Iterable

from app.domain.events import OrderEvent
from app.messaging.base import OrderEventPublisher


class CompositeOrderEventPublisher(OrderEventPublisher):
    def __init__(self, publishers: Iterable[OrderEventPublisher]) -> None:
        self._publishers = list(publishers)

    def publish(self, event: OrderEvent) -> None:
        for publisher in self._publishers:
            publisher.publish(event)

    def close(self) -> None:
        for publisher in self._publishers:
            publisher.close()
