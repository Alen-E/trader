# User Service Startup Script
# Starts the User Service on port 8010

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  USER SERVICE STARTUP" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""

# Navigate to user service directory
cd C:\Users\HP\Desktop\x\ai_trader2\services\user_service

# Check if venv exists, create if not
if (!(Test-Path "venv")) {
    Write-Host "Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
}

# Activate venv
Write-Host "Activating virtual environment..." -ForegroundColor Yellow
& .\venv\Scripts\Activate.ps1

# Install/upgrade dependencies
Write-Host "Installing dependencies..." -ForegroundColor Yellow
pip install -q -r requirements.txt

# Create .env if it doesn't exist
if (!(Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
}

# Run the service
Write-Host ""
Write-Host "Starting User Service on port 8010..." -ForegroundColor Green
Write-Host ""

# Start with uvicorn
python -m uvicorn app.main:app `
    --host 0.0.0.0 `
    --port 8010 `
    --reload `
    --log-level info
