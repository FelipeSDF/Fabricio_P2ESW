"""Publicação de eventos de pedido no Kafka.

Modelo de evento/stream: o pedido criado vira um evento em um tópico, pronto
para ser consumido por outros sistemas.
"""

from __future__ import annotations

import json
import logging
import time
from threading import Lock

from kafka import KafkaProducer
from kafka.errors import NoBrokersAvailable

from app.domain.events import OrderEvent
from app.messaging.base import OrderEventPublisher

logger = logging.getLogger(__name__)


class KafkaOrderEventPublisher(OrderEventPublisher):
    def __init__(
        self,
        bootstrap_servers: str,
        topic: str,
        *,
        max_retries: int = 10,
        retry_delay: float = 3.0,
    ) -> None:
        self._bootstrap_servers = bootstrap_servers
        self._topic = topic
        self._max_retries = max_retries
        self._retry_delay = retry_delay
        # O producer é criado sob demanda (lazy) e reutilizado entre publicações.
        self._producer: KafkaProducer | None = None
        self._lock = Lock()

    def publish(self, event: OrderEvent) -> None:
        producer = self._get_producer()
        producer.send(self._topic, event.to_message())
        producer.flush()

    def close(self) -> None:
        with self._lock:
            if self._producer is not None:
                self._producer.close()
                self._producer = None

    def _get_producer(self) -> KafkaProducer:
        with self._lock:
            if self._producer is not None:
                return self._producer

            # Na subida via Compose o broker pode ainda não estar pronto:
            # tentamos algumas vezes antes de desistir, em vez de falhar de imediato.
            attempt = 0
            while True:
                try:
                    self._producer = KafkaProducer(
                        bootstrap_servers=self._bootstrap_servers,
                        value_serializer=lambda value: json.dumps(value).encode("utf-8"),
                    )
                    return self._producer
                except NoBrokersAvailable:
                    attempt += 1
                    if attempt >= self._max_retries:
                        raise
                    logger.warning(
                        "Kafka indisponível (tentativa %s/%s). Nova tentativa em %ss.",
                        attempt,
                        self._max_retries,
                        self._retry_delay,
                    )
                    time.sleep(self._retry_delay)
