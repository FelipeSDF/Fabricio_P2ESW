"""Publicação de eventos de pedido no RabbitMQ.

Modelo de fila de trabalho: o evento entra em uma fila durável, contendo as
informações mínimas para identificar o pedido.
"""

from __future__ import annotations

import json

import pika

from app.domain.events import OrderEvent
from app.messaging.base import OrderEventPublisher


class RabbitMQOrderEventPublisher(OrderEventPublisher):
    def __init__(self, url: str, queue: str) -> None:
        self._url = url
        self._queue = queue

    def publish(self, event: OrderEvent) -> None:
        body = json.dumps(event.to_message())
        connection = None
        try:
            connection = pika.BlockingConnection(pika.URLParameters(self._url))
            channel = connection.channel()
            # Garante que a fila exista e seja durável antes de publicar.
            channel.queue_declare(queue=self._queue, durable=True)
            channel.basic_publish(
                exchange="",
                routing_key=self._queue,
                body=body,
                # delivery_mode=2 torna a mensagem persistente.
                properties=pika.BasicProperties(delivery_mode=2),
            )
        finally:
            if connection is not None and connection.is_open:
                connection.close()
