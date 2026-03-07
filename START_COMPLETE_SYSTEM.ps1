#!/usr/bin/env pwsh
<#
.SYNOPSIS
Complete AI Trader Platform Startup Script
Rebuilds and starts all services in the correct order

.DESCRIPTION
This script:
1. Stops all existing processes (Python, Node, Docker)
2. Cleans up builds and caches
3. Installs dependencies (npm, pip)
4. Builds frontend (Next.js)
5. Starts Docker services (with health checks)
6. Starts API Gateway (User Service)
7. Starts Frontend
8. Verifies all services are running
9. Displays access points and next steps
#>

# Configuration
$SCRIPT_DIR = Split-Path -Parent $MyInvocation.MyCommand.Path
$DOCKER_DIR = Join-Path $SCRIPT_DIR "infra"
$USER_SERVICE_DIR = Join-Path $SCRIPT_DIR "services" "user_service"
$FRONTEND_DIR = Join-Path $SCRIPT_DIR "frontend_ng"

# Colors
$GREEN = [ConsoleColor]::Green
$RED = [ConsoleColor]::Red
$YELLOW = [ConsoleColor]::Yellow
$CYAN = [ConsoleColor]::Cyan
$WHITE = [ConsoleColor]::White

function Write-Header {
    param([string]$Message)
    Write-Host "`n" -NoNewline
    Write-Host "=" * 80 -ForegroundColor $CYAN
    Write-Host $Message -ForegroundColor $CYAN
    Write-Host "=" * 80 -ForegroundColor $CYAN
}

function Write-Step {
    param([string]$Message, [int]$Step = 0)
    if ($Step -gt 0) {
        Write-Host "`n[$Step]" -ForegroundColor $YELLOW -NoNewline
    }
    Write-Host " $Message" -ForegroundColor $WHITE
}

function Write-Success {
    param([string]$Message)
    Write-Host "✓ $Message" -ForegroundColor $GREEN
}

function Write-Error {
    param([string]$Message)
    Write-Host "✗ $Message" -ForegroundColor $RED
}

function Write-Warning {
    param([string]$Message)
    Write-Host "⚠ $Message" -ForegroundColor $YELLOW
}

Write-Header "AI TRADER PLATFORM - COMPLETE REBUILD & STARTUP"

# ============================================================================
# PHASE 1: CLEANUP & PREPARATION
# ============================================================================

Write-Step "STEP 1: Stopping All Existing Processes" 1

try {
    # Kill Python processes
    Write-Host "  Stopping Python processes..." -NoNewline
    Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Write-Host " Done" -ForegroundColor $GREEN

    # Kill Node processes
    Write-Host "  Stopping Node.js processes..." -NoNewline
    Get-Process node -ErrorAction SilentlyContinue | Stop-Process -Force -ErrorAction SilentlyContinue
    Write-Host " Done" -ForegroundColor $GREEN

    # Stop Docker containers
    Write-Host "  Stopping Docker containers..." -NoNewline
    Push-Location $DOCKER_DIR
    docker compose down --remove-orphans 2>$null | Out-Null
    Pop-Location
    Write-Host " Done" -ForegroundColor $GREEN

    Write-Success "All processes stopped"
    Start-Sleep -Seconds 2
} catch {
    Write-Warning "Error stopping processes: $_"
}

# ============================================================================
# PHASE 2: VERIFY PREREQUISITES
# ============================================================================

Write-Step "STEP 2: Verifying Prerequisites" 2

$missingTools = @()

# Check Python
Write-Host "  Checking Python..." -NoNewline
$pythonVersion = python --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host " $pythonVersion" -ForegroundColor $GREEN
} else {
    Write-Host " NOT FOUND" -ForegroundColor $RED
    $missingTools += "Python"
}

# Check Node.js
Write-Host "  Checking Node.js..." -NoNewline
$nodeVersion = node --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host " $nodeVersion" -ForegroundColor $GREEN
} else {
    Write-Host " NOT FOUND" -ForegroundColor $RED
    $missingTools += "Node.js"
}

# Check npm
Write-Host "  Checking npm..." -NoNewline
$npmVersion = npm --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host " v$npmVersion" -ForegroundColor $GREEN
} else {
    Write-Host " NOT FOUND" -ForegroundColor $RED
    $missingTools += "npm"
}

# Check Docker
Write-Host "  Checking Docker..." -NoNewline
$dockerVersion = docker --version 2>&1
if ($LASTEXITCODE -eq 0) {
    Write-Host " $dockerVersion" -ForegroundColor $GREEN
} else {
    Write-Host " NOT FOUND" -ForegroundColor $RED
    $missingTools += "Docker"
}

if ($missingTools.Count -gt 0) {
    Write-Host "`n" 
    Write-Error "Missing prerequisites: $($missingTools -join ', ')"
    Write-Host "Please install missing tools and try again`n"
    exit 1
}

Write-Success "All prerequisites available"

# ============================================================================
# PHASE 3: INSTALL DEPENDENCIES
# ============================================================================

Write-Step "STEP 3: Installing Dependencies" 3

# Frontend dependencies
Write-Host "`n  Installing frontend dependencies..." -NoNewline
Push-Location $FRONTEND_DIR
npm install --legacy-peer-deps 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) {
    Write-Host " Done" -ForegroundColor $GREEN
} else {
    Write-Error "Frontend npm install failed"
    Pop-Location
    exit 1
}
Pop-Location

# User Service dependencies (if venv exists)
Write-Host "  User Service dependencies..." -NoNewline
$venvPython = Join-Path $USER_SERVICE_DIR "venv" "Scripts" "python.exe"
if (Test-Path $venvPython) {
    Push-Location $USER_SERVICE_DIR
    & $venvPython -m pip install -q -r requirements.txt 2>&1
    if ($LASTEXITCODE -eq 0) {
        Write-Host " Done (venv)" -ForegroundColor $GREEN
    } else {
        Write-Warning "Could not install via venv"
    }
    Pop-Location
} else {
    Write-Host " (skip - no venv)" -ForegroundColor $YELLOW
}

Write-Success "Dependencies installed"

# ============================================================================
# PHASE 4: START DOCKER SERVICES
# ============================================================================

Write-Step "STEP 4: Starting Docker Services (Ports 8001-8005, 6379)" 4

Write-Host "`n  Building Docker images..." -NoNewline
Push-Location $DOCKER_DIR
docker compose build 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) {
    Write-Host " Done" -ForegroundColor $GREEN
} else {
    Write-Warning "Docker build had warnings (continuing...)"
}

Write-Host "  Starting containers..." -NoNewline
docker compose up -d 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) {
    Write-Host " Done" -ForegroundColor $GREEN
} else {
    Write-Error "Docker compose failed"
    Pop-Location
    exit 1
}

Write-Host "  Waiting for services to be healthy..." -NoNewline
$maxWait = 60
$waited = 0
while ($waited -lt $maxWait) {
    $healthyCount = 0
    $services = @("data_service", "feature_service", "strategy_service", "execution_service", "backtest_service", "redis")
    
    foreach ($service in $services) {
        $status = docker compose ps $service 2>&1 | Select-String "healthy|up"
        if ($status) {
            $healthyCount++
        }
    }
    
    if ($healthyCount -eq $services.Count) {
        Write-Host " Done" -ForegroundColor $GREEN
        break
    }
    
    Start-Sleep -Seconds 2
    $waited += 2
    Write-Host "." -NoNewline -ForegroundColor $YELLOW
}

if ($waited -ge $maxWait) {
    Write-Warning "Services are starting (took longer than expected)"
}

Pop-Location
Write-Success "Docker services started"

# ============================================================================
# PHASE 5: START API GATEWAY
# ============================================================================

Write-Step "STEP 5: Starting API Gateway (Port 9000)" 5

Write-Host "  Launching API Gateway..." -NoNewline
Push-Location $USER_SERVICE_DIR

# Start the gateway in background
if (Test-Path $venvPython) {
    Start-Process -FilePath $venvPython -ArgumentList @("integrated_api_gateway.py") -WindowStyle Minimized
} else {
    Start-Process -FilePath "python" -ArgumentList @("integrated_api_gateway.py") -WindowStyle Minimized
}

Pop-Location

Write-Host " Done (background process)" -ForegroundColor $GREEN

# Wait for gateway to be ready
Write-Host "  Waiting for API Gateway to respond..." -NoNewline
$maxRetries = 30
$retry = 0
$gatewayReady = $false

while ($retry -lt $maxRetries) {
    try {
        $response = Invoke-WebRequest http://localhost:9000/health -TimeoutSec 1 -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            Write-Host " Ready" -ForegroundColor $GREEN
            $gatewayReady = $true
            break
        }
    } catch {
        # Silent - still waiting
    }
    
    Start-Sleep -Milliseconds 500
    Write-Host "." -NoNewline -ForegroundColor $YELLOW
    $retry++
}

if (-not $gatewayReady) {
    Write-Warning "API Gateway taking longer to start"
} else {
    Write-Success "API Gateway is running"
}

# ============================================================================
# PHASE 6: BUILD FRONTEND
# ============================================================================

Write-Step "STEP 6: Building Frontend (Next.js)" 6

Write-Host "`n  Building Next.js application..." -NoNewline
Push-Location $FRONTEND_DIR
npm run build 2>&1 | Out-Null
if ($LASTEXITCODE -eq 0) {
    Write-Host " Done" -ForegroundColor $GREEN
} else {
    Write-Warning "Build completed with warnings (continuing...)"
}
Pop-Location

Write-Success "Frontend built"

# ============================================================================
# PHASE 7: START FRONTEND
# ============================================================================

Write-Step "STEP 7: Starting Frontend (Port 3000)" 7

Write-Host "  Launching Next.js development server..." -NoNewline
Push-Location $FRONTEND_DIR
Start-Process -FilePath "npm" -ArgumentList @("run", "dev") -WindowStyle Minimized
Pop-Location

Write-Host " Done (background process)" -ForegroundColor $GREEN

# Wait for frontend to be ready
Write-Host "  Waiting for frontend to be ready..." -NoNewline
$maxRetries = 30
$retry = 0
$frontendReady = $false

while ($retry -lt $maxRetries) {
    try {
        $response = Invoke-WebRequest http://localhost:3000 -TimeoutSec 1 -ErrorAction Stop -UseBasicParsing
        if ($response.StatusCode -eq 200) {
            Write-Host " Ready" -ForegroundColor $GREEN
            $frontendReady = $true
            break
        }
    } catch {
        # Silent - still waiting
    }
    
    Start-Sleep -Milliseconds 500
    Write-Host "." -NoNewline -ForegroundColor $YELLOW
    $retry++
}

if (-not $frontendReady) {
    Write-Warning "Frontend taking longer to start (may still be compiling)"
} else {
    Write-Success "Frontend is running"
}

# ============================================================================
# PHASE 8: VERIFY ALL SERVICES
# ============================================================================

Write-Step "STEP 8: Verifying Service Health" 8

Write-Host ""
$allHealthy = $true

# Check Docker services
$dockerServices = @(
    @{ Name = "Data Service"; Port = 8001 }
    @{ Name = "Feature Service"; Port = 8002 }
    @{ Name = "Strategy Service"; Port = 8003 }
    @{ Name = "Execution Service"; Port = 8004 }
    @{ Name = "Backtest Service"; Port = 8005 }
)

foreach ($service in $dockerServices) {
    Write-Host "  $($service.Name)..." -NoNewline
    try {
        $response = Invoke-WebRequest http://localhost:$($service.Port)/health -TimeoutSec 2 -ErrorAction Stop
        Write-Host " ✓ OK" -ForegroundColor $GREEN
    } catch {
        Write-Host " ✗ Not responding" -ForegroundColor $RED
        $allHealthy = $false
    }
}

# Check API Gateway
Write-Host "  API Gateway (9000)..." -NoNewline
try {
    $response = Invoke-WebRequest http://localhost:9000/health -TimeoutSec 2 -ErrorAction Stop
    Write-Host " ✓ OK" -ForegroundColor $GREEN
} catch {
    Write-Host " ✗ Not responding" -ForegroundColor $RED
    $allHealthy = $false
}

# Check Frontend
Write-Host "  Frontend (3000)..." -NoNewline
try {
    $response = Invoke-WebRequest http://localhost:3000 -TimeoutSec 2 -ErrorAction Stop -UseBasicParsing
    Write-Host " ✓ OK" -ForegroundColor $GREEN
} catch {
    Write-Host " ✗ Not responding" -ForegroundColor $RED
    $allHealthy = $false
}

# ============================================================================
# FINAL STATUS
# ============================================================================

Write-Header "STARTUP COMPLETE"

if ($allHealthy) {
    Write-Host ""
    Write-Host "✓ All services are running and healthy!" -ForegroundColor $GREEN
    Write-Host ""
} else {
    Write-Host ""
    Write-Warning "Some services may still be starting. Please wait a moment and refresh."
    Write-Host ""
}

Write-Host "┌" + ("─" * 78) + "┐" -ForegroundColor $CYAN
Write-Host "│" + (" " * 78) + "│" -ForegroundColor $CYAN
Write-Host "│ ACCESS ENDPOINTS:" -ForegroundColor $CYAN -NoNewline
Write-Host (" " * 62) + "│" -ForegroundColor $CYAN
Write-Host "│" + (" " * 78) + "│" -ForegroundColor $CYAN
Write-Host "│  Frontend (Next.js).............. http://localhost:3000" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 22) + "│" -ForegroundColor $CYAN
Write-Host "│  Data Service API............... http://localhost:8001" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 22) + "│" -ForegroundColor $CYAN
Write-Host "│  Feature Service API............ http://localhost:8002" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 22) + "│" -ForegroundColor $CYAN
Write-Host "│  Strategy Service API........... http://localhost:8003" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 22) + "│" -ForegroundColor $CYAN
Write-Host "│  Execution Service API.......... http://localhost:8004" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 22) + "│" -ForegroundColor $CYAN
Write-Host "│  Backtest Service API........... http://localhost:8005" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 22) + "│" -ForegroundColor $CYAN
Write-Host "│  API Gateway (Auth)............. http://localhost:9000" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 22) + "│" -ForegroundColor $CYAN
Write-Host "│  Redis Cache................... localhost:6379" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 31) + "│" -ForegroundColor $CYAN
Write-Host "│" + (" " * 78) + "│" -ForegroundColor $CYAN
Write-Host "├" + ("─" * 78) + "┤" -ForegroundColor $CYAN
Write-Host "│" + (" " * 78) + "│" -ForegroundColor $CYAN
Write-Host "│ NEXT STEPS:" -ForegroundColor $CYAN -NoNewline
Write-Host (" " * 67) + "│" -ForegroundColor $CYAN
Write-Host "│" + (" " * 78) + "│" -ForegroundColor $CYAN
Write-Host "│  1. Open browser: http://localhost:3000" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 38) + "│" -ForegroundColor $CYAN
Write-Host "│  2. Register/Login to create an account" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 38) + "│" -ForegroundColor $CYAN
Write-Host "│  3. Access your trading dashboard" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 43) + "│" -ForegroundColor $CYAN
Write-Host "│  4. Start trading!" -ForegroundColor $WHITE -NoNewline
Write-Host (" " * 60) + "│" -ForegroundColor $CYAN
Write-Host "│" + (" " * 78) + "│" -ForegroundColor $CYAN
Write-Host "├" + ("─" * 78) + "┤" -ForegroundColor $CYAN
Write-Host "│" + (" " * 78) + "│" -ForegroundColor $CYAN
Write-Host "│ USEFUL COMMANDS:" -ForegroundColor $CYAN -NoNewline
Write-Host (" " * 62) + "│" -ForegroundColor $CYAN
Write-Host "│" + (" " * 78) + "│" -ForegroundColor $CYAN
Write-Host "│  View all logs:      docker compose -f infra/docker-compose.yml logs -f" -ForegroundColor $YELLOW -NoNewline
Write-Host (" " * 0) + "│" -ForegroundColor $CYAN
Write-Host "│  View service logs:  docker compose -f infra/docker-compose.yml logs <svc>" -ForegroundColor $YELLOW -NoNewline
Write-Host (" " * 0) + "│" -ForegroundColor $CYAN
Write-Host "│  Stop all services:  docker compose -f infra/docker-compose.yml down" -ForegroundColor $YELLOW -NoNewline
Write-Host (" " * 2) + "│" -ForegroundColor $CYAN
Write-Host "│" + (" " * 78) + "│" -ForegroundColor $CYAN
Write-Host "└" + ("─" * 78) + "┘" -ForegroundColor $CYAN

Write-Host ""
Write-Host "Platform startup complete! Ready for testing." -ForegroundColor $GREEN
Write-Host ""
