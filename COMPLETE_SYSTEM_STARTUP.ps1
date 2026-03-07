# Complete AI Trader System Startup Script
# Starts all services in the correct order

Write-Host ""
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "  AI TRADING PLATFORM - COMPLETE SYSTEM STARTUP" -ForegroundColor Cyan
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host ""

$workspace = "C:\Users\HP\Desktop\x\ai_trader2"
cd $workspace

Write-Host "Workspace: $workspace" -ForegroundColor Yellow
Write-Host ""

# Check prerequisites
Write-Host "Checking prerequisites..." -ForegroundColor Yellow
Write-Host ""

# Check Python
try {
    $pythonVersion = python --version 2>&1
    Write-Host "  ✓ Python: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "  ✗ Python NOT FOUND - Install from https://www.python.org" -ForegroundColor Red
    exit 1
}

# Check Node.js
try {
    $nodeVersion = node --version 2>&1
    Write-Host "  ✓ Node.js: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "  ✗ Node.js NOT FOUND - Install from https://nodejs.org" -ForegroundColor Red
    exit 1
}

# Check Docker
try {
    $dockerVersion = docker --version 2>&1
    Write-Host "  ✓ Docker: $dockerVersion" -ForegroundColor Green
} catch {
    Write-Host "  ✗ Docker NOT FOUND - Install from https://www.docker.com" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "All prerequisites met! Starting system..." -ForegroundColor Green
Write-Host ""
Write-Host "STARTUP SEQUENCE:" -ForegroundColor Cyan
Write-Host "  1. Docker Services (ports 8001-8005, 6379)" -ForegroundColor Yellow
Write-Host "  2. User Service (port 8010)" -ForegroundColor Yellow
Write-Host "  3. Frontend (port 3000)" -ForegroundColor Yellow
Write-Host ""

Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "PHASE 1: Starting Docker Services" -ForegroundColor Green
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host ""

# Start Docker services
cd "$workspace\infra"
Write-Host "Command: docker compose up -d" -ForegroundColor Cyan
Write-Host ""
docker compose up -d

Start-Sleep -Seconds 2

# Check Docker services
Write-Host ""
Write-Host "Waiting for services to be healthy..." -ForegroundColor Yellow
Start-Sleep -Seconds 10

Write-Host ""
Write-Host "Docker Service Status:" -ForegroundColor Cyan
docker compose ps

Write-Host ""
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "PHASE 2: Starting User Service" -ForegroundColor Green
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host ""

cd "$workspace\services\user_service"

# Create venv if needed
if (!(Test-Path "venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate venv
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1

# Install dependencies
Write-Host "Installing dependencies (quietly)..." -ForegroundColor Yellow
pip install -q -r requirements.txt 2>&1 | Out-Null

# Create .env if missing
if (!(Test-Path ".env")) {
    Write-Host "Creating .env file..." -ForegroundColor Yellow
    if (Test-Path ".env.example") {
        Copy-Item ".env.example" ".env"
    }
}

Write-Host "Starting User Service on port 8010..." -ForegroundColor Green
Write-Host ""
Write-Host "Command: python -m uvicorn app.main:app --host 0.0.0.0 --port 8010 --reload" -ForegroundColor Cyan
Write-Host ""

# Start user service in background
Start-Process -NoNewWindow -FilePath python `
    -ArgumentList @("-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8010", "--reload") `
    -WorkingDirectory "$workspace\services\user_service"

Start-Sleep -Seconds 3

# Verify User Service
Write-Host ""
Write-Host "Verifying User Service..." -ForegroundColor Yellow
$userServiceStatus = "initializing"
try {
    $response = Invoke-WebRequest -Uri "http://localhost:8010/health" -TimeoutSec 2 -ErrorAction SilentlyContinue
    if ($response.StatusCode -eq 200) {
        $userServiceStatus = "running"
    }
} catch {
    $userServiceStatus = "initializing"
}

if ($userServiceStatus -eq "running") {
    Write-Host "✓ User Service is running on http://localhost:8010" -ForegroundColor Green
} else {
    Write-Host "! User Service status: Initializing..." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "PHASE 3: Starting Frontend" -ForegroundColor Green
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host ""

cd "$workspace\frontend_ng"

# Install dependencies if needed
if (!(Test-Path "node_modules")) {
    Write-Host "Installing npm dependencies..." -ForegroundColor Yellow
    npm install --legacy-peer-deps
} else {
    Write-Host "npm dependencies already installed" -ForegroundColor Green
}

Write-Host "Starting Frontend on port 3000..." -ForegroundColor Green
Write-Host ""
Write-Host "Command: npm run dev" -ForegroundColor Cyan
Write-Host ""

# Start frontend
npm run dev 2>&1 | Out-null

Write-Host ""
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "STARTUP COMPLETE!" -ForegroundColor Green
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host ""
Write-Host "SERVICE ENDPOINTS:" -ForegroundColor Green
Write-Host "  Frontend............. http://localhost:3000" -ForegroundColor Cyan
Write-Host "  User Service......... http://localhost:8010" -ForegroundColor Cyan
Write-Host "  Data Service......... http://localhost:8001" -ForegroundColor Cyan
Write-Host "  Feature Service...... http://localhost:8002" -ForegroundColor Cyan
Write-Host "  Strategy Service..... http://localhost:8003" -ForegroundColor Cyan
Write-Host "  Execution Service.... http://localhost:8004" -ForegroundColor Cyan
Write-Host "  Backtest Service..... http://localhost:8005" -ForegroundColor Cyan
Write-Host "  Redis Cache.......... localhost:6379" -ForegroundColor Cyan
Write-Host ""
Write-Host "NEXT STEPS:" -ForegroundColor Yellow
Write-Host "  1. Open browser: http://localhost:3000" -ForegroundColor White
Write-Host "  2. Register a new account" -ForegroundColor White
Write-Host "  3. Login and access the dashboard" -ForegroundColor White
Write-Host "  4. Start trading!" -ForegroundColor White
Write-Host ""
Write-Host "USEFUL COMMANDS:" -ForegroundColor Yellow
Write-Host "  View logs:        docker compose -f infra/docker-compose.yml logs -f" -ForegroundColor White
Write-Host "  Stop all:         docker compose -f infra/docker-compose.yml down" -ForegroundColor White
Write-Host "  Restart all:      docker compose -f infra/docker-compose.yml restart" -ForegroundColor White
Write-Host ""
