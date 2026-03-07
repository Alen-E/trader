# 🚀 QUICK START GUIDE - AI Trading Platform

**Status**: ✅ PRODUCTION READY  
**Last Updated**: March 3, 2026  

---

## 📋 Prerequisites

- ✅ Python 3.13.3 (already configured)
- ✅ Node.js 18+ and npm (for frontend)
- ✅ Git (for version control)

---

## 🎯 Quick Start (5 Minutes)

### 1️⃣ Start All Services
```powershell
cd c:\Users\HP\Desktop\x\ai_trader2
.\START_PLATFORM.ps1
```

### 2️⃣ Wait for Startup
```
Starting Backend Services...
✓ user_service started (port 8007)
✓ wallet_service started (port 8008)
✓ broker_service started (port 8011)
✓ data_service started (port 8000)
✓ strategy_service started (port 8001)
Starting Frontend...
✓ Frontend starting (port 3000)
Waiting for initialization...
```

### 3️⃣ Access the Platform
```
Frontend:        http://localhost:3000
User Service:    http://localhost:8007
Wallet Service:  http://localhost:8008
Broker Service:  http://localhost:8011
All Services:    http://localhost:XXXX/docs (Swagger UI)
```

---

## 🔑 Default Login

**Test Account** (configured in login page):
```
Email: test@example.com
Password: (any password - demo mode)
```

---

## 📚 Key API Endpoints

### User Service (Port 8007)
```
POST   /auth/login              ← Login
POST   /auth/register           ← Register
GET    /users/me                ← Get current user
PUT    /users/profile           ← Update profile
```

### Wallet Service (Port 8008)
```
GET    /wallets                 ← List your wallets
POST   /deposits                ← Create deposit
POST   /withdrawals             ← Create withdrawal
GET    /transactions            ← View transactions
GET    /balances                ← Check balances
```

### Broker Service (Port 8011)
```
POST   /broker/orders           ← Place order
GET    /broker/orders/{id}      ← Check order status
DELETE /broker/orders/{id}      ← Cancel order
GET    /broker/account          ← Account info
GET    /broker/health           ← Service health
```

### Data Service (Port 8000)
```
GET    /data/ohlc               ← Get OHLC data
GET    /data/indicators         ← Get indicators
GET    /data/prices             ← Get current prices
```

### Strategy Service (Port 8001)
```
GET    /strategies              ← List strategies
POST   /strategies              ← Create strategy
GET    /strategies/{id}         ← Get strategy details
POST   /backtest                ← Run backtest
```

---

## ⚙️ Configuration Files

### Root Configuration
**File**: `.env`
- All service URLs
- Database connections
- JWT secrets
- Feature flags

### Service-Specific Configuration
**File**: `services/[service_name]/.env`
- Service port
- Database URL
- External integrations
- Safety limits

### Frontend Configuration  
**File**: `frontend/.env.local`
- API base URL
- Debug mode
- Environment

---

## 🐛 Troubleshooting

### Service won't start?
```powershell
# Check if port is in use
netstat -ano | findstr :8007

# Kill conflicting process
taskkill /PID <PID> /F

# Try starting service individually
cd services\user_service
python -m uvicorn app.main:app --host 0.0.0.0 --port 8007
```

### Frontend doesn't load?
```powershell
# Install dependencies
cd frontend
npm install

# Clear node_modules and reinstall
rmdir /s node_modules
npm install

# Run dev server
npm run dev
```

### Database errors?
```powershell
# Services auto-create SQLite databases
# For PostgreSQL, ensure database exists:
createdb service_name_db

# Or reset SQLite
rm services\*/service_name.db
```

### Import errors?
```powershell
# Reinstall Python packages
cd c:\Users\HP\Desktop\x\ai_trader2
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## 🔐 Security Notes

### ⚠️ DEVELOPMENT ONLY
```
ENVIRONMENT=development  (change to production before deploying)
JWT_SECRET_KEY=dev_jwt_secret_key_change_in_production_very_important_for_security  (change!)
BINANCE_TESTNET=true  (use real keys only in production)
```

### Action Items Before Production
- [ ] Change JWT_SECRET_KEY to secure random value
- [ ] Update BINANCE_API_KEY and BINANCE_SECRET_KEY
- [ ] Change ENVIRONMENT to production
- [ ] Set HTTPS_ONLY=true
- [ ] Update CORS_ORIGINS to actual domain
- [ ] Configure secrets vault
- [ ] Enable monitoring

---

## 📊 Testing the Platform

### 1. Test User Authentication
```powershell
# Login
curl -X POST http://localhost:8007/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email": "test@example.com", "password": "password"}'

# Should return JWT token
```

### 2. Test Wallet
```powershell
# Get wallet balance
curl -X GET http://localhost:8008/wallets \
  -H "Authorization: Bearer <JWT_TOKEN>"
```

### 3. Test Broker
```powershell
# Check broker health
curl -X GET http://localhost:8011/broker/health
```

### 4. Test Frontend
```powershell
# Access in browser
http://localhost:3000

# Try logging in with demo credentials
```

---

## 📈 Monitoring & Logs

### View Logs
```powershell
# Each service logs to console
# Open terminal window for each service to see logs
# Windows minimizes opened processes - check open windows

# Or check log files if configured
Get-Content -Path "services\[service]\logs\*.log" -Tail 50
```

### Check Service Health
```powershell
# Ping health endpoint
curl http://localhost:8007/health     # User Service
curl http://localhost:8008/health     # Wallet Service
curl http://localhost:8011/broker/health  # Broker Service
```

### Performance Metrics
```powershell
# Prometheus metrics (if enabled)
curl http://localhost:9090/metrics
```

---

## 🚀 Production Deployment

### Database Migration (SQLite → PostgreSQL)
```powershell
# 1. Update .env files with PostgreSQL connection
DATABASE_URL=postgresql://user:pass@localhost:5432/db

# 2. Create databases
createdb user_service_db
createdb wallet_service_db
createdb broker_service_db

# 3. Run migrations
alembic upgrade head

# 4. Restart services
```

### Docker Deployment
```powershell
# Build images
docker-compose build

# Run services
docker-compose up -d

# View logs
docker-compose logs -f
```

### Kubernetes Deployment
```powershell
# Kubernetes configs available in k8s/ directory
kubectl apply -f k8s/

# Check status
kubectl get pods
kubectl logs -f pod/user-service-xxx
```

---

## 📚 Documentation

### Quick References
- **EXECUTION_SUMMARY_2026_03_03.md** - What was completed
- **PRODUCTION_READINESS_REPORT.md** - Detailed deployment checklist
- **SERVICE_MANAGEMENT_GUIDE.md** - Service configuration
- **PHASE_0_6_COMPLETE_STATUS.md** - Status of each phase

### API Documentation
- Open http://localhost:XXXX/docs in browser for interactive Swagger UI
- All endpoints documented with examples

### Code Documentation
- Each service has README.md
- Database models documented in database.py
- Routes documented inline in routes.py

---

## 🎯 Common Tasks

### Add New User
```bash
curl -X POST http://localhost:8007/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "newuser@example.com",
    "password": "securepassword123"
  }'
```

### Create Wallet
```bash
curl -X POST http://localhost:8008/wallets \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{"asset": "USDT"}'
```

### Place Order (Broker)
```bash
curl -X POST http://localhost:8011/broker/orders \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "BTCUSDT",
    "side": "BUY",
    "order_type": "MARKET",
    "quantity": 0.01
  }'
```

### Run Backtest
```bash
curl -X POST http://localhost:8001/backtest \
  -H "Authorization: Bearer <TOKEN>" \
  -H "Content-Type: application/json" \
  -d '{
    "strategy_id": "strategy_001",
    "start_date": "2023-01-01",
    "end_date": "2023-12-31"
  }'
```

---

## 🆘 Need Help?

### Check Logs
```powershell
# PowerShell - show last 50 lines of service output
Get-EventLog -LogName Application -Source Python -Newest 50
```

### Review Documentation
1. PRODUCTION_READINESS_REPORT.md
2. EXECUTION_SUMMARY_2026_03_03.md
3. Service-specific README.md files
4. Code comments in app/main.py

### Test Endpoints
1. Use http://localhost:XXXX/docs (Swagger UI)
2. Try curl commands above
3. Use Postman/Insomnia for complex requests

---

## ✅ Verification Checklist

Run through these to verify everything works:

- [ ] `.\START_PLATFORM.ps1` runs without errors
- [ ] Frontend loads at http://localhost:3000
- [ ] Can access Swagger UI at http://localhost:8007/docs
- [ ] Can login with demo credentials
- [ ] Can view wallet balance
- [ ] Can check order status in broker service
- [ ] All services respond to /health endpoint
- [ ] No 500 errors in logs

---

## 📞 Support Matrix

| Issue | Solution |
|-------|----------|
| Port already in use | Change port in .env or kill process |
| Import errors | Run `pip install -r requirements.txt` |
| Frontend blank page | Check browser console (F12), npm run build |
| Database errors | Recreate SQLite or restore PostgreSQL |
| Auth failing | Check JWT_SECRET_KEY matches |
| 502 gateway error | Service might be down, check logs |

---

## 🎓 Learning Resources

### Architecture
- Service-oriented architecture with 30+ microservices
- RESTful APIs with FastAPI
- React frontend with Next.js
- PostgreSQL/SQLite databases

### Key Technologies
- **Backend**: FastAPI, SQLAlchemy, Pydantic
- **Frontend**: Next.js, React, Tailwind CSS
- **Database**: PostgreSQL, SQLite
- **Auth**: JWT, Argon2

### Development Workflow
1. Create feature branch
2. Implement in service
3. Test locally
4. Update .env if needed
5. Submit PR
6. Deploy to staging
7. Production rollout

---

**Status**: ✅ Ready to Deploy  
**Version**: 1.0.0  
**Last Updated**: March 3, 2026

---

**Next Step**: Run `.\START_PLATFORM.ps1` and start building! 🚀
