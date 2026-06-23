# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A FastAPI **orders** API for an e-commerce scenario, implementing `.spec/Especificações.txt` (and going beyond it with an order lifecycle). Creating an order persists it to **MongoDB** and publishes a domain event to both **RabbitMQ** (work queue) and **Kafka** (event topic). The whole stack runs via Docker Compose. Source and docs are in Portuguese.

Endpoints: `POST /orders`, `GET /orders` (optional `?status=` filter), `GET /orders/{id}`, `PATCH /orders/{id}/status`, `GET /health`, `GET /health/ready`.

## Commands

- **Run everything:** `docker compose up --build` — starts `api`, `mongodb`, `zookeeper`, `kafka`, `rabbitmq` (single command, as the spec requires).
- **Tests:** `pip install -r requirements.txt` then `pytest`. A single test: `pytest tests/test_orders.py::test_create_order_returns_201_with_pending_status`.
- **Run the API alone:** `uvicorn app.main:app` (config falls back to `localhost` defaults; brokers/Mongo must be reachable).

Ports: API/Swagger `:8000` (`/docs`), RabbitMQ UI `:15672` (guest/guest), Mongo `:27017`, Kafka host `:9094`.

## Architecture — SOLID layering

Dependencies point at abstractions; concrete infrastructure is wired only in the composition root. Layers (`app/`):

- **`domain/`** — `models.py` (`Order`, `OrderStatus`, and the status state machine `Order.change_status` with `_ALLOWED_TRANSITIONS`), `events.py` (`OrderEvent.created` / `.status_changed`, both serialized via `to_message()`), `exceptions.py` (`OrderNotFound`, `InvalidStatusTransition`). `id` is an auto-generated UUID; status defaults to `PENDENTE`. No infra imports.
- **`schemas/order.py`** — Pydantic request/response (`CreateOrderRequest`, `UpdateOrderStatusRequest`, `OrderResponse`). Keeps web concerns out of the domain.
- **`repositories/`** — `base.OrderRepository` (ABC: `add`/`get_by_id`/`update`/`list_all(status)`/`ping`) + `mongo` + `memory`. The order's UUID is stored as Mongo `_id`; the memory impl returns copies (`dataclasses.replace`) to mimic a real store.
- **`messaging/`** — `base.OrderEventPublisher` (ABC, single `publish(event)` method) + `kafka.py` + `rabbitmq.py` + `composite.py`. `CompositeOrderEventPublisher` fans one publish out to several backends, so adding a destination — or a new event type — doesn't touch the service (Open/Closed).
- **`services/order_service.py`** — `OrderService` (`create_order` / `get_order` / `list_orders` / `update_status` / `storage_ready`). Business logic depends only on the two ABCs, never on Mongo/Kafka/Rabbit (Dependency Inversion). Status validation lives in the domain, not the service.
- **`api/`** — `routes.py` (the `/orders` router) and `dependencies.py` (`get_order_service` reads `request.app.state.order_service`). Domain exceptions are mapped to HTTP (404/409) by `_register_exception_handlers` in `main.py`, so routes stay free of error translation.
- **`config.py`** — `Settings.from_env()`, the only place env vars are read.
- **`main.py`** — composition root.

### How `main.py` wiring works (important)

- `create_app(settings=None, *, order_service=None)` is a factory. In production it builds `MongoOrderRepository` + a composite Kafka/RabbitMQ publisher and injects them into `OrderService`. In tests, pass a ready `order_service` (in-memory repo + fake publisher) and **no infrastructure is touched**.
- Infra imports (`pymongo`, `kafka`, `pika`) are done **inside** `build_repository` / `build_event_publisher`, not at module top, so importing `app.main` stays light.
- There is **no module-level `app = create_app()`**. Instead `app` is exposed lazily via module `__getattr__` (PEP 562): `uvicorn app.main:app` builds it on attribute access, but importing the module (as the tests do) does not. If you reintroduce an eager `app = create_app()`, the test suite will fail trying to import pymongo/kafka.

### Tests

`tests/conftest.py` builds the app with `create_app(order_service=...)` using `InMemoryOrderRepository` and a `RecordingEventPublisher`. This is why the suite needs no MongoDB/Kafka/RabbitMQ and runs in well under a second. When changing the service/repository/publisher contracts, keep these fakes in sync.

## Gotchas

- **`kafka-python-ng`, not `kafka-python`.** The original `kafka-python==2.0.2` fails to import on Python 3.12 (`kafka.vendor.six.moves`). `kafka-python-ng` is a drop-in fork (`from kafka import ...` unchanged) that works on 3.11 (Docker) and 3.12 (local).
- **Kafka dual listener:** `kafka:9092` inside the Docker network (what the API uses) vs `localhost:9094` from the host.
- **Startup ordering:** the Kafka producer is created lazily with a bounded retry loop (`NoBrokersAvailable`), so the API tolerates the broker not being ready yet at first publish. Keep that resilience if you edit `messaging/kafka.py`.
