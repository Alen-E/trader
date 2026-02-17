# Strategy Service - Quick Start Summary

## 🚀 How to Run Strategy Service Manually

### **Step 1: Start the Service**

Open PowerShell and run:

```powershell
cd c:\Users\HP\Desktop\x\ai_trader2\services\strategy_service

# Start service (development mode with auto-reload)
C:/Users/HP/Desktop/x/ai_trader2/.venv/Scripts/python.exe -m uvicorn app.main:app --reload --port 8000
```

**Expected Output:**
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Application startup complete
INFO:     strategy_service_started version=phase3-v1.0.0 port=8000
```

---

## ✅ Verify Service is Running

Open **new terminal** and test:

```powershell
# Test health
curl http://localhost:8000/health

# Expected: {"status": "healthy", "service": "strategy-service"}
```

---

## 📡 Generate Trading Signals

### **Option 1: Using Python Test Script**

```powershell
cd c:\Users\HP\Desktop\x\ai_trader2

# Install requests library (if needed)
C:/Users/HP/Desktop/x/ai_trader2/.venv/Scripts/python.exe -m pip install requests

# Run test script
C:/Users/HP/Desktop/x/ai_trader2/.venv/Scripts/python.exe test_strategy_service.py
```

**Output:**
```
================================================================================
STRATEGY SERVICE TEST SUITE
================================================================================

1. Checking Service Health... ✅ Service is Running

2. Running Test Scenarios...

================================================================================
Testing: Bullish Market - LONG Signal Expected
================================================================================

✅ Signal Generated Successfully
   Signal Type:    LONG
   Confidence:     82.00%
   Regime:         TRENDING_UP
   Processing:     23ms
   Filters Passed: True

   Entry Reasons:
     • Price above SMA50 (50234.56 > 50123.45)
     • Price above SMA200 (50234.56 > 49856.10)
     • MACD positive histogram (5.30 > 0)
     • ADX trending (28.5 > 25.0)
     • RSI in optimal range (55.2 in [40, 70])
     • Volume above average (1.25x multiplier)

================================================================================
TEST SUMMARY
================================================================================

Tests Passed: 4/4

✅ All tests completed successfully!

================================================================================
```

### **Option 2: Using curl (PowerShell)**

```powershell
# Test bullish signal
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

# Send request
Invoke-WebRequest -Uri "http://localhost:8000/api/v1/signal/generate" `
    -Method POST `
    -ContentType "application/json" `
    -Body $body | Select-Object -ExpandProperty Content | ConvertFrom-Json | ConvertTo-Json -Depth 10
```

---

## 🎯 Expected Signal Outputs

### **Bullish Market → LONG Signal**
```json
{
  "signal_type": "LONG",
  "confidence": 0.82,
  "regime": "TRENDING_UP",
  "filters_passed": true,
  "entry_reasons": [
    "Price above SMA50",
    "Price above SMA200",
    "MACD positive histogram",
    "ADX trending",
    "RSI in optimal range",
    "Volume above average"
  ]
}
```

### **Bearish Market → SHORT Signal**
```json
{
  "signal_type": "SHORT",
  "confidence": 0.79,
  "regime": "TRENDING_DOWN",
  "filters_passed": true,
  "entry_reasons": [
    "Price below SMA50",
    "Price below SMA200",
    "MACD negative histogram",
    "ADX trending",
    "RSI in optimal range",
    "Volume above average"
  ]
}
```

### **Ranging Market → HOLD Signal**
```json
{
  "signal_type": "HOLD",
  "confidence": 0.55,
  "regime": "RANGING",
  "filters_passed": true,
  "entry_reasons": []
}
```

### **High Volatility → NO_TRADE Signal**
```json
{
  "signal_type": "NO_TRADE",
  "confidence": 0.45,
  "regime": "VOLATILE_UNCERTAIN",
  "filters_passed": false,
  "rejection_reasons": [
    "Volatile market condition detected (ATR spike > 2.0x)"
  ]
}
```

---

## 📊 Available Endpoints

| Endpoint | Method | Purpose |
|----------|--------|---------|
| `/health` | GET | Basic health check |
| `/healthz` | GET | Kubernetes liveness probe |
| `/api/v1/signal/status` | GET | Signal service status |
| **`/api/v1/signal/generate`** | **POST** | **Generate trading signal** |
| `/docs` | GET | Swagger UI (interactive) |
| `/redoc` | GET | ReDoc documentation |
| `/openapi.json` | GET | OpenAPI schema |
| `/metrics` | GET | Prometheus metrics |

---

## 🧪 Test Scenarios Included

### **File: `test_strategy_service.py`**

Runs 4 automated test scenarios:

1. **Bullish** (Strong uptrend)
   - Expected: LONG signal with ~82% confidence
   
2. **Bearish** (Strong downtrend)
   - Expected: SHORT signal with ~79% confidence
   
3. **Ranging** (Low trend strength)
   - Expected: HOLD signal with ~55% confidence
   
4. **Volatile** (High volatility spike)
   - Expected: NO_TRADE with rejection reason

---

## 🔌 Integration with Feature Service

The Strategy Service expects input from Feature Service (Phase 2):

```
[Feature Service Phase 2]
        ↓
   Generate technical indicators
        ↓
[POST /api/v1/signal/generate]
        ↓
[Strategy Service Phase 3]
   1. Validate input
   2. Classify market regime
   3. Generate entry signal
   4. Calculate confidence
   5. Apply safety filters
        ↓
[TradeIntent Response]
        ↓
[Risk Management Service Phase 4]
```

---

## 📋 Input Data Requirements

**Required Features (19 technical indicators):**

```
Trend Indicators:
- sma_50, sma_200, ema_20, adx

Momentum Indicators:
- rsi_14, macd, macd_signal, macd_histogram

Volatility Indicators:
- atr_14, bollinger_upper, bollinger_lower

Volume:
- volume_24h, volume_sma_20

Price (OHLC):
- open, high, low, close

Market Structure (optional):
- support_level, resistance_level
```

---

## 🔧 Configuration

### **Default Settings:**

```
Strategy Parameters:
- Min confidence threshold: 0.5
- Min signal strength: 0.4
- ADX trending threshold: 25.0
- ADX ranging threshold: 20.0

Safety Filters:
- Max signals per day: 20
- Max signals per hour: 4
- Min minutes between signals: 15
- Volatility spike threshold: 2.0x

Service Config:
- Port: 8000
- Host: 0.0.0.0
- Workers: 1 (development) / 4 (production)
- Log level: INFO
```

### **Override via Environment Variables:**

```powershell
$env:STRATEGY_MIN_CONFIDENCE_THRESHOLD = "0.6"
$env:FILTER_MAX_SIGNALS_PER_DAY = "25"
$env:SERVICE_LOG_LEVEL = "DEBUG"

# Then start the service
```

---

## 🛑 Stopping the Service

Press **CTRL+C** in the terminal where the service is running.

```
^C
INFO:     Shutdown complete.
```

---

## 🚨 Troubleshooting

| Issue | Solution |
|-------|----------|
| Port 8000 already in use | Kill process: `Get-NetTCPConnection -LocalPort 8000 \| Stop-Process -Force` |
| Import errors | Verify working directory: `cd services/strategy_service` |
| Connection refused | Check service is running: `curl http://localhost:8000/health` |
| Module not found | Use full Python path: `C:/Users/HP/Desktop/x/ai_trader2/.venv/Scripts/python.exe` |

---

## 📚 Further Information

See **`STRATEGY_SERVICE_MANUAL.md`** for:
- Detailed endpoint documentation
- Request/response examples
- Configuration options
- API schema details
- Prometheus metrics guide

---

## ✨ Key Features

✅ **Deterministic**: Same input = Same output (no randomness)  
✅ **Safe**: Multi-layer safety filters prevent bad trades  
✅ **Fast**: <50ms signal generation  
✅ **Auditable**: Complete reasoning for every decision  
✅ **Scalable**: Supports multiple symbols simultaneously  
✅ **Observable**: Prometheus metrics and structured logging  

---

