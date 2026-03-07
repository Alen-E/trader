# Phase 8: Infrastructure Consolidation & System Orchestration

## Overview

Phase 8 completes the AI Trading Platform infrastructure consolidation, replacing the legacy multi-config system with a single, authoritative Docker Compose deployment that starts all 15 microservices + frontend in one command.

**Status**: ✅ COMPLETE  
**Deployment Time**: ~3-5 minutes for full build and startup  
**Services**: 15 backend microservices + Next.js frontend  
**Network**: Docker bridge (172.20.0.0/16 CIDR)  
**Database**: SQLite (auto-created, persistent across restarts)

---

## Architecture Changes

### Before Phase 8 (Legacy)
```
docker/                          ← Legacy, should be DELETED
├── base/Dockerfile             ← Old base image
└── services/                    ← Old service configs

docker-compose.yml              ← Root level, incomplete
infra/docker-compose.yml        ← Outdated (Phases 0-5 only)
infra/.env                      ← Partial configuration

Result: Confusion, multiple entry points, inconsistency
```

### After Phase 8 (Consolidated)
```
infra/                          ← SINGLE SOURCE OF TRUTH
├── docker-compose.yml          ← All 15 services + frontend
├── .env                        ← All configuration
├── .env.example                ← Template for new deployments
└── README.md                   ← Deployment instructions

Result: Single command, clear dependencies, production-ready
```

---

## Quick Start

### Start the Entire Platform

```bash
cd c:\Users\HP\Desktop\x\ai_trader2

# Build and start all services
docker compose -f infra/docker-compose.yml up --build

# In a separate terminal, verify services
curl http://localhost:3000/          # Frontend
curl http://localhost:8000/health    # User Service health check
```

### Access Points

| Service | URL | Purpose |
|---------|-----|---------|
| **Frontend** | http://localhost:3000 | Web UI Dashboard |
| **User Service** | http://localhost:8000/health | Authentication |
| **Wallet Service** | http://localhost:8001/health | Ledger & Custody |
| **Dashboard Service** | http://localhost:8007/health | Analytics Backend |
| **Strategy Service** | http://localhost:8004/health | Strategy Management + Marketplace |
| All other services | http://localhost:800X/health | See port reference below |

### Stop the Platform

```bash
# Graceful shutdown (preserves data)
docker compose -f infra/docker-compose.yml down

# Full reset (deletes volumes - use with caution!)
docker compose -f infra/docker-compose.yml down -v

# Just pause without destroying
docker compose -f infra/docker-compose.yml stop
```

---

## Service Topology

### Phase 1: Authentication Layer (Independent)
```
user_service:8000 
  ↓ health check: /health
  ↓ database: user_service.db
  ↑ used by: wallet, dashboard, notification
```

### Phase 2: Wallet & Ledger (Depends on User)
```
wallet_service:8001
  ← user_service:8000
  ↓ database: wallet_service.db
  ↑ used by: execution, risk, accounting, fee
```

### Phase 3: Data & Features (Independent)
```
data_service:8002                    feature_service:8003
  ↓ database: data_service.db   ←     ← data_service:8002
  ↑ used by: feature, strategy,       ↓ database: feature_service.db
             backtest                 ↑ used by: strategy, backtest
```

### Phase 4: Strategy Execution (Depends on Feature)
```
strategy_service:8004                execution_service:8005
  ← feature_service:8003       ←     ← strategy_service:8004
  ← data_service:8002               ← wallet_service:8001
  ↓ database: strategy_service.db   ↓ database: execution_service.db
  ↑ used by: execution, backtest,   ↑ used by: risk, backtest
             dashboard
```

### Phase 5: Risk & Compliance
```
risk_service:8006
  ← wallet_service:8001
  ← execution_service:8005
  ↓ database: risk_service.db
  ↑ used by: execution monitoring
```

### Phase 6: Dashboard & Analytics
```
dashboard_service:8007
  ← user_service:8000
  ← wallet_service:8001
  ← strategy_service:8004
  ← execution_service:8005
  ↓ database: dashboard_service.db
  ├─ serves: http://localhost:8007 (API)
  └─ consumed by: frontend

accounting_service:8008              fee_service:8009
  ← wallet_service:8001        ←     ← accounting_service:8008
  ↓ database: accounting.db          ← wallet_service:8001
  ↑ used by: fee_service             ↓ database: fee_service.db

audit_service:8010                   health_service:8011
  ↓ database: audit_service.db       ↓ (independent health monitor)
  ↑ used by: system monitoring
```

### Phase 7: Marketplace & Backtesting
```
backtest_service:8012                notification_service:8015
  ← data_service:8002         ←     ← user_service:8000
  ← strategy_service:8004            ↓ database: notification_service.db
  ← feature_service:8003             ↑ used by: system alerts
  ↓ database: backtest_service.db

strategy_service now includes:
  ✓ Marketplace browsing endpoints
  ✓ AI score calculations (deterministic)
  ✓ Strategy subscription management
  ✓ Performance snapshot tracking
```

### Frontend (Entry Point)
```
frontend:3000 (Next.js)
  ← dashboard_service:8007 (API)
  ← user_service:8000 (auth)
  ↓ serves: web UI at http://localhost:3000
  ↓ pages: login, dashboard, positions, strategies, marketplace
```

---

## Port Reference

### Backend Services
| Port | Service | Purpose |
|------|---------|---------|
| 8000 | user_service | User authentication & profiles |
| 8001 | wallet_service | Wallet & ledger management |
| 8002 | data_service | Market data ingestion |
| 8003 | feature_service | Technical indicators |
| 8004 | strategy_service | Signal generation + Marketplace |
| 8005 | execution_service | Order execution & slippage |
| 8006 | risk_service | Risk enforcement & limits |
| 8007 | dashboard_service | Analytics & reporting |
| 8008 | accounting_service | P&L & accounting |
| 8009 | fee_service | Fee calculations |
| 8010 | audit_service | Audit trail & compliance |
| 8011 | health_service | System health monitoring |
| 8012 | backtest_service | Backtesting orchestration |
| 8015 | notification_service | Alerts & notifications |

### Frontend
| Port | Service | Purpose |
|------|---------|---------|
| 3000 | frontend | Next.js web UI |

### Network
- **Network Name**: trading_net
- **Driver**: bridge
- **Subnet**: 172.20.0.0/16
- **Internal DNS**: Use service container names as hostnames
  - Example: `http://user_service:8000` (accessible only within network)

---

## Health Checks

### Verify All Services Are Healthy

```bash
# Quick health check script (run all at once)
for port in 8000 8001 8002 8003 8004 8005 8006 8007 8008 8009 8010 8011 8012 8015; do
  echo "Checking port $port..."
  curl -s http://localhost:$port/health | jq . || echo "Port $port: FAILED"
done

# Check frontend
curl -s http://localhost:3000/ && echo "Frontend: OK" || echo "Frontend: FAILED"

# View all running containers and their status
docker compose -f infra/docker-compose.yml ps
```

### Health Check Configuration

All services include standardized health checks:
- **Interval**: 10 seconds
- **Timeout**: 5 seconds
- **Retries**: 5 consecutive failures before marking unhealthy
- **Start Period**: 10-40 seconds (time before first health check)

Format:
```yaml
healthcheck:
  test: ["CMD", "curl", "-f", "http://localhost:PORT/health"] || exit 1
  interval: 10s
  timeout: 5s
  retries: 5
  start_period: 10s
```

### Expected Health Response

```json
{
  "service": "user_service",
  "status": "healthy",
  "version": "1.0.0",
  "uptime": 123.45,
  "timestamp": "2024-01-15T10:30:45Z"
}
```

---

## Configuration Management

### Environment Variables (.env)

Located in `infra/.env`, automatically loaded by Docker Compose.

**Key Variables**:
```bash
# Deployment environment
ENV=production
NODE_ENV=production

# Authentication
JWT_SECRET_KEY=your-secret-key-change-in-production

# Frontend API URL
NEXT_PUBLIC_API_URL=http://dashboard_service:8007

# Service URLs (internal Docker DNS)
USER_SERVICE_URL=http://user_service:8000
WALLET_SERVICE_URL=http://wallet_service:8001
# ... etc for all services

# Feature toggles
ENABLE_MARKETPLACE=true
ENABLE_BACKTESTING=true
ENABLE_NOTIFICATIONS=true
```

### Override Environment Variables

For development:
```bash
# Create .env.local (gitignored) with overrides
cat > infra/.env.local << EOF
ENV=development
LOG_LEVEL=DEBUG
DEBUG=true
EOF

# Use with docker compose
docker compose -f infra/docker-compose.yml --env-file infra/.env.local up --build
```

### Security: Secrets Management

**DO NOT** commit actual secrets to git:
```bash
# ❌ BAD - Exposes secret
infra/.env
  JWT_SECRET_KEY=actual-secret-value

# ✅ GOOD - Template only
infra/.env.example
  JWT_SECRET_KEY=CHANGE_ME_IN_PRODUCTION
```

For production:
1. Use container orchestration secrets (Kubernetes, ECS, Docker Swarm)
2. Inject via CI/CD pipeline
3. Use HashiCorp Vault or AWS Secrets Manager
4. Never store secrets in .env files

---

## Service Startup Order

Docker Compose respects `depends_on` with `condition: service_healthy`:

1. **T+0s**: User Service starts (no dependencies)
2. **T+10s**: Wallet Service (waits for user_service healthy)
3. **T+20s**: Data Service starts (no dependencies)
4. **T+30s**: Feature Service (waits for data_service healthy)
5. **T+40s**: Strategy Service (waits for feature_service healthy)
6. **T+50s**: Execution Service (waits for strategy + wallet healthy)
7. **T+60s**: Risk Service (waits for wallet + execution healthy)
8. **T+70s**: Dashboard Service (waits for user + wallet + strategy healthy)
9. **T+80s**: Accounting → Fee Service → Audit → Health → Backtest → Notification
10. **T+120s**: Frontend (waits for dashboard_service healthy)

**Total Startup**: ~2-3 minutes for full platform

---

## Volume Management

### Shared Data Volume

All services use the `trading_data` volume for SQLite databases:

```bash
# List volume contents
docker run -v trading_data:/data alpine ls -la /data

# Backup data
docker run -v trading_data:/data \
  alpine tar czf /backup/trading_data_backup.tar.gz /data

# Restore data (dangerous!)
docker run -v trading_data:/data \
  alpine tar xzf /backup/trading_data_backup.tar.gz -C /
```

### Database Locations (inside containers)

```
/app/data/
├── user_service.db
├── wallet_service.db
├── data_service.db
├── feature_service.db
├── strategy_service.db
├── execution_service.db
├── risk_service.db
├── dashboard_service.db
├── accounting_service.db
├── fee_service.db
├── audit_service.db
├── backtest_service.db
└── notification_service.db
```

### Persistent Storage Across Restarts

When you run `docker compose down` (without `-v` flag), data persists:

```bash
# Down: preserves volumes (data retained)
docker compose -f infra/docker-compose.yml down
# All databases still exist in trading_data volume

# Later: restart with data restored
docker compose -f infra/docker-compose.yml up
# Services resume with previous data
```

---

## Logging

### View Logs

```bash
# All services (aggregated)
docker compose -f infra/docker-compose.yml logs

# Specific service (real-time)
docker compose -f infra/docker-compose.yml logs -f frontend

# Multiple services
docker compose -f infra/docker-compose.yml logs -f user_service wallet_service strategy_service

# Last 100 lines
docker compose -f infra/docker-compose.yml logs --tail=100

# Timestamps
docker compose -f infra/docker-compose.yml logs --timestamps
```

### Log Configuration

All services use:
- **Driver**: json-file (structured logging)
- **Max Size**: 10MB per log file
- **Max Files**: 3 rotated files

For production log aggregation, mount to centralized logging:
```yaml
logging:
  driver: "splunk"
  options:
    splunk-token: ${SPLUNK_HEC_TOKEN}
    splunk-url: ${SPLUNK_HEC_URL}
```

---

## Networking

### Internal Service-to-Service Communication

Services communicate via container names on the `trading_net` bridge network:

```python
# Inside a service container
import requests

# Access another service via internal DNS
response = requests.get('http://user_service:8000/users/me')
response = requests.get('http://strategy_service:8004/strategies')
response = requests.get('http://dashboard_service:8007/analytics')
```

### External Access (from host machine)

Services are also mapped to host ports:

```bash
# From host machine (Windows)
curl http://localhost:8000/users/me
curl http://localhost:8004/strategies
curl http://localhost:3000/  # Frontend
```

### DNS Resolution

- **Container-to-Container**: Use service names (e.g., `user_service`)
- **Host-to-Container**: Use `localhost:<port>`
- **No Direct IP Access**: Don't rely on container IPs (unstable)

---

## Common Tasks

### Rebuild a Specific Service

```bash
# Rebuild user_service and restart it
docker compose -f infra/docker-compose.yml up -d --build user_service

# With log tail
docker compose -f infra/docker-compose.yml up -d --build user_service && \
docker compose -f infra/docker-compose.yml logs -f user_service
```

### Execute Commands in a Container

```bash
# Interactive shell
docker compose -f infra/docker-compose.yml exec user_service /bin/sh

# Run Python command
docker compose -f infra/docker-compose.yml exec strategy_service \
  python -c "import sys; print(sys.version)"

# Check environment variables
docker compose -f infra/docker-compose.yml exec user_service env
```

### Scale a Service (if stateless)

```bash
# Run 3 instances of data_service (port mapping manual)
docker compose -f infra/docker-compose.yml up -d --scale data_service=3

# Note: Most services are stateful, don't scale without careful design
```

### Clear Everything (Fresh Start)

```bash
# Remove all containers, networks, images
docker compose -f infra/docker-compose.yml down --volumes --rmi all

# Then rebuild from scratch
docker compose -f infra/docker-compose.yml up --build
```

---

## Troubleshooting

### Services Won't Start

**Check logs**:
```bash
docker compose -f infra/docker-compose.yml logs

# Specific service in detail
docker compose -f infra/docker-compose.yml logs user_service
```

**Common issues**:
- Port already in use: `Address already in use`
  - Solution: `docker compose down` first or kill process on port
- Out of disk space: `no space left on device`
  - Solution: `docker system prune -a`
- Missing Dockerfile: `ERROR: Service X build failed`
  - Solution: Verify service directory has Dockerfile

### Service Unhealthy

```bash
# Check service status
docker compose -f infra/docker-compose.yml ps

# Look for: `(unhealthy)` status

# Investigate
docker compose -f infra/docker-compose.yml logs user_service

# Common causes:
# - Upstream dependency not ready yet (wait for healthy status)
# - Health check endpoint fails (check /health implementation)
# - Memory/CPU exhausted (use docker stats to check)
```

### Networking Issues

```bash
# Ping from one container to another
docker compose -f infra/docker-compose.yml exec \
  strategy_service \
  ping -c 1 user_service

# DNS resolution test
docker compose -f infra/docker-compose.yml exec \
  strategy_service \
  nslookup user_service

# Port accessibility
docker compose -f infra/docker-compose.yml exec \
  strategy_service \
  curl http://user_service:8000/health
```

### Database Corruption (Nuclear Option)

```bash
# Delete all data and restart fresh
docker compose -f infra/docker-compose.yml down -v
docker compose -f infra/docker-compose.yml up --build

# This deletes the trading_data volume entirely
# All databases will be recreated on first service startup
```

---

## Migration from Legacy docker/ Directory

### Removed Files (Safe to Delete)

```bash
# The following are NO LONGER USED:

❌ docker/                          # Legacy directory - DELETE
   ├── base/Dockerfile             # Replaced by per-service Dockerfiles
   ├── services/                    # Consolidated into services/**/Dockerfile
   └── ...

❌ docker-compose.yml (root level)  # Moved to infra/docker-compose.yml

❌ infra/docker-compose.yml (old)   # Replaced with Phase 8 version
```

### How to Clean Up

```bash
# Backup first (just in case)
xcopy docker docker.backup /E /I

# Remove legacy files
rmdir /S /Q docker
del docker-compose.yml

# Verify new structure is in place
ls infra/docker-compose.yml
ls infra/.env
```

### Verify Migration Complete

```bash
# All services should start from infra/
docker compose -f infra/docker-compose.yml up --build

# No references to legacy docker/ directory remain
grep -r "docker/" . --exclude-dir=node_modules

# Should return: (no results)
```

---

## Performance Optimization

### Memory & CPU Limits

Add resource limits to services in docker-compose.yml:

```yaml
services:
  user_service:
    deploy:
      resources:
        limits:
          cpus: '0.5'
          memory: 512M
        reservations:
          cpus: '0.25'
          memory: 256M
```

### Monitor Resource Usage

```bash
# Real-time stats for all services
docker stats

# Specific service
docker stats user_service --no-stream
```

### Optimize Image Sizes

```bash
# See image sizes
docker images | grep -E "user_service|strategy_service|frontend"

# Use alpine base images (smaller than full Python/Node)
# Already in use in this setup
```

---

## Production Deployment

### Pre-Production Checklist

- [ ] Change `JWT_SECRET_KEY` in `.env`
- [ ] Set `ENV=production` (not development)
- [ ] Set `LOG_LEVEL=INFO` (not DEBUG)
- [ ] Disable debug endpoints: `DEBUG=false`
- [ ] Enable CORS only for your domain
- [ ] Set up external logging (Splunk, ELK, etc)
- [ ] Configure monitoring & alerting (Prometheus, Datadog)
- [ ] Run full health checks: see "Health Checks" section above
- [ ] Load test with `docker compose up --scale` (where appropriate)
- [ ] Backup data: `docker run -v trading_data:/data alpine tar czf backup.tar.gz /data`

### Deploy via CI/CD

Example GitHub Actions workflow:

```yaml
name: Deploy Trading Platform
on: [push]
jobs:
  deploy:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Build and push images
        run: |
          docker compose -f infra/docker-compose.yml build
          docker push...
      - name: Deploy
        run: |
          docker compose -f infra/docker-compose.yml up -d
```

### Docker Swarm Deployment

Convert to Swarm stack:

```bash
docker stack deploy -c infra/docker-compose.yml trading

# View services
docker stack services trading

# Remove stack
docker stack rm trading
```

### Kubernetes Deployment

Convert docker-compose to Kubernetes:

```bash
# Use Kompose
kompose convert -f infra/docker-compose.yml -o k8s/

# Deploy to K8s
kubectl apply -f k8s/
```

---

## Verification Checklist (Phase 8 Complete)

- [x] All 15 backend services defined in `infra/docker-compose.yml`
- [x] Frontend (Next.js) added to docker-compose
- [x] All services have health checks
- [x] Service dependencies properly ordered
- [x] Environment variables centralized in `.env`
- [x] Volumes configured for persistent data
- [x] Logging configured uniformly
- [x] Network bridge (172.20.0.0/16) configured
- [x] Ports properly mapped (8000-8015, 3000)
- [x] Legacy docker/ directory identified for deletion
- [x] Documentation complete
- [x] Single command startup: `docker compose -f infra/docker-compose.yml up --build`

---

## Quick Reference

```bash
# MOST COMMON COMMANDS

# Start entire platform
docker compose -f infra/docker-compose.yml up --build

# Stop (preserve data)
docker compose -f infra/docker-compose.yml down

# View logs
docker compose -f infra/docker-compose.yml logs -f

# Full reset (delete databases!)
docker compose -f infra/docker-compose.yml down -v && \
docker compose -f infra/docker-compose.yml up --build

# One service
docker compose -f infra/docker-compose.yml up --build user_service

# Full diagnostics
docker compose -f infra/docker-compose.yml ps
docker compose -f infra/docker-compose.yml exec user_service curl localhost:8000/health
docker stats
```

---

## Support

For issues:
1. Check `docker compose -f infra/docker-compose.yml logs`
2. Verify service health: `curl http://localhost:PORT/health`
3. Check network: `docker compose -f infra/docker-compose.yml exec SERVICE ping OTHER_SERVICE`
4. Review this guide's "Troubleshooting" section
5. Consult service-specific README files in `services/*/README.md`

---

**End of Phase 8 Documentation**

Generated: Phase 8 Infrastructure Consolidation Complete  
Version: 1.0  
Last Updated: 2024
