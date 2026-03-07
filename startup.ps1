#!/usr/bin/env powershell
# AI Trader Platform - Docker Compose Startup Script
# This script safely starts all 12 microservices with proper dependency ordering

param(
    [switch]$Full = $false,     # Start all services
    [switch]$Core = $false,     # Start only core services (user, wallet, data)
    [switch]$Rebuild = $false,  # Rebuild all images
    [switch]$Clean = $false,    # Remove all stopped containers first
    [switch]$Down = $false      # Stop all services
)

$ErrorActionPreference = "Stop"

function Write-Title {
    param([string]$Title)
    Write-Host ""
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host $Title -ForegroundColor Cyan
    Write-Host "========================================" -ForegroundColor Cyan
    Write-Host ""
}

function Write-Status {
    param([string]$Message, [string]$Color = "Green")
    Write-Host "✓ $Message" -ForegroundColor $Color
}

function Write-Error-Custom {
    param([string]$Message)
    Write-Host "✗ $Message" -ForegroundColor Red
}

# Confirm we're in the right directory
if (-not (Test-Path "docker-compose.yml")) {
    Write-Error-Custom "docker-compose.yml not found. Run from ai_trader2 directory."
    exit 1
}

if ($Down) {
    Write-Title "Stopping AI Trader Platform"
    docker compose down
    Write-Status "Platform stopped"
    exit 0
}

if ($Clean) {
    Write-Title "Cleaning Docker Environment"
    docker container prune -f
    docker image prune -f
    Write-Status "Cleanup complete"
}

Write-Title "Starting AI Trader Platform"
Write-Status "Platform directory: $(Get-Location)"
Write-Status "Docker Compose version: $(docker compose version | Select-Object -First 1)"

# Start core services first
if ($Core -or $Full) {
    Write-Title "Starting Core Services"
    
    Write-Status "Starting User Service (8000)..."
    docker compose up -d user_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Waiting for User Service to be healthy..."
    Start-Sleep -Seconds 5
    
    Write-Status "Starting Wallet Service (8001)..."
    docker compose up -d wallet_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Starting Data Service (8002)..."
    docker compose up -d data_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Starting Health Service (8011)..."
    docker compose up -d health_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Core services started, waiting for health checks..."
    Start-Sleep -Seconds 10
}

if ($Full) {
    Write-Title "Starting Trading Services"
    
    Write-Status "Starting Feature Service (8003)..."
    docker compose up -d feature_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Starting Strategy Service (8004)..."
    docker compose up -d strategy_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Starting Execution Service (8005)..."
    docker compose up -d execution_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Starting Risk Service (8006)..."
    docker compose up -d risk_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Starting Accounting Service (8008)..."
    docker compose up -d accounting_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Starting Fee Service (8009)..."
    docker compose up -d fee_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Starting Audit Service (8010)..."
    docker compose up -d audit_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Starting Backtest Service (8012)..."
    docker compose up -d backtest_service $(if ($Rebuild) { "--build" })
    
    Write-Status "Starting Notification Service (8015)..."
    docker compose up -d notification_service $(if ($Rebuild) { "--build" })
    
    Write-Status "All services started, waiting for health checks..."
    Start-Sleep -Seconds 15
}

# If no flags, start everything
if (-not $Core -and -not $Full) {
    Write-Title "Starting All Services (Full Platform)"
    docker compose up -d $(if ($Rebuild) { "--build" })
    Start-Sleep -Seconds 20
}

# Show status
Write-Title "Service Status"
docker compose ps

# Check health
Write-Title "Health Check Results"
$Services = @(
    @{Name = "User Service"; Port = 8000},
    @{Name = "Wallet Service"; Port = 8001},
    @{Name = "Data Service"; Port = 8002},
    @{Name = "Feature Service"; Port = 8003},
    @{Name = "Strategy Service"; Port = 8004},
    @{Name = "Execution Service"; Port = 8005},
    @{Name = "Risk Service"; Port = 8006},
    @{Name = "Accounting Service"; Port = 8008},
    @{Name = "Fee Service"; Port = 8009},
    @{Name = "Audit Service"; Port = 8010},
    @{Name = "Health Service"; Port = 8011},
    @{Name = "Backtest Service"; Port = 8012},
    @{Name = "Notification Service"; Port = 8015}
)

foreach ($Service in $Services) {
    try {
        $Response = Invoke-WebRequest -Uri "http://localhost:$($Service.Port)/health" -TimeoutSec 2 -ErrorAction SilentlyContinue
        if ($Response.StatusCode -eq 200) {
            Write-Status "$($Service.Name) - OK" "Green"
        } else {
            Write-Status "$($Service.Name) - ERROR" "Yellow"
        }
    } catch {
        Write-Status "$($Service.Name) - Not Available" "Yellow"
    }
}

Write-Title "Platform Ready"
Write-Host @"
AI Trader Platform is running!

Core Services:
  User Service:       http://localhost:8000
  Wallet Service:     http://localhost:8001
  Data Service:       http://localhost:8002
  Health Service:     http://localhost:8011

Trading Services:
  Feature Service:    http://localhost:8003
  Strategy Service:   http://localhost:8004
  Execution Service:  http://localhost:8005
  Risk Service:       http://localhost:8006

Financial Services:
  Accounting Service: http://localhost:8008
  Fee Service:        http://localhost:8009
  Audit Service:      http://localhost:8010

Analysis Services:
  Backtest Service:   http://localhost:8012
  
Support Services:
  Notification Service: http://localhost:8015

Monitor:
  docker compose logs -f [service_name]
  docker compose ps
  
Docs:
  See STARTUP.md for testing endpoints and operations

Stop the platform:
  PowerShell -ExecutionPolicy Bypass -File startup.ps1 -Down
"@ -ForegroundColor Cyan

Write-Status "Initialization complete!"
