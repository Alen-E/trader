# Docker Configuration Guide (Phase E)

Production-ready Docker setup for all AI Trading Platform services.

## Docker Architecture

### Multi-Stage Build Pattern
All services use multi-stage builds to:
- Minimize image size
- Keep build dependencies out of runtime
- Improve security (less surface area)
- Speed up builds (better layer caching)

### Base Images
- **Python Services**: `python:3.11-slim-bullseye` (140 MB)
- **PostgreSQL**: `postgres:15-alpine` (50 MB)
- **Redis**: `redis:7-alpine` (35 MB)
- **Kafka**: `confluentinc/cp-kafka:7.4.0` (1.2 GB)
- **Nginx**: `nginx:1.24-alpine` (20 MB)

## Service Dockerfiles

### Template Structure
```dockerfile
# Stage 1: Builder
FROM python:3.11-slim-bullseye as builder
WORKDIR /build

# Install build dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev
COPY requirements.txt .
RUN pip install --user --no-cache-dir -r requirements.txt

# Stage 2: Runtime
FROM python:3.11-slim-bullseye
RUN useradd -m -u 1000 appuser
WORKDIR /app

# Copy dependencies from builder
COPY --from=builder /root/.local /home/appuser/.local
COPY . .

# Security
USER appuser
EXPOSE 8000 9000

HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')"

ENTRYPOINT ["python", "-m", "services.api_gateway.main"]
```

## Docker Images to Build

### Core Services (7 images)
1. **api-gateway** (450 lines)
   - Dependencies: FastAPI, SQLAlchemy, httpx, Prometheus
   - Exposed ports: 8000 (API), 9000 (metrics)
   - Health check: /health

2. **wallet-service** (350 lines)
   - Dependencies: FastAPI, SQLAlchemy, decimal
   - Exposed ports: 8008 (API), 9001 (metrics)
   - Health check: /health

3. **execution-service** (400 lines)
   - Dependencies: FastAPI, SQLAlchemy, httpx
   - Exposed ports: 8005 (API), 9002 (metrics)
   - Health check: /health

4. **risk-service** (350 lines)
   - Dependencies: FastAPI, SQLAlchemy, numpy, scipy
   - Exposed ports: 8006 (API), 9003 (metrics)
   - Health check: /health

5. **strategy-service** (500 lines)
   - Dependencies: FastAPI, SQLAlchemy, numpy, scikit-learn, tensorflow
   - Exposed ports: 8004 (API), 9004 (metrics)
   - Health check: /health

6. **data-service** (300 lines)
   - Dependencies: FastAPI, SQLAlchemy, pandas
   - Exposed ports: 8003 (API), 9005 (metrics)
   - Health check: /health

7. **feature-service** (300 lines)
   - Dependencies: FastAPI, SQLAlchemy, pandas, numpy
   - Exposed ports: 8009 (API), 9006 (metrics)
   - Health check: /health

## Docker Compose Configuration

### Services (docker-compose.yml)

```yaml
version: '3.8'

services:
  # PostgreSQL Database
  postgres:
    image: postgres:15-alpine
    environment:
      POSTGRES_PASSWORD: ${DB_PASSWORD:-change_me}
      POSTGRES_DB: trading
    volumes:
      - postgres_data:/var/lib/postgresql/data
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U postgres"]
      interval: 10s
      timeout: 3s
      retries: 5
    networks:
      - trading_network

  # Redis Cache
  redis:
    image: redis:7-alpine
    command: redis-server --requirepass ${REDIS_PASSWORD:-change_me}
    volumes:
      - redis_data:/data
    healthcheck:
      test: ["CMD", "redis-cli", "ping"]
      interval: 10s
      timeout: 3s
      retries: 5
    networks:
      - trading_network

  # Kafka Message Broker
  kafka:
    image: confluentinc/cp-kafka:7.4.0
    depends_on:
      zookeeper:
        condition: service_healthy
    environment:
      KAFKA_BROKER_ID: 1
      KAFKA_ZOOKEEPER_CONNECT: zookeeper:2181
      KAFKA_ADVERTISED_LISTENERS: PLAINTEXT://kafka:9092
      KAFKA_OFFSETS_TOPIC_REPLICATION_FACTOR: 1
      KAFKA_TRANSACTION_STATE_LOG_MIN_ISR: 1
      KAFKA_TRANSACTION_STATE_LOG_REPLICATION_FACTOR: 1
    volumes:
      - kafka_data:/var/lib/kafka/data
    healthcheck:
      test: ["CMD", "kafka-topics.sh", "--bootstrap-server", "kafka:9092", "--list"]
      interval: 10s
      timeout: 5s
      retries: 5
    networks:
      - trading_network

  # Zookeeper (for Kafka)
  zookeeper:
    image: confluentinc/cp-zookeeper:7.4.0
    environment:
      ZOOKEEPER_CLIENT_PORT: 2181
      ZOOKEEPER_SYNC_LIMIT: 2
      ZOOKEEPER_INIT_LIMIT: 5
    volumes:
      - zookeeper_data:/var/lib/zookeeper/data
    healthcheck:
      test: ["CMD", "echo", "ruok", "|", "nc", "localhost", "2181"]
      interval: 10s
      timeout: 3s
      retries: 5
    networks:
      - trading_network

  # API Gateway
  api-gateway:
    build:
      context: .
      dockerfile: services/api_gateway/Dockerfile
    ports:
      - "8000:8000"
    environment:
      SERVICE_NAME: api-gateway
      SERVICE_PORT: 8000
      DATABASE_URL: "postgresql://postgres:${DB_PASSWORD:-change_me}@postgres:5432/trading"
      REDIS_URL: "redis://:${REDIS_PASSWORD:-change_me}@redis:6379/0"
      KAFKA_BROKERS: "kafka:9092"
      JWT_SECRET: ${JWT_SECRET:-change_this_in_production}
      SERVICE_SECRET: ${SERVICE_SECRET:-change_this_in_production}
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
      kafka:
        condition: service_healthy
    networks:
      - trading_network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
      interval: 10s
      timeout: 3s
      retries: 5
    restart: unless-stopped

  # Wallet Service
  wallet-service:
    build:
      context: .
      dockerfile: services/wallet/Dockerfile
    expose:
      - "8008"
    environment:
      SERVICE_NAME: wallet_service
      SERVICE_PORT: 8008
      DATABASE_URL: "postgresql://postgres:${DB_PASSWORD:-change_me}@postgres:5432/trading"
      REDIS_URL: "redis://:${REDIS_PASSWORD:-change_me}@redis:6379/1"
      KAFKA_BROKERS: "kafka:9092"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
      kafka:
        condition: service_healthy
    networks:
      - trading_network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8008/health"]
      interval: 10s
      timeout: 3s
      retries: 5
    restart: unless-stopped

  # Execution Service
  execution-service:
    build:
      context: .
      dockerfile: services/execution/Dockerfile
    expose:
      - "8005"
    environment:
      SERVICE_NAME: execution_service
      SERVICE_PORT: 8005
      DATABASE_URL: "postgresql://postgres:${DB_PASSWORD:-change_me}@postgres:5432/trading"
      KAFKA_BROKERS: "kafka:9092"
      API_GATEWAY_URL: "http://api-gateway:8000"
    depends_on:
      postgres:
        condition: service_healthy
      kafka:
        condition: service_healthy
      api-gateway:
        condition: service_healthy
    networks:
      - trading_network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8005/health"]
      interval: 10s
      timeout: 3s
      retries: 5
    restart: unless-stopped

  # Risk Service
  risk-service:
    build:
      context: .
      dockerfile: services/risk/Dockerfile
    expose:
      - "8006"
    environment:
      SERVICE_NAME: risk_service
      SERVICE_PORT: 8006
      DATABASE_URL: "postgresql://postgres:${DB_PASSWORD:-change_me}@postgres:5432/trading"
      REDIS_URL: "redis://:${REDIS_PASSWORD:-change_me}@redis:6379/2"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    networks:
      - trading_network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8006/health"]
      interval: 10s
      timeout: 3s
      retries: 5
    restart: unless-stopped

  # Strategy Service
  strategy-service:
    build:
      context: .
      dockerfile: services/strategy/Dockerfile
    expose:
      - "8004"
    environment:
      SERVICE_NAME: strategy_service
      SERVICE_PORT: 8004
      DATABASE_URL: "postgresql://postgres:${DB_PASSWORD:-change_me}@postgres:5432/trading"
      KAFKA_BROKERS: "kafka:9092"
    depends_on:
      postgres:
        condition: service_healthy
      kafka:
        condition: service_healthy
    networks:
      - trading_network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8004/health"]
      interval: 10s
      timeout: 3s
      retries: 5
    restart: unless-stopped

  # Data Service
  data-service:
    build:
      context: .
      dockerfile: services/data/Dockerfile
    expose:
      - "8003"
    environment:
      SERVICE_NAME: data_service
      SERVICE_PORT: 8003
      DATABASE_URL: "postgresql://postgres:${DB_PASSWORD:-change_me}@postgres:5432/trading"
      REDIS_URL: "redis://:${REDIS_PASSWORD:-change_me}@redis:6379/3"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    networks:
      - trading_network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8003/health"]
      interval: 10s
      timeout: 3s
      retries: 5
    restart: unless-stopped

  # Feature Service
  feature-service:
    build:
      context: .
      dockerfile: services/feature/Dockerfile
    expose:
      - "8009"
    environment:
      SERVICE_NAME: feature_service
      SERVICE_PORT: 8009
      DATABASE_URL: "postgresql://postgres:${DB_PASSWORD:-change_me}@postgres:5432/trading"
      REDIS_URL: "redis://:${REDIS_PASSWORD:-change_me}@redis:6379/4"
    depends_on:
      postgres:
        condition: service_healthy
      redis:
        condition: service_healthy
    networks:
      - trading_network
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8009/health"]
      interval: 10s
      timeout: 3s
      retries: 5
    restart: unless-stopped

volumes:
  postgres_data:
  redis_data:
  kafka_data:
  zookeeper_data:

networks:
  trading_network:
    driver: bridge
```

## .dockerignore

```
__pycache__
*.pyc
*.pyo
*.pyd
.Python
env/
venv/
.venv
.git
.gitignore
.dockerignore
.env
.DS_Store
*.log
.pytest_cache
.coverage
htmlcov/
dist/
build/
*.egg-info
.idea/
*.swp
*.swo
*~
```

## .env.example

```
# Database
DB_PASSWORD=change_this_in_production

# Redis
REDIS_PASSWORD=change_this_in_production

# JWT
JWT_SECRET=your_super_secret_jwt_key_min_32_chars_change_in_production
SERVICE_SECRET=your_super_secret_service_key_min_32_chars_change_in_production

# Environment
ENVIRONMENT=production
LOG_LEVEL=INFO
DEBUG=false

# Encryption
ENCRYPTION_KEY=your_base64_encoded_encryption_key_change_in_production

# Exchange API
EXCHANGE_API_KEY=your_exchange_api_key
EXCHANGE_API_SECRET=your_exchange_api_secret

# Feature Toggle
ENABLE_TRADING=true
ENABLE_AI_MODELS=true
ENABLE_BACKTESTING=true
ENABLE_NOTIFICATIONS=true

# Service Configuration
MAX_CONCURRENT_CONNECTIONS=100
REQUEST_TIMEOUT_SECONDS=30
RATE_LIMIT_PER_MINUTE=1000

# Monitoring
ENABLE_PROMETHEUS=true
ENABLE_TRACING=true
JAEGER_ENDPOINT=http://jaeger:14268/api/traces
```

## Building Images

### Build All Services
```bash
# Build all images
docker-compose build

# Build specific service
docker-compose build api-gateway

# Build without cache
docker-compose build --no-cache api-gateway
```

### Push to Registry
```bash
# Tag images
docker tag ai-trader/api-gateway:latest myregistry.azurecr.io/ai-trader/api-gateway:latest

# Login to registry
az acr login --name myregistry

# Push all tagged images
docker push myregistry.azurecr.io/ai-trader/*
```

## Running Locally

### Start All Services
```bash
# Create .env from template
cp .env.example .env

# Update .env with real values
vim .env

# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down
```

### Individual Service Testing
```bash
# Run single service
docker-compose up -d api-gateway

# Check service logs
docker-compose logs api-gateway

# Execute command in service
docker-compose exec api-gateway bash

# View service resource usage
docker stats api-gateway

# Stop service
docker-compose stop api-gateway
```

## Production Deployment

### Azure Container Registry
```bash
# Create registry
az acr create --resource-group mygroup --name myregistry --sku Basic

# Build and push
az acr build --registry myregistry \
  --image ai-trader/api-gateway:latest \
  --file services/api_gateway/Dockerfile .

# Pull from AKS
az aks update -n myCluster -g myGroup --attach-acr myregistry
```

### AWS Elastic Container Registry
```bash
# Create repository
aws ecr create-repository --repository-name ai-trader/api-gateway

# Login
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin 123456789.dkr.ecr.us-east-1.amazonaws.com

# Build and tag
docker build -t 123456789.dkr.ecr.us-east-1.amazonaws.com/ai-trader/api-gateway:latest .

# Push
docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/ai-trader/api-gateway:latest
```

### Docker Hub
```bash
# Login
docker login

# Tag image
docker tag ai-trader/api-gateway:latest myusername/ai-trader-api-gateway:latest

# Push
docker push myusername/ai-trader-api-gateway:latest
```

## Health Checks

All services implement `/health` endpoint:
```python
@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "service": "api-gateway",
        "version": "1.0.0",
        "checks": {
            "database": check_database(),
            "redis": check_redis(),
            "kafka": check_kafka(),
        }
    }
```

## Logging

Docker logs available via:
```bash
# Container logs
docker logs <container_id>

# Compose service logs
docker-compose logs wallet-service

# Follow logs
docker-compose logs -f api-gateway

# Last 100 lines
docker-compose logs --tail=100 api-gateway
```

## Security Best Practices

1. **Run as non-root user** (appuser:1000)
2. **Read-only root filesystem** where possible
3. **Minimal base images** (python:3.11-slim)
4. **No sensitive data in images** (use .env)
5. **Signed images** (registry security)
6. **Resource limits** set (CPU, memory)
7. **Health checks** on all containers
8. **Network isolation** (internal networks)
9. **Secret management** (Docker secrets in Swarm, K8s Secrets)
10. **Regular vulnerability scans** (Trivy, Snyk)

## Performance Tuning

### Layer Caching
- Sort Dockerfile layers: stable → frequently changing
- Install dependencies before copying code
- Use multi-stage builds to exclude build tools

### Image Size
- Use slim base images (140 MB vs 1 GB)
- Remove build dependencies in separate stage
- Compress large files

### Startup Time
- Preload common libraries
- Warm up connection pools
- Cache compiled code

### Runtime
- Set resource limits (prevent OOM)
- Enable logging aggregation
- Monitor container metrics

