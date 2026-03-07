#!/usr/bin/env pwsh
<#
PHASE 8.8: Complete System Startup Script
Starts all services in order with health checks
#>

param(
    [switch]$BuildNoCache = $false,
    [switch]$Down = $false,
    [switch]$Logs = $false,
    [switch]$Health = $false
)

$ErrorActionPreference = "Stop"
$INFRA_DIR = Split-Path -Parent $MyInvocation.MyCommandPath

function Write-Header {
    param([string]$Text)
    Write-Host ""
    Write-Host "=" * 70 -ForegroundColor Cyan
    Write-Host $Text -ForegroundColor Cyan
    Write-Host "=" * 70 -ForegroundColor Cyan
    Write-Host ""
}

function Write-Success {
    param([string]$Text)
    Write-Host "✓ $Text" -ForegroundColor Green
}

function Write-Error-Custom {
    param([string]$Text)
    Write-Host "✗ $Text" -ForegroundColor Red
}

function Write-Info {
    param([string]$Text)
    Write-Host "ℹ $Text" -ForegroundColor Yellow
}

# Stop services and cleanup
if ($Down) {
    Write-Header "STOPPING ALL SERVICES"
    docker compose -f "$INFRA_DIR/docker-compose-phase8.yml" down -v
    Write-Success "All services stopped"
    exit 0
}

# Show logs
if ($Logs) {
    Write-Header "STREAMING LOGS (Ctrl+C to exit)"
    docker compose -f "$INFRA_DIR/docker-compose-phase8.yml" logs -f
    exit 0
}

# Health check only
if ($Health) {
    Write-Header "CHECKING SERVICE HEALTH"
    
    $services = @(
        @{ name = "API Gateway"; url = "http://localhost:9000/health" }
        @{ name = "Auth Service"; url = "http://localhost:8000/health" }
        @{ name = "User Service"; url = "http://localhost:8001/health" }
        @{ name = "Wallet Service"; url = "http://localhost:8008/health" }
        @{ name = "Strategy Service"; url = "http://localhost:8003/health" }
        @{ name = "Execution Service"; url = "http://localhost:8004/health" }
        @{ name = "Risk Service"; url = "http://localhost:8006/health" }
        @{ name = "Audit Service"; url = "http://localhost:8010/health" }
        @{ name = "Notification Service"; url = "http://localhost:8007/health" }
        @{ name = "Admin Service"; url = "http://localhost:8011/health" }
        @{ name = "Frontend"; url = "http://localhost:3000" }
    )
    
    foreach ($service in $services) {
        try {
            $response = Invoke-WebRequest -Uri $service.url -UseBasicParsing -TimeoutSec 2
            if ($response.StatusCode -eq 200) {
                Write-Success "$($service.name)"
            } else {
                Write-Info "$($service.name) (Status: $($response.StatusCode))"
            }
        } catch {
            Write-Error-Custom "$($service.name) (Not responding)"
        }
    }
    exit 0
}

# Full startup
Write-Header "PHASE 8.8: PRODUCTION SYSTEM STARTUP"
Write-Host "Infra Directory: $INFRA_DIR"
Write-Host ""

# Check prerequisites
Write-Info "Checking prerequisites..."
try {
    $dockerVersion = docker --version
    Write-Success "Docker: $dockerVersion"
    
    $composeVersion = docker compose version
    Write-Success "Docker Compose available"
} catch {
    Write-Error-Custom "Docker or Docker Compose not found"
    exit 1
}

# Load environment
if (Test-Path "$INFRA_DIR/.env") {
    Write-Info "Loading .env file"
    Get-Content "$INFRA_DIR/.env" | foreach {
        if ($_ -NotMatch "^#" -and $_ -NotMatch "^\s*$") {
            $key, $value = $_.Split("=", 2)
            [Environment]::SetEnvironmentVariable($key.Trim(), $value.Trim())
        }
    }
} else {
    Write-Info "No .env file found, using defaults"
}

# Step 1: Cleanup
Write-Header "STEP 1: CLEANUP"
Write-Info "Removing old containers and volumes..."
docker compose -f "$INFRA_DIR/docker-compose-phase8.yml" down --remove-orphans 2>$null
Write-Success "Old containers removed"

# Step 2: Build
Write-Header "STEP 2: BUILD IMAGES"
Write-Info "Building Docker images (this may take a few minutes)..."

if ($BuildNoCache) {
    Write-Info "Building without cache..."
    docker compose -f "$INFRA_DIR/docker-compose-phase8.yml" build --no-cache
} else {
    docker compose -f "$INFRA_DIR/docker-compose-phase8.yml" build
}

if ($LASTEXITCODE -ne 0) {
    Write-Error-Custom "Build failed"
    exit 1
}
Write-Success "All images built"

# Step 3: Start infrastructure
Write-Header "STEP 3: START INFRASTRUCTURE"
Write-Info "Starting PostgreSQL and Redis..."
docker compose -f "$INFRA_DIR/docker-compose-phase8.yml" up -d postgres redis

Write-Info "Waiting for services to be healthy..."
$maxAttempts = 30
$attempt = 0
$postgres_healthy = $false
$redis_healthy = $false

while ($attempt -lt $maxAttempts) {
    $attempt++
    
    # Check PostgreSQL
    try {
        $pgResult = docker exec postgres pg_isready -U postgres -d trading
        if ($LASTEXITCODE -eq 0) {
            $postgres_healthy = $true
        }
    } catch { }
    
    # Check Redis
    try {
        $redisResult = docker exec redis redis-cli ping
        if ($LASTEXITCODE -eq 0) {
            $redis_healthy = $true
        }
    } catch { }
    
    if ($postgres_healthy -and $redis_healthy) {
        Write-Success "PostgreSQL and Redis ready"
        break
    }
    
    Write-Info "Attempt $attempt/$maxAttempts - Waiting for infrastructure..."
    Start-Sleep -Seconds 2
}

if (-not $postgres_healthy) {
    Write-Error-Custom "PostgreSQL failed to become healthy"
    docker compose -f "$INFRA_DIR/docker-compose-phase8.yml" logs postgres
    exit 1
}

if (-not $redis_healthy) {
    Write-Error-Custom "Redis failed to become healthy"
    docker compose -f "$INFRA_DIR/docker-compose-phase8.yml" logs redis
    exit 1
}

# Step 4: Start core services
Write-Header "STEP 4: START CORE SERVICES"
Write-Info "Starting API Gateway, Auth, and User Services..."
docker compose -f "$INFRA_DIR/docker-compose-phase8.yml" up -d api_gateway auth_service user_service

Write-Info "Waiting for core services to be healthy..."
$maxAttempts = 30
$attempt = 0
$gateway_healthy = $false

while ($attempt -lt $maxAttempts) {
    $attempt++
    
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:9000/health" -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) {
            $gateway_healthy = $true
        }
    } catch { }
    
    if ($gateway_healthy) {
        Write-Success "API Gateway and core services healthy"
        break
    }
    
    Write-Info "Attempt $attempt/$maxAttempts - Waiting for services..."
    Start-Sleep -Seconds 2
}

if (-not $gateway_healthy) {
    Write-Error-Custom "API Gateway failed to become healthy"
    docker compose -f "$INFRA_DIR/docker-compose-phase8.yml" logs api_gateway
    exit 1
}

# Step 5: Start all remaining services
Write-Header "STEP 5: START ALL SERVICES"
Write-Info "Starting remaining services..."
docker compose -f "$INFRA_DIR/docker-compose-phase8.yml" up -d

Start-Sleep -Seconds 5

# Step 6: Health check all services
Write-Header "STEP 6: FINAL HEALTH CHECK"
Write-Info "Checking all services..."

$services = @(
    @{ name = "API Gateway"; url = "http://localhost:9000/health"; port = 9000 }
    @{ name = "Auth Service"; url = "http://localhost:8000/health"; port = 8000 }
    @{ name = "User Service"; url = "http://localhost:8001/health"; port = 8001 }
    @{ name = "Wallet Service"; url = "http://localhost:8008/health"; port = 8008 }
    @{ name = "Strategy Service"; url = "http://localhost:8003/health"; port = 8003 }
    @{ name = "Execution Service"; url = "http://localhost:8004/health"; port = 8004 }
    @{ name = "Risk Service"; url = "http://localhost:8006/health"; port = 8006 }
    @{ name = "Audit Service"; url = "http://localhost:8010/health"; port = 8010 }
    @{ name = "Notification Service"; url = "http://localhost:8007/health"; port = 8007 }
    @{ name = "Admin Service"; url = "http://localhost:8011/health"; port = 8011 }
    @{ name = "Frontend"; url = "http://localhost:3000"; port = 3000 }
)

$allHealthy = $true
foreach ($service in $services) {
    try {
        $response = Invoke-WebRequest -Uri $service.url -UseBasicParsing -TimeoutSec 2
        if ($response.StatusCode -eq 200) {
            Write-Success "$($service.name) - http://localhost:$($service.port)"
        } else {
            Write-Info "$($service.name) - Status: $($response.StatusCode)"
        }
    } catch {
        Write-Error-Custom "$($service.name) - Not responding"
        $allHealthy = $false
    }
}

# Final summary
Write-Header "STARTUP SUMMARY"

if ($allHealthy) {
    Write-Success "ALL SERVICES STARTED SUCCESSFULLY!"
    Write-Host ""
    Write-Host "🎉 SYSTEM IS READY FOR TESTING" -ForegroundColor Green
    Write-Host ""
    Write-Host "Access Points:" -ForegroundColor Cyan
    Write-Host "  Frontend:      http://localhost:3000"
    Write-Host "  API Gateway:   http://localhost:9000"
    Write-Host "  Admin Panel:   http://localhost:3000/dashboard/admin"
    Write-Host ""
    Write-Host "Database:" -ForegroundColor Cyan
    Write-Host "  PostgreSQL:    localhost:5432 (postgres/root)"
    Write-Host "  Redis:         localhost:6379"
    Write-Host ""
    Write-Host "Logs:" -ForegroundColor Cyan
    Write-Host "  docker compose -f $INFRA_DIR/docker-compose-phase8.yml logs -f"
    Write-Host ""
    Write-Host "Stop services:" -ForegroundColor Cyan
    Write-Host "  docker compose -f $INFRA_DIR/docker-compose-phase8.yml down"
    Write-Host ""
} else {
    Write-Error-Custom "SOME SERVICES FAILED TO START"
    Write-Host ""
    Write-Host "Troubleshooting:" -ForegroundColor Yellow
    Write-Host "  1. Check Docker daemon is running: docker ps"
    Write-Host "  2. View service logs: docker compose -f $INFRA_DIR/docker-compose-phase8.yml logs"
    Write-Host "  3. Rebuild images: docker compose -f $INFRA_DIR/docker-compose-phase8.yml build --no-cache"
    exit 1
}
