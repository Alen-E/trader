# Strategy Service - Manual Execution Guide

## Overview
The Strategy Service (Phase 3) is a FastAPI-based microservice that generates trading signals from technical indicator data. It runs on **port 8000** and provides REST API endpoints for signal generation and health checks.

---

## Prerequisites

✅ **Already Installed:**
- Python 3.13.3 (via virtual environment)
- All dependencies in `.venv`
- FastAPI, Uvicorn, and supporting libraries

---

## Step 1: Navigate to Strategy Service Directory

```powershell
cd c:\Users\HP\Desktop\x\ai_trader2\services\strategy_service
```

---

## Step 2: Activate Virtual Environment (If Needed)

```powershell
# Windows PowerShell
C:/Users/HP/Desktop/x/ai_trader2/.venv/Scripts/Activate.ps1

# Or use the Python directly (no activation needed for single commands)
C:/Users/HP/Desktop/x/ai_trader2/.venv/Scripts/python.exe
```

---

## Step 3: Start the Strategy Service

### **Option A: Development Mode (with auto-reload)**
```powershell
C:/Users/HP/Desktop/x/ai_trader2/.venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8000 --host 0.0.0.0
```

**Output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Started server process [12345]
INFO:     Waiting for applications startup.
INFO:     Application startup complete
```

### **Option B: Production Mode (recommended for testing)**
```powershell
C:/Users/HP/Desktop/x/ai_trader2/.venv/Scripts/python.exe -m uvicorn app.main:app --port 8000 --host 0.0.0.0 --workers 1
```

**Output:**
```
INFO:     Started server process [12345]
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

---

## Step 4: Verify Service is Running

In a **new terminal**, test the health endpoints:

### **Health Check Endpoint**
```powershell
curl http://localhost:8000/health
```

**Expected Output:**
```json
{
  "status": "healthy",
  "service": "strategy-service"
}
```

### **Kubernetes Probe Endpoint**
```powershell
curl http://localhost:8000/healthz
```

**Expected Output:**
```json
{
  "ok": true
}
```

### **Signal Service Status**
```powershell
curl http://localhost:8000/api/v1/signal/status
```

**Expected Output:**
```json
{
  "status": "healthy",
  "service": "strategy-signal",
  "version": "phase3-v1.0.0"
}
```

---

## Step 5: Generate a Trading Signal

### **Endpoint:**
- **Method:** POST
- **URL:** `http://localhost:8000/api/v1/signal/generate`
- **Content-Type:** `application/json`

### **Request Body (Example - Bullish Market):**

```json
{
  "timestamp": "2026-01-12T10:30:00Z",
  "symbol": "BTC/USD",
  "exchange": "coinbase",
  "features": {
    "sma_50": 50123.45,
    "sma_200": 49856.10,
    "ema_20": 50234.56,
    "adx": 28.5,
    "rsi_14": 55.2,
    "macd": 145.50,
    "macd_signal": 140.20,
    "macd_histogram": 5.30,
    "atr_14": 250.75,
    "bollinger_upper": 50800.00,
    "bollinger_lower": 49500.00,
    "volume_24h": 1500000000.0,
    "volume_sma_20": 1200000000.0,
    "open": 50100.00,
    "high": 50500.00,
    "low": 49500.00,
    "close": 50300.00,
    "support_level": 49000.00,
    "resistance_level": 51500.00
  },
  "metadata": {
    "phase2_version": "phase2-v1.0.0",
    "data_quality_score": 0.95,
    "feature_count": 19,
    "missing_features": null
  }
}
```

### **Using curl (PowerShell):**

```powershell
$body = @{
    timestamp = "2026-01-12T10:30:00Z"
    symbol = "BTC/USD"
    exchange = "coinbase"
    features = @{
        sma_50 = 50123.45
        sma_200 = 49856.10
        ema_20 = 50234.56
        adx = 28.5
        rsi_14 = 55.2
        macd = 145.50
        macd_signal = 140.20
        macd_histogram = 5.30
        atr_14 = 250.75
        bollinger_upper = 50800.00
        bollinger_lower = 49500.00
        volume_24h = 1500000000.0
        volume_sma_20 = 1200000000.0
        open = 50100.00
        high = 50500.00
        low = 49500.00
        close = 50300.00
        support_level = 49000.00
        resistance_level = 51500.00
    }
    metadata = @{
        phase2_version = "phase2-v1.0.0"
        data_quality_score = 0.95
        feature_count = 19
        missing_features = $null
    }
} | ConvertTo-Json

$response = Invoke-WebRequest -Uri "http://localhost:8000/api/v1/signal/generate" `
    -Method POST `
    -ContentType "application/json" `
    -Body $body

$response.Content | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

---

## Expected Output - Trading Signal Response

### **Successful LONG Signal (Bullish Market):**

```json
{
  "intent_id": "f47ac10b-58cc-4372-a567-0e02b2c3d479",
  "timestamp": "2026-01-12T10:30:00Z",
  "strategy_version": "phase3-v1.0.0",
  "symbol": "BTC/USD",
  "exchange": "coinbase",
  "signal_type": "LONG",
  "signal_strength": 0.78,
  "confidence": 0.82,
  "regime": "TRENDING_UP",
  "regime_confidence": 0.85,
  "entry_reasons": [
    "Price above SMA50 (50234.56 > 50123.45)",
    "Price above SMA200 (50234.56 > 49856.10)",
    "MACD positive histogram (5.30 > 0)",
    "ADX trending (28.5 > 25.0)",
    "RSI in optimal range (55.2 in [40, 70])",
    "Volume above average (1.25x multiplier)"
  ],
  "rejection_reasons": null,
  "suggested_entry_price": 50300.00,
  "suggested_stop_loss": 49980.00,
  "suggested_take_profit": 51300.00,
  "max_hold_duration_seconds": 14400,
  "features_used": [
    "sma_50",
    "sma_200",
    "ema_20",
    "adx",
    "rsi_14",
    "macd",
    "atr_14",
    "volume_24h"
  ],
  "cooldown_until": null,
  "next_evaluation_time": "2026-01-12T10:35:00Z",
  "processing_time_ms": 23,
  "filters_applied": [
    "overtrading_limit_check",
    "volatility_check",
    "cooldown_check",
    "regime_compatibility"
  ],
  "filters_passed": true
}
```

### **Rejected Signal (Due to Safety Filter):**

```json
{
  "intent_id": "a1b2c3d4-e5f6-7890-abcd-ef1234567890",
  "timestamp": "2026-01-12T10:30:00Z",
  "strategy_version": "phase3-v1.0.0",
  "symbol": "BTC/USD",
  "exchange": "coinbase",
  "signal_type": "NO_TRADE",
  "signal_strength": 0.65,
  "confidence": 0.45,
  "regime": "VOLATILE_UNCERTAIN",
  "regime_confidence": 0.72,
  "entry_reasons": [],
  "rejection_reasons": [
    "Volatile market condition detected (ATR spike > 2.0x)",
    "Failed volatility safety filter"
  ],
  "suggested_entry_price": null,
  "suggested_stop_loss": null,
  "suggested_take_profit": null,
  "max_hold_duration_seconds": null,
  "features_used": [
    "atr_14",
    "adx"
  ],
  "cooldown_until": null,
  "next_evaluation_time": "2026-01-12T10:35:00Z",
  "processing_time_ms": 18,
  "filters_applied": [
    "volatility_check"
  ],
  "filters_passed": false
}
```

---

## Test Scenarios

### **Scenario 1: Bearish Market (SHORT Signal)**

Modify the request with:
- `close < sma_50 < sma_200`
- `macd_histogram < 0` (negative)
- `adx > 25` (trending)

**Expected Output:** `signal_type: "SHORT"` with bearish entry reasons

### **Scenario 2: Ranging Market (HOLD Signal)**

Modify the request with:
- `sma_50 ≈ sma_200` (similar values)
- `adx < 20` (low trend strength)
- `rsi_14 ≈ 50` (neutral)

**Expected Output:** `signal_type: "HOLD"` with regime RANGING

### **Scenario 3: High Volatility (NO_TRADE Signal)**

Modify the request with:
- `atr_14 > (avg_atr * 2.0)` (spike)

**Expected Output:** `signal_type: "NO_TRADE"`, rejection reason: "Volatility spike detected"

### **Scenario 4: Overtrading Limit (Rejected)**

Send multiple requests in short succession:
- 1st request: ✅ LONG
- 2nd request (within 15 min): ❌ NO_TRADE, "Minimum 15 minutes between signals"

---

## API Documentation

### **Access Interactive Docs:**

1. **Swagger UI (Interactive):**
   ```
   http://localhost:8000/docs
   ```

2. **ReDoc (Alternative):**
   ```
   http://localhost:8000/redoc
   ```

3. **OpenAPI Schema (JSON):**
   ```
   http://localhost:8000/openapi.json
   ```

---

## Monitoring & Logging

### **Check Server Logs:**

The terminal running the service will show:

```
INFO:     strategy_service_starting
INFO:     strategy_service_started version=phase3-v1.0.0 port=8000
INFO:     signal_generation_request symbol=BTC/USD timestamp=2026-01-12T10:30:00Z exchange=coinbase
INFO:     signal_generation_success intent_id=f47ac10b... signal_type=LONG confidence=0.82 processing_time_ms=23
```

### **Prometheus Metrics:**

Access raw metrics:
```
curl http://localhost:8000/metrics
```

Metrics tracked:
- `strategy_signals_generated_total` - Total signals by type and symbol
- `strategy_signal_processing_seconds` - Processing time histogram
- `strategy_filter_rejections_total` - Rejections by filter type

---

## Stopping the Service

Press **CTRL+C** in the terminal where the service is running:

```
^C
INFO:     Shutdown complete.
```

---

## Configuration

### **Environment Variables (Optional):**

```powershell
$env:STRATEGY_VERSION = "phase3-v1.0.0"
$env:STRATEGY_MIN_CONFIDENCE_THRESHOLD = "0.5"
$env:FILTER_MAX_SIGNALS_PER_DAY = "20"
$env:SERVICE_LOG_LEVEL = "INFO"

# Then start the service
```

---

## Troubleshooting

### **Port Already in Use:**
```powershell
# Kill the process using port 8000
Get-NetTCPConnection -LocalPort 8000 | Stop-Process -Force

# Or use a different port
python -m uvicorn app.main:app --port 8001
```

### **Import Errors:**
```powershell
# Ensure you're in the correct directory
cd c:\Users\HP\Desktop\x\ai_trader2\services\strategy_service

# Check Python path
python -c "import sys; print(sys.path)"
```

### **Connection Refused:**
```powershell
# Verify service is running
curl http://localhost:8000/health

# If not, restart with verbose logging
python -m uvicorn app.main:app --reload --log-level debug
```

---

## Summary of Endpoints

| Endpoint | Method | Purpose | Status Code |
|----------|--------|---------|------------|
| `/health` | GET | Basic health check | 200 |
| `/healthz` | GET | Kubernetes probe | 200 |
| `/api/v1/signal/status` | GET | Signal service status | 200 |
| `/api/v1/signal/generate` | POST | Generate trading signal | 200/400/500 |
| `/docs` | GET | Swagger UI documentation | 200 |
| `/redoc` | GET | ReDoc documentation | 200 |
| `/openapi.json` | GET | OpenAPI schema | 200 |
| `/metrics` | GET | Prometheus metrics | 200 |

---

## Next Steps

1. ✅ Service is running and responding
2. ✅ Test with sample data (bullish/bearish/ranging)
3. ✅ Verify signal generation logic
4. ✅ Check safety filters are working
5. ✅ Integrate with Feature Service (Phase 2) for real data
6. ✅ Send signals to Risk Management Service (Phase 4)

---

