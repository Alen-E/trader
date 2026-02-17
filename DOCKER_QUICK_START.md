# Docker Quick Start - AI Trading Platform

Get the entire AI Trading Platform running with Docker in 5 minutes.

---

## Prerequisites

- Docker (20.10+): https://www.docker.com/products/docker-desktop
- Docker Compose (2.0+): Included with Docker Desktop

---

## Quick Start (5 minutes)

### 1. Clone or Navigate to Repository
```bash
cd /path/to/ai_trader2
```

### 2. Set Up Environment
```bash
# Copy environment template
cp .env.example .env

# Optional: Edit .env for custom configuration
# Leave defaults for local development
```

### 3. Start All Services
```bash
# Start all 12 services
docker-compose up -d

# Wait for services to become healthy (~30-40 seconds)
# Monitor startup:
docker-compose logs -f
```

### 4. Verify Services Are Running
```bash
# Check all services
docker-compose ps

# Should see all services with status "Up" or "healthy"
```

### 5. Test Services

```bash
# Data Service
curl http://localhost:8000/health

# Strategy Service
curl http://localhost:8001/health

# User Service
curl http://localhost:8007/health

# All should return: {"status":"healthy"} or similar
```

---

## Service Ports & Access

```
┌─ CORE SERVICES ──────────────────────────────────────────┐
│ Data Service          http://localhost:8000              │
│ Strategy Service      http://localhost:8001              │
│ Execution Service     http://localhost:8002              │
├─ FINANCIAL SERVICES ─────────────────────────────────────┤
│ User Service          http://localhost:8007              │
│ Wallet Service        http://localhost:8008              │
│ Accounting Service    http://localhost:8009              │
│ Fee Service           http://localhost:8010              │
├─ RISK & GOVERNANCE ──────────────────────────────────────┤
│ Risk Service          http://localhost:8011              │
├─ INFRASTRUCTURE ─────────────────────────────────────────┤
│ Feature Service       http://localhost:8500              │
│ Health Service        http://localhost:8400              │
│ Notification Service  http://localhost:8300              │
│ Audit Service         http://localhost:8600              │
│ Backtest Service      http://localhost:8700              │
└──────────────────────────────────────────────────────────┘
```

---

## Common Commands

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f data_service

# Last 50 lines
docker-compose logs --tail=50
```

### Execute Commands
```bash
# Run Python in a service
docker-compose exec data_service python -c "print('Hello')"

# Open shell in container
docker-compose exec data_service /bin/bash

# Create database
docker-compose exec user_service python -m alembic upgrade head
```

### Stop Services
```bash
# Stop (containers remain)
docker-compose stop

# Stop and remove (clean shutdown)
docker-compose down

# Stop specific service
docker-compose stop data_service
```

### Restart Service
```bash
docker-compose restart data_service
```

### View Resource Usage
```bash
docker stats
```

---

## Configuration

### Environment Variables

Edit `.env` file to customize:

```bash
# .env
DEBUG=false
LOG_LEVEL=INFO

# Custom database URL
DATA_SERVICE_DATABASE_URL=postgresql://user:pass@localhost/db

# API keys and secrets
JWT_SECRET_KEY=your-secret-here
```

### Service-Specific Configuration

Each service has `.env.example`:

```bash
# Copy service-specific config
cp services/data_service/.env.example services/data_service/.env

# Edit service config
nano services/data_service/.env
```

---

## Troubleshooting

### Service Won't Start
```bash
# Check logs
docker-compose logs data_service

# Restart service
docker-compose restart data_service

# Rebuild service
docker-compose build --no-cache data_service
docker-compose up -d data_service
```

### Port Already in Use
```bash
# Find what's using port 8000
lsof -i :8000        # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Use different port
docker-compose up -d --publish 9000:8000 data_service
```

### Service Unhealthy
```bash
# Check health status
docker-compose ps

# Test health endpoint manually
curl http://localhost:8000/health

# Check service logs
docker-compose logs data_service
```

### Memory Issues
```bash
# Check memory usage
docker stats

# Increase Docker memory (Desktop Settings)
# Settings → Resources → Memory → Increase value
```

### Clean Everything
```bash
# Stop and remove everything
docker-compose down -v

# Remove all images
docker-compose down --rmi all

# Start fresh
docker-compose build
docker-compose up -d
```

---

## Next Steps

1. **Read Full Documentation**: See [DOCKER.md](DOCKER.md) for complete guide
2. **Production Deployment**: See [DOCKER.md#production-deployment](DOCKER.md#production-deployment)
3. **Configure Services**: Copy `.env.example` files and customize
4. **Run Tests**: Execute service test suites with Docker
5. **Monitor Services**: Set up logging and metrics collection

---

## Quick Reference

| Command | Purpose |
|---------|---------|
| `docker-compose up -d` | Start all services |
| `docker-compose logs -f` | View logs |
| `docker-compose ps` | List services |
| `docker-compose exec SERVICE bash` | Shell into service |
| `docker-compose stop` | Stop services |
| `docker-compose down` | Stop and remove |
| `docker-compose build` | Build images |
| `docker-compose restart SERVICE` | Restart service |

---

## Useful Endpoints

```bash
# Health Checks
curl http://localhost:8000/health    # Data Service
curl http://localhost:8400/health    # Health Service

# Metrics (if enabled)
curl http://localhost:8000/metrics

# API Documentation (if available)
curl http://localhost:8000/docs      # OpenAPI/Swagger
curl http://localhost:8000/redoc     # ReDoc
```

---

For detailed information, see [DOCKER.md](DOCKER.md)
