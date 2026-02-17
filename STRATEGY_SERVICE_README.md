# Strategy Service - Documentation Index

## 📚 Complete Documentation Files

This folder contains comprehensive documentation for running and testing the Strategy Service (Phase 3):

### **1. [STRATEGY_SERVICE_QUICK_START.md](STRATEGY_SERVICE_QUICK_START.md)** ⭐ START HERE
- **Purpose**: Quick reference guide for getting started
- **Contains**:
  - 3-step startup instructions
  - How to run the service manually
  - Test scenarios and expected outputs
  - Sample responses for all signal types
  - Troubleshooting tips
- **Time to Read**: 5 minutes
- **Best For**: New users, quick reference

---

### **2. [STRATEGY_SERVICE_MANUAL.md](STRATEGY_SERVICE_MANUAL.md)** 📖 DETAILED GUIDE
- **Purpose**: Comprehensive manual with step-by-step instructions
- **Contains**:
  - Prerequisites and environment setup
  - 5-step startup procedure
  - Health check endpoints
  - Signal generation endpoint with full request/response examples
  - Test scenarios (Bullish, Bearish, Ranging, Volatile)
  - Configuration options
  - Troubleshooting guide
  - API endpoint summary table
- **Time to Read**: 15 minutes
- **Best For**: Detailed setup, reference material

---

### **3. [STRATEGY_SERVICE_ARCHITECTURE.md](STRATEGY_SERVICE_ARCHITECTURE.md)** 🏗️ TECHNICAL DESIGN
- **Purpose**: Understand the system architecture and signal generation flow
- **Contains**:
  - System architecture diagram
  - 7-stage signal generation pipeline (detailed)
  - Signal decision tree (visual)
  - Example bullish market signal flow
  - Endpoints summary
  - Prometheus metrics documentation
  - Key characteristics table
- **Time to Read**: 10 minutes
- **Best For**: Understanding how it works, debugging

---

## 🧪 Test Scripts

### **4. [test_strategy_service.py](test_strategy_service.py)** 🐍 PYTHON TEST
- **Purpose**: Automated test script with 4 scenarios
- **Usage**:
  ```powershell
  python test_strategy_service.py
  ```
- **Tests**:
  - ✅ Bullish market → LONG signal expected
  - ✅ Bearish market → SHORT signal expected
  - ✅ Ranging market → HOLD signal expected
  - ✅ Volatile market → NO_TRADE expected
- **Output**: Color-coded results with signal details

---

### **5. [test_strategy_service.sh](test_strategy_service.sh)** 🔧 BASH/CURL TEST
- **Purpose**: curl-based testing (for Linux/Mac users)
- **Usage**:
  ```bash
  bash test_strategy_service.sh
  ```
- **Tests**: Same 4 scenarios using curl commands

---

## 🚀 Quick Start (5 minutes)

### **Step 1: Start the Service**
```powershell
cd c:\Users\HP\Desktop\x\ai_trader2\services\strategy_service

C:/Users/HP/Desktop/x/ai_trader2/.venv/Scripts/python.exe `
  -m uvicorn app.main:app --reload --port 8000
```

### **Step 2: Verify It's Running**
```powershell
curl http://localhost:8000/health
# Expected: {"status": "healthy", "service": "strategy-service"}
```

### **Step 3: Run Automated Tests**
```powershell
cd c:\Users\HP\Desktop\x\ai_trader2

python test_strategy_service.py
```

### **Step 4: View Results**
- ✅ All 4 test scenarios pass
- 📊 See signal outputs for each scenario
- ⏱️ Check processing times (<50ms)

---

## 📡 API Quick Reference

| Endpoint | Method | Purpose | Response |
|----------|--------|---------|----------|
| `/health` | GET | Health check | `{"status": "healthy"}` |
| `/healthz` | GET | K8s probe | `{"ok": true}` |
| `/api/v1/signal/status` | GET | Service status | `{"status": "healthy", "version": "..."}` |
| **`/api/v1/signal/generate`** | **POST** | **Generate signal** | **TradeIntent** |
| `/docs` | GET | Swagger UI | Interactive API browser |
| `/redoc` | GET | ReDoc docs | Alternative API browser |
| `/openapi.json` | GET | Schema | OpenAPI spec JSON |
| `/metrics` | GET | Prometheus | Metrics data |

---

## 🎯 Expected Signal Outputs

### **Bullish Market (LONG)**
```json
{
  "signal_type": "LONG",
  "confidence": 0.82,
  "regime": "TRENDING_UP",
  "filters_passed": true,
  "processing_time_ms": 23
}
```

### **Bearish Market (SHORT)**
```json
{
  "signal_type": "SHORT",
  "confidence": 0.79,
  "regime": "TRENDING_DOWN",
  "filters_passed": true,
  "processing_time_ms": 21
}
```

### **Ranging Market (HOLD)**
```json
{
  "signal_type": "HOLD",
  "confidence": 0.55,
  "regime": "RANGING",
  "filters_passed": true,
  "processing_time_ms": 18
}
```

### **Volatile Market (NO_TRADE)**
```json
{
  "signal_type": "NO_TRADE",
  "confidence": 0.45,
  "regime": "VOLATILE_UNCERTAIN",
  "filters_passed": false,
  "rejection_reasons": ["Volatility spike detected (ATR > 2.0x)"]
}
```

---

## 🔧 Configuration

### **Service Settings**
```
Port: 8000
Host: 0.0.0.0
Log Level: INFO
Workers: 1 (dev) / 4 (prod)
```

### **Strategy Parameters**
```
Min Confidence Threshold: 0.5
Min Signal Strength: 0.4
ADX Trending Threshold: 25.0
ADX Ranging Threshold: 20.0
```

### **Safety Filters**
```
Max Signals/Day: 20
Max Signals/Hour: 4
Min Minutes Between: 15
Volatility Spike: 2.0x ATR
```

---

## 📊 Key Features

✅ **Deterministic**: Same inputs always produce same outputs  
✅ **Fast**: <50ms signal generation  
✅ **Safe**: 5 layers of safety filters  
✅ **Auditable**: Complete reasoning for every decision  
✅ **Scalable**: Handles multiple symbols  
✅ **Observable**: Prometheus metrics + structured logging  
✅ **Production-Ready**: Full error handling and validation  

---

## 📋 Architecture Overview

```
[Feature Service Phase 2]
        ↓
   POST /signal/generate
        ↓
[Strategy Service Phase 3]
   1. Validate input
   2. Classify regime (TRENDING_UP/DOWN, RANGING, VOLATILE)
   3. Generate signal (LONG/SHORT/HOLD/NO_TRADE)
   4. Calculate confidence (0.0-1.0)
   5. Apply 5 safety filters
        ↓
   TradeIntent Response
        ↓
[Risk Management Service Phase 4]
```

---

## 🧠 Signal Generation Logic (ATMS Strategy)

### **For LONG Entry:**
1. ✅ Trending UP regime (ADX > 25)
2. ✅ Price > SMA200
3. ✅ SMA50 > SMA200
4. ✅ ADX trending strength
5. ✅ MACD positive histogram
6. ✅ RSI in range [40-70]
7. ✅ Volume > 1.2x average
8. ✅ Price within Bollinger Bands

### **For SHORT Entry:**
- Mirror of LONG conditions
- All checks inverted for downtrend

### **Safety Filters (All Must Pass):**
1. ✅ Not over-trading (limits per time period)
2. ✅ No volatility spike (ATR > 2.0x)
3. ✅ No active cooldown (after loss/whipsaw)
4. ✅ Regime compatible (not opposite trend)
5. ✅ Data quality OK (score > 0.7)

---

## 🐛 Troubleshooting

| Problem | Solution |
|---------|----------|
| Port 8000 in use | `Get-NetTCPConnection -LocalPort 8000 \| Stop-Process -Force` |
| Service won't start | Check working directory: `cd services/strategy_service` |
| Connection refused | Verify service running: `curl http://localhost:8000/health` |
| Import errors | Use full Python path from `.venv` |
| No response from API | Check service logs for errors, restart service |

---

## 📞 Support & Testing

### **Verification Checklist:**
- [ ] Service starts without errors
- [ ] `/health` endpoint returns healthy status
- [ ] `/api/v1/signal/generate` accepts POST requests
- [ ] Test script runs all 4 scenarios successfully
- [ ] Bullish scenario generates LONG signal
- [ ] Bearish scenario generates SHORT signal
- [ ] Ranging scenario generates HOLD signal
- [ ] Volatile scenario generates NO_TRADE signal
- [ ] Processing time < 50ms
- [ ] All safety filters functional

---

## 📚 Related Documentation

- **Phase 2 (Feature Service)**: Feature engineering and technical indicators
- **Phase 4 (Risk Management)**: Position sizing and risk controls
- **Data Service**: Market data provisioning
- **Health Service**: System health monitoring
- **Execution Service**: Trade execution

---

## 🎓 Learning Path

1. **New User?**
   - Start: [STRATEGY_SERVICE_QUICK_START.md](STRATEGY_SERVICE_QUICK_START.md) (5 min)
   - Then: Run `test_strategy_service.py` (2 min)

2. **Want Details?**
   - Read: [STRATEGY_SERVICE_MANUAL.md](STRATEGY_SERVICE_MANUAL.md) (15 min)
   - Reference: [STRATEGY_SERVICE_ARCHITECTURE.md](STRATEGY_SERVICE_ARCHITECTURE.md)

3. **Need to Debug?**
   - Check: Architecture diagram in ARCHITECTURE.md
   - Review: Test scenarios and expected outputs
   - Run: Python test script with verbose output

---

## 📞 Contact & Issues

If you encounter issues:
1. Check the troubleshooting section
2. Review the service logs for error messages
3. Verify all prerequisites are installed
4. Run the test suite to identify specific failures

---

**Version**: v1.0.0 (Phase 3: Strategy Service)  
**Last Updated**: January 12, 2026  
**Status**: Production Ready ✅

