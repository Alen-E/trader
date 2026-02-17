> **Context:**
> We already have a multi-service crypto trading platform implemented through **Phase 0–6**, including:
>
> * Market data ingestion
> * Feature engineering
> * Strategy service
> * Risk engine
> * Execution & exchange adapters
> * Portfolio & PnL services
> * Backtesting & simulation
>
> This task implements **Phase 7**, which focuses on **operational safety, observability, governance, and production controls**.
>
> This code must be **production-grade**, fault-tolerant, auditable, and suitable for live crypto **spot and futures trading**.

---

## 🧱 ARCHITECTURAL REQUIREMENTS

Implement Phase 7 as **new modules/services** without breaking existing phases.

Use:

* Python 3.11
* FastAPI
* OpenTelemetry
* Prometheus
* Grafana
* PostgreSQL
* Redis
* Kafka / RabbitMQ
* Docker & Docker Compose
* Pydantic v2
* Structured JSON logging

Follow:

* PEP8
* SOLID
* Clean Architecture
* Event-driven design
* Strict separation of concerns

---

## 📁 REQUIRED FILE & MODULE STRUCTURE

Create or extend the following:

```
services/
 ├─ observability/
 │   ├─ logging.py
 │   ├─ metrics.py
 │   ├─ tracing.py
 │   └─ middleware.py
 │
 ├─ governance/
 │   ├─ rbac.py
 │   ├─ approvals.py
 │   ├─ permissions.py
 │   └─ schemas.py
 │
 ├─ safety/
 │   ├─ kill_switch.py
 │   ├─ circuit_breaker.py
 │   ├─ emergency_controls.py
 │   └─ policies.py
 │
 ├─ audit/
 │   ├─ audit_logger.py
 │   ├─ models.py
 │   └─ repository.py
 │
 ├─ risk/
 │   ├─ portfolio_limits.py
 │   ├─ realtime_enforcer.py
 │   └─ exposure_aggregator.py
 │
 ├─ alerts/
 │   ├─ alert_manager.py
 │   ├─ channels.py
 │   └─ severity.py
 │
 ├─ admin_api/
 │   ├─ routes.py
 │   ├─ dependencies.py
 │   └─ schemas.py
```

---

## 🔭 OBSERVABILITY IMPLEMENTATION

### Logging

* Structured JSON logs only
* Include:

  * trace_id
  * strategy_id
  * symbol
  * order_id
* Integrate OpenTelemetry logging
* Add request/response middleware

### Metrics

Expose Prometheus metrics:

* Orders/sec
* Trades/sec
* Slippage
* Latency (p50/p95/p99)
* Realized/unrealized PnL
* Drawdown
* Funding cost
* Risk utilization

### Tracing

* Distributed tracing across:

  * Market data → features → strategy → order → fill → PnL
* Propagate trace context via headers/events

---

## 🛑 SAFETY CONTROLS (CRITICAL)

### Global Kill Switch

* Immediate halt of all new trading activity
* Optional forced position close
* Triggerable:

  * via admin API
  * via automated risk thresholds

### Strategy-Level Kill Switch

* Per-strategy enable/disable
* Auto-disable on:

  * Max drawdown
  * Consecutive losses
  * Abnormal behavior

### Circuit Breakers

* Per symbol:

  * Extreme price moves
  * Liquidity collapse
  * Spread explosion

All checks must occur **before order placement**.

---

## 🧑‍⚖️ GOVERNANCE & RBAC

Implement:

* Role-based access control:

  * Admin
  * Risk Manager
  * Trader
  * Auditor (read-only)
* Approval workflows for:

  * Strategy activation
  * Risk parameter changes
  * Live deployments

RBAC must be enforced via FastAPI dependencies.

---

## 📜 AUDIT & COMPLIANCE

### Immutable Audit Log

Record:

* Strategy decisions
* Orders placed/rejected
* Risk overrides
* Kill switch events
* Admin actions

Requirements:

* Append-only
* Time-stamped
* Tamper-evident
* Stored in PostgreSQL

### Trade Reconstruction

Provide utilities to reconstruct:

```
Market data → Features → Signal → Order → Fill → PnL
```

---

## ⚠️ RISK & CAPITAL GOVERNANCE

Implement:

* Portfolio-level risk limits
* Leverage limits (futures)
* Max exposure per symbol
* Correlation exposure controls

Risk checks must:

* Run synchronously before every order
* Fail closed (block trade if uncertain)

---

## 🚨 ALERTING & INCIDENT RESPONSE

Implement:

* Alert manager with severity levels
* Alert channels (Slack/Webhook placeholder)
* Trigger alerts for:

  * Kill switch activation
  * Drawdown breach
  * Exchange/API failures
  * Latency spikes

---

## 🚀 DEPLOYMENT REQUIREMENTS

* Environment separation: dev / paper / staging / live
* No secrets in code
* Support Vault/KMS integration
* Add Docker Compose services for:

  * Prometheus
  * Grafana
  * OpenTelemetry Collector

---

## ✅ QUALITY REQUIREMENTS

* Full type hints
* Google-style docstrings
* Defensive error handling
* No silent failures
* Extensive logging
* Idempotent operations
* Thread-safe where applicable

---

## 🧪 TESTING

Provide:

* Unit tests (pytest)
* RBAC permission tests
* Kill switch behavior tests
* Risk enforcement tests
* Audit log integrity tests

---

## 🎯 FINAL GOAL

When complete, the platform must:

* Halt trading safely in <1s
* Fully trace every trade
* Enforce hard risk limits
* Allow human intervention
* Survive partial failures
* Be ready for real capital deployment

---

**Implement Phase 7 fully and integrate it into the existing system without breaking previous phases.**

