# 🛒 K8s Shop Project

A minimal e-commerce system deployed on Kubernetes — DevOps Portfolio Project

## 📐 Architecture
Client Request
↓
Nginx (Reverse Proxy) :30080
↓
FastAPI (App)
↓
┌────┴──────────────────┐
↓                       ↓
PostgreSQL              Redis
(Persistent Storage)   (1h Cache)
↓
RabbitMQ
(Order Queue)
Prometheus :30090  ← Metrics & Monitoring
## 🛠 Services

| Service | Role | Port |
|---|---|---|
| Nginx | Reverse Proxy | 30080 |
| FastAPI | REST API | internal |
| PostgreSQL | Main Database | internal |
| Redis | Cache + Session | internal |
| RabbitMQ | Message Queue | 30672 |
| Prometheus | Monitoring | 30090 |

## 🚀 Getting Started

### Prerequisites
- Ubuntu 22.04+
- k3s
- Helm 3+
- Docker

### Installation

```bash
# Clone the project
git clone git@github.com:NoraTech-AI/k8s-shop-project.git
cd k8s-shop-project

# Create namespace
kubectl create namespace shop

# Deploy all services
kubectl apply -f k8s/postgres/
kubectl apply -f k8s/redis/
kubectl apply -f k8s/rabbitmq/
kubectl apply -f k8s/nginx/
kubectl apply -f k8s/prometheus/

# Build and import app image
docker build -t shop-app:v1 ./app/
docker save shop-app:v1 | sudo k3s ctr images import -
kubectl apply -f k8s/app/

# Check status
kubectl get pods -n shop
```

## 📡 API Endpoints

### Create Order
```bash
curl -X POST http://localhost:30080/orders \
  -H "Content-Type: application/json" \
  -d '{"product": "laptop", "quantity": 1, "price": 25000000}'
```

### Get Order (from Cache)
```bash
curl http://localhost:30080/orders/1
```

### List All Orders
```bash
curl http://localhost:30080/orders
```

## 📊 Monitoring

| Tool | URL |
|---|---|
| Prometheus | http://localhost:30090 |
| RabbitMQ Management | http://localhost:30672 |

## 🔄 Order Flow

1. User sends order → `POST /orders`
2. Nginx forwards request to FastAPI
3. FastAPI saves order to **PostgreSQL**
4. Order is cached in **Redis** (1 hour TTL)
5. Order message is published to **RabbitMQ** queue
6. **Prometheus** collects metrics from all services

## 📁 Project Structure
k8s-shop-project/
├── app/
│   ├── main.py          # FastAPI application
│   ├── requirements.txt # Python dependencies
│   └── Dockerfile       # Container image
└── k8s/
├── postgres/        # Database manifests
├── redis/           # Cache manifests
├── rabbitmq/        # Message queue manifests
├── nginx/           # Reverse proxy manifests
├── prometheus/      # Monitoring manifests
└── app/             # Application manifests
## 🧰 Tech Stack

- **Kubernetes** — Container orchestration (k3s)
- **FastAPI** — REST API framework
- **PostgreSQL** — Relational database
- **Redis** — In-memory cache
- **RabbitMQ** — Message broker
- **Nginx** — Reverse proxy
- **Prometheus** — Metrics collection
