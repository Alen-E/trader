# AI Trader Platform - Quick Reference Card

## 🚀 FASTEST WAY TO GET STARTED (3 terminals, 5 minutes)

### Terminal 1: Docker Services
```powershell
cd C:\Users\HP\Desktop\x\ai_trader2\infra
docker compose up -d
# Wait 30 seconds for all services to start
```

### Terminal 2: API Gateway
```powershell
cd C:\Users\HP\Desktop\x\ai_trader2
python services/user_service/integrated_api_gateway.py
# ✓ Keep running - don't close this window
```

### Terminal 3: Frontend
```powershell
cd C:\Users\HP\Desktop\x\ai_trader2\frontend_ng
npm run dev
# ✓ Keep running - don't close this window
```

### Browser
```
http://localhost:3001
```

---

## ✅ VERIFY EVERYTHING IS WORKING

```powershell
# Test API Gateway
curl http://localhost:9000/health

# Test Frontend
curl http://localhost:3001

# Check Docker Services
docker compose ps
```

---

## 🧪 TEST SCENARIO (10 test cases)

### 1. Register
```
URL: http://localhost:3001
Click: Sign Up
Email: test@example.com
Password: Test123!
Username: test_user
Result: ✓ Account created, $10,000 balance received
```

### 2. Login
```
Email: test@example.com
Password: Test123!
Result: ✓ Logged in, token stored, redirected to dashboard
```

### 3. View Dashboard
```
Result: ✓ See $10,000 balance, 0/3 trades used
```

### 4. View Wallet
```
Click: Dashboard → Wallet
Result: ✓ Shows $10,000 available
```

### 5. Deposit $5,000
```
Enter: 5000
Click: Deposit
Result: ✓ Balance: $15,000, transaction recorded
```

### 6. Withdraw $1,000
```
Enter: 1,000
Destination: bank123
Click: Withdraw
Result: ✓ Balance: $14,000, withdrawal recorded
```

### 7. View Transactions
```
Click: Transaction History
Result: ✓ See 3 transactions (initial, deposit, withdraw)
```

### 8. View Profile
```
Click: Settings or Profile
Result: ✓ See user info, email, created date, role
```

### 9. Test Logout
```
Click: Logout
Result: ✓ Logged out, redirected to login
```

### 10. Security Test
```
Open Incognito/Private window
Try: http://localhost:3001/dashboard
Result: ✓ Redirected to login (protected)
```

---

## 📊 SERVICES STATUS

| Service | Port | Status | Command |
|---------|------|--------|---------|
| **API Gateway** | 9000 | ✅ Python | `python services/user_service/integrated_api_gateway.py` |
| **Frontend** | 3001 | ✅ Node.js | `npm run dev` (in frontend_ng) |
| **Data Service** | 8001 | ✅ Docker | `docker compose up` (in infra) |
| **Feature Service** | 8002 | ✅ Docker | `docker compose up` (in infra) |
| **Strategy Service** | 8003 | ✅ Docker | `docker compose up` (in infra) |
| **Execution Service** | 8004 | ✅ Docker | `docker compose up` (in infra) |
| **Backtest Service** | 8005 | ✅ Docker | `docker compose up` (in infra) |
| **Redis Cache** | 6379 | ✅ Docker | `docker compose up` (in infra) |

---

## 🔧 USEFUL COMMANDS

### View All Services Status
```powershell
docker compose ps
```

### View Service Logs
```powershell
docker compose logs -f data_service
docker compose logs -f feature_service
docker compose logs -f strategy_service
```

### Restart All Services
```powershell
docker compose restart
```

### Stop All Services
```powershell
docker compose down
```

### Stop and Remove Data
```powershell
docker compose down -v
```

### Run Integration Tests
```powershell
python test_integration_complete.py
```

### Check Port Usage
```powershell
netstat -ano | findstr "3001\|9000\|8001"
```

### Kill Process Using Port
```powershell
Get-Process -Id XXXX | Stop-Process -Force
```

---

## 🧪 MANUAL API TESTING

### Register via API
```bash
curl -X POST http://localhost:9000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email":"user@example.com",
    "password":"Pass123!",
    "username":"user"
  }'
```

### Login via API
```bash
curl -X POST http://localhost:9000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"user@example.com","password":"Pass123!"}'
```

### Get Wallet (requires token)
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:9000/api/wallet/balance
```

### Deposit
```bash
curl -X POST http://localhost:9000/api/wallet/deposit \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"amount":5000,"currency":"USD"}'
```

### Withdraw
```bash
curl -X POST http://localhost:9000/api/wallet/withdraw \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"amount":1000,"currency":"USD","destination":"bank123"}'
```

### Get Transactions
```bash
curl -H "Authorization: Bearer YOUR_TOKEN" \
  http://localhost:9000/api/wallet/transactions
```

---

## ⚠️ COMMON ISSUES & FIXES

| Issue | Fix |
|-------|-----|
| Port already in use | `Get-Process -Id XXXX \| Stop-Process -Force` |
| API Gateway not responding | Restart: `python services/user_service/integrated_api_gateway.py` |
| Frontend not loading | Restart npm: `npm run dev` |
| Docker services offline | `docker compose restart` |
| Can't login | Check email/password, or register new account |
| Data resets on restart | Normal - API Gateway uses in-memory storage |
| Cannot connect to Docker | Verify Docker Desktop is running |

---

## 📝 FILE STRUCTURE

```
ai_trader2/
├── services/
│   ├── user_service/
│   │   └── integrated_api_gateway.py     ← API Gateway
│   └── [other services]
├── frontend_ng/                           ← Frontend React/Next.js
│   ├── lib/
│   │   ├── api.ts                        ← API client
│   │   ├── store.ts                      ← Zustand store
│   │   └── types.ts                      ← Type definitions
│   └── app/
│       ├── dashboard/                    ← Dashboard pages
│       ├── login/                        ← Login page
│       └── register/                     ← Register page
├── infra/
│   └── docker-compose.yml                ← Docker services
├── test_integration_complete.py           ← Test suite
├── COMPREHENSIVE_SETUP_GUIDE.txt         ← Full setup guide
├── INTEGRATION_COMPLETE_REPORT.md        ← Technical report
└── QUICK_START.md                        ← Quick start guide
```

---

## 🎯 WHAT WORKS NOW

✅ **Authentication**
  - Register new users
  - Login with credentials
  - JWT token generation
  - Automatic token refresh
  - Protected routes

✅ **Wallet Management**
  - View balance ($10,000 starting)
  - Deposit funds
  - Withdraw funds
  - Transaction history
  - Balance validation

✅ **Dashboard**
  - User profile display
  - Wallet balance card
  - Daily trade counter
  - Risk metrics
  - Transaction list

✅ **Security**
  - Password hashing
  - JWT authentication
  - Authorization checks
  - Unauthorized access blocking
  - Token expiration

---

## 🔜 COMING SOON

⏳ **Trading Features**
  - Execute trades
  - View market data
  - Generate trading signals
  - Backtest strategies

⏳ **Advanced Features**
  - Email verification
  - 2FA/TOTP
  - Password reset
  - Social sign-in

⏳ **Production Ready**
  - PostgreSQL persistence
  - HTTPS/SSL
  - Rate limiting
  - Advanced monitoring

---

## 📞 GETTING HELP

1. **Check logs**: Look at PowerShell windows for error messages
2. **Browser console**: F12 → Console tab for frontend errors
3. **API responses**: Use curl to test API directly
4. **Docker logs**: `docker compose logs -f service_name`
5. **Documentation**: 
   - `COMPREHENSIVE_SETUP_GUIDE.txt` (detailed steps)
   - `INTEGRATION_COMPLETE_REPORT.md` (architecture & features)
   - `QUICK_START.md` (basic usage)

---

## ✨ THAT'S IT!

Your AI Trader Platform is ready to use! 

**Access it at:** http://localhost:3001

**Start with:** Register → Login → Dashboard → Wallet → Enjoy!

Questions? Check the full `COMPREHENSIVE_SETUP_GUIDE.txt` for detailed troubleshooting.

Happy Trading! 🚀
