# Phase 0 Integration Guide for Existing Services

This guide explains how to integrate Phase 0 into the existing services (data_service, feature_service, strategy_service, backtest_service, execution_service, risk_service, health_service).

---

## 🎯 Integration Goals

Replace duplicated infrastructure code in each service with Phase 0, achieving:
- Consistent configuration across all services
- Standardized structured logging
- Deterministic time handling
- Unified exception hierarchy
- Common health endpoints
- Security best practices

---

## 📋 Integration Checklist

### Phase 1: Dependencies

- [ ] Add Phase 0 to `requirements.txt` in each service
- [ ] Pin Phase 0 version (if publishing)
- [ ] Test dependency resolution

### Phase 2: Configuration

- [ ] Replace service-specific config with Phase 0 config
- [ ] Update all imports to use `from app.core.config import get_config`
- [ ] Remove custom config files
- [ ] Update `.env` and `.env.example`

### Phase 3: Logging

- [ ] Replace all `print()` with `logger.info()`
- [ ] Replace custom logging with Phase 0 logging
- [ ] Update imports to `from app.core.logging import get_logger, configure_logging`
- [ ] Call `configure_logging()` on startup
- [ ] Verify JSON output format

### Phase 4: Time

- [ ] Replace all `datetime.now()` with `get_current_time_utc()`
- [ ] Replace custom time utilities with Phase 0
- [ ] Update imports to `from app.utils.time import ...`
- [ ] Test with frozen clock in unit tests

### Phase 5: Exceptions

- [ ] Replace custom exception classes with Phase 0 exceptions
- [ ] Update all `raise CustomError()` to use Phase 0 exceptions
- [ ] Update exception handlers to catch Phase 0 exceptions
- [ ] Update imports

### Phase 6: Health Endpoint

- [ ] Add Phase 0 health router to FastAPI app
- [ ] Import: `from app.health.router import create_health_router`
- [ ] Add to FastAPI: `app.include_router(create_health_router())`
- [ ] Remove duplicate health endpoints
- [ ] Test `/health`, `/health/live`, `/health/ready`

### Phase 7: Security

- [ ] Replace custom API key validation with Phase 0
- [ ] Replace custom HMAC code with Phase 0
- [ ] Update imports

### Phase 8: Testing

- [ ] Run all existing tests
- [ ] Update test fixtures to use Phase 0 config
- [ ] Fix any import errors
- [ ] Verify test pass rate

### Phase 9: Docker

- [ ] Update Dockerfile to install phase0_platform
- [ ] Verify build succeeds
- [ ] Test container health checks

### Phase 10: Validation

- [ ] Run all tests
- [ ] Verify configuration loads correctly
- [ ] Check logs are JSON formatted
- [ ] Confirm health endpoint responds
- [ ] Validate no imports of removed modules

---

## 🔧 Step-by-Step Integration Example

### Service: data_service

#### Step 1: Update requirements.txt

**Before:**
```
fastapi==0.104.0
uvicorn[standard]>=0.24.0
pydantic>=2.0.0
python-dotenv>=1.0.0
```

**After:**
```
# Phase 0 Platform
-e ../phase0_platform

fastapi>=0.104.0
uvicorn[standard]>=0.24.0
pydantic>=2.0.0
python-dotenv>=1.0.0
```

#### Step 2: Update main.py

**Before:**
```python
import logging
import sys
from datetime import datetime, timezone
from fastapi import FastAPI
from dotenv import load_dotenv

# Custom config
class Config:
    env = os.getenv("ENVIRONMENT", "dev")
    log_level = os.getenv("LOG_LEVEL", "INFO")

load_dotenv()
app = FastAPI()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
```

**After:**
```python
from fastapi import FastAPI

from app.core.config import get_config
from app.core.logging import get_logger, configure_logging
from app.health.router import create_health_router
from app.lifecycle.startup import startup_event
from app.lifecycle.shutdown import shutdown_event

# Initialize at startup
configure_logging()
config = get_config()
logger = get_logger(__name__)

app = FastAPI(
    title=config.SERVICE_NAME,
    version="1.0.0",
    environment=config.ENVIRONMENT,
)

# Add health router
app.include_router(create_health_router())

@app.on_event("startup")
async def on_startup():
    await startup_event()
    logger.info(f"Data service starting in {config.ENVIRONMENT}")

@app.on_event("shutdown")
async def on_shutdown():
    await shutdown_event()
```

#### Step 3: Update time usage

**Before:**
```python
from datetime import datetime

def get_data():
    timestamp = datetime.now()
    print(f"Getting data at {timestamp}")
```

**After:**
```python
from app.utils.time import get_current_time_utc
from app.core.logging import get_logger

logger = get_logger(__name__)

def get_data():
    timestamp = get_current_time_utc()
    logger.info(f"Getting data at {timestamp}")
```

#### Step 4: Update exception handling

**Before:**
```python
class DataError(Exception):
    pass

def load_file(path):
    if not os.path.exists(path):
        raise DataError(f"File not found: {path}")
```

**After:**
```python
from app.core.exceptions import ValidationError

def load_file(path):
    if not os.path.exists(path):
        raise ValidationError(
            f"Data file not found",
            details={"path": path}
        )
```

#### Step 5: Update Docker

**Before:**
```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app/ ./app/
CMD ["uvicorn", "app.main:app"]
```

**After:**
```dockerfile
FROM python:3.11-slim
WORKDIR /app

# Copy phase0_platform first (if using -e syntax)
COPY ../phase0_platform ./phase0_platform
RUN pip install -e ./phase0_platform

COPY requirements.txt .
RUN pip install -r requirements.txt
COPY app/ ./app/

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health').read()"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0"]
```

#### Step 6: Run Tests

```bash
cd services/data_service
pytest tests/ -v
```

---

## 📝 Configuration Migration

### Before (custom .env)

```env
DATA_SERVICE_ENV=development
DATA_LOG_LEVEL=DEBUG
DATA_DB_HOST=localhost
DATA_DB_PORT=5432
```

### After (Phase 0 .env)

```env
SERVICE_NAME=data_service
ENVIRONMENT=dev
LOG_LEVEL=DEBUG
HOST=0.0.0.0
PORT=8000
ENABLE_HEALTH_CHECKS=true

# Service-specific config (still OK)
DATA_DB_HOST=localhost
DATA_DB_PORT=5432
```

---

## 🔍 Key Import Changes

| Old | New |
|-----|-----|
| `from config import Config` | `from app.core.config import get_config` |
| `import logging` | `from app.core.logging import get_logger` |
| `from datetime import datetime` | `from app.utils.time import get_current_time_utc` |
| `class MyError(Exception)` | `from app.core.exceptions import ValidationError` |
| `print(msg)` | `logger.info(msg)` |
| `datetime.now()` | `get_current_time_utc()` |
| Custom health check | `from app.health.router import create_health_router` |

---

## 🧪 Testing with Phase 0

### Before

```python
from datetime import datetime

def test_process_data():
    result = process_data()
    assert result["timestamp"] > datetime.now()
```

### After

```python
from datetime import datetime, timezone
from app.utils.time import set_clock_provider, reset_clock

def test_process_data():
    # Freeze time for deterministic test
    fixed_time = datetime(2026, 1, 7, 12, 0, 0, tzinfo=timezone.utc)
    set_clock_provider(lambda: fixed_time)
    
    result = process_data()
    assert result["timestamp"] == fixed_time
    
    reset_clock()
```

---

## 📊 Service-by-Service Integration Order

Recommend integrating in this order:

1. **data_service** - Simplest, good learning example
2. **feature_service** - More config
3. **strategy_service** - Uses time heavily
4. **backtest_service** - Deterministic time critical
5. **execution_service** - Error handling critical
6. **risk_service** - Security critical
7. **health_service** - Already health-focused

---

## ✅ Validation Checklist (per service)

After integrating Phase 0:

- [ ] `pytest tests/ -v` passes 100%
- [ ] Service starts without errors
- [ ] `curl http://localhost:8000/health` returns JSON
- [ ] Logs are JSON formatted with correlation IDs
- [ ] All timestamps are UTC
- [ ] Config loads from environment variables
- [ ] Docker builds successfully
- [ ] Docker container has health check
- [ ] No `print()` statements in logs
- [ ] No `datetime.now()` in code (only `get_current_time_utc()`)
- [ ] All custom exceptions replaced with Phase 0 exceptions
- [ ] No duplicate health endpoints
- [ ] Service restarts cleanly

---

## 🐛 Troubleshooting

### ImportError: No module named 'app'

**Cause:** Phase 0 not installed  
**Fix:** `pip install -e ../phase0_platform`

### Config validation fails

**Cause:** Invalid environment variables  
**Fix:** Check `.env` file and valid values (dev/staging/prod for ENVIRONMENT, etc.)

### Tests fail with "datetime not in UTC"

**Cause:** Using `datetime.now()` instead of `get_current_time_utc()`  
**Fix:** Replace all `datetime.now()` calls

### Logs not JSON formatted

**Cause:** Using `print()` or custom logging  
**Fix:** Use `logger.info()` from Phase 0

### Health endpoint returns 404

**Cause:** Health router not included  
**Fix:** Add `app.include_router(create_health_router())` in main.py

---

## 📞 Support

- **Questions:** Check Phase 0 [README.md](../phase0_platform/README.md)
- **Examples:** Look at test files in `phase0_platform/tests/`
- **Issues:** Check error message for clear guidance
- **Code:** All Phase 0 code is in `phase0_platform/app/`

---

## 🎉 Integration Success Criteria

Phase 0 integration is complete when:

✓ All tests pass (100%)  
✓ Configuration centralized  
✓ Logging standardized (JSON)  
✓ Time handling unified (UTC)  
✓ Exceptions consistent  
✓ Health endpoint working  
✓ Docker working with health checks  
✓ No duplicate infrastructure code  
✓ No `print()` in code  
✓ No `datetime.now()` in code  

**Result:** Unified, observable, secure, production-ready microservices platform.
