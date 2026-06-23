# API de Pedidos — FastAPI + MongoDB + RabbitMQ + Kafka

API de gerenciamento de pedidos para um cenário de e-commerce. Ao cadastrar um
pedido, a aplicação persiste no **MongoDB** e publica o evento de criação no
**RabbitMQ** (fila de trabalho) e no **Kafka** (tópico de eventos). Todo o
ambiente sobe com **Docker Compose** em um único comando.

## Arquitetura (organizada por SOLID)

O código é dividido em camadas, cada uma com uma responsabilidade, e as
dependências apontam para abstrações — não para detalhes de infraestrutura.

```text
app/
|-- domain/        # Núcleo de negócio, sem infra.
|   |-- models.py      Order, OrderStatus e a máquina de estados do ciclo de vida
|   |-- events.py      OrderEvent (order_created / order_status_changed)
|   `-- exceptions.py  OrderNotFound, InvalidStatusTransition
|-- schemas/       # Contrato HTTP (Pydantic): entrada e saída da API.
|-- repositories/  # Persistência: interface + Mongo + memória (testes).
|   |-- base.py        OrderRepository (abstração)
|   |-- mongo.py       MongoOrderRepository
|   `-- memory.py      InMemoryOrderRepository
|-- messaging/     # Publicação de eventos: interface + Kafka + RabbitMQ.
|   |-- base.py        OrderEventPublisher (abstração)
|   |-- kafka.py       KafkaOrderEventPublisher
|   |-- rabbitmq.py    RabbitMQOrderEventPublisher
|   `-- composite.py   CompositeOrderEventPublisher (fan-out p/ vários destinos)
|-- services/      # Regra de negócio (OrderService). Depende só de abstrações.
|-- api/           # Rotas HTTP e injeção de dependência.
|-- config.py      # Settings lidas do ambiente.
`-- main.py        # Composition root: cria as implementações concretas e injeta.
```

Como os princípios SOLID aparecem:

- **S — Responsabilidade única:** cada camada faz uma coisa. Repositório
  persiste, publisher publica, serviço orquestra, rota traduz HTTP.
- **O — Aberto/Fechado:** o `CompositeOrderEventPublisher` permite adicionar um
  novo destino de mensageria sem alterar o `OrderService`.
- **L — Substituição de Liskov:** `MongoOrderRepository` e
  `InMemoryOrderRepository` são intercambiáveis; os testes usam o de memória.
- **I — Segregação de interfaces:** abstrações pequenas e focadas
  (`OrderRepository`, `OrderEventPublisher`).
- **D — Inversão de dependência:** o `OrderService` depende das interfaces; as
  implementações concretas são montadas e injetadas só no `main.py`.

## Endpoints

| Método | Rota                      | Descrição                                      |
|--------|---------------------------|------------------------------------------------|
| POST   | `/orders`                 | Cadastra um pedido (status PENDENTE)           |
| GET    | `/orders`                 | Lista pedidos; aceita `?status=` para filtrar  |
| GET    | `/orders/{id}`            | Consulta um pedido por id (404 se não existir) |
| PATCH  | `/orders/{id}/status`     | Atualiza o status seguindo o ciclo de vida     |
| GET    | `/health`                 | Liveness                                       |
| GET    | `/health/ready`           | Readiness (verifica o MongoDB)                 |

Cada pedido tem: `id` (UUID gerado), `customer_name`, `product_name`,
`quantity`, `status` (inicia em `PENDENTE`) e `created_at`.

### Ciclo de vida do status

A transição é validada no domínio (`Order.change_status`). Transições inválidas
retornam **409 Conflict**; pedido inexistente retorna **404**.

```text
PENDENTE ──► PROCESSANDO ──► CONCLUIDO
   │              │
   └──────────────┴────────► CANCELADO
```

Tanto a criação quanto a mudança de status publicam um evento
(`order_created` / `order_status_changed`) no RabbitMQ e no Kafka.

## Como executar

Na raiz do projeto:

```bash
docker compose up --build
```

Sobe, em um único comando: **api**, **mongodb**, **zookeeper**, **kafka** e
**rabbitmq**.

Acessos principais:

- API: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>
- RabbitMQ Management: <http://localhost:15672> (usuário `guest`, senha `guest`)

## Como testar manualmente

```bash
# cadastrar um pedido
curl -X POST http://localhost:8000/orders \
  -H "Content-Type: application/json" \
  -d '{"customer_name":"Maria Silva","product_name":"Teclado","quantity":2}'

# listar os pedidos
curl http://localhost:8000/orders
```

Exemplo de resposta do cadastro:

```json
{
  "id": "b1c2...",
  "customer_name": "Maria Silva",
  "product_name": "Teclado",
  "quantity": 2,
  "status": "PENDENTE"
}
```

## Testes automatizados (Pytest)

Os testes validam o cadastro e a listagem de pedidos. Graças à inversão de
dependência, rodam com um repositório em memória e um publisher fake — sem
precisar de MongoDB, Kafka ou RabbitMQ no ar.

```bash
pip install -r requirements.txt
pytest                 # roda toda a suíte
pytest tests/test_orders.py::test_list_orders_returns_created_orders   # um teste
```

## Configuração

Tudo vem de variáveis de ambiente (defaults para localhost; o `docker-compose`
sobrescreve com os hostnames internos):

| Variável                  | Default                                   |
|---------------------------|-------------------------------------------|
| `MONGODB_URL`             | `mongodb://localhost:27017`               |
| `MONGODB_DATABASE`        | `ecommerce`                               |
| `MONGODB_COLLECTION`      | `orders`                                  |
| `KAFKA_BOOTSTRAP_SERVERS` | `localhost:9094`                          |
| `KAFKA_TOPIC`             | `orders-events`                           |
| `RABBITMQ_URL`            | `amqp://guest:guest@localhost:5672/%2F`   |
| `RABBITMQ_QUEUE`          | `orders-queue`                            |
