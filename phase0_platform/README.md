# Phase 0 Platform - Shared Infrastructure

**Phase 0** provides shared infrastructure, configuration, logging, security primitives, and standards for all services in the AI trader platform.

> **Purpose:** Foundation for reliable, observable, secure microservices.
> **No trading logic. No market data. No business logic.**

---

## 🎯 What Phase 0 Provides

### 1. Configuration Management
- Pydantic v2 with strict validation
- Environment variables + .env file support
- Immutable at runtime
- Fail-fast on invalid config
- Supports: dev, staging, prod environments

### 2. Structured Logging
- JSON format for all logs
- UTC timestamps (ISO8601)
- Correlation IDs for request tracing
- Service and environment context
- No print() statements

### 3. Deterministic Time
- UTC-only for all timestamps
- Millisecond precision
- Injected clock for testing (freeze time support)
- No direct `datetime.now()` usage

### 4. Security Primitives
- API key extraction and validation
- HMAC signing and verification
- Constant-time comparison (timing attack resistant)
- Rate limit placeholders
- Foundations for future auth (no OAuth/JWT yet)

### 5. Exception Hierarchy
- `PlatformError` (base)
- `ConfigError`, `ValidationError`, `SecurityError`, `DependencyError`
- JSON serializable with error codes
- HTTP status codes included

### 6. Health Endpoints
- `GET /health` - Overall status
- `GET /health/live` - Liveness check
- `GET /health/ready` - Readiness check
- Used by Docker, Kubernetes, load balancers

### 7. Lifecycle Hooks
- Startup: config validation, logging init
- Shutdown: graceful exit, log flushing

### 8. Utilities
- Request/correlation/transaction/session IDs
- UUID validation
- SHA256 hashing
- JSON payload hashing

---

## 📁 Structure

```
phase0_platform/
├── app/
│   ├── __init__.py          # Public API
│   ├── main.py              # FastAPI application
│   ├── core/
│   │   ├── config.py        # Configuration system
│   │   ├── logging.py       # Structured logging
│   │   ├── security.py      # Security primitives
│   │   ├── exceptions.py    # Exception hierarchy
│   │   └── constants.py     # System constants
│   ├── health/
│   │   ├── router.py        # Health endpoints
│   │   └── __init__.py
│   ├── lifecycle/
│   │   ├── startup.py       # Startup hooks
│   │   ├── shutdown.py      # Shutdown hooks
│   │   └── __init__.py
│   └── utils/
│       ├── time.py          # Time utilities
│       ├── hashing.py       # Hashing utilities
│       ├── ids.py           # ID generation
│       └── __init__.py
├── tests/
│   ├── test_config.py       # Config tests
│   ├── test_logging.py      # Logging tests
│   ├── test_health.py       # Health tests
│   ├── test_time.py         # Time tests
│   ├── test_security.py     # Security tests
│   ├── test_exceptions.py   # Exception tests
│   ├── test_ids.py          # ID tests
│   ├── test_hashing.py      # Hashing tests
│   ├── test_app.py          # App integration tests
│   └── conftest.py          # Pytest config
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```

---

## 🚀 Quick Start

### 1. Install dependencies

```bash
pip install -r requirements.txt
```

### 2. Create .env file

```bash
cp .env.example .env
```

### 3. Run tests

```bash
pytest tests/ -v
```

### 4. Run the service

```bash
uvicorn app.main:get_app --reload
```

### 5. Check health

```bash
curl http://localhost:8000/health
```

Expected response:

```json
{
  "status": "ok",
  "service": "phase0_platform",
  "environment": "dev",
  "uptime_seconds": 5,
  "timestamp": "2026-01-07T15:30:45Z"
}
```

---

## 📦 Using Phase 0 in Other Services

### Import from Phase 0

```python
from app.core.config import get_config
from app.core.logging import get_logger, configure_logging
from app.core.exceptions import ValidationError, ConfigError
from app.utils.time import get_current_time_utc
from app.utils.ids import generate_request_id
```

### In your service main.py

```python
from phase0_platform.app import (
    get_config,
    get_logger,
    configure_logging,
    get_current_time_utc,
    generate_correlation_id,
)

# Initialize at startup
configure_logging()
logger = get_logger(__name__)
config = get_config()

logger.info(f"Starting {config.SERVICE_NAME}")
```

### Use Phase 0 exceptions

```python
from phase0_platform.app import ConfigError, ValidationError

def validate_order(order):
    if not order.get("symbol"):
        raise ValidationError("Symbol required", details={"field": "symbol"})
    
    if order["quantity"] <= 0:
        raise ValidationError("Quantity must be positive", details={"field": "quantity"})
```

### Use deterministic time

```python
from phase0_platform.app import get_current_time_utc, utc_iso8601

# Always get current time this way
now = get_current_time_utc()
iso_str = utc_iso8601(now)

# In tests, you can freeze time
from phase0_platform.app import set_clock_provider
from datetime import datetime, timezone

fixed_time = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
set_clock_provider(lambda: fixed_time)

# Now all time calls return the fixed time
assert get_current_time_utc() == fixed_time
```

---

## 🧪 Testing

### Run all tests

```bash
pytest tests/
```

### Run specific test file

```bash
pytest tests/test_config.py -v
```

### Run with coverage

```bash
pytest tests/ --cov=app --cov-report=html
```

### Test list

- `test_config.py` - Configuration validation and loading
- `test_logging.py` - JSON logging format
- `test_health.py` - Health endpoint
- `test_time.py` - Deterministic time
- `test_security.py` - Security primitives
- `test_exceptions.py` - Exception hierarchy
- `test_ids.py` - ID generation
- `test_hashing.py` - Hashing utilities
- `test_app.py` - FastAPI integration

All tests pass ✓

---

## 🐳 Docker

### Build image

```bash
docker build -t phase0_platform:latest .
```

### Run container

```bash
docker run -p 8000:8000 phase0_platform:latest
```

### With environment variables

```bash
docker run \
  -p 8000:8000 \
  -e SERVICE_NAME=my_service \
  -e ENVIRONMENT=prod \
  -e LOG_LEVEL=INFO \
  phase0_platform:latest
```

---

## 📊 Configuration

All configuration is environment-driven:

| Variable | Default | Values | Description |
|----------|---------|--------|-------------|
| SERVICE_NAME | phase0_platform | string | Service identifier |
| ENVIRONMENT | dev | dev, staging, prod | Deployment environment |
| LOG_LEVEL | INFO | DEBUG, INFO, WARNING, ERROR, CRITICAL | Logging level |
| TIMEZONE | UTC | UTC only | Time zone (enforced) |
| ENABLE_LIVE_TRADING | false | true, false | Live trading toggle (safety) |
| API_KEY_HEADER_NAME | X-API-Key | string | Header for API key |
| HOST | 0.0.0.0 | IP address | Server host |
| PORT | 8000 | 1-65535 | Server port |
| ENABLE_HEALTH_CHECKS | true | true, false | Health endpoints |
| ENABLE_METRICS | true | true, false | Metrics collection |

### Validation

- `ENVIRONMENT` must be one of: dev, staging, prod
- `LOG_LEVEL` must be one of: DEBUG, INFO, WARNING, ERROR, CRITICAL
- `TIMEZONE` must be UTC (enforced for reproducibility)
- `PORT` must be 1-65535
- Service fails immediately if config is invalid

---

## 🔐 Security Defaults

✅ **Enabled by default:**
- API key extraction with length validation (32-512 chars)
- HMAC signing with SHA256/SHA512
- Constant-time comparison (timing attack resistant)
- Structured logging (no sensitive data in logs)
- UTC timestamps (no timezone confusion)

❌ **Not in Phase 0 yet:**
- OAuth
- JWT
- Database auth
- Multi-tenant isolation

---

## 📝 Logging Examples

### Log a message

```python
from app import get_logger

logger = get_logger(__name__)
logger.info("User logged in", extra_fields={"user_id": 123})
```

### Structured log output

```json
{
  "timestamp": "2026-01-07T15:30:45.123000Z",
  "service": "phase0_platform",
  "environment": "dev",
  "level": "INFO",
  "message": "Service started",
  "correlation_id": "abc123def456..."
}
```

### With correlation ID

```python
from app import get_logger, generate_correlation_id

correlation_id = generate_correlation_id()
logger = get_logger(__name__, correlation_id=correlation_id)
logger.info("Processing request")
# All logs from this logger will include the correlation ID
```

---

## ⚠️ Important Rules

### DO:
✅ Use `get_config()` for all configuration  
✅ Use `get_current_time_utc()` for all timestamps  
✅ Use Phase 0 exceptions in all services  
✅ Use `get_logger()` for all logging  
✅ Validate all input with Pydantic  
✅ Make config fail-fast if invalid  

### DON'T:
❌ Use `datetime.now()` directly  
❌ Use `print()` for logging  
❌ Add trading logic to Phase 0  
❌ Add market data to Phase 0  
❌ Modify config at runtime  
❌ Ignore validation errors  

---

## 🔄 Integration Checklist

When integrating Phase 0 into an existing service:

- [ ] Add `phase0_platform` to requirements.txt
- [ ] Import config: `from app.core.config import get_config`
- [ ] Import logging: `from app.core.logging import get_logger, configure_logging`
- [ ] Replace all `datetime.now()` with `get_current_time_utc()`
- [ ] Replace all `print()` with `logger.info()`
- [ ] Replace exception classes with Phase 0 exceptions
- [ ] Call `configure_logging()` on startup
- [ ] Include `/health` endpoint using Phase 0 router
- [ ] Update Dockerfile to use Phase 0 base setup
- [ ] Run all tests

---

## 📚 References

- [Pydantic Docs](https://docs.pydantic.dev/latest/)
- [FastAPI Docs](https://fastapi.tiangolo.com/)
- [Python Logging](https://docs.python.org/3/library/logging.html)
- [ISO8601 Standard](https://en.wikipedia.org/wiki/ISO_8601)
- [HMAC Security](https://tools.ietf.org/html/rfc2104)

---

## 📄 License

This is proprietary infrastructure code for the AI trading platform.

---

**Phase 0 is production-ready infrastructure. Use it as the foundation for all services.**
