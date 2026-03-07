# AI Trading Platform - Complete Startup Script
# Starts all critical backend services and frontend

param(
    [switch]$SkipFrontend = $false,
    [switch]$SkipBackend = $false,
    [string]$Environment = "development"
)

$pythonExe = "C:/Users/HP/Desktop/x/ai_trader2/.venv/Scripts/python.exe"
$rootDir = "c:\Users\HP\Desktop\x\ai_trader2"
$servicesDir = "$rootDir\services"

Write-Host "================================================" -ForegroundColor Cyan
Write-Host "AI TRADING PLATFORM - STARTING ALL SERVICES" -ForegroundColor Cyan
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "Environment: $Environment" -ForegroundColor Yellow
Write-Host ""

# List of services to start (in order of dependency)
$services = @(
    @{ name = "user_service"; port = 8007 }
    @{ name = "wallet_service"; port = 8008 }
    @{ name = "accounting_service"; port = 8009 }
    @{ name = "notification_service"; port = 8010 }
    @{ name = "data_service"; port = 8000 }
    @{ name = "strategy_service"; port = 8001 }
    @{ name = "execution_service"; port = 8002 }
    @{ name = "broker_service"; port = 8011 }
    @{ name = "feature_service"; port = 8500 }
)

Write-Host "Starting Backend Services..." -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

if (-not $SkipBackend) {
    foreach ($service in $services) {
        $servicePath = "$servicesDir\$($service.name)"
        $port = $service.port
        
        if (-not (Test-Path "$servicePath\app\main.py")) {
            Write-Host "✗ Skipping $($service.name) - main.py not found" -ForegroundColor Yellow
            continue
        }
        
        Write-Host "Starting $($service.name) on port $port..." -ForegroundColor Green
        
        # Start service in background
        Start-Process -FilePath $pythonExe -ArgumentList "-m uvicorn app.main:app --host 0.0.0.0 --port $port --reload" -WorkingDirectory $servicePath -WindowStyle Minimized
        
        # Wait a moment for service to start
        Start-Sleep -Milliseconds 500
        Write-Host "✓ $($service.name) started" -ForegroundColor Green
    }
    
    Write-Host ""
    Write-Host "Backend services starting..." -ForegroundColor Yellow
    Write-Host "Waiting 5 seconds for services to initialize..." -ForegroundColor Yellow
    Start-Sleep -Seconds 5
}

Write-Host ""
Write-Host "Starting Frontend (Next.js)..." -ForegroundColor Cyan
Write-Host "============================================" -ForegroundColor Cyan

if (-not $SkipFrontend) {
    $frontendPath = "$rootDir\frontend"
    
    if ((Test-Path "$frontendPath\package.json") -and (Test-Path "$frontendPath\node_modules")) {
        Write-Host "Starting Next.js dev server on port 3000..." -ForegroundColor Green
        
        # Start frontend in background
        Start-Process -FilePath "cmd.exe" -ArgumentList "/c cd $frontendPath && npm run dev" -WindowStyle Minimized
        
        Write-Host "✓ Frontend starting" -ForegroundColor Green
        Write-Host ""
        Write-Host "Waiting 10 seconds for frontend initialization..." -ForegroundColor Yellow
        Start-Sleep -Seconds 10
    } else {
        Write-Host "⚠ Frontend dependencies not installed or package.json missing" -ForegroundColor Yellow
        Write-Host "  Run: cd $frontendPath && npm install" -ForegroundColor Yellow
    }
}

Write-Host ""
Write-Host "================================================" -ForegroundColor Cyan
Write-Host "PLATFORM STARTUP COMPLETE!" -ForegroundColor Green
Write-Host "================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Available Endpoints:" -ForegroundColor Cyan
Write-Host "  Frontend:          http://localhost:3000"
Write-Host "  User Service:      http://localhost:8007"
Write-Host "  Wallet Service:    http://localhost:8008"
Write-Host "  Data Service:      http://localhost:8000"
Write-Host "  Strategy Service:  http://localhost:8001"
Write-Host "  Execution Service: http://localhost:8002"
Write-Host "  Broker Service:    http://localhost:8011"
Write-Host ""
Write-Host "API Documentation:" -ForegroundColor Cyan
Write-Host "  http://localhost:8007/docs (User Service Swagger UI)"
Write-Host ""
Write-Host "Press Ctrl+C to stop" -ForegroundColor Yellow
