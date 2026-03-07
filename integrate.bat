@echo off
REM ============================================
REM AI Trader Platform - Integrated Startup
REM ============================================
REM This script manages the complete platform:
REM - Frontend (Port 3000)
REM - API Gateway (Port 9000)  
REM - 13 Backend Microservices
REM ============================================

setlocal enabledelayedexpansion

cls
echo.
echo ============================================
echo   AI Trader Platform - Integrated System
echo ============================================
echo.

if "%1"=="" goto :start_all
if "%1"=="down" goto :stop_all
if "%1"=="status" goto :status
if "%1"=="logs" goto :logs
if "%1"=="browser" goto :open_browser
if "%1"=="restart" goto :restart_all
goto :usage

:start_all
echo.
echo [1/3] Starting API Infrastructure Layer...
echo ========================================
docker compose up -d health_service user_service 2>&1 | findstr /C:"Running" /C:"healthy"

timeout /t 10 /nobreak

echo.
echo [2/3] Starting Core Backend Services...
echo ========================================
docker compose up -d data_service wallet_service accounting_service feature_service strategy_service execution_service risk_service audit_service notification_service fee_service backtest_service 2>&1 | findstr /C:"Running" /C:"healthy"

timeout /t 15 /nobreak

echo.
echo [3/3] Starting Frontend and API Gateway...
echo ========================================
docker compose up -d api_gateway frontend 2>&1 | findstr /C:"Running" /C:"healthy"

timeout /t 10 /nobreak

echo.
echo ========================================
echo   Platform Status
echo ========================================
docker compose ps

echo.
echo ========================================
echo   Integration Complete!
echo ========================================
echo.
echo Web Frontend:    http://localhost:3000
echo API Gateway:     http://localhost:9000
echo.
echo Backend Services:
echo   User Service:         http://localhost:8000
echo   Wallet Service:       http://localhost:8001
echo   Data Service:         http://localhost:8002
echo   Feature Service:      http://localhost:8003
echo   Strategy Service:     http://localhost:8004
echo   Execution Service:    http://localhost:8005
echo   Risk Service:         http://localhost:8006
echo   Accounting Service:   http://localhost:8008
echo   Fee Service:          http://localhost:8009
echo   Audit Service:        http://localhost:8010
echo   Health Service:       http://localhost:8011
echo   Backtest Service:     http://localhost:8012
echo   Notification Service: http://localhost:8015
echo.
echo Access the platform:
echo   start http://localhost:3000
echo.
echo Stop the platform:
echo   run: integrate.bat down
echo.
echo View logs:
echo   run: integrate.bat logs frontend
echo.
goto :end

:stop_all
echo.
echo Stopping all services...
docker compose down
echo All services stopped.
goto :end

:status
echo.
echo ========================================
echo Platform Status
echo ========================================
docker compose ps
echo.
docker compose ps -a | find /C "/"
echo.
goto :end

:logs
if "%2"=="" (
    docker compose logs --tail=50 -f
) else (
    docker compose logs --tail=50 -f %2
)
goto :end

:open_browser
echo.
echo Opening browser to http://localhost:3000...
start http://localhost:3000
goto :end

:restart_all
echo.
echo Restarting platform...
docker compose down
timeout /t 3 /nobreak
cls
goto :start_all

:usage
echo.
echo Usage: integrate.bat [command]
echo.
echo Commands:
echo   (no args)  Start complete integrated platform
echo   down       Stop all services
echo   status     Show service status
echo   logs       Show logs (add service name for specific)
echo   browser    Open frontend in default browser
echo   restart    Full platform restart
echo.
echo Examples:
echo   integrate.bat              - Start everything
echo   integrate.bat down         - Stop all services
echo   integrate.bat status       - Show status
echo   integrate.bat logs frontend - View frontend logs
echo   integrate.bat browser      - Open UI in browser
echo.
goto :end

:end
