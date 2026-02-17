# 🚀 AI Trading Platform - Complete Deployment Guide

**Last Updated:** February 17, 2026  
**Platform Version:** Production-Ready  
**Total Services:** 13 microservices

---

## 📋 Prerequisites

Before running the platform, ensure you have:

- ✅ **Docker Desktop** installed and running
- ✅ **Docker Compose** (comes with Docker Desktop)
- ✅ **Python 3.11+** (for utility scripts)
- ✅ **PowerShell 5.1+** (on Windows)
- ✅ **Minimum 4GB RAM** (Docker containers)
- ✅ **Minimum 20GB Disk Space** (Docker images + volumes)

### Verify Prerequisites

```powershell
# Check Docker version
docker --version
docker-compose --version

# Check Python version
python --version

# Check available disk space
Get-Volume | Select-Object DriveLetter, SizeRemaining, Size
```

---

## 🔧 Step 1: Initialize Environment

### 1.1 Navigate to Platform Directory

```powershell
cd "c:\Users\HP\Desktop\x\ai_trader2"

# Verify you're in the right directory
Get-ChildItem docker-compose.yml, COMPREHENSIVE_AUDIT_REPORT.md
```

### 1.2 Check Docker is Running

```powershell
# This should show Docker daemon is running
docker ps

# If not running, start Docker Desktop manually
# Wait 30 seconds for it to fully initialize
Start-Sleep -Seconds 30
```

### 1.3 Create .env File for Root Configuration

```powershell
# Create main .env file if it doesn't exist
@"
# Database Configuration
DATA_SERVICE_DATABASE_URL=sqlite:///./data_service.db
USER_SERVICE_DATABASE_URL=sqlite:///./user_service.db
WALLET_SERVICE_DATABASE_URL=sqlite:///./wallet_service.db
ACCOUNTING_SERVICE_DATABASE_URL=sqlite:///./accounting_service.db
FEE_SERVICE_DATABASE_URL=sqlite:///./fee_service.db
NOTIFICATION_SERVICE_DATABASE_URL=sqlite:///./notification_service.db
AUDIT_SERVICE_DATABASE_URL=sqlite:///./audit_service.db

# Security
JWT_SECRET_KEY=your-super-secret-key-change-in-production

# Logging
DEBUG=false
LOG_LEVEL=INFO
"@ | Set-Content ".env" -Encoding UTF8
```

---

## 🏗️ Step 2: Build Docker Images

### 2.1 Clean Previous Builds (Optional)

```powershell
# Remove old containers and volumes (WARNING: deletes data!)
docker-compose down -v

# Clean up unused Docker resources
docker system prune -f

# List images to verify cleanup
docker images | grep -E "data-service|strategy-service|execution-service"
```

### 2.2 Build All Services

```powershell
# Build all 13 services (takes 5-15 minutes depending on system)
Write-Host "🔨 Building all services..."
$startTime = Get-Date

docker-compose build --no-cache

$elapsed = (Get-Date) - $startTime
Write-Host "✅ Build completed in $($elapsed.TotalSeconds) seconds"

# Verify images were created
Write-Host "`n📦 Verifying Docker images..."
docker images | Select-String "data-service|strategy-service|execution-service|user-service|wallet-service|accounting-service|fee-service|risk-service|notification-service|health-service|audit-service|feature-service|backtest-service"
```

### 2.3 Inspect Build Results

```powershell
# Show detailed image information
docker images --format "table {{.Repository}}\t{{.Tag}}\t{{.Size}}"

# Check total disk space used by Docker
docker system df
```

---

## ▶️ Step 3: Start All Services

### 3.1 Start Services in Background

```powershell
# Start all 13 services
Write-Host "🚀 Starting all services (this may take 2-3 minutes)..."
$startTime = Get-Date

docker-compose up -d

$elapsed = (Get-Date) - $startTime
Write-Host "✅ Services launched in $($elapsed.TotalSeconds) seconds"
```

### 3.2 Wait for Services to Initialize

```powershell
# Services need time to start and pass health checks
# Standard startup time: 40-60 seconds per service

Write-Host "`n⏳ Waiting 45 seconds for services to initialize..."
Start-Sleep -Seconds 45

Write-Host "✅ Initialization period complete"
```

### 3.3 Monitor Service Startup (Real-time)

```powershell
# Watch services starting in real-time
Write-Host "📡 Checking service startup status..."

for ($i = 1; $i -le 5; $i++) {
    Clear-Host
    Write-Host "=== Service Status Check $i/5 ==="
    docker-compose ps
    
    if ($i -lt 5) {
        Write-Host "`nRefreshing in 10 seconds..."
        Start-Sleep -Seconds 10
    }
}
```

---

## ✅ Step 4: Verify All Services Are Running

### 4.1 Check Container Status

```powershell
# Show all running containers
Write-Host "📦 Checking container status..."
docker-compose ps

# All should show "Up"
# Expected output: 13 containers with status "Up (X seconds)"
```

### 4.2 Test Health Endpoints

```powershell
# Test all service health endpoints
Write-Host "`n🏥 Testing health endpoints..."

$services = @{
    "data_service" = 8000
    "strategy_service" = 8001
    "execution_service" = 8002
    "feature_service" = 8500
    "user_service" = 8007
    "wallet_service" = 8008
    "accounting_service" = 8009
    "fee_service" = 8010
    "risk_service" = 8011
    "notification_service" = 8300
    "health_service" = 8400
    "audit_service" = 8600
    "backtest_service" = 8700
}

$healthyCount = 0
foreach ($service in $services.GetEnumerator()) {
    $url = "http://localhost:$($service.Value)/health"
    try {
        $response = Invoke-WebRequest -Uri $url -UseBasicParsing -TimeoutSec 3
        if ($response.StatusCode -eq 200) {
            Write-Host "✅ $($service.Key) (port $($service.Value)): Healthy"
            $healthyCount++
        }
    }
    catch {
        Write-Host "❌ $($service.Key) (port $($service.Value)): Not responding"
    }
}

Write-Host "`n📊 Summary: $healthyCount/13 services healthy"
```

### 4.3 Check Port Availability

```powershell
# Verify all expected ports are listening
Write-Host "`n🔌 Checking port availability..."

$ports = @(8000, 8001, 8002, 8500, 8007, 8008, 8009, 8010, 8011, 8300, 8400, 8500, 8600, 8700)

foreach ($port in $ports) {
    $connection = Test-NetConnection -ComputerName localhost -Port $port -WarningAction SilentlyContinue
    if ($connection.TcpTestSucceeded) {
        Write-Host "✅ Port $port: Open"
    }
    else {
        Write-Host "❌ Port $port: Closed"
    }
}
```

---

## 📊 Step 5: Test Inter-Service Communication

### 5.1 Test Core Data Flow

```powershell
# Test data service → strategy service → execution service

Write-Host "📡 Testing core trading pipeline..."

# 1. Get data from data_service
Write-Host "`n1️⃣  Testing data_service..."
$dataHealth = Invoke-WebRequest -Uri "http://localhost:8000/health" -UseBasicParsing
Write-Host "   Status: $($dataHealth.StatusCode)"

# 2. Get strategy signals
Write-Host "`n2️⃣  Testing strategy_service..."
$strategyHealth = Invoke-WebRequest -Uri "http://localhost:8001/health" -UseBasicParsing
Write-Host "   Status: $($strategyHealth.StatusCode)"

# 3. Test execution service
Write-Host "`n3️⃣  Testing execution_service..."
$executionHealth = Invoke-WebRequest -Uri "http://localhost:8002/health" -UseBasicParsing
Write-Host "   Status: $($executionHealth.StatusCode)"
```

### 5.2 Test User Service Dependencies

```powershell
# Test user_service → wallet_service → accounting_service → fee_service

Write-Host "`n📡 Testing user/financial services chain..."

Write-Host "`n1️⃣  Testing user_service..."
$userHealth = Invoke-WebRequest -Uri "http://localhost:8007/health" -UseBasicParsing
Write-Host "   Status: $($userHealth.StatusCode)"

Write-Host "`n2️⃣  Testing wallet_service..."
$walletHealth = Invoke-WebRequest -Uri "http://localhost:8008/health" -UseBasicParsing
Write-Host "   Status: $($walletHealth.StatusCode)"

Write-Host "`n3️⃣  Testing accounting_service..."
$accountingHealth = Invoke-WebRequest -Uri "http://localhost:8009/health" -UseBasicParsing
Write-Host "   Status: $($accountingHealth.StatusCode)"

Write-Host "`n4️⃣  Testing fee_service..."
$feeHealth = Invoke-WebRequest -Uri "http://localhost:8010/health" -UseBasicParsing
Write-Host "   Status: $($feeHealth.StatusCode)"
```

### 5.3 Test Risk Service

```powershell
Write-Host "`n📡 Testing risk management..."

Write-Host "`n1️⃣  Testing risk_service..."
$riskHealth = Invoke-WebRequest -Uri "http://localhost:8011/health" -UseBasicParsing
Write-Host "   Status: $($riskHealth.StatusCode)"
```

### 5.4 Test Infrastructure Services

```powershell
Write-Host "`n📡 Testing infrastructure services..."

Write-Host "`n1️⃣  Testing notification_service..."
$notifHealth = Invoke-WebRequest -Uri "http://localhost:8300/health" -UseBasicParsing
Write-Host "   Status: $($notifHealth.StatusCode)"

Write-Host "`n2️⃣  Testing health_service..."
$healthHealth = Invoke-WebRequest -Uri "http://localhost:8400/health" -UseBasicParsing
Write-Host "   Status: $($healthHealth.StatusCode)"

Write-Host "`n3️⃣  Testing audit_service..."
$auditHealth = Invoke-WebRequest -Uri "http://localhost:8600/health" -UseBasicParsing
Write-Host "   Status: $($auditHealth.StatusCode)"

Write-Host "`n4️⃣  Testing feature_service..."
$featureHealth = Invoke-WebRequest -Uri "http://localhost:8500/health" -UseBasicParsing
Write-Host "   Status: $($featureHealth.StatusCode)"

Write-Host "`n5️⃣  Testing backtest_service..."
$backtestHealth = Invoke-WebRequest -Uri "http://localhost:8700/health" -UseBasicParsing
Write-Host "   Status: $($backtestHealth.StatusCode)"
```

---

## 📈 Step 6: Monitor Logs

### 6.1 View All Logs in Real-Time

```powershell
# Watch all service logs
Write-Host "📖 Displaying real-time logs (Ctrl+C to stop)..."
docker-compose logs -f --tail=100
```

### 6.2 View Specific Service Logs

```powershell
# View logs from a specific service
# Example: View data_service logs
docker-compose logs -f data_service

# View logs from multiple services
docker-compose logs -f data_service strategy_service execution_service

# View last 50 lines
docker-compose logs --tail=50

# View logs with timestamps
docker-compose logs -f -t
```

### 6.3 Export Logs to File

```powershell
# Save all logs to a file
docker-compose logs > all_services.log

Write-Host "✅ Logs exported to all_services.log"
```

---

## 🧪 Step 7: Test Core Functionality (Optional)

### 7.1 Test Data Ingestion

```powershell
# Example: Send data to data_service
Write-Host "📤 Testing data ingestion..."

$dataPayload = @{
    symbol = "BTC/USD"
    price = 45000
    timestamp = (Get-Date).ToUniversalTime()
} | ConvertTo-Json

Invoke-RestMethod -Uri "http://localhost:8000/data/ingest" `
    -Method POST `
    -Body $dataPayload `
    -ContentType "application/json"

Write-Host "✅ Data sent to data_service"
```

### 7.2 Test Strategy Signal Generation

```powershell
# Example: Request strategy signals
Write-Host "📊 Requesting strategy signals..."

try {
    $signals = Invoke-RestMethod -Uri "http://localhost:8001/signals" `
        -Method GET `
        -ContentType "application/json"
    
    Write-Host "✅ Received signals:"
    Write-Host ($signals | ConvertTo-Json)
}
catch {
    Write-Host "⚠️  Strategy signals endpoint not implemented or returned error"
}
```

### 7.3 Test Execution

```powershell
# Example: Submit execution request
Write-Host "⚡ Testing order execution..."

$orderPayload = @{
    symbol = "BTC/USD"
    side = "BUY"
    quantity = 1.0
    price = 44000
} | ConvertTo-Json

try {
    $result = Invoke-RestMethod -Uri "http://localhost:8002/execute" `
        -Method POST `
        -Body $orderPayload `
        -ContentType "application/json"
    
    Write-Host "✅ Execution result:"
    Write-Host ($result | ConvertTo-Json)
}
catch {
    Write-Host "⚠️  Execution endpoint not ready or returned error"
}
```

---

## 📊 Step 8: Performance & Monitoring Dashboard

### 8.1 View System Resource Usage

```powershell
# Check CPU and memory usage of Docker containers
Write-Host "📊 Container resource usage..."
docker stats --no-stream

# Or for continuous monitoring (Ctrl+C to stop)
docker stats
```

### 8.2 Container Details

```powershell
# Inspect a specific container
docker inspect data-service

# View container network connectivity
docker network inspect trading_network
```

### 8.3 Docker Compose Status Summary

```powershell
# Comprehensive status check
Write-Host "==================== PLATFORM STATUS ===================="
Write-Host ""

Write-Host "1️⃣  Container Status:"
docker-compose ps

Write-Host "`n2️⃣  Service Logs (Last 5 lines per service):"
docker-compose logs --tail=5

Write-Host "`n3️⃣  Resource Usage:"
docker stats --no-stream --format "table {{.Container}}\t{{.CPUPerc}}\t{{.MemUsage}}"

Write-Host "`n=========================================================="
```

---

## 🛑 Step 9: Stop & Cleanup

### 9.1 Stop All Services (Keep Data)

```powershell
# Stop all containers but keep volumes
Write-Host "⏹️  Stopping all services..."
docker-compose stop

# Verify they're stopped
docker-compose ps

Write-Host "✅ All services stopped. Data preserved."
```

### 9.2 Stop & Remove Everything

```powershell
# WARNING: This deletes all data!
Write-Host "⚠️  WARNING: This will delete all data!"

$continue = Read-Host "Continue? (yes/no)"
if ($continue -eq "yes") {
    docker-compose down -v
    Write-Host "✅ All services and volumes removed"
}
else {
    Write-Host "Cancellation confirmed"
}
```

### 9.3 Remove Only Containers (Keep Volumes)

```powershell
# Remove containers but preserve data volumes
docker-compose down

Write-Host "✅ Containers stopped and removed. Volumes preserved."
```

---

## 🔧 Quick Command Reference

```powershell
# Start services
docker-compose up -d

# Stop services
docker-compose stop

# View status
docker-compose ps

# View logs (all services)
docker-compose logs -f

# View logs (specific service)
docker-compose logs -f data_service

# Rebuild images
docker-compose build --no-cache

# Restart services
docker-compose restart

# Remove everything
docker-compose down -v

# Check resource usage
docker stats --no-stream

# Execute command in container
docker-compose exec data_service bash

# Pull latest images
docker-compose pull

# Validate configuration
docker-compose config
```

---

## 🚨 Troubleshooting

### Service Won't Start

```powershell
# Check logs for errors
docker-compose logs <service_name>

# Rebuild the service
docker-compose build <service_name>

# Restart the service
docker-compose restart <service_name>
```

### Port Already in Use

```powershell
# Find what's using the port
Get-NetTCPConnection -LocalPort 8000 -ErrorAction SilentlyContinue

# Kill the process using the port
Stop-Process -Id (Get-NetTCPConnection -LocalPort 8000).OwningProcess -Force

# Or change port in docker-compose.yml
# Then rebuild and restart
```

### Disk Space Issues

```powershell
# Clean up Docker resources
docker system prune -a --volumes

# Check Docker disk usage
docker system df

# Remove unused images
docker image prune -a
```

### Memory Issues

```powershell
# Check Docker resource limits
docker system info | Select-String -Pattern "Memory|CPUs"

# Increase Docker memory (Docker Desktop settings)
# Or reduce number of running services
docker-compose stop <service_name>
```

---

## ✨ Complete Automated Startup Script

```powershell
# Save this as deploy.ps1 and run: .\deploy.ps1

param(
    [string]$Action = "start",
    [switch]$Clean
)

$ErrorActionPreference = "Stop"

function Start-Platform {
    Write-Host "🚀 Starting AI Trading Platform..." -ForegroundColor Green
    
    if ($Clean) {
        Write-Host "🧹 Cleaning previous builds..."
        docker-compose down -v
        docker system prune -f
    }
    
    Write-Host "🔨 Building services..."
    docker-compose build --no-cache
    
    Write-Host "▶️  Starting services..."
    docker-compose up -d
    
    Write-Host "⏳ Waiting for services to initialize..."
    Start-Sleep -Seconds 45
    
    Write-Host "✅ Platform started!"
    Get-PlatformStatus
}

function Stop-Platform {
    Write-Host "⏹️  Stopping AI Trading Platform..." -ForegroundColor Yellow
    docker-compose down
    Write-Host "✅ Platform stopped"
}

function Get-PlatformStatus {
    Write-Host "`n📊 Platform Status:" -ForegroundColor Cyan
    docker-compose ps
    
    Write-Host "`n🏥 Health Check:" -ForegroundColor Cyan
    $ports = @(8000, 8001, 8002, 8500, 8007, 8008, 8009, 8010, 8011, 8300, 8400, 8600, 8700)
    $healthy = 0
    
    foreach ($port in $ports) {
        try {
            $response = Invoke-WebRequest -Uri "http://localhost:$port/health" -UseBasicParsing -TimeoutSec 2
            if ($response.StatusCode -eq 200) {
                Write-Host "  ✅ Port $port: Healthy" -ForegroundColor Green
                $healthy++
            }
        }
        catch {
            Write-Host "  ❌ Port $port: Unhealthy" -ForegroundColor Red
        }
    }
    
    Write-Host "`n📈 Summary: $healthy/13 services healthy" -ForegroundColor Cyan
}

switch ($Action.ToLower()) {
    "start" { Start-Platform }
    "stop" { Stop-Platform }
    "status" { Get-PlatformStatus }
    default { Write-Host "Usage: .\deploy.ps1 -Action [start|stop|status] [-Clean]" }
}
```

---

## 📋 Verification Checklist

After running the platform, verify:

- [ ] All 13 containers are running (`docker-compose ps`)
- [ ] All health endpoints return status 200
- [ ] No errors in service logs (`docker-compose logs`)
- [ ] Port 8000-8700 available and responding
- [ ] Docker resource usage acceptable
- [ ] Database volumes created and accessible
- [ ] Inter-service network connectivity working
- [ ] No persistent errors in logs

---

## 🎯 Next Steps

1. **Monitor Logs:** `docker-compose logs -f`
2. **Test APIs:** Use Postman or curl to test endpoints
3. **Load Testing:** Gradually send data and signals
4. **Performance Analysis:** Monitor resource usage and response times
5. **Production Deployment:** Configure reverse proxy and SSL/TLS

---

**Platform Status: ✅ READY FOR DEPLOYMENT**

For detailed configuration, see: [COMPREHENSIVE_AUDIT_REPORT.md](COMPREHENSIVE_AUDIT_REPORT.md)
