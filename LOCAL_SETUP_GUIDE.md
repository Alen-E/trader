# AI Trading Platform - Local Development Setup Guide

Complete step-by-step instructions to run the entire platform locally.

---

## Prerequisites

Before starting, ensure you have installed:

### Required Software
- **Python 3.13.3** - [Download](https://www.python.org/downloads/)
- **Node.js 18+** - [Download](https://nodejs.org/)
- **npm 9+** - Included with Node.js
- **Git** - [Download](https://git-scm.com/)

### Verify Installation
```bash
# Check Python
python --version
# Expected: Python 3.13.3

# Check Node.js
node --version
# Expected: v18.0.0 or higher

# Check npm
npm --version
# Expected: 9.0.0 or higher
```

---

## Part 1: Backend Setup

### Step 1.1: Navigate to Project Root
```bash
cd c:\Users\HP\Desktop\x\ai_trader2
# Or wherever you cloned the repository
```

### Step 1.2: Create Python Virtual Environment
```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
# On Windows:
.venv\Scripts\activate

# On Mac/Linux:
source .venv/bin/activate
```

**Expected Output:**
```
(.venv) C:\Users\HP\Desktop\x\ai_trader2>
```

The `(.venv)` prefix indicates the environment is active.

### Step 1.3: Install Python Dependencies
```bash
# Install all required packages
pip install -r requirements.txt
```

**This installs:**
- FastAPI (web framework)
- SQLAlchemy (database ORM)
- Pydantic (data validation)
- python-jose (JWT tokens)
- And 20+ other dependencies

**Expected output:**
```
Successfully installed fastapi sqlalchemy pydantic ...
```

### Step 1.4: Verify Backend Installation
```bash
# Test imports
python -c "import fastapi; print('FastAPI OK'); from sqlalchemy import create_engine; print('SQLAlchemy OK')"
```

**Expected output:**
```
FastAPI OK
SQLAlchemy OK
```

---

## Part 2: Frontend Setup

### Step 2.1: Navigate to Frontend Directory
```bash
cd frontend
```

### Step 2.2: Install npm Dependencies
```bash
npm install
```

**This installs:**
- Next.js 14
- React 18
- TanStack Query
- Tailwind CSS
- TypeScript
- And 10+ other packages

**Installation time:** 2-5 minutes

**Expected output:**
```
added 500+ packages in 2m
```

### Step 2.3: Verify Frontend Installation
```bash
# Check if all packages installed
npm list --depth=0
```

**Expected output - key packages:**
```
├── next@14.0.0
├── react@18.2.0
├── tailwindcss@3.3.0
├── typescript@5.3.0
└── ... (other packages)
```

---

## Part 3: Database Setup

### Step 3.1: Check Database
```bash
# Navigate back to project root
cd ..

# The platform uses SQLite by default (no setup needed!)
# Database file will be created automatically in: data/trading.db
```

**No database installation required** - SQLite is built-in.

---

## Part 4: Start the Backend Services

### Step 4.1: Open New Terminal for Backend

**Option A: PowerShell (Recommended)**
```bash
# Ensure virtual environment is active
.venv\Scripts\activate

# Navigate to project root
cd c:\Users\HP\Desktop\x\ai_trader2
```

**Option B: New PowerShell Window**
```bash
# Open new PowerShell and navigate to project
cd c:\Users\HP\Desktop\x\ai_trader2
.venv\Scripts\activate
```

### Step 4.2: Verify and Start Backend Services

```bash
# First, verify all services exist
python verify_and_run_services.py --verify-only

# Expected output - all services should show as found:
# ✓ services/user_service/main.py found
# ✓ services/wallet_service/main.py found
# ✓ services/dashboard_service/main.py found
# ... (and more)
```

### Step 4.3: Start All Backend Services

```bash
# Start all microservices
python verify_and_run_services.py --run-all
```

**This starts 15 microservices on different ports:**

| Service | Port | Status |
|---------|------|--------|
| User Service | 8000 | ✅ |
| Wallet Service | 8001 | ✅ |
| Dashboard Service | 8007 | ✅ (Frontend uses this) |
| Execution Service | 8002 | ✅ |
| Risk Service | 8003 | ✅ |
| Backtest Service | 8004 | ✅ |
| Data Service | 8005 | ✅ |
| Notification Service | 8015 | ✅ |
| Admin API | 8010 | ✅ |
| Events Service | 8011 | ✅ |
| Accounting Service | 8012 | ✅ |
| Audit Service | 8013 | ✅ |
| Governance Service | 8014 | ✅ |
| Alert Service | 8016 | ✅ |
| Monitoring Service | 8017 | ✅ |

**Expected output:**
```
Starting User Service on port 8000...
Starting Wallet Service on port 8001...
...
All services started successfully!
```

**Keep this terminal open!** Services will run in foreground.

---

## Part 5: Start the Frontend

### Step 5.1: Open New Terminal for Frontend

Open a **second PowerShell window** (keep backend terminal running)

```bash
# Navigate to frontend directory
cd c:\Users\HP\Desktop\x\ai_trader2\frontend
```

### Step 5.2: Set Environment Variables

```bash
# Set API URL for local development
$env:NEXT_PUBLIC_API_URL = "http://localhost:8007"

# Verify it's set
echo $env:NEXT_PUBLIC_API_URL
# Expected: http://localhost:8007
```

Alternatively, it's already in `.env.local`:
```
NEXT_PUBLIC_API_URL=http://localhost:8007
```

### Step 5.3: Start Frontend Development Server

```bash
# Start Next.js development server
npm run dev
```

**Expected output:**
```
> ai-trader-dashboard@1.0.0 dev
> next dev

  ▲ Next.js 14.0.0

  ✓ Ready in 2.5s
  ✓ Compiled client and server successfully
  
  → Local:        http://localhost:3000
  → Blockchain:   http://localhost:3000
```

**Keep this terminal open!** Next.js runs in watch mode.

---

## Part 6: Access the Platform

### Step 6.1: Open Web Browser

1. Open your browser (Chrome, Firefox, Edge, etc.)
2. Navigate to: **http://localhost:3000**

### Step 6.2: Login

On the login page, enter any credentials:
- **Email:** `test@example.com` (or any email)
- **Password:** `password` (or any password)

**Note:** This is demo mode - any credentials work for testing.

### Step 6.3: Explore Dashboard

Once logged in, you should see:

✅ **Dashboard Page** (`/dashboard`)
- Total Balance: $100,000.00
- Unrealized PnL chart
- Risk metrics
- Performance overview

✅ **Positions Page** (`/positions`)
- Open trading positions
- Entry/exit prices
- Unrealized P&L
- Risk levels

✅ **Strategies Page** (`/strategies`)
- Active trading strategies
- Win rates and metrics
- PnL per strategy
- Strategy controls

---

## Part 7: Verify Everything is Working

### Checklist - Backend Services

```bash
# In backend terminal, verify ports are open:

# Test User Service
curl http://localhost:8000/api/v1/health
# Expected: {"status": "ok"}

# Test Dashboard Service (Frontend uses this)
curl http://localhost:8007/api/v1/dashboard/overview
# Expected: JSON response with balance data

# Test Wallet Service
curl http://localhost:8001/api/v1/health
# Expected: {"status": "ok"}
```

### Checklist - Frontend

```bash
# In frontend terminal, check for no errors:

# Look for output like:
# ✓ Compiled successfully
# → Local: http://localhost:3000
# → Blocks: http://localhost:3000

# No RED ERROR lines should appear
```

### Checklist - Browser

In browser console (F12 → Console tab):
- No red error messages
- Dashboard data loads
- Charts render
- No CORS errors

---

## Part 8: Common Issues & Fixes

### Issue 1: "Address already in use" on port 8000

**Problem:** Services won't start because ports are in use

```bash
# Solution: Kill existing processes on that port
# On Windows:
netstat -ano | findstr :8000
taskkill /PID <PID> /F

# Or restart your computer
```

### Issue 2: "Cannot find module" errors in backend

```bash
# Solution: Reinstall dependencies
pip install --force-reinstall requirements.txt

# Or clear pip cache and reinstall
pip cache purge
pip install requirements.txt
```

### Issue 3: "NEXT_PUBLIC_API_URL not set" in frontend

```bash
# Solution: Ensure .env.local exists with:
NEXT_PUBLIC_API_URL=http://localhost:8007

# Or set in PowerShell:
$env:NEXT_PUBLIC_API_URL = "http://localhost:8007"
npm run dev
```

### Issue 4: npm install fails

```bash
# Solution: Clear npm cache and retry
npm cache clean --force
npm install

# Or use legacy peer deps:
npm install --legacy-peer-deps
```

### Issue 5: Python venv not activating

```bash
# Verify .venv exists
dir .venv

# If not, create it:
python -m venv .venv

# Activate:
.venv\Scripts\activate
```

### Issue 6: Database locked error

```bash
# Solution: Delete old database and restart
rm data/trading.db

# Restart backend services
# New database will be created automatically
```

---

## Part 9: Stopping Services

### Stop Frontend
In frontend terminal:
```bash
# Press Ctrl+C
Ctrl+C

# Expected: Stopped successfully
```

### Stop Backend
In backend terminal:
```bash
# Press Ctrl+C
Ctrl+C

# Expected: Services stopped
```

### Deactivate Python Environment
```bash
# In backend terminal:
deactivate

# Expected: (.venv) prefix disappears
```

---

## Part 10: Development Workflow

### Making Backend Changes

1. Edit Python files (e.g., `services/user_service/main.py`)
2. Backend auto-reloads on save (FastAPI with `--reload`)
3. Test changes via browser or curl

```bash
# Restart specific service if needed:
python -m services.user_service.main
```

### Making Frontend Changes

1. Edit TypeScript/React files (e.g., `src/pages/dashboard.tsx`)
2. Frontend auto-compiles on save
3. Browser hot-reloads automatically

**No restart needed!** Next.js has hot module replacement.

### Testing API Endpoints

```bash
# Get dashboard overview
curl http://localhost:8007/api/v1/dashboard/overview

# Get positions
curl http://localhost:8007/api/v1/positions

# List wallets
curl http://localhost:8001/api/v1/wallets

# Check user service
curl http://localhost:8000/api/v1/health
```

---

## Part 11: Database Inspection

### View Database Contents

```bash
# Install SQLite browser (optional but recommended)
pip install sqlite-web

# Or use built-in sqlite3:
sqlite3 data/trading.db

# View tables
.tables

# Query users
SELECT * FROM users;

# Exit
.quit
```

---

## Part 12: Enable Debug Mode

### Backend Debug Logging

```bash
# Set log level to DEBUG
$env:LOG_LEVEL = "DEBUG"
python verify_and_run_services.py --run-all

# Now all requests are logged
```

### Frontend Debug Mode

In browser console (F12):
```javascript
// Enable React DevTools
localStorage.setItem('debug', '*');
location.reload();
```

---

## Part 13: Production Build

### Build Frontend for Production

```bash
cd frontend

# Build optimized version
npm run build

# Expected output:
# ✓ Compiled successfully
# ✓ Build completed in 45s

# Start production server
npm run start
# Access: http://localhost:3000
```

### Build Backend for Deployment

```bash
# Backend doesn't need building (pure Python)
# Just ensure requirements.txt is up to date:
pip freeze > requirements.txt
```

---

## Part 14: Project Structure Reference

```
ai_trader2/
├── .venv/                          # Python virtual environment
├── frontend/                       # Next.js frontend
│   ├── src/
│   │   ├── pages/                 # Routes (dashboard, positions, etc)
│   │   ├── components/            # UI components
│   │   ├── hooks/                 # React hooks
│   │   ├── lib/                   # API client, auth store
│   │   └── styles/                # Tailwind CSS
│   ├── package.json               # npm config
│   ├── tsconfig.json              # TypeScript config
│   └── .env.local                 # Environment variables
├── services/                       # 15 microservices
│   ├── user_service/              # Port 8000 - Authentication
│   ├── wallet_service/            # Port 8001 - Wallet management
│   ├── dashboard_service/         # Port 8007 - Dashboard (Frontend uses)
│   ├── execution_service/         # Port 8002 - Trade execution
│   ├── risk_service/              # Port 8003 - Risk management
│   └── ... (10 more services)
├── core/                          # Core modules
│   ├── wallet/                    # Wallet & ledger logic
│   ├── ai_advisory/               # AI engine
│   └── trading/                   # Trading logic
├── data/
│   └── trading.db                 # SQLite database (auto-created)
├── verify_and_run_services.py     # Service launcher
└── requirements.txt               # Python dependencies
```

---

## Part 15: Quick Start Commands

### One-Time Setup
```bash
# Setup (run once):
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

### Daily Startup (Two Terminals)

**Terminal 1 - Backend:**
```bash
.venv\Scripts\activate
python verify_and_run_services.py --run-all
```

**Terminal 2 - Frontend:**
```bash
cd frontend
npm run dev
```

Then open browser to: **http://localhost:3000**

---

## Part 16: Performance Optimization

### Backend Performance
```bash
# Use production ASGI server (instead of development):
pip install gunicorn uvicorn

# Start with multiple workers:
uvicorn services.dashboard_service.main:app --host 0.0.0.0 --port 8007 --workers 4
```

### Frontend Performance
```bash
# Create production build
cd frontend
npm run build
npm run start

# This runs optimized production server
# Much faster than development mode
```

---

## Part 17: Useful Commands Reference

| Task | Command |
|------|---------|
| Activate Python env | `.venv\Scripts\activate` |
| Deactivate Python env | `deactivate` |
| Install Python deps | `pip install -r requirements.txt` |
| Update Python deps | `pip freeze > requirements.txt` |
| Install npm deps | `npm install` |
| Start frontend dev | `npm run dev` |
| Build frontend | `npm run build` |
| Start frontend prod | `npm run start` |
| Run type check | `npm run type-check` |
| Format code | `npm run format` |
| Run linter | `npm run lint` |
| Start backend | `python verify_and_run_services.py --run-all` |
| Verify backend | `python verify_and_run_services.py --verify-only` |
| View database | `sqlite3 data/trading.db` |
| Test API | `curl http://localhost:8007/api/v1/dashboard/overview` |

---

## Part 18: Support & Documentation

### Backend Documentation
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [SQLAlchemy Documentation](https://docs.sqlalchemy.org/)
- [Pydantic Documentation](https://docs.pydantic.dev/)

### Frontend Documentation
- [Next.js Documentation](https://nextjs.org/docs)
- [React Documentation](https://react.dev)
- [Tailwind CSS Documentation](https://tailwindcss.com/docs)
- [TanStack Query Documentation](https://tanstack.com/query/latest)

### Project Documentation
- `FRONTEND_AUDIT_COMPLETE.md` - Frontend audit report
- `PHASE_6_COMPLETION.md` - Latest phase completion status
- `DELIVERY_COMPLETE.md` - Project delivery status

---

## Troubleshooting Checklist

- [ ] Python 3.13.3+ installed and in PATH
- [ ] Node.js 18+ installed and in PATH
- [ ] Virtual environment created (.venv folder exists)
- [ ] Virtual environment activated (see `.venv` prefix)
- [ ] requirements.txt installed (`pip install -r requirements.txt`)
- [ ] frontend/node_modules exists (run `npm install`)
- [ ] Backend starts without errors (`python verify_and_run_services.py --run-all`)
- [ ] Frontend starts without errors (`npm run dev`)
- [ ] http://localhost:3000 loads (browser)
- [ ] http://localhost:8007/api/v1/dashboard/overview returns data (curl)
- [ ] No red errors in browser console (F12)
- [ ] .env.local file exists in frontend directory

---

## Next Steps

1. ✅ **Complete this setup** - Run all parts above
2. 🧪 **Test the platform** - Login and explore all pages
3. 📚 **Read documentation** - Check FRONTEND_AUDIT_COMPLETE.md
4. 🔧 **Make changes** - Edit code and see live reload
5. 🚀 **Deploy** - Follow deployment guide when ready

---

**Happy Trading! 🚀**

For questions or issues, check troubleshooting section above.

Last Updated: February 19, 2026
