from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import psycopg2
import redis
import pika
import json
import os

app = FastAPI(title="Shop API")

# --- Config ---
PG_HOST = os.getenv("PG_HOST", "postgres-svc")
PG_DB   = os.getenv("POSTGRES_DB", "shopdb")
PG_USER = os.getenv("POSTGRES_USER", "shopuser")
PG_PASS = os.getenv("POSTGRES_PASSWORD", "shoppass123")

REDIS_HOST = os.getenv("REDIS_HOST", "redis-svc")
RABBIT_HOST = os.getenv("RABBIT_HOST", "rabbitmq-svc")
RABBIT_USER = os.getenv("RABBITMQ_DEFAULT_USER", "shopuser")
RABBIT_PASS = os.getenv("RABBITMQ_DEFAULT_PASS", "shoppass123")

# --- Models ---
class Order(BaseModel):
    product: str
    quantity: int
    price: float

# --- DB Setup ---
def get_db():
    return psycopg2.connect(
        host=PG_HOST, dbname=PG_DB,
        user=PG_USER, password=PG_PASS
    )

def init_db():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id SERIAL PRIMARY KEY,
            product VARCHAR(100),
            quantity INT,
            price FLOAT,
            created_at TIMESTAMP DEFAULT NOW()
        )
    """)
    conn.commit()
    cur.close()
    conn.close()

# --- Redis ---
def get_redis():
    return redis.Redis(host=REDIS_HOST, port=6379, decode_responses=True)

# --- RabbitMQ ---
def send_to_queue(order_data: dict):
    credentials = pika.PlainCredentials(RABBIT_USER, RABBIT_PASS)
    conn = pika.BlockingConnection(
        pika.ConnectionParameters(host=RABBIT_HOST, credentials=credentials)
    )
    channel = conn.channel()
    channel.queue_declare(queue="orders")
    channel.basic_publish(
        exchange="",
        routing_key="orders",
        body=json.dumps(order_data)
    )
    conn.close()

# --- Routes ---
@app.on_event("startup")
def startup():
    init_db()

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/orders")
def create_order(order: Order):
    # ذخیره تو PostgreSQL
    conn = get_db()
    cur = conn.cursor()
    cur.execute(
        "INSERT INTO orders (product, quantity, price) VALUES (%s, %s, %s) RETURNING id",
        (order.product, order.quantity, order.price)
    )
    order_id = cur.fetchone()[0]
    conn.commit()
    cur.close()
    conn.close()

    order_data = {"id": order_id, **order.dict()}

    # کش تو Redis
    r = get_redis()
    r.setex(f"order:{order_id}", 3600, json.dumps(order_data))

    # ارسال به RabbitMQ
    send_to_queue(order_data)

    return {"message": "Order created", "order_id": order_id}

@app.get("/orders/{order_id}")
def get_order(order_id: int):
    # اول از Redis چک کن
    r = get_redis()
    cached = r.get(f"order:{order_id}")
    if cached:
        return {"source": "cache", "order": json.loads(cached)}

    # اگه نبود از PostgreSQL بخون
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, product, quantity, price FROM orders WHERE id = %s", (order_id,))
    row = cur.fetchone()
    cur.close()
    conn.close()

    if not row:
        raise HTTPException(status_code=404, detail="Order not found")

    return {"source": "database", "order": {
        "id": row[0], "product": row[1],
        "quantity": row[2], "price": row[3]
    }}

@app.get("/orders")
def list_orders():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT id, product, quantity, price FROM orders ORDER BY id DESC LIMIT 10")
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return {"orders": [
        {"id": r[0], "product": r[1], "quantity": r[2], "price": r[3]}
        for r in rows
    ]}
