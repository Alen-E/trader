

Your task is to IMPLEMENT **PHASE 0 – PLATFORM FOUNDATION** and INTEGRATE it into an existing microservices-based AI trading system (Phases 1–6 already exist: data, features, strategy, risk, backtest, execution).

This is PRODUCTION-GRADE infrastructure code. Do NOT write toy code.

====================================================
PHASE 0 OBJECTIVES
====================================================

Phase 0 provides shared infrastructure for ALL services.
It must contain:
- Configuration management
- Structured logging
- Deterministic time utilities
- Security primitives (no full auth yet)
- Exception hierarchy
- Health endpoint
- Lifecycle hooks (startup / shutdown)
- Strict validation
- Zero trading or business logic

Every other service must IMPORT and USE Phase 0.

====================================================
ARCHITECTURE & STRUCTURE
====================================================

Create a new reusable module:

phase0_platform/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py
│   │   ├── logging.py
│   │   ├── security.py
│   │   ├── constants.py
│   │   └── exceptions.py
│   ├── health/
│   │   └── router.py
│   ├── lifecycle/
│   │   ├── startup.py
│   │   └── shutdown.py
│   └── utils/
│       ├── time.py
│       ├── hashing.py
│       └── ids.py
├── tests/
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md

====================================================
REQUIREMENTS (NON-NEGOTIABLE)
====================================================

1) CONFIGURATION (config.py)
- Use pydantic v2 + pydantic-settings
- Load from environment variables
- Support .env files
- Strict validation
- Fail-fast if invalid
- Immutable at runtime
- Include:
  - SERVICE_NAME
  - ENVIRONMENT (dev/staging/prod)
  - LOG_LEVEL
  - TIMEZONE (UTC only)
  - ENABLE_LIVE_TRADING (default false)
  - API_KEY_HEADER_NAME

2) LOGGING (logging.py)
- JSON structured logging
- No print()
- Include:
  - timestamp (UTC, ISO8601)
  - service
  - environment
  - level
  - message
  - correlation_id
- Provide get_logger(service_name)

3) SECURITY PRIMITIVES (security.py)
- API key extraction from headers
- HMAC helpers (sign / verify)
- Rate-limit placeholders
- NO OAuth / NO JWT yet

4) DETERMINISTIC TIME (utils/time.py)
- UTC only
- Injectable clock
- Freeze time support for tests
- No direct datetime.now() usage anywhere else

5) EXCEPTIONS (exceptions.py)
Create a hierarchy:
- PlatformError (base)
- ConfigError
- ValidationError
- SecurityError
- DependencyError

Each error:
- Has error_code
- Has message
- Is JSON serializable

6) HEALTH ENDPOINT
- GET /health
- Returns:
  {
    "status": "ok",
    "service": "<service_name>",
    "uptime_seconds": <int>
  }

7) LIFECYCLE
Startup:
- Load config
- Initialize logging
- Validate environment
- Log service startup

Shutdown:
- Graceful exit
- Log shutdown

====================================================
INTEGRATION REQUIREMENTS
====================================================

Integrate Phase 0 into ALL existing services (Phase 1–6):

- Replace duplicated config with Phase 0 config
- Replace logging with Phase 0 logging
- Replace datetime usage with Phase 0 time utilities
- All services must expose /health using Phase 0 router
- All services must raise Phase 0 exceptions
- Dockerfiles must import and install phase0_platform

====================================================
DOCKER REQUIREMENTS
====================================================

- Python 3.11 slim
- Non-root user
- Explicit ENTRYPOINT
- Fails if config missing
- HEALTHCHECK using /health

====================================================
TESTING
====================================================

Provide pytest unit tests for:
- Config validation
- Logging format
- Health endpoint
- Deterministic time

====================================================
CODING STANDARDS
====================================================

- PEP 8
- Type hints everywhere
- Google-style docstrings
- No magic numbers
- No silent failures
- Explicit error messages
- Production-level logging

====================================================
IMPORTANT RULES
====================================================

- DO NOT add trading logic
- DO NOT add market data
- DO NOT connect to databases
- DO NOT call external APIs
- DO NOT skip validation
- DO NOT simplify for demo purposes

This code must be safe for REAL MONEY SYSTEMS.

Implement Phase 0 fully and refactor existing services to use it.
```

---

## 🧠 HOW TO USE THIS PROMPT EFFECTIVELY

### Best practice:

1. Paste this into **GitHub Copilot Chat**
2. Run it **per folder/file**
3. Let Copilot generate
4. Review + enforce standards
5. Run tests
6. Only then proceed to Phase 1 hardening

---

## 🔐 Why this prompt is strong

✔ Forces deterministic behavior
✔ Enforces security-first defaults
✔ Prevents config drift
✔ Makes all services observable
✔ Eliminates hidden bugs
✔ Scales to institutional trading

---

If you want next, I can:

* 🔍 Review Copilot’s output line-by-line
* 🧪 Generate exact pytest files
* 🐳 Harden Docker & Docker Compose
* 📦 Convert Phase 0 into a shared internal SDK

Just say the word.








Excellent question.
**Phase 0 is the foundation of the entire platform**. If Phase 0 is weak, everything above it will eventually fail in production.

Below is the **clean, production-grade Phase 0 structure and requirements**, exactly how a **real trading firm** would design it.

---

# 🔰 PHASE 0 — PLATFORM FOUNDATION

**Purpose:**
Phase 0 provides **shared infrastructure**, **configuration**, **logging**, **security**, **standards**, and **bootstrapping** for *all* services.

> No trading logic
> No market data
> No strategy
> Only foundation & guarantees

---

## 🎯 PHASE 0 GOALS

Phase 0 must guarantee:

1. **Determinism** – Same inputs → same outputs
2. **Config-driven behavior** – No magic values
3. **Observability** – Logs, metrics, traceability
4. **Security-first defaults**
5. **Service isolation**
6. **Production deployability**
7. **Zero business logic**

---

## 🧱 PHASE 0 SERVICE STRUCTURE

```
phase0_platform/
├── app/
│   ├── main.py
│   ├── core/
│   │   ├── config.py          # Global configuration (env + file)
│   │   ├── logging.py         # Structured logging
│   │   ├── security.py        # API keys, auth primitives
│   │   ├── constants.py       # System-wide constants
│   │   └── exceptions.py      # Base exception hierarchy
│   ├── health/
│   │   └── router.py          # /health endpoint
│   ├── lifecycle/
│   │   ├── startup.py
│   │   └── shutdown.py
│   └── utils/
│       ├── time.py            # Deterministic time helpers
│       ├── hashing.py         # Request & payload hashing
│       └── ids.py             # UUID generation
├── tests/
│   ├── test_config.py
│   ├── test_logging.py
│   └── test_health.py
├── Dockerfile
├── requirements.txt
├── .env.example
├── README.md
```

---

## ⚙️ CORE REQUIREMENTS (NON-NEGOTIABLE)

### 1️⃣ Configuration System (`config.py`)

**Requirements:**

* Pydantic v2 (`pydantic-settings`)
* Environment + file support
* Immutable at runtime
* Strict validation
* Explicit defaults

**Must include:**

* ENV name (dev / staging / prod)
* Service name
* Log level
* Timezone
* Feature flags
* Safety toggles (e.g. live trading disabled)

Example concepts:

```python
SERVICE_NAME
ENVIRONMENT
LOG_LEVEL
ENABLE_LIVE_TRADING = false
```

🚨 **No service may start if config is invalid**

---

### 2️⃣ Logging System (`logging.py`)

**Requirements:**

* JSON structured logs
* Correlation IDs
* Deterministic timestamps
* Log levels enforced
* No `print()`

**Every log must include:**

* service
* environment
* request_id
* timestamp
* severity

Example:

```json
{
  "service": "data_service",
  "level": "INFO",
  "event": "service_started",
  "timestamp": "2026-01-07T15:00:00Z"
}
```

---

### 3️⃣ Security Primitives (`security.py`)

**Phase 0 does NOT implement full auth**, but provides:

* API key validation
* Header parsing
* Request signing stubs
* HMAC helpers
* Rate limit placeholders

🚫 No OAuth
🚫 No JWT (yet)
✔ Foundations only

---

### 4️⃣ Deterministic Time (`time.py`)

**Critical for backtesting & reproducibility**

Requirements:

* UTC only
* Injected clock (no direct `datetime.now()`)
* Ability to freeze time (tests)
* Millisecond precision

---

### 5️⃣ Exception Hierarchy (`exceptions.py`)

All services must inherit from this.

Required base classes:

* `PlatformError`
* `ConfigError`
* `ValidationError`
* `SecurityError`
* `DependencyError`

Each error must:

* Have a code
* Have a message
* Be serializable

---

### 6️⃣ Health & Readiness (`/health`)

**Must exist before any other endpoint**

Returns:

```json
{
  "status": "ok",
  "service": "phase0_platform",
  "uptime_seconds": 120
}
```

Used by:

* Docker
* Kubernetes
* Load balancers

---

### 7️⃣ Lifecycle Hooks

Startup:

* Load config
* Init logging
* Validate environment
* Fail fast on errors

Shutdown:

* Graceful exit
* Flush logs
* Close connections

---

## 🧪 TESTING REQUIREMENTS

Phase 0 must include:

* Config validation tests
* Logging format tests
* Health endpoint tests
* Deterministic time tests

🚫 No integration tests
✔ Pure unit tests only

---

## 🐳 DOCKER REQUIREMENTS

Dockerfile must:

* Use slim base
* Non-root user
* Explicit entrypoint
* Fail on missing config

---

## 📋 WHAT PHASE 0 MUST NOT DO

❌ No market data
❌ No trading logic
❌ No databases
❌ No Redis
❌ No Kafka
❌ No external APIs

Phase 0 is **pure foundation**.

---

## ✅ SUCCESS CRITERIA (PHASE 0)

Phase 0 is complete when:

* Service starts with valid config
* Service refuses to start with invalid config
* `/health` responds correctly
* Logs are structured JSON
* Time is deterministic
* All tests pass

