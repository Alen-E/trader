@echo off
REM Run all services for integration testing

SET PYTHON=C:\Users\HP\Desktop\x\ai_trader2\.venv\Scripts\python.exe
SET VENV_PYTHON=%PYTHON%

echo Starting Notification Service on port 8015...
start "Notification Service" %VENV_PYTHON% -m uvicorn services.notification_service.app.main:app --host 0.0.0.0 --port 8015

timeout /t 2

echo All services started. Check console windows for status.
echo.
echo Services:
echo - Notification Service: http://localhost:8015/health
pause
