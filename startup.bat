@echo off
REM AI Trader Platform - Startup Script
REM This script starts all 12 microservices

setlocal enabledelayedexpansion

if "%1"=="" goto :start_all
if "%1"=="down" goto :stop_all
if "%1"=="status" goto :status
if "%1"=="logs" goto :logs
goto :usage

:start_all
echo.
echo ========================================
echo Starting AI Trader Platform (Full)
echo ========================================
echo.

echo Starting core services...
docker compose up -d user_service wallet_service data_service health_service

echo Waiting 10 seconds for core services...
timeout /t 10 /nobreak

echo Starting trading services...
docker compose up -d feature_service strategy_service execution_service risk_service

echo Waiting 10 seconds...
timeout /t 10 /nobreak

echo Starting financial services...
docker compose up -d accounting_service fee_service audit_service

echo Starting analysis services...
docker compose up -d backtest_service notification_service

echo.
echo Waiting for all services to become healthy...
timeout /t 15 /nobreak

echo.
echo ========================================
echo Service Status
echo ========================================
docker compose ps
echo.

echo ========================================
echo AI Trader Platform is Running!
echo ========================================
echo.
echo Access Services:
echo   User Service:        http://localhost:8000
echo   Wallet Service:      http://localhost:8001
echo   Data Service:        http://localhost:8002
echo   Feature Service:     http://localhost:8003
echo   Strategy Service:    http://localhost:8004
echo   Execution Service:   http://localhost:8005
echo   Risk Service:        http://localhost:8006
echo   Accounting Service:  http://localhost:8008
echo   Fee Service:         http://localhost:8009
echo   Audit Service:       http://localhost:8010
echo   Health Service:      http://localhost:8011
echo   Backtest Service:    http://localhost:8012
echo   Notification Service: http://localhost:8015
echo.
echo View logs:
echo   docker compose logs -f [service_name]
echo.
echo Stop platform:
echo   startup.bat down
echo.
goto :end

:stop_all
echo.
echo ========================================
echo Stopping AI Trader Platform
echo ========================================
echo.
docker compose stop
docker compose down
echo.
echo Platform stopped.
echo.
goto :end

:status
echo.
echo ========================================
echo Platform Status
echo ========================================
echo.
docker compose ps
echo.
goto :end

:logs
echo.
echo ========================================
echo Recent Service Logs
echo ========================================
echo.
if "%2"=="" (
    docker compose logs --tail=20
) else (
    docker compose logs %2 --tail=20
)
echo.
goto :end

:usage
echo.
echo Usage: startup.bat [command]
echo.
echo Commands:
echo   (no args)  Start all services (full platform)
echo   down       Stop all services
echo   status     Show service status
echo   logs       Show recent logs
echo.
goto :end

:end
