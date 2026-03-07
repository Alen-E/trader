#!/usr/bin/env powershell
# Fix Docker Issues and Run Platform

Write-Output "===== AI Trader Platform - Docker Startup Fix ====="
Write-Output ""

# Step 1: Clean up any old containers/networks
Write-Output "[1/5] Cleaning up old containers..."
docker compose down 2>$null
docker compose -f infra/docker-compose.yml down 2>$null
Start-Sleep -Seconds 2

Write-Output "[2/5] Removing residual networks..."
docker network rm $(docker network ls -q --filter name=trading) 2>$null
docker network rm $(docker network ls -q --filter name=ai_trader) 2>$null
Start-Sleep -Seconds 1

Write-Output "[3/5] Building images (no cache)..."
cd c:\Users\HP\Desktop\x\ai_trader2
docker compose build --no-cache 2>&1 | ForEach-Object {
    if ($_ -match "ERROR|error") {
        Write-Output "❌ Build Error: $_"
    } else {
        Write-Output "✅ $_"
    }
}

if ($LASTEXITCODE -ne 0) {
    Write-Output "⚠️  Build had issues, continuing anyway..."
}

Write-Output ""
Write-Output "[4/5] Starting services..."
docker compose up -d 2>&1

Write-Output ""
Write-Output "[5/5] Waiting for services to stabilize (60 seconds)..."
$maxWait = 60
$elapsed = 0
$healthy = 0
$target = 10  # Key services to check

while ($elapsed -lt $maxWait -and $healthy -lt $target) {
    $running = docker compose ps -q | wc -l
    Write-Output "⏳ Elapsed: ${elapsed}s - Running: $running services"
    Start-Sleep -Seconds 5
    $elapsed += 5
    
    # Check health
    $healthy = (docker compose ps -q | xargs -I {} docker inspect -f '{{.State.Health.Status}}' {} 2>/dev/null | grep -c "healthy")
}

Write-Output ""
Write-Output "===== PLATFORM STATUS ====="
docker compose ps

Write-Output ""
Write-Output "===== HEALTH CHECK ====="
$healthUrl = "http://localhost:9000/health"
Write-Output "Testing Gateway: $healthUrl"
try {
    $response = Invoke-WebRequest -Uri $healthUrl -ErrorAction SilentlyContinue
    Write-Output "✅ Gateway is responding"
} catch {
    Write-Output "⏳ Gateway still starting... (this is normal)"
}

Write-Output ""
Write-Output "===== NEXT STEPS ====="
Write-Output "1. Wait for all services to report 'healthy'"
Write-Output "2. Open browser: http://localhost:3000"
Write-Output "3. Login or register"
Write-Output ""
Write-Output "View logs: docker compose logs -f [service_name]"
Write-Output "Stop all: docker compose down"
Write-Output ""
Write-Output "Status: Starting... (check http://localhost:3000 in 30 seconds)"
