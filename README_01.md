
## Docker Compose — Phase 0 → Phase 5 (Production-Grade Wiring)

> **Role**
> You are a senior platform engineer wiring a deterministic, production-grade crypto trading system using Docker Compose.
> This system must be **modular**, **observable**, **fault-isolated**, and **safe for later cloud deployment**.

---

## 📌 SYSTEM PHASES OVERVIEW

### Phase 0 — Core Infrastructure (FOUNDATION)

| Service    | Purpose                       | Port |
| ---------- | ----------------------------- | ---- |
| `postgres` | Metadata, results, audit logs | 5432 |
| `redis`    | Caching, coordination, state  | 6379 |

> ⚠️ Kafka / RabbitMQ are **NOT required yet**.
> Compose must be extensible to add them later.

---

### Phase 1 — Market Data Service

| Service        | Port |
| -------------- | ---- |
| `data_service` | 8001 |

* Offline OHLCV candles (CSV)
* Deterministic
* No external APIs

---

### Phase 2 — Feature Engineering Service

| Service           | Port |
| ----------------- | ---- |
| `feature_service` | 8002 |

* Computes EMA, returns, spreads, indicators
* Pulls candles from `data_service`

---

### Phase 3 — Strategy Service

| Service            | Port |
| ------------------ | ---- |
| `strategy_service` | 8003 |

* Consumes features
* Emits trade signals
* No execution logic

---

### Phase 4 — Execution Service

| Service             | Port |
| ------------------- | ---- |
| `execution_service` | 8004 |

* Simulated fills
* Slippage + fees
* No exchange APIs

---

### Phase 5 — Backtest / Orchestration Service

| Service            | Port |
| ------------------ | ---- |
| `backtest_service` | 8005 |

* Walk-forward orchestration
* Controls entire pipeline
* Writes results to PostgreSQL

---

## 🎯 OBJECTIVE

Create **one docker-compose.yml** that:

1. Wires **Phase 0 → Phase 5**
2. Uses **Docker internal DNS**
3. Enforces correct startup order
4. Shares data safely (read-only)
5. Exposes ports for debugging
6. Is production-safe and cloud-ready
7. Avoids localhost inside containers

---

## 🌐 NETWORKING (CRITICAL)

* Create a single bridge network:

  ```
  trading_net
  ```
* All services communicate via:

  ```
  http://<service_name>:<port>
  ```
* **NEVER** use `localhost` between containers

---

## 🗄️ DATA & STORAGE RULES

### Offline Data

* Mounted read-only:

  ```yaml
  ./data:/data:ro
  ```

### PostgreSQL

* Named volume:

  ```yaml
  postgres_data
  ```
* Credentials via environment variables
* No hardcoded secrets

---

## 🧱 REQUIRED SERVICES

### 0️⃣ PostgreSQL

* Image: `postgres:15`
* Expose 5432
* Volume: `postgres_data`
* Network: `trading_net`

---

### 0️⃣ Redis

* Image: `redis:7`
* Expose 6379
* No persistence required yet
* Network: `trading_net`

---

### 1️⃣ data_service

* Port: 8001
* Mount `/data` read-only
* No dependencies

---

### 2️⃣ feature_service

* Port: 8002
* Depends on: `data_service`
* Environment:

  ```
  DATA_SERVICE_URL=http://data_service:8001
  ```

---

### 3️⃣ strategy_service

* Port: 8003
* Depends on: `feature_service`
* Environment:

  ```
  FEATURE_SERVICE_URL=http://feature_service:8002
  ```

---

### 4️⃣ execution_service

* Port: 8004
* Depends on: `strategy_service`
* Fully deterministic

---

### 5️⃣ backtest_service

* Port: 8005
* Depends on:

  * `data_service`
  * `feature_service`
  * `strategy_service`
  * `execution_service`
  * `postgres`
  * `redis`
* Environment:

  ```
  DATA_SERVICE_URL=http://data_service:8001
  FEATURE_SERVICE_URL=http://feature_service:8002
  STRATEGY_SERVICE_URL=http://strategy_service:8003
  EXECUTION_SERVICE_URL=http://execution_service:8004
  DATABASE_URL=postgresql://user:password@postgres:5432/trading
  REDIS_URL=redis://redis:6379
  ```

---

## 🧪 REQUIRED VALIDATION

After:

```bash
docker compose up --build
```

The following must succeed:

```bash
curl http://localhost:8001/health
curl http://localhost:8002/health
curl http://localhost:8003/health
curl http://localhost:8004/health
curl http://localhost:8005/health
```

Backtest execution:

```bash
curl -X POST http://localhost:8005/backtest
```

Expected:

* Deterministic results
* No service crashes
* No race conditions
* Logs clearly show phase progression

---

## 🚨 HARD RULES (NON-NEGOTIABLE)

* ❌ No localhost between containers
* ❌ No random behavior
* ❌ No circular dependencies
* ❌ No missing environment variables
* ❌ No shared writable volumes between services

---

## 🏁 OUTPUT EXPECTATION

Generate **only**:

* `docker-compose.yml`
* Clean, readable, commented
* Production-grade structure




