"""Implementação do repositório de pedidos sobre MongoDB."""

from __future__ import annotations

from pymongo.collection import Collection

from app.domain.exceptions import OrderNotFound
from app.domain.models import Order, OrderStatus
from app.repositories.base import OrderRepository


class MongoOrderRepository(OrderRepository):
    """Persiste pedidos em uma coleção dedicada do MongoDB.

    O `id` do pedido (UUID) é usado como `_id` do documento, evitando um
    ObjectId paralelo e garantindo unicidade no próprio banco.
    """

    def __init__(self, collection: Collection) -> None:
        self._collection = collection

    def add(self, order: Order) -> Order:
        self._collection.insert_one(self._to_document(order))
        return order

    def get_by_id(self, order_id: str) -> Order:
        document = self._collection.find_one({"_id": order_id})
        if document is None:
            raise OrderNotFound(order_id)
        return self._to_order(document)

    def update(self, order: Order) -> Order:
        result = self._collection.replace_one(
            {"_id": order.id}, self._to_document(order)
        )
        if result.matched_count == 0:
            raise OrderNotFound(order.id)
        return order

    def list_all(self, status: OrderStatus | None = None) -> list[Order]:
        query = {} if status is None else {"status": status.value}
        return [self._to_order(doc) for doc in self._collection.find(query)]

    def ping(self) -> bool:
        self._collection.database.client.admin.command("ping")
        return True

    @staticmethod
    def _to_document(order: Order) -> dict:
        return {
            "_id": order.id,
            "customer_name": order.customer_name,
            "product_name": order.product_name,
            "quantity": order.quantity,
            "status": order.status.value,
            "created_at": order.created_at,
        }

    @staticmethod
    def _to_order(document: dict) -> Order:
        return Order(
            id=document["_id"],
            customer_name=document["customer_name"],
            product_name=document["product_name"],
            quantity=document["quantity"],
            status=OrderStatus(document["status"]),
            created_at=document["created_at"],
        )
