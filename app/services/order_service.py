"""Serviço de aplicação para o recurso de pedidos.

Concentra a regra de negócio (criar, consultar, listar e atualizar o status de
pedidos) e depende apenas de abstrações: OrderRepository e OrderEventPublisher.
Não sabe que existe Mongo, Kafka ou RabbitMQ — isso é decidido na composição
da aplicação (main).
"""

from __future__ import annotations

from app.domain.events import OrderEvent
from app.domain.models import Order, OrderStatus
from app.messaging.base import OrderEventPublisher
from app.repositories.base import OrderRepository
from app.schemas.order import CreateOrderRequest


class OrderService:
    def __init__(
        self,
        repository: OrderRepository,
        event_publisher: OrderEventPublisher,
    ) -> None:
        self._repository = repository
        self._event_publisher = event_publisher

    def create_order(self, data: CreateOrderRequest) -> Order:
        """Cria um pedido: gera o id, persiste e publica o evento de criação.

        O status inicial PENDENTE vem do default da entidade Order.
        """
        order = Order(
            customer_name=data.customer_name,
            product_name=data.product_name,
            quantity=data.quantity,
        )
        self._repository.add(order)
        self._event_publisher.publish(OrderEvent.created(order))
        return order

    def get_order(self, order_id: str) -> Order:
        """Retorna um pedido pelo id (lança OrderNotFound se não existir)."""
        return self._repository.get_by_id(order_id)

    def list_orders(self, status: OrderStatus | None = None) -> list[Order]:
        return self._repository.list_all(status)

    def update_status(self, order_id: str, new_status: OrderStatus) -> Order:
        """Aplica uma transição de status e publica o evento correspondente.

        A validação da transição é responsabilidade do domínio (Order). Se o
        status não mudar (já era o mesmo), nada é persistido nem publicado.
        """
        order = self._repository.get_by_id(order_id)
        previous = order.status
        if order.change_status(new_status):
            self._repository.update(order)
            self._event_publisher.publish(OrderEvent.status_changed(order, previous))
        return order

    def storage_ready(self) -> bool:
        """Verifica se o armazenamento está acessível (readiness)."""
        return self._repository.ping()
