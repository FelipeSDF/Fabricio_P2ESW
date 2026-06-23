"""Configuração da aplicação lida do ambiente.

Centraliza o acesso às variáveis de ambiente para que nenhuma outra parte do
código precise chamar os.getenv diretamente. Os defaults apontam para
localhost, úteis ao rodar fora do Docker; o docker-compose sobrescreve com os
hostnames da rede interna.
"""

from __future__ import annotations

import os
from dataclasses import dataclass


@dataclass(slots=True, frozen=True)
class Settings:
    # MongoDB — banco principal da aplicação.
    mongodb_url: str
    mongodb_database: str
    mongodb_collection: str
    # Kafka — tópico de eventos.
    kafka_bootstrap_servers: str
    kafka_topic: str
    # RabbitMQ — fila de trabalho.
    rabbitmq_url: str
    rabbitmq_queue: str

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            mongodb_url=os.getenv("MONGODB_URL", "mongodb://localhost:27017"),
            mongodb_database=os.getenv("MONGODB_DATABASE", "ecommerce"),
            mongodb_collection=os.getenv("MONGODB_COLLECTION", "orders"),
            kafka_bootstrap_servers=os.getenv(
                "KAFKA_BOOTSTRAP_SERVERS", "localhost:9094"
            ),
            kafka_topic=os.getenv("KAFKA_TOPIC", "orders-events"),
            rabbitmq_url=os.getenv(
                "RABBITMQ_URL", "amqp://guest:guest@localhost:5672/%2F"
            ),
            rabbitmq_queue=os.getenv("RABBITMQ_QUEUE", "orders-queue"),
        )
