You are acting as a Senior Site Reliability Engineer (SRE).

MISSION:
Implement Chaos Testing and Failure Simulation for the trading platform.

GOAL:
Ensure the system survives infrastructure, network, and service failures.

========================================
PHASE 0 — AUDIT ARCHITECTURE
========================================

Scan:

- Docker Compose / Kubernetes manifests
- Auth service
- API Gateway
- Execution Engine
- Strategy Service
- Broker/Binance service
- Redis
- Postgres

Document:
- Service dependencies
- Startup order
- Healthcheck endpoints
- Retry logic
- Circuit breakers

========================================
PHASE 1 — HEALTH CHECK STANDARDIZATION
========================================

Every service must expose:

GET /health
GET /ready

Health:
- Returns 200 if process alive

Ready:
- Checks:
   - DB connection
   - Redis connection
   - External broker API connectivity
   - Required ENV variables

If dependency unavailable → return 503.

========================================
PHASE 2 — FAILURE SCENARIOS
========================================

Implement scripts to simulate:

1. Kill Auth Service
2. Kill Execution Engine
3. Kill Redis
4. Kill Postgres
5. Drop network between services
6. Introduce 3s artificial latency
7. Force Binance API timeout
8. Crash strategy engine mid-trade

Use Docker commands to simulate.

========================================
PHASE 3 — RESILIENCY MECHANISMS
========================================

Add:

- Exponential retry logic
- Circuit breaker for broker API
- Graceful shutdown handler
- Queue-based order buffering
- Idempotent order processing

Ensure no duplicate trades occur.

========================================
PHASE 4 — DATA INTEGRITY TEST
========================================

Simulate:

- Execution crash after order sent
- Restart system

Verify:
- Order state reconciled correctly
- No double execution
- PnL recalculated properly

========================================
PHASE 5 — LOAD + STRESS TEST
========================================

Simulate:

- 200 concurrent users
- 2000 concurrent users
- Rapid order submission

Validate:
- Auth still validates
- Redis not bottleneck
- DB not deadlocking
- No memory leaks

========================================
PHASE 6 — CHAOS AUTOMATION
========================================

Create:

chaos-test.sh

Script randomly:
- Stops containers
- Restarts them
- Injects latency

System must auto-recover.

Do not complete until:
- No data corruption
- No duplicate orders
- No stuck sessions
- All services recover automatically