# How to Run Locally: Complete Setup Guide

## Prerequisites

### System Requirements
- **OS**: Windows 10+, macOS 11+, or Linux (Ubuntu 20.04+)
- **Docker**: 20.10+ with Docker Compose 2.0+
- **Node.js**: 18.0+ (for frontend development)
- **Python**: 3.11+ (optional, for local development outside Docker)
- **RAM**: 8GB minimum, 16GB recommended
- **Disk**: 10GB free space for Docker images and volumes

### Installation Instructions

#### Windows
```powershell
# Install Docker Desktop
# Download from: https://www.docker.com/products/docker-desktop

# Verify Docker installation
docker --version
docker compose version

# Install Node.js
# Download from: https://nodejs.org/ (LTS version)
node --version
npm --version
```

#### macOS
```bash
# Install Docker Desktop
brew install docker

# Verify
docker --version
docker compose version

# Install Node.js
brew install node
node --version
npm --version
```

#### Linux (Ubuntu 20.04+)
```bash
# Install Docker
sudo apt-get update
sudo apt-get install -y docker.io docker-compose

# Add user to docker group (no need for sudo)
sudo usermod -aG docker $USER
newgrp docker

# Verify
docker --version
docker compose version

# Install Node.js
sudo apt-get install -y nodejs npm
node --version
npm --version
```

---

## Step 1: Clone / Setup Repository

```bash
# Navigate to project directory
cd /path/to/ai_trader2

# Verify structure
ls -la
# Should show: docker-compose.yml, infra/, services/, frontend/, etc.

# Verify all services exist
ls services/
# Should show: user_service/, wallet_service/, data_service/, etc.
```

---

## Step 2: Configure Environment Variables

```bash
# Copy environment template
cp infra/.env.example infra/.env

# Edit configuration (change JWT_SECRET_KEY at minimum)
nano infra/.env  # or use your preferred editor

# For local development, use:
cat > infra/.env << 'EOF'
# ========== ENVIRONMENT ==========
ENV=prod
NODE_ENV=production
LOG_LEVEL=INFO

# ========== AUTHENTICATION ==========
JWT_SECRET_KEY=dev-secret-key-change-in-production-1234567890

# ========== FRONTEND ==========
NEXT_PUBLIC_API_URL=http://localhost:8000
NODE_ENV=production

# ========== SERVICE PORTS ==========
USER_SERVICE_PORT=8000
WALLET_SERVICE_PORT=8001
DATA_SERVICE_PORT=8002
FEATURE_SERVICE_PORT=8003
STRATEGY_SERVICE_PORT=8004
EXECUTION_SERVICE_PORT=8005
RISK_SERVICE_PORT=8006
ACCOUNTING_SERVICE_PORT=8008
FEE_SERVICE_PORT=8009
AUDIT_SERVICE_PORT=8010
HEALTH_SERVICE_PORT=8011
BACKTEST_SERVICE_PORT=8012
NOTIFICATION_SERVICE_PORT=8015

# ========== DATABASE CONFIGURATION ==========
USER_SERVICE_URL=http://user_service:8000
WALLET_SERVICE_URL=http://wallet_service:8001
DATA_SERVICE_URL=http://data_service:8002
FEATURE_SERVICE_URL=http://feature_service:8003
STRATEGY_SERVICE_URL=http://strategy_service:8004
EXECUTION_SERVICE_URL=http://execution_service:8005
RISK_SERVICE_URL=http://risk_service:8006
ACCOUNTING_SERVICE_URL=http://accounting_service:8008
FEE_SERVICE_URL=http://fee_service:8009
AUDIT_SERVICE_URL=http://audit_service:8010
HEALTH_SERVICE_URL=http://health_service:8011
BACKTEST_SERVICE_URL=http://backtest_service:8012
NOTIFICATION_SERVICE_URL=http://notification_service:8015

EOF
```

---

## Step 3: Build Docker Images

```bash
# Navigate to project root (where docker-compose.yml is)
cd /path/to/ai_trader2

# Verify docker-compose.yml exists
ls docker-compose.yml

# Build all services (this takes 5-10 minutes on first run)
docker compose build

# Expected output:
# Building data-service ... done
# Building user-service ... done
# Building wallet-service ... done
# ... (all services built)

# Verify build success
docker images | grep ai_trader2
# Should show 13 images, one for each service
```

### Troubleshooting Build Issues

```bash
# If build fails, check Docker daemon
docker ps
# Should show: "CONTAINER ID  IMAGE  COMMAND  CREATED  STATUS  PORTS  NAMES"

# Clean up and retry
docker system prune -a --volumes
docker compose build --no-cache

# View build logs for specific service
docker compose build --progress plain user_service 2>&1 | tail -50
```

---

## Step 4: Start Services

### Option A: Start All Services (Recommended)

```bash
# cd to project root
cd /path/to/ai_trader2

# Start all services in the background
docker compose up -d

# Expected output:
# Creating network "ai_trader2_trading_network" with driver "bridge"
# Creating containers...
# Creating user-service ... done
# Creating wallet-service ... done
# ... (all services started)

# Verify all services are running
docker compose ps

# Expected:
# CONTAINER ID  IMAGE                        STATUS
# xxxxxx        ai_trader2-user-service      Up (healthy)
# xxxxxx        ai_trader2-wallet-service    Up (healthy)
# ... (all healthy)
```

### Option B: Start and Watch Logs

```bash
# Start services and attach to logs
docker compose up

# You'll see real-time logs from all services:
# data-service    | INFO: Application startup complete
# user-service    | INFO: Application startup complete
# ... etc

# Press Ctrl+C to stop (but services keep running in background)
```

### Option C: Start Specific Services

```bash
# Start only core services first
docker compose up -d health_service user_service data_service

# Wait for them to be healthy
docker compose ps

# Then add others
docker compose up -d wallet_service strategy_service
```

---

## Step 5: Verify Services are Healthy

```bash
# Check individual service health
docker compose ps

# Expected for all services: "Up (healthy)"
# If any show "Up (unhealthy)" or "Exited", check logs:
docker compose logs <service-name>

# Example: Check wallet service logs
docker compose logs wallet_service

# Test specific service endpoint
curl http://localhost:8000/health          # User Service
curl http://localhost:8001/health          # Wallet Service
curl http://localhost:8002/health          # Data Service
# ... etc for ports 8003-8015 (except 8005, 8007)

# All should respond with HTTP 200 and JSON:
# {"status": "healthy", "timestamp": "2024-02-21T10:30:00Z"}
```

---

## Step 6: Start Frontend (Next.js)

### Option A: Frontend in Docker (Part of Stack)

The frontend runs inside Docker via docker-compose and is accessible at http://localhost:3000

### Option B: Frontend Standalone (Development)

```bash
# Navigate to frontend directory
cd /path/to/ai_trader2/frontend

# Install dependencies
npm install

# Start development server
npm run dev

# Expected output:
# > next dev
# - ready started server on 0.0.0.0:3000, url: http://localhost:3000
# - event compiled client and server successfully

# Access frontend
# Open browser: http://localhost:3000

# Default credentials (from database):
# Email: admin@ai-trader.com
# Password: admin123456 (change in production!)
```

---

## Step 7: Verify End-to-End Connectivity

### Test All Services

```bash
# PowerShell script to test all 13 services
$services = @{
    8000 = "User Service"
    8001 = "Wallet Service"
    8002 = "Data Service"
    8003 = "Feature Service"
    8004 = "Strategy Service"
    8005 = "Execution Service"
    8006 = "Risk Service"
    8008 = "Accounting Service"
    8009 = "Fee Service"
    8010 = "Audit Service"
    8011 = "Health Service"
    8012 = "Backtest Service"
    8015 = "Notification Service"
}

Write-Host "Testing all services..."
foreach ($port in $services.Keys) {
    $name = $services[$port]
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:$port/health" -TimeoutSec 5 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            Write-Host "✓ Port $port ($name) - OK" -ForegroundColor Green
        }
    } catch {
        Write-Host "✗ Port $port ($name) - FAILED" -ForegroundColor Red
    }
}
```

### Test Frontend

```bash
# Test frontend health
curl http://localhost:3000
# Should return HTML (Next.js page)

# Open in browser
# Windows: start http://localhost:3000
# macOS: open http://localhost:3000
# Linux: xdg-open http://localhost:3000
```

---

## Step 8: Test Key Workflows

### 1. User Registration & Authentication

```bash
# Create new user
curl -X POST http://localhost:8000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "testuser@example.com",
    "password": "SecurePassword123",
    "name": "Test User"
  }'

# Expected response:
# {
#   "user_id": "uuid-here",
#   "email": "testuser@example.com",
#   "token": "jwt-token-here",
#   "expires_in": 86400
# }

# Store the token for next requests
export TOKEN="jwt-token-here"
```

### 2. Create Wallet & Check Balance

```bash
# Get wallet balance
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8001/api/wallets/balance

# Expected response:
# {
#   "wallet_id": "uuid",
#   "user_id": "uuid",
#   "balance_usd": 10000.00,
#   "currency": "USD",
#   "last_updated": "2024-02-21T10:30:00Z"
# }
```

### 3. Deposit Funds (Testnet)

```bash
# Create deposit (test - uses mock with random amount 1000-5000 USD)
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "amount_usd": 5000,
    "currency": "USD"
  }' \
  http://localhost:8001/api/wallets/deposit

# Expected response:
# {
#   "transaction_id": "uuid",
#   "status": "completed",
#   "amount": 5000,
#   "balance_after": 15000
# }
```

### 4. Generate Trading Signal (AI Strategy)

```bash
# Get strategy signal for BTC
curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8004/api/strategies/signal?pair=BTC/USDT

# Expected response:
# {
#   "pair": "BTC/USDT",
#   "signal": "BUY",
#   "confidence": 0.78,
#   "price": 42500.00,
#   "timestamp": "2024-02-21T10:30:00Z"
# }
```

### 5. Execute Trade (Passes Risk Checks)

```bash
# Submit order (will be approved by Risk Service)
curl -X POST -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "pair": "BTC/USDT",
    "side": "BUY",
    "quantity": 0.5,
    "order_type": "market"
  }' \
  http://localhost:8005/api/orders/create

# Expected response:
# {
#   "order_id": "uuid",
#   "status": "executed",
#   "pair": "BTC/USDT",
#   "side": "BUY",
#   "quantity": 0.5,
#   "executed_price": 42500.00,
#   "total_cost": 21250.00,
#   "fees": 21.25,
#   "net_cost": 21271.25
# }
```

---

## Step 9: Monitoring & Logs

### View Real-Time Logs

```bash
# All services
docker compose logs -f

# Specific service
docker compose logs -f user_service
docker compose logs -f wallet_service
docker compose logs -f risk_service

# Last 50 lines
docker compose logs --tail 50 user_service

# Specific time range
docker compose logs --since 10m  # Last 10 minutes
```

### Check Service Health

```bash
# Real-time status
watch docker compose ps   # Updates every 2 seconds (Ctrl+C to exit)

# One-time check
docker compose ps

# Check individual service status
docker compose ps | grep wallet-service
```

### Debug Service Issues

```bash
# Get full logs for service
docker compose logs --tail 100 wallet_service

# Check resource usage
docker stats                    # All containers
docker stats wallet-service     # Specific container

# Inspect service configuration
docker compose config --services
docker compose config | grep -A 20 "wallet_service:"

# Check network connectivity
docker network ls
docker network inspect ai_trader2_trading_network
```

---

## Step 10: Cleanup & Shutdown

### Stop Services

```bash
# Stop all services (but keep volumes/data)
docker compose stop

# Stop specific service
docker compose stop wallet_service

# Restart services
docker compose restart
docker compose restart wallet_service
```

### Shutdown Completely

```bash
# Shutdown and remove containers (but keep volumes/data)
docker compose down

# Shutdown, remove containers AND volumes (DELETES DATA)
docker compose down -v

# Complete cleanup (remove everything)
docker system prune -a --volumes
```

---

## Common Issues & Solutions

### Issue 1: "Port already in use"
```bash
# Find what's using the port
# Windows:
netstat -ano | findstr :8000

# macOS/Linux:
lsof -i :8000

# Kill the process or map to different port in docker-compose.yml
```

### Issue 2: "Service unhealthy"
```bash
# Check logs
docker compose logs user_service

# Common causes:
# - Database not initialized: Wait 30 seconds and retry
# - Port mismatch: Check docker-compose.yml matches Dockerfile
# - Network issue: Verify service URLs in .env file
```

### Issue 3: "Connection refused"
```bash
# Verify service is running
docker compose ps | grep user_service

# Should show: Up (healthy)

# If not, check logs
docker compose logs user_service

# Restart service
docker compose restart user_service
```

### Issue 4: "Out of disk space"
```bash
# Check Docker disk usage
docker system df

# Clean up unused images/volumes
docker system prune -a --volumes

# Nuclear option (if needed)
docker system prune -a --volumes -f
```

---

## Local Development Workflow

### Adding New Service Code

```bash
# 1. Modify service code (e.g., /services/user_service/app/)
nano /path/to/service/app/main.py

# 2. Service auto-reloads with volume mount (if configured)
# OR rebuild if needed:
docker compose up -d --build user_service

# 3. Check logs
docker compose logs -f user_service
```

### Frontend Development

```bash
# Run frontend standalone (hot reload enabled)
cd frontend
npm install
npm run dev

# Changes auto-reload in browser
# Open http://localhost:3000

# To build for production
npm run build
npm start  # production build
```

### Database Inspection

```bash
# SQLite (local dev)
sqlite3 /path/to/data_service.db

# Or use db browser
# Download from: https://sqlitebrowser.org

# Check wallet ledger
SELECT * FROM ledger LIMIT 10;
SELECT SUM(debit) as total_debits, SUM(credit) as total_credits FROM ledger;
```

---

## Performance Tuning

### Increase Resource Limits

Edit `docker-compose.yml` for each service:

```yaml
services:
  user_service:
    deploy:
      resources:
        limits:
          cpus: '1.0'
          memory: 2G
        reservations:
          cpus: '0.5'
          memory: 1G
```

### Enable Debug Logging

```bash
# Set LOG_LEVEL in .env
LOG_LEVEL=DEBUG

# Restart services
docker compose restart
```

---

## Next Steps

- [ ] Complete local setup & verify all services healthy
- [ ] Run integration tests (see INTEGRATION_TESTS.md)
- [ ] Load test with 2000 users (see LOAD_TESTING.md)
- [ ] Deploy to staging (see STAGING_DEPLOYMENT.md)
- [ ] Configure production environment
- [ ] Deploy to production

