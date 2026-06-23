"""Abstração de publicação de eventos de pedido (Dependency Inversion).

O serviço de aplicação publica eventos através desta interface, sem saber se
por trás existe Kafka, RabbitMQ, ambos ou nenhum (nos testes).
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from app.domain.events import OrderEvent


class OrderEventPublisher(ABC):
    @abstractmethod
    def publish(self, event: OrderEvent) -> None:
        """Publica um evento de pedido."""

    def close(self) -> None:
        """Libera recursos (conexões/producers). No-op por padrão."""
