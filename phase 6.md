# ✅ GITHUB COPILOT PROMPT — PHASE 6 (EXECUTION SERVICE)

> **Paste this at the top of the Phase 6 repo or main file before implementation**

---

## 📌 CONTEXT

You are implementing **Phase 6: Execution Service** of a **production-grade crypto trading platform**.

This service:

* Receives **approved orders** from Phase 4 (Risk Engine)
* Executes them via **Paper Broker** (default) or **Live Broker** (disabled by default)
* Updates **account balances, positions, and trade ledger**
* Enforces **idempotency, safety, and determinism**

The Execution Service **never decides trades** — it only executes validated orders.

---

## 🎯 PRIMARY GOALS

* Safe, deterministic order execution
* Full auditability
* Idempotent behavior (no duplicate execution)
* Paper trading by default
* Live trading only when explicitly enabled
* Production-grade logging, validation, and error handling

---

## 🧱 REQUIRED PROJECT STRUCTURE

Implement exactly this structure:

```
execution/
├── app/
│   ├── main.py
│   ├── api/
│   │   ├── routes.py
│   │   └── schemas.py
│   ├── core/
│   │   ├── config.py
│   │   ├── enums.py
│   │   └── exceptions.py
│   ├── engine/
│   │   ├── execution_engine.py
│   │   ├── order_validator.py
│   │   └── idempotency.py
│   ├── brokers/
│   │   ├── base.py
│   │   ├── paper.py
│   │   └── live.py
│   ├── state/
│   │   ├── account.py
│   │   ├── positions.py
│   │   └── ledger.py
│   ├── services/
│   │   ├── pricing.py
│   │   └── fees.py
│   ├── storage/
│   │   ├── repository.py
│   │   └── sqlite_repo.py
│   └── utils/
│       ├── logging.py
│       └── time.py
├── tests/
├── Dockerfile
├── requirements.txt
└── README.md
```

Do not skip any file.

---

## ⚙️ TECH STACK

* Python 3.11
* FastAPI
* Pydantic v2
* SQLAlchemy or SQLite (paper trading)
* Structured JSON logging
* Pytest

---

## 🧠 CORE BEHAVIOR RULES (MANDATORY)

### Execution Modes

* `PAPER` (default)
* `LIVE` (disabled unless explicitly enabled via env var)

LIVE mode MUST:

* Require `ENABLE_LIVE_TRADING=true`
* Raise error if disabled

---

### Order Lifecycle

Implement strictly:

```
RECEIVED → VALIDATED → EXECUTED → RECORDED → ACKNOWLEDGED
```

Each stage must:

* Emit logs
* Track timestamps
* Be idempotent

---

### Supported Orders

* MARKET
* LIMIT
* STOP (simulated)
* TAKE_PROFIT (simulated)

---

## 🧮 PAPER BROKER REQUIREMENTS

Implement a deterministic **PaperBroker** with:

* Configurable slippage
* Configurable fees
* Partial fill simulation
* Latency simulation
* Rejection simulation

Example fill output:

```json
{
  "order_id": "uuid",
  "symbol": "BTCUSDT",
  "side": "BUY",
  "filled_qty": 0.1,
  "avg_price": 30015.0,
  "fees": 3.00,
  "status": "FILLED"
}
```

---

## 🔐 IDENTITY & SAFETY (CRITICAL)

* Every order MUST include `client_order_id`
* Duplicate `client_order_id`:

  * Must NOT re-execute
  * Must return previous result
* Execution must be safe under retries and restarts

---

## 📊 STATE MANAGEMENT

### Account

* Balance
* Equity
* Used margin
* Free margin

### Positions

* Symbol
* Side
* Entry price
* Quantity
* Unrealized / Realized PnL

### Ledger

* Append-only trade history
* Immutable records

---

## 🌐 API ENDPOINTS

Implement via FastAPI:

| Endpoint           | Purpose             |
| ------------------ | ------------------- |
| POST `/execute`    | Submit order        |
| GET `/orders/{id}` | Order status        |
| GET `/positions`   | Open positions      |
| GET `/balance`     | Account             |
| GET `/ledger`      | Trade history       |
| POST `/reset`      | Reset paper account |

---

## 🚨 ERROR HANDLING

Never silently fail.

Return structured errors:

```json
{
  "error_code": "ORDER_INVALID",
  "message": "Insufficient balance",
  "context": {...}
}
```

---

## 📈 LOGGING & METRICS

* JSON structured logs
* Execution latency
* Slippage tracking
* Fill quality metrics
* Daily PnL snapshot

---

## 🧪 TESTING REQUIREMENTS

Implement pytest tests for:

* Order validation
* Idempotency behavior
* Paper execution correctness

---

## 🧾 CODING STANDARDS

* Type hints everywhere
* Google-style docstrings
* PEP8
* No magic numbers
* Single responsibility per class
* Defensive programming

---

## ❌ FORBIDDEN

* No look-ahead data
* No silent exception swallowing
* No direct exchange calls in PaperBroker
* No live trading by default
* No mutable global state

---

## ✅ FINAL EXPECTATION

By the end of implementation:

* Paper trading works end-to-end
* Orders are idempotent
* Balances & positions update correctly
* Execution is deterministic
* System is safe for future live trading

---

### 🔚 END OF PROMPT

---

If you want next:

* 🔄 **Copilot prompt for Phase 7 (Live Exchange Adapters)**
* 🐳 **Docker-Compose wiring Phase 0 → 6**
* 🧪 **End-to-End test flow across all phases**
* 🛑 **Kill-switch & circuit breaker design**

Just say the word.
