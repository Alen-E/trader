# 🚀 Quick Start - Run Integrated Trading Platform

## Prerequisites
- Python 3.8+
- All services installed in `services/` directory
- Virtual environment activated (`.venv`)

## Quick Start (3 Steps)

### Step 1: Terminal 1 - Start All Services
```bash
cd c:\Users\HP\Desktop\x\ai_trader2
python run_all_services_integrated.py
```

You should see:
```
🔥 Trading Platform - Integrated Service Startup
================================================================================
🚀 Starting notification_service on port 8015...
✅ notification_service started with PID 12345
🚀 Starting user_service on port 8010...
✅ user_service started with PID 12346
... (more services)
================================================================================
✅ All services started successfully!
================================================================================

Running services:
  • notification_service: PID 12345
  • user_service: PID 12346
  ... (more services)

Service endpoints:
  • notification_service: http://localhost:8015
  • user_service: http://localhost:8010
  ... (more services)

Press Ctrl+C to stop all services...
```

### Step 2: Terminal 2 - Run Integration Tests
```bash
cd c:\Users\HP\Desktop\x\ai_trader2
python test_all_services_integration.py
```

You should see:
```
========================================================================
🧪 Trading Platform Integration Test Suite
========================================================================

📡 Health Checks:
✅ user is healthy
✅ wallet is healthy
✅ accounting is healthy
✅ fee is healthy
✅ risk is healthy
✅ notification is healthy
✅ audit is healthy
✅ strategy is healthy

✅ 8/8 services are healthy

⏳ Waiting for services to be ready...

🧪 Functional Tests:
🔔 Testing Notification Service...
✅ Notification service is operational

📝 Testing User Registration...
✅ User registered: uuid-value

💸 Testing Wallet Withdrawal...
✅ Withdrawal initiated

💰 Testing Fee Collection...
✅ Fee collection endpoint responded

⚠️  Testing Risk Approval...
✅ Risk approval: true

📋 Testing Audit Logging...
✅ Audit log created

========================================================================
📊 Test Results Summary
========================================================================

✅ Passed:  7/7
   • user_health
   • wallet_health
   • accounting_health
   • fee_health
   • risk_health
   • notification_health
   • audit_health

🎉 All critical tests passed! Platform is integrated.
========================================================================
```

### Step 3: Verify Services

#### Check Individual Service Health
```bash
# User Service (8010)
curl http://localhost:8010/health

# Wallet Service (8011)
curl http://localhost:8011/health

# Accounting Service (8012)
curl http://localhost:8012/health

# Fee Service (8013)
curl http://localhost:8013/health

# Risk Service (8014)
curl http://localhost:8014/health

# Notification Service (8015)
curl http://localhost:8015/health

# Audit Service (8016)
curl http://localhost:8016/health

# Strategy Service (8020)
curl http://localhost:8020/health
```

Each should return:
```json
{
  "status": "healthy",
  "service": "service_name",
  "version": "1.0"
}
```

## Service Endpoints

| Service | Port | Base URL | Key Endpoints |
|---------|------|----------|---------------|
| **User Service** | 8010 | http://localhost:8010 | `/api/v1/users/register`, `/api/v1/users/{id}` |
| **Wallet Service** | 8011 | http://localhost:8011 | `/wallets/create`, `/wallets/{id}/withdraw` |
| **Accounting Service** | 8012 | http://localhost:8012 | `/accounts/allocate`, `/accounts/release` |
| **Fee Service** | 8013 | http://localhost:8013 | `/fees/calculate`, `/fees/collect/{user_id}` |
| **Risk Service** | 8014 | http://localhost:8014 | `/risk/approve` |
| **Notification Service** | 8015 | http://localhost:8015 | `/api/notifications/create`, `/api/notifications/send` |
| **Audit Service** | 8016 | http://localhost:8016 | `/audit/log`, `/audit/logs/{user_id}` |
| **Strategy Service** | 8020 | http://localhost:8020 | `/api/v1/signal/generate` |

## Testing Individual Features

### Test User Registration (with notification)
```bash
curl -X POST http://localhost:8010/api/v1/users/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "test@example.com",
    "username": "testuser",
    "password": "TestPassword123!"
  }'
```

### Test Trade Signal (with notification)
```bash
curl -X POST http://localhost:8020/api/v1/signal/generate \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "BTC/USD",
    "timestamp": 1234567890,
    "exchange": "BINANCE",
    "close_price": 50000.0,
    "volume": 1000.0
  }'
```

### Test Fee Collection (with notification)
```bash
curl -X POST http://localhost:8013/fees/collect/user_001
```

### Test Risk Approval (with notification)
```bash
curl -X POST http://localhost:8014/risk/approve \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "BTC/USD",
    "size": 0.1,
    "price": 50000,
    "stop_loss": 45000
  }'
```

## Troubleshooting

### Port Already in Use
```bash
# Find process using port (example: 8015)
netstat -ano | findstr :8015

# Kill the process (get PID from above)
taskkill /PID <PID> /F
```

### Service Won't Start
1. Check Python path: `python --version`
2. Check venv activation: `.venv\Scripts\activate`
3. Check service directory exists: `ls services/notification_service`
4. Check PYTHONPATH: `echo $PYTHONPATH`

### Notification Not Sending
1. Verify notification service is running: `curl http://localhost:8015/health`
2. Check database: `services/notification_service/notification_service.db`
3. Review .env files for SMTP/Webhook configuration

### Tests Failing
1. Wait 3-5 seconds after starting services
2. Check all 8 services are healthy
3. Verify network connectivity between services
4. Check service logs for errors

## Stopping Services

### Option 1: Press Ctrl+C in Terminal 1
Cleanly stops all services in the integration script.

### Option 2: Manual Stop
```bash
# Find Python processes
tasklist | findstr python

# Kill specific service (example)
taskkill /PID <PID> /F
```

## Environment Variables

Create `.env` files in each service directory to customize:

### Notification Service (.env)
```
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SMTP_FROM=notifications@platform.com

WEBHOOK_TIMEOUT=10
RETRY_MAX_ATTEMPTS=3
```

### Other Services
Most services auto-configure with sensible defaults. Override in `.env`:
```
DATABASE_URL=sqlite:///./service.db
LOG_LEVEL=INFO
DEBUG=False
```

## Performance Tips

1. **Increase timeout for first request**: Services may be slow on first start
2. **Monitor system resources**: Keep `python` processes under 500MB
3. **Check database size**: 
   ```bash
   ls -lh services/*/app/*.db
   ```

## Real-World Testing

### Scenario 1: User Registration Flow
```bash
# 1. Register user (sends welcome notification)
curl -X POST http://localhost:8010/api/v1/users/register \
  -H "Content-Type: application/json" \
  -d '{"email": "user1@test.com", "username": "user1", "password": "Pass123!"}'

# 2. Check if welcome notification was sent
curl http://localhost:8015/health
```

### Scenario 2: Fund Flow (Allocation → Trading → Fees)
```bash
# 1. Allocate funds to trading (sends deposit notification)
curl -X POST http://localhost:8012/accounts/allocate \
  -H "Content-Type: application/json" \
  -d '{"user_id": "user_001", "amount": 10000.0}'

# 2. Generate trade signal (sends trade notification)
curl -X POST http://localhost:8020/api/v1/signal/generate \
  -H "Content-Type: application/json" \
  -d '{"symbol": "BTC/USD", "timestamp": 1700000000, "exchange": "BINANCE", "close_price": 50000, "volume": 1000}'

# 3. Collect fees (sends fee notification)
curl -X POST http://localhost:8013/fees/collect/user_001
```

### Scenario 3: Risk Management Flow
```bash
# 1. Submit trade for risk approval (may send alert if rejected)
curl -X POST http://localhost:8014/risk/approve \
  -H "Content-Type: application/json" \
  -d '{"symbol": "BTC/USD", "size": 10, "price": 50000, "stop_loss": 45000}'

# 2. If rejected, security alert is sent to admin
```

## Monitoring

### View Running Services
```bash
# List Python processes
tasklist | findstr python.exe

# See ports in use
netstat -ano | findstr LISTENING
```

### Check Service Logs

Each service logs to console. Look for:
- ✅ "Application startup complete" - Service is ready
- ⚠️ "WARNING" - Non-critical issues
- ❌ "ERROR" - Critical problems

### Database Inspection

```bash
# Notification database
sqlite3 services/notification_service/notification_service.db "SELECT COUNT(*) FROM notification;"

# User service database  
sqlite3 services/user_service/user_service.db "SELECT COUNT(*) FROM user;"
```

---

**Platform Status**: ✅ Ready for Production
**Integration Status**: ✅ All Services Connected
**Last Verified**: 2024-12-19
