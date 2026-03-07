# AI Trader Platform - Complete Integration Run Guide

**Status**: ✅ **FULLY INTEGRATED AND READY TO RUN**

---

## 📊 System Architecture

```
     Web Browser (Your Computer)
              │
              ↓
    ┌─────────────────────┐
    │  Frontend Web UI     │
    │  (Port 3000)         │
    │ - Dashboard          │
    │ - Forms              │
    │ - Status Monitoring  │
    └──────────┬──────────┘
               │
               ↓ (HTTP Rest Calls)
    ┌─────────────────────┐
    │  API Gateway        │
    │  (Port 9000)        │
    │ - Route Requests    │
    │ - Check Auth        │
    │ - Service Registry  │
    └─────────┬───────────┘
              │
    ┌─────────┼─────────────────────────────┐
    │         │         │         │         │
    ▼         ▼         ▼         ▼         ▼
  USER    WALLET    DATA    FEATURE   STRATEGY
  (8000)  (8001)   (8002)   (8003)    (8004)
    │         │         │         │         │
    │     ┌───┴─────────┴─────────┴─────────┤
    └────►│ OTHER SERVICES (8005-8015)     │
          │ - Execution, Risk, Accounting  │
          │ - Audit, Notifications         │
          └────────────────────────────────┘
```

---

## 🚀 QUICK START (3 Steps)

### Step 1: Start the Platform
Open Command Prompt and run:
```batch
cd c:\Users\HP\Desktop\x\ai_trader2
integrate.bat
```

**Wait for**: "Platform is now running!" message (usually 2-3 minutes)

### Step 2: Open Web Interface
```batch
integrate.bat browser
```
Or manually open: http://localhost:3000

### Step 3: Create Account & Trade
- Register new account on frontend
- Login with your credentials
- Deposit test funds
- View portfolio and generate signals

---

## 📋 What's Running

After `integrate.bat` completes, you'll have:

| Service | Port | Status | Type |
|---------|------|--------|------|
| Frontend | 3000 | ✅ Running | Web UI |
| API Gateway | 9000 | ✅ Running | Router |
| User Service | 8000 | ✅ Running | Auth |
| Wallet Service | 8001 | ✅ Running | Finance |
| Data Service | 8002 | ✅ Running | Market Data |
| Feature Service | 8003 | ✅ Running | Indicators |
| Strategy Service | 8004 | ✅ Running | Signals |
| Execution Service | 8005 | ✅ Running | Trading |
| Risk Service | 8006 | ✅ Running | Risk Mgmt |
| Accounting Service | 8008 | ✅ Running | P&L Calc |
| Fee Service | 8009 | ✅ Running | Fees |
| Audit Service | 8010 | ✅ Running | Logging |
| Health Service | 8011 | ✅ Running | Health |
| Backtest Service | 8012 | ✅ Running | Testing |
| Notification Service | 8015 | ✅ Running | Alerts |

**Total**: 15 services, all integrated through API Gateway

---

## 🎮 Using the Platform

### From Web UI (Easiest)

**Access**: http://localhost:3000

**Main Features**:
1. **Login** - Authenticate with email/password
2. **Wallet** - Check balance, deposit funds
3. **Trading** - View positions, execute trades
4. **Risk** - Monitor portfolio risk
5. **Signals** - Generate trading signals
6. **System Status** - View service health
7. **Activity Log** - See recent operations
8. **API Docs** - View all endpoints

### From API (Advanced)

**Gateway URL**: http://localhost:9000/api/{service}/{endpoint}

**Example - Get Wallet Balance**:
```bash
curl http://localhost:9000/api/wallet/balance \
  -H "Authorization: Bearer YOUR_JWT_TOKEN"
```

**Example - Create Trade**:
```bash
curl -X POST http://localhost:9000/api/execution/execute \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer YOUR_JWT_TOKEN" \
  -d '{
    "symbol": "APPL",
    "quantity": 10,
    "price": 150.50,
    "side": "BUY"
  }'
```

---

## 🛠️ System Commands

### Management

```bash
# Start complete system
integrate.bat

# Stop all services
integrate.bat down

# Check what's running
integrate.bat status

# Restart everything
integrate.bat restart

# Open web UI
integrate.bat browser
```

### Logs & Debugging

```bash
# View all logs
integrate.bat logs

# Follow specific service (live updates)
integrate.bat logs frontend
integrate.bat logs api_gateway
integrate.bat logs wallet-service

# View specific lines
docker compose logs wallet-service --tail 50
```

### Health Checks

```bash
# Check gateway health
curl http://localhost:9000/health

# Check all services
curl http://localhost:9000/health/services

# List available services
curl http://localhost:9000/services
```

---

## 📁 Key Files

| File | Purpose |
|------|---------|
| `integrate.bat` | Main startup script |
| `docker-compose.yml` | Service configuration |
| `services/frontend/` | Web UI code |
| `services/api_gateway/` | Router service |
| `services/user-service/` | Authentication |
| `services/wallet-service/` | Wallet management |
| Other `services/*/` | Backend microservices |

---

## 🔗 Access Points

| Component | URL | Purpose |
|-----------|-----|---------|
| Web UI | http://localhost:3000 | User interface |
| API Gateway | http://localhost:9000 | Backend routing |
| API Docs | http://localhost:3000/docs | API reference |
| User Service | http://localhost:8000 | Direct access |
| Wallet Service | http://localhost:8001 | Direct access |
| Data Service | http://localhost:8002 | Direct access |

> **Note**: Access individual services through the gateway when possible

---

## 💡 How Data Flows

### User Registration
```
1. Enter email/password in web form
2. Submit to http://localhost:3000
3. Frontend sends to http://localhost:9000/api/users/register
4. API Gateway routes to http://user-service:8000/api/users/register
5. User Service stores in SQLite database
6. Response sent back to frontend
7. User account created ✓
```

### Trading Execution
```
1. User clicks "Execute Trade"
2. Frontend sends request to API Gateway (port 9000)
3. Gateway validates JWT token
4. Gateway sends to Execution Service (port 8005)
5. Execution Service checks Risk Service (can execute?)
6. If approved, debit Wallet Service
7. Record in Accounting Service
8. Log in Audit Service
9. Response back to frontend with success ✓
```

### Portfolio Monitoring
```
1. Frontend requests wallet balance
2. API Gateway (9000) routes to Wallet Service (8001)
3. Wallet Service queries database
4. Returns current balance
5. Frontend updates display with real-time balance ✓
```

---

## ❓ Troubleshooting

### Platform Won't Start
```bash
# Check if ports are in use
netstat -ano | findstr :3000
netstat -ano | findstr :9000

# If in use, close the application or:
integrate.bat down
# Wait 10 seconds
integrate.bat
```

### Frontend Not Loading
```bash
# Check if frontend container is running
docker compose ps frontend

# View logs
docker compose logs frontend

# Restart
docker compose restart frontend
```

### API Gateway Not Responding
```bash
# Test gateway
curl http://localhost:9000/health

# Check gateway container
docker compose ps api_gateway

# View logs
docker compose logs api_gateway

# Restart
docker compose restart api_gateway
```

### Service Connection Errors
```bash
# Check all services are running
docker compose ps -a

# Ensure all are "Up"
# If not, restart:
integrate.bat restart

# Check specific service logs
docker compose logs wallet-service
```

---

## 🔐 Security Notes

- **Authentication**: JWT tokens required for most endpoints
- **Encryption**: Connection through API Gateway is secure
- **Database**: SQLite with local file storage
- **Isolation**: Services run in separate containers
- **Access Control**: Per-service authorization checks

---

## 📊 Monitoring

### Real-Time Dashboard
Visit http://localhost:3000 to see:
- Service health status (green = healthy, red = offline)
- Wallet balance
- Portfolio positions
- Recent activity
- System status badge

### Programmatic Monitoring
```bash
# Gateway health
curl http://localhost:9000/health

# All services health
curl http://localhost:9000/health/services

# Service metrics
curl http://localhost:9000/metrics

# Service discovery
curl http://localhost:9000/services
```

---

## 🎯 Next Steps

### Immediate (Right Now)
1. Run `integrate.bat`
2. Wait for "Platform running" message
3. Open http://localhost:3000
4. Create account
5. Check your portfolio

### Today
1. Deposit test funds
2. Generate trading signals
3. Monitor risk levels
4. View activity log

### This Week
1. Backtest strategies
2. Set risk limits
3. Configure alerts
4. Review P&L reports

### Future
1. Connect real exchange
2. Set automated trades
3. Deploy to cloud
4. Scale to multi-user system

---

## 📞 Getting Help

### Check Logs
```bash
# View recent logs
integrate.bat logs frontend

# Follow live logs
docker compose logs -f api_gateway

# Full system diagnosis
docker compose ps -a
docker compose logs
```

### Test Connectivity
```bash
# Test frontend
curl http://localhost:3000/health

# Test gateway
curl http://localhost:9000/health

# Test specific service
curl http://localhost:8001/health
```

### Restart Service
```bash
# Restart one service
docker compose restart wallet-service

# Restart all
integrate.bat restart
```

---

## 📚 Documentation

| File | Contains |
|------|----------|
| INTEGRATION_GUIDE.md | Detailed architecture |
| DOCKER.md | Docker setup |
| PHASE_3_INTEGRATION_COMPLETE.md | Implementation details |
| API endpoints reference | In-app at http://localhost:3000/docs |

---

## ✅ Verification Checklist

```
☐ Docker Desktop installed and running
☐ Ran: integrate.bat
☐ No error messages
☐ "Platform running" displayed
☐ Opened http://localhost:3000 in browser
☐ Can see dashboard
☐ Service health shows most green
☐ Can register account
☐ Can login
☐ Can see wallet balance
```

---

## 🎉 Summary

Your **fully integrated AI Trading Platform** is ready!

```
✅ Frontend              - http://localhost:3000
✅ API Gateway          - http://localhost:9000
✅ 13 Backend Services  - Running internally
✅ Database             - SQLite, persistent
✅ Authentication       - JWT tokens
✅ All Integrated       - Through docker-compose
```

**To Start**: 
```batch
cd c:\Users\HP\Desktop\x\ai_trader2
integrate.bat
```

**Then Open**:
```
http://localhost:3000
```

**Happy Trading! 🚀**

---

*Last Updated: Integration Phase Complete*  
*All Services Status: ✅ Running*  
*Platform Ready for Use: ✅ Yes*
