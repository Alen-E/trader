# Docker & Containerization Guide - AI Trading Platform

This guide provides comprehensive instructions for building, deploying, and managing containerized microservices for the AI Trading Platform.

---

## Table of Contents

1. [Quick Start](#quick-start)
2. [Architecture](#architecture)
3. [Prerequisites](#prerequisites)
4. [Building Images](#building-images)
5. [Running with Docker Compose](#running-with-docker-compose)
6. [Service Dependencies](#service-dependencies)
7. [Environment Configuration](#environment-configuration)
8. [Health Checks & Monitoring](#health-checks--monitoring)
9. [Production Deployment](#production-deployment)
10. [Troubleshooting](#troubleshooting)

---

## Quick Start

### Start All Services

```bash
# 1. Copy environment template
cp .env.example .env

# 2. Start all services with Docker Compose
docker-compose up -d

# 3. Verify all services are healthy
docker-compose ps
docker-compose logs -f

# 4. Stop all services
docker-compose down
```

### Start Single Service

```bash
# Build and run a specific service
docker-compose up -d data_service

# View logs for a service
docker-compose logs -f data_service

# Execute command in running container
docker-compose exec data_service python -c "print('Hello')"
```

---

## Architecture

### Service Topology

The platform consists of the following service tiers:

#### Tier 1: Core Data & Processing
- **Data Service** (port 8000): Fetches and caches market data
- **Strategy Service** (port 8001): Computes trading signals
- **Execution Service** (port 8002): Executes trades on exchanges

#### Tier 2: Feature Engineering
- **Feature Service** (port 8500): Computes ML features from raw data
- **Backtest Service** (port 8700): Backtests strategies on historical data

#### Tier 3: User & Financial Services
- **User Service** (port 8007): User authentication and management
- **Wallet Service** (port 8008): User wallet and balance management
- **Accounting Service** (port 8009): Financial accounting and reporting
- **Fee Service** (port 8010): Fee calculation and management

#### Tier 4: Risk & Governance
- **Risk Service** (port 8011): Risk management and circuit breakers

#### Tier 5: Infrastructure Services
- **Health Service** (port 8400): Health checks and service discovery
- **Notification Service** (port 8300): Alerts and notifications
- **Audit Service** (port 8600): Audit logging and compliance

### Service Dependencies

```
execution_service
├── strategy_service
├── risk_service
└── accounting_service

strategy_service
├── data_service
└── feature_service

feature_service
└── data_service

fee_service
└── accounting_service

accounting_service
└── wallet_service

wallet_service
└── user_service

backtest_service
├── data_service
└── strategy_service
```

---

## Prerequisites

### System Requirements
- **Docker**: >= 20.10 (with BuildKit support)
- **Docker Compose**: >= 2.0
- **CPU**: Minimum 4 cores (8+ recommended)
- **RAM**: Minimum 8GB (16GB+ recommended)
- **Disk**: Minimum 20GB free space

### Installation

**Windows:**
```powershell
# Install Docker Desktop for Windows
# Download from: https://www.docker.com/products/docker-desktop
# Enable WSL2 backend during installation
```

**macOS:**
```bash
# Install Docker Desktop for macOS
brew install --cask docker

# Or download from: https://www.docker.com/products/docker-desktop
```

**Linux:**
```bash
# Ubuntu/Debian
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo apt-get install docker-compose

# Verify installation
docker --version
docker-compose --version
```

---

## Building Images

### Build All Services

```bash
# Build all service images
docker-compose build

# Build with specific Python version
docker-compose build --build-arg PYTHON_VERSION=3.11

# Build without cache (clean build)
docker-compose build --no-cache
```

### Build Individual Service

```bash
# Build a specific service
docker build -f services/data_service/Dockerfile \
  -t ai-trading-platform/data-service:1.0 \
  services/data_service

# Use build args
docker build \
  --build-arg PYTHON_VERSION=3.11 \
  -f services/data_service/Dockerfile \
  -t ai-trading-platform/data-service:1.0 \
  services/data_service
```

### Multi-Architecture Builds

```bash
# Build for multiple architectures (requires buildx)
docker buildx build --platform linux/amd64,linux/arm64 \
  -t ai-trading-platform/data-service:1.0 \
  -f services/data_service/Dockerfile \
  services/data_service
```

---

## Running with Docker Compose

### Start Services

```bash
# Start all services in background
docker-compose up -d

# Start with verbose output
docker-compose up

# Start specific services
docker-compose up -d data_service strategy_service execution_service
```

### Monitor Services

```bash
# View status of all services
docker-compose ps

# View logs for all services
docker-compose logs

# View logs for specific service
docker-compose logs data_service

# Follow logs in real-time
docker-compose logs -f

# Show last 100 lines
docker-compose logs --tail=100
```

### Execute Commands

```bash
# Run command in service container
docker-compose exec data_service python -c "import sys; print(sys.version)"

# Open shell in container
docker-compose exec data_service /bin/bash

# Install additional package (not recommended in production)
docker-compose exec data_service pip install requests
```

### Clean Up

```bash
# Stop all services
docker-compose stop

# Stop and remove containers
docker-compose down

# Remove containers and volumes (WARNING: DELETES DATA)
docker-compose down -v

# Remove images as well
docker-compose down --rmi all
```

---

## Service Dependencies

### Startup Order

Services are configured with health checks and dependencies. Docker Compose will:

1. Start health_service first (no dependencies)
2. Start data_service (depends on health_service)
3. Start strategy_service and feature_service (depend on data_service)
4. Start other dependent services in dependency order

### Waiting for Service Readiness

```bash
# Wait for service health check
docker-compose up -d && docker-compose exec data_service curl localhost:8000/health

# Check all services are healthy
docker-compose ps | grep healthy
```

---

## Environment Configuration

### Configuration Hierarchy

1. **Docker Compose environment** (highest priority)
2. **.env file** (loaded by Docker Compose)
3. **Service .env.example** (documentation)
4. **Dockerfile defaults** (fallback)

### Setting Up Environment

```bash
# 1. Copy root environment template
cp .env.example .env

# 2. Copy service-specific overrides (optional)
cp services/data_service/.env.example services/data_service/.env

# 3. Edit .env file with your configuration
# Set custom ports, database URLs, API keys, etc.

# 4. Load environment in docker-compose
docker-compose up --env-file .env -d
```

### Example Configuration

```bash
# .env
DEBUG=false
LOG_LEVEL=INFO
DATA_SERVICE_LOG_LEVEL=DEBUG
DATABASE_URL=postgresql://user:password@postgres:5432/trading_db
JWT_SECRET_KEY=your-secret-key
NOTIFICATION_SERVICE_URL=http://notification-service:8300
```

### Service-Specific Environment

Each service has its own `.env.example` file. Create `.env` from the example:

```bash
# For each service
cd services/data_service
cp .env.example .env
# Edit .env with service-specific configuration
```

---

## Health Checks & Monitoring

### Health Check Endpoints

All services expose `/health` endpoint:

```bash
# Check service health
curl http://localhost:8000/health

# Get detailed health metrics
curl http://localhost:8000/health/detailed

# Expected response
{
  "status": "healthy",
  "timestamp": "2024-02-17T10:30:00Z",
  "version": "1.0",
  "checks": {
    "database": "ok",
    "cache": "ok"
  }
}
```

### Docker Health Checks

Health checks are configured in docker-compose.yml:

```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:8000/health"]
  interval: 30s
  timeout: 3s
  retries: 3
  start_period: 40s
```

**Monitoring Health:**

```bash
# View health status
docker-compose ps

# Watch health changes
docker stats
docker-compose ps --no-trunc

# Check container logs for health issues
docker-compose logs service_name | grep -i health
```

### Metrics Collection

```bash
# Prometheus metrics endpoint
curl http://localhost:8000/metrics

# View service metrics
curl http://localhost:8400/health/metrics
```

---

## Production Deployment

### Pre-Deployment Checklist

- [ ] All services built with pinned dependency versions
- [ ] Environment variables configured securely (use secrets management)
- [ ] SSL/TLS certificates obtained
- [ ] Database backups configured
- [ ] Log aggregation set up
- [ ] Monitoring and alerting configured
- [ ] Health checks verified
- [ ] Load testing completed

### Production Configuration

```yaml
# docker-compose.prod.yml
version: '3.9'

services:
  data_service:
    image: registry.example.com/ai-trading/data-service:1.0
    restart: always
    environment:
      - ENVIRONMENT=production
      - DEBUG=false
      - LOG_LEVEL=WARNING
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 2G
        reservations:
          cpus: '1'
          memory: 1G
```

### Production Deployment Command

```bash
# Deploy to production
docker-compose \
  -f docker-compose.yml \
  -f docker-compose.prod.yml \
  --env-file .env.production \
  up -d
```

### Scaling Services

```bash
# Scale service to multiple instances
docker-compose up -d --scale data_service=3

# Use Swarm for production scaling
docker swarm init
docker stack deploy -c docker-compose.yml trading

# Use Kubernetes for large-scale deployments
kubectl apply -f kubernetes/
```

---

## Troubleshooting

### Common Issues

#### 1. Port Already in Use

```bash
# Find process using port
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Kill process
kill -9 <PID>  # macOS/Linux
taskkill /PID <PID> /F  # Windows

# Or use different port
docker-compose up -d -p 9000:8000 data_service
```

#### 2. Container Exits Immediately

```bash
# Check logs
docker-compose logs data_service

# Check event logs
docker events --filter container=data-service

# Run interactively
docker-compose run --rm data_service /bin/bash
```

#### 3. Service Unhealthy

```bash
# Check health status
docker-compose ps

# View health check logs
docker inspect $(docker-compose ps -q data_service) | grep -A 10 "Health"

# Manually test health endpoint
docker-compose exec data_service curl localhost:8000/health

# Increase health check timeout
# Edit docker-compose.yml healthcheck section
```

#### 4. Database Connection Errors

```bash
# Check database URL in .env
grep DATABASE_URL .env

# Test connection from container
docker-compose exec data_service \
  python -c "import psycopg2; psycopg2.connect('postgresql://...')"

# Check database service is running
docker-compose ps | grep postgres
```

#### 5. Memory Issues

```bash
# Check memory usage
docker stats

# Set memory limits in docker-compose.yml
deploy:
  resources:
    limits:
      memory: 1G

# Increase Docker desktop memory allocation
# Settings → Resources → Memory (Windows/macOS)
```

#### 6. Network Issues

```bash
# Check network
docker network ls
docker inspect trading_network

# Test connectivity between containers
docker-compose exec data_service \
  curl http://strategy-service:8001/health

# Check firewall rules
# Ensure ports are not blocked
```

### Debug Mode

```bash
# Start service with debug logging
docker-compose up -d -e LOG_LEVEL=DEBUG data_service

# Enable Python debugging
docker-compose up -d -e PYTHONUNBUFFERED=1 data_service

# Attach debugger
docker-compose exec -e DEBUGPY_LISTEN=0.0.0.0:5678 data_service python -m debugpy.adapter
```

### Cleanup

```bash
# Remove stopped containers
docker container prune

# Remove unused images
docker image prune

# Remove unused volumes
docker volume prune

# Remove dangling networks
docker network prune

# Full cleanup (WARNING: removes ALL unused resources)
docker system prune -a
```

---

## Best Practices

### Security

- ✅ Use non-root users in containers
- ✅ Pin all dependency versions
- ✅ Scan images for vulnerabilities
- ✅ Use secrets management for sensitive data
- ✅ Enable read-only filesystems where possible

### Performance

- ✅ Use multi-stage builds to minimize image size
- ✅ Cache dependencies properly
- ✅ Optimize layer ordering
- ✅ Use specific base image versions
- ✅ Implement health checks

### Maintainability

- ✅ Document all environment variables
- ✅ Use consistent naming conventions
- ✅ Version all images
- ✅ Keep Dockerfiles simple and focused
- ✅ Use docker-compose for local development

### Monitoring

- ✅ Collect container metrics
- ✅ Aggregate logs
- ✅ Set up alerting
- ✅ Monitor service dependencies
- ✅ Track resource usage

---

## References

- [Docker Documentation](https://docs.docker.com/)
- [Docker Compose Reference](https://docs.docker.com/compose/compose-file/)
- [Docker Security Best Practices](https://docs.docker.com/engine/security/)
- [Container Registry Best Practices](https://docs.docker.com/docker-hub/best-practices/)

---

## Support

For issues or questions:

1. Check the [Troubleshooting](#troubleshooting) section
2. Review service logs: `docker-compose logs service_name`
3. Check health endpoint: `curl http://localhost:PORT/health`
4. Consult service README files in `services/*/README.md`
