# Infrastructure Directory - Phase 8

## Overview

This directory contains the **complete, consolidated infrastructure** for the AI Trading Platform. All 15 microservices + frontend can be deployed with a single command.

**What's Here**:
- ✅ `docker-compose.yml` - Complete service orchestration (ALL services)
- ✅ `.env` - Runtime configuration (all environment variables)
- ✅ `.env.example` - Configuration template for fresh deployments

**What's NOT Here Anymore** (Removed in Phase 8):
- ❌ Legacy `docker/` directory (in root) - OBSOLETE
- ❌ Old Dockerfiles (one per service now, in their directories)
- ❌ Fragmented configs - Everything consolidated here

---

## Quick Start

### 1. Start Everything

```bash
cd /path/to/ai_trader2
docker compose -f infra/docker-compose.yml up --build
```

**Wait 2-3 minutes for all services to start...**

### 2. Access the Platform

- **Frontend**: http://localhost:3000
- **Dashboard Service API**: http://localhost:8007
- **Strategy Service (+ Marketplace)**: http://localhost:8004

### 3. Verify All Healthy

```bash
# Quick health check
docker compose -f infra/docker-compose.yml ps

# All services should show "Up" with green health indicator ✓
```

---

## What's Inside

### docker-compose.yml

**Complete service definition** including:

| Section | Description |
|---------|-------------|
| `networks` | Docker bridge `trading_net` (172.20.0.0/16) |
| `volumes` | Shared `trading_data` for SQLite databases |
| **Services** | **15 backend + 1 frontend** |
| - User Service | Authentication, user profiles (8000) |
| - Wallet Service | Ledger, custody, balances (8001) |
| - Data Service | Market data ingestion (8002) |
| - Feature Service | Technical indicators (8003) |
| - Strategy Service | Signal generation + Marketplace (8004) |
| - Execution Service | Order execution, fills (8005) |
| - Risk Service | Risk limits, enforcement (8006) |
| - Dashboard Service | Analytics backend (8007) |
| - Accounting Service | P&L tracking (8008) |
| - Fee Service | Fee calculations (8009) |
| - Audit Service | Compliance & audit trail (8010) |
| - Health Service | System monitoring (8011) |
| - Backtest Service | Backtesting orchestration (8012) |
| - Notification Service | Alerts & emails (8015) |
| - Frontend | Next.js web UI (3000) |

**Each service includes**:
- Build configuration pointing to service directory
- Port mappings (8000-8015, 3000)
- Environment variables
- Volume mounts (databases)
- Health checks (healthcheck endpoint)
- Dependency ordering (depends_on)
- Logging configuration (json-file)
- Network assignment (trading_net)

### .env

**Runtime configuration** for all services:

| Category | Variables | Purpose |
|----------|-----------|---------|
| Environment | `ENV`, `NODE_ENV` | deployment context (dev/prod) |
| Authentication | `JWT_SECRET_KEY` | session tokens |
| Frontend | `NEXT_PUBLIC_API_URL` | API endpoint for web UI |
| Service URLs | `*_SERVICE_URL` | internal DNS names |
| Databases | `*_DATABASE_URL` | SQLite connection strings |
| Feature Flags | `ENABLE_*` | optional features (marketplace, backtest) |
| Trading Params | `DEFAULT_MAX_*` | risk limits |
| Monitoring | `LOG_LEVEL`, `ENABLE_METRICS` | observability |
| Security | `CORS_ORIGINS`, `JWT_SECRET_KEY` | access control |

**How it works**:
1. Docker Compose loads `.env` automatically
2. Services read variables from environment
3. Each service connects to others via URLs
4. All settings centralized in one place

### .env.example

**Template** showing all possible configuration options.

**Usage**:
```bash
# For fresh deployment
cp .env.example .env
# Edit .env with your values
vim .env
# Run
docker compose -f infra/docker-compose.yml up --build
```

---

## Configuration

### Change Settings

Edit `infra/.env`:

```bash
# For development
ENV=development
LOG_LEVEL=DEBUG
DEBUG=true

# For production
ENV=production
LOG_LEVEL=INFO
DEBUG=false

# Change authentication
JWT_SECRET_KEY=your-new-secret-key
```

Apply changes:
```bash
docker compose -f infra/docker-compose.yml up --build
```

### Development Overrides (.env.local)

Never commit `.env.local` to git:

```bash
# Create local overrides (ignored by git)
cat > .env.local << EOF
ENV=development
LOG_LEVEL=DEBUG
DEBUG=true
EOF

# Use when running
docker compose -f infra/docker-compose.yml --env-file .env.local up --build
```

### Production Secrets

**Never commit secrets!** Use CI/CD injection:

```bash
# ❌ BAD - Hardcoded secret in .env
JWT_SECRET_KEY=abc123xyz

# ✅ GOOD - Template only
JWT_SECRET_KEY=CHANGE_ME_IN_PRODUCTION

# Generate secure key
python3 -c "import secrets; print(secrets.token_urlsafe(32))"

# Inject from CI/CD or secrets manager
docker compose -f infra/docker-compose.yml up --build
```

---

## Service Connectivity

### Internal (Container-to-Container)

Services communicate via **Docker DNS** on the `trading_net` bridge:

```python
# Inside a service
import requests

user_data = requests.get('http://user_service:8000/users/me')
strategies = requests.get('http://strategy_service:8004/strategies')
dashboard = requests.get('http://dashboard_service:8007/dashboard')
```

Use **container names** (hostname resolution automatic):
- `user_service:8000`
- `wallet_service:8001`
- `strategy_service:8004`
- etc.

### External (Host-to-Container)

From your machine:

```bash
# Use localhost + mapped port
curl http://localhost:8000/health
curl http://localhost:3000/
```

Port mappings:
- Host port 8000 → Container user_service port 8000
- Host port 8001 → Container wallet_service port 8001
- Host port 3000 → Container frontend port 3000
- etc.

### Network Details

```bash
# View network
docker network ls | grep trading_net

# Inspect network
docker network inspect trading_net

# Test DNS within container
docker compose -f infra/docker-compose.yml exec \
  strategy_service \
  nslookup user_service
# Should resolve to IP in 172.20.0.0/16 range
```

---

## Common Operations

### Start Platform

```bash
docker compose -f infra/docker-compose.yml up --build
```

### Stop (Preserve Data)

```bash
docker compose -f infra/docker-compose.yml down
# All services stop, databases remain (in trading_data volume)
```

### Restart Without Rebuild

```bash
docker compose -f infra/docker-compose.yml restart
```

### View Logs

```bash
# All services
docker compose -f infra/docker-compose.yml logs

# Specific service
docker compose -f infra/docker-compose.yml logs -f user_service

# Last 50 lines
docker compose -f infra/docker-compose.yml logs --tail=50

# Real-time stream
docker compose -f infra/docker-compose.yml logs -f
```

### Health Check

```bash
# Docker Compose status
docker compose -f infra/docker-compose.yml ps

# HTTP health checks
for port in 8000 8001 8002 8003 8004 8005 8006 8007 8008 8009 8010 8011 8012 8015; do
  echo "Port $port: $(curl -s http://localhost:$port/health | jq -r .status)"
done
```

### Execute Commands

```bash
# Interactive shell
docker compose -f infra/docker-compose.yml exec user_service /bin/sh

# Run command
docker compose -f infra/docker-compose.yml exec \
  strategy_service \
  python -c "import sys; print(sys.version)"
```

### Rebuild Single Service

```bash
docker compose -f infra/docker-compose.yml up -d --build user_service
docker compose -f infra/docker-compose.yml logs -f user_service
```

### Full Reset (DELETE Data)

```bash
# ⚠️ WARNING: Deletes all databases!
docker compose -f infra/docker-compose.yml down -v

# Start fresh
docker compose -f infra/docker-compose.yml up --build
```

---

## Troubleshooting

### Get Error "Address already in use"?

```bash
# Option 1: Stop existing containers
docker compose down
docker compose -f infra/docker-compose.yml up --build

# Option 2: Kill process on specific port
lsof -i :8000 | grep -v PID | awk '{print $2}' | xargs kill -9

# Option 3: Use different ports temporarily
docker compose -f infra/docker-compose.yml up -d -p 9000:8000
```

### Service Unhealthy?

```bash
# Check docker compose status
docker compose -f infra/docker-compose.yml ps

# Look for "unhealthy" status

# View logs for that service
docker compose -f infra/docker-compose.yml logs user_service

# Common causes:
# - Waiting for upstream dependency (check depends_on)
# - Health check endpoint not implemented
# - Service crashed (check error in logs)
```

### Can't Connect Between Services?

```bash
# Test DNS resolution
docker compose -f infra/docker-compose.yml exec \
  user_service \
  nslookup strategy_service

# Test connectivity
docker compose -f infra/docker-compose.yml exec \
  user_service \
  ping strategy_service

# Test HTTP
docker compose -f infra/docker-compose.yml exec \
  user_service \
  curl http://strategy_service:8004/health
```

### Out of Disk Space?

```bash
# Clean up Docker
docker system prune -a

# Remove specific volume (⚠️ DELETES DATA)
docker volume rm trading_data

# Restart fresh
docker compose -f infra/docker-compose.yml up --build
```

### Rebuild Everything from Scratch?

```bash
# Remove all containers, networks, volumes, images
docker compose -f infra/docker-compose.yml down --volumes --rmi all

# Rebuild fresh
docker compose -f infra/docker-compose.yml up --build
```

---

## Architecture

### Service Startup Order

1. **Independent services** start immediately:
   - user_service
   - data_service
   - audit_service
   - health_service

2. **Dependent services** wait for upstream `condition: service_healthy`:
   - wallet_service ← user_service
   - feature_service ← data_service
   - strategy_service ← feature_service
   - execution_service ← strategy_service + wallet_service
   - dashboard_service ← user_service + wallet_service + strategy_service
   - accounting_service ← wallet_service
   - fee_service ← accounting_service
   - backtest_service ← feature_service + strategy_service + data_service
   - notification_service ← user_service
   - frontend ← dashboard_service

3. **Total startup time**: 2-3 minutes

### Network Topology

```
┌──────────────────────────────────────────────────────────────┐
│                    trading_net (Bridge)                       │
│                     172.20.0.0/16                             │
├──────────────────────────────────────────────────────────────┤
│                                                                │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │         Frontend (3000) - Next.js Entry Point           │ │
│  └────────────────────────┬────────────────────────────────┘ │
│                           │                                   │
│                           ↓                                   │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │  Dashboard Service (8007) - Analytics & UI Backend      │ │
│  └────┬──────────────────────┬──────────────────┬──────────┘ │
│       ↓                      ↓                  ↓             │
│  ┌─────────┐  ┌──────────┐  ┌──────────────┐  ┌──────────┐  │
│  │  User   │  │ Wallet   │  │  Strategy    │  │Execution │  │
│  │ (8000)  │  │ (8001)   │  │ (8004)       │  │ (8005)   │  │
│  └────┬────┘  └────┬─────┘  └──────┬───────┘  └────┬─────┘  │
│       ↓           ↓                ↓              ↓       │
│  ┌────────╥────────────────────────────────────────────┐  │
│  │  Data (8002) ← Feature (8003) ← Risk (8006)        │  │
│  └────────╨────────────────────────────────────────────┘  │
│       ↓                                                     │
│  ┌──────────────────────────────────────────────────────┐  │
│  │ Backtest (8012)  Accounting (8008)  Fee (8009)      │  │
│  │ Audit (8010)     Health (8011)      Notification    │  │
│  │                                      (8015)          │  │
│  └──────────────────────────────────────────────────────┘  │
│                                                                │
│  All services use internal DNS: http://service_name:port    │
│  All services persist data to trading_data volume          │
│                                                                │
└──────────────────────────────────────────────────────────────┘
```

---

## Monitoring

### Real-Time Statistics

```bash
docker stats
```

Shows CPU, memory, network I/O for all containers.

### Health Status

```bash
docker compose -f infra/docker-compose.yml ps
```

All services should show:
- Status: `Up`
- Health: `✓` (green checkmark)

### Logs Aggregation

For production, forward logs to external system:

```yaml
# In docker-compose.yml
logging:
  driver: "splunk"
  options:
    splunk-token: ${SPLUNK_HEC_TOKEN}
    splunk-url: ${SPLUNK_HEC_URL}
```

Or use log drivers: `awslogs`, `splunk`, `awsfirelens`, etc.

---

## Production Deployment

### Pre-Deployment Checklist

- [ ] Change `JWT_SECRET_KEY` to random secure value
- [ ] Set `ENV=production` (not development)
- [ ] Set `LOG_LEVEL=INFO` (not DEBUG)
- [ ] Set `DEBUG=false`
- [ ] Configure external logging
- [ ] Set up monitoring/alerting
- [ ] Run full health checks
- [ ] Test service-to-service communication
- [ ] Backup database plan
- [ ] Have rollback procedure

### Kubernetes Deployment

Convert to K8s manifests:

```bash
# Use Kompose tool
kompose convert -f docker-compose.yml -o k8s/

# Deploy
kubectl apply -f k8s/
```

### Docker Swarm Deployment

```bash
docker stack deploy -c docker-compose.yml trading

# View
docker stack services trading

# Remove
docker stack rm trading
```

### Containerized Platform (Complete)

**This infrastructure is production-ready for**:
- Docker Compose (local /dev)
- Docker Swarm (small-medium)
- Kubernetes (large-scale)
- AWS ECS
- Google Cloud Run
- Azure Container Instances

For cloud deployment, use infrastructure-as-code:
- Terraform
- CloudFormation
- ARM Templates

---

## Reference

### Configuration Files

| File | Purpose | Editable? |
|------|---------|-----------|
| `docker-compose.yml` | Service definitions | ⚠️ Caution |
| `.env` | Runtime configuration | ✅ Yes |
| `.env.example` | Configuration template | ✅ For reference |
| `.env.local` | Dev overrides (gitignored) | ✅ Yes |

### Port Ranges

- **8000-8015**: Backend services
- **3000**: Frontend
- **6379**: Redis (if used)
- **5432**: PostgreSQL (if used)

### Volume Reference

| Name | Mount Point | Purpose | Persistent? |
|------|-------------|---------|-------------|
| `trading_data` | `/app/data` | All SQLite databases | ✅ Yes |

### Docker Network

| Property | Value |
|----------|-------|
| Name | `trading_net` |
| Driver | bridge |
| Subnet | 172.20.0.0/16 |
| DNS | Internal (service names resolved) |

---

## Support

### Documentation

- **Full Guide**: `../PHASE_8_INFRASTRUCTURE_COMPLETE.md`
- **Quick Ref**: `../PHASE_8_QUICK_REFERENCE.md`
- **This File**: `README.md`

### Getting Help

1. Check logs: `docker compose -f infra/docker-compose.yml logs`
2. Verify health: `docker compose -f infra/docker-compose.yml ps`
3. Test connectivity: `docker compose -f infra/docker-compose.yml exec USER_SERVICE curl http://ANOTHER_SERVICE:8000/health`
4. Review PHASE_8_INFRASTRUCTURE_COMPLETE.md troubleshooting section
5. Check individual service README files in `../services/*/README.md`

---

**Last Updated**: Phase 8 Complete  
**Status**: Production Ready ✅
