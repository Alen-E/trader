# ⚡ EXECUTION SERVICE - QUICK START

## 1. Start the Service (30 seconds)

```bash
cd services/execution_service
python -m uvicorn app.main:app --reload --port 8000
```

Expected output:
```
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
INFO:     Application startup complete
```

## 2. Verify It's Running

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{"status": "healthy", "service": "execution-service", "version": "1.0.0", "balance": "10000", "positions": 0}
```

## 3. Execute Your First Trade

```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -d '{
    "action": "BUY",
    "candle": {"close": 30000}
  }'
```

Expected response:
```json
{
  "order_id": "550e8400-e29b-41d4-a716-446655440000",
  "side": "BUY",
  "price": "30001.5",
  "quantity": "0.0333",
  "fee": "1.20",
  "slippage": "1.5",
  "status": "FILLED",
  "reason": null,
  "notional": "1000.50"
}
```

## 4. Check Service Status

```bash
curl http://localhost:8000/status
```

Returns:
- Current balance
- Execution statistics
- Risk parameters
- Position details

## 5. View Performance Metrics

```bash
curl http://localhost:8000/metrics
```

Returns:
- Execution metrics (trades, volume, fees)
- Performance metrics (PnL, return %, drawdown)
- Risk metrics (available balance, max trade size)

## 6. Get Complete Ledger

```bash
curl http://localhost:8000/ledger
```

Returns all transaction entries with timestamps, amounts, and order IDs.

## 7. Run Tests

```bash
pytest tests/ -v
```

Expected: All tests pass (90+)

---

## API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| GET | `/` | Service info |
| GET | `/health` | Health check |
| GET | `/status` | Full status |
| POST | `/execute` | Execute trade |
| GET | `/metrics` | Performance metrics |
| GET | `/ledger` | Transaction ledger |

---

## Trade Execution Examples

### BUY (Long Position)
```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -d '{"action": "BUY", "candle": {"close": 30000}}'
```

### SELL (Short Position)
```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -d '{"action": "SELL", "candle": {"close": 30000}}'
```

### HOLD (No-op)
```bash
curl -X POST http://localhost:8000/execute \
  -H "Content-Type: application/json" \
  -d '{"action": "HOLD", "candle": {"close": 30000}}'
```

Expected: Status = "NOOP", No balance change

---

## What Gets Validated

✅ **Before Execution:**
- Action is BUY/SELL/HOLD
- Candle has 'close' price
- Close price > 0
- Notional ≤ balance
- Risk ≤ max_risk_per_trade
- Drawdown ≤ max_drawdown

❌ **If Validation Fails:**
- Returns HTTP 403 Forbidden
- Status = "REJECTED"
- Includes rejection reason
- Recorded in ledger

---

## Configuration

Default configuration:
- Starting balance: $10,000
- Max risk per trade: 1%
- Max drawdown: 25%
- Slippage: 5 basis points
- Fee rate: 0.04%

Override via environment variables:
```bash
export EXEC_STARTING_BALANCE=50000
export EXEC_MAX_RISK_PER_TRADE=0.02
export EXEC_MAX_DRAWDOWN=0.1
python -m uvicorn app.main:app --reload --port 8000
```

---

## Common Issues & Solutions

### Issue: Service won't start
```
ModuleNotFoundError: No module named 'app'
```
**Solution:** Make sure you're in the correct directory:
```bash
cd services/execution_service
```

### Issue: Port 8000 already in use
**Solution:** Use a different port:
```bash
python -m uvicorn app.main:app --port 8001
```

### Issue: Trade is rejected
**Solution:** Check the reason:
```bash
curl http://localhost:8000/status
# Look for current_drawdown and available_balance
```

---

## Next Steps

1. ✅ Service is running
2. ✅ Trade execution works
3. ✅ Risk validation verified
4. 👉 **Next**: Connect with other services
   - Feature Service (Phase 2) → Input features
   - Risk Management (Phase 4) → Validate positions
   - Health Service → Monitor health
   - Data Service → Get market data

---

## Documentation

- `README.md` - Service documentation
- `EXECUTION_SERVICE_REFACTOR_COMPLETE.md` - Complete refactoring guide (500+ lines)
- `REFACTOR_VERIFICATION.md` - Verification checklist
- `/docs` - Interactive Swagger UI
- `/redoc` - ReDoc alternative

---

## Version

- **Phase**: Phase 4 - Execution Simulator
- **Version**: 1.0.0
- **Status**: ✅ Production Ready
- **Date**: January 12, 2026

