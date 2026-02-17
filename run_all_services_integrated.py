"""Run all services together."""

import subprocess
import os
import time
import signal
import sys

# Base directory
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
VENV_PYTHON = os.path.join(BASE_DIR, ".venv", "Scripts", "python.exe")

# Services to start
SERVICES = [
    {
        "name": "User Service",
        "port": 8007,
        "path": "services/user_service",
        "module": "app.main:app"
    },
    {
        "name": "Wallet Service",
        "port": 8008,
        "path": "services/wallet_service",
        "module": "app.main:app"
    },
    {
        "name": "Accounting Service",
        "port": 8009,
        "path": "services/accounting_service",
        "module": "app.main:app"
    },
    {
        "name": "Fee Service",
        "port": 8010,
        "path": "services/fee_service",
        "module": "app.main:app"
    },
    {
        "name": "Risk Service",
        "port": 8011,
        "path": "services/risk_service",
        "module": "app.main:app"
    },
    {
        "name": "Notification Service",
        "port": 8012,
        "path": "services/notification_service",
        "module": "app.main:app"
    },
    {
        "name": "Audit Service",
        "port": 8013,
        "path": "services/audit_service",
        "module": "app.main:app"
    },
    {
        "name": "Strategy Service",
        "port": 8014,
        "path": "services/strategy_service",
        "module": "app.main:app"
    },
]

# Store process handles
processes = {}


def start_service(service):
    """Start a single service."""
    print(f"\n[{service['name']}] Starting on port {service['port']}...")
    
    service_dir = os.path.join(BASE_DIR, service["path"])
    
    if not os.path.exists(service_dir):
        print(f"[{service['name']}] Service directory not found: {service_dir}")
        return False
    
    try:
        # Set environment variables
        env = os.environ.copy()
        env["PYTHONUNBUFFERED"] = "1"
        
        # Start service
        cmd = [
            VENV_PYTHON,
            "-m", "uvicorn",
            service["module"],
            "--host", "0.0.0.0",
            "--port", str(service["port"])
        ]
        
        process = subprocess.Popen(
            cmd,
            cwd=service_dir,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True
        )
        
        processes[service["name"]] = process
        print(f"[{service['name']}] Started with PID {process.pid}")
        return True
    
    except Exception as e:
        print(f"[{service['name']}] Failed to start: {str(e)}")
        return False


def main():
    """Start all services."""
    print("=" * 80)
    print("AI TRADER PLATFORM - All Services Startup")
    print("=" * 80)
    
    # Start all services
    for service in SERVICES:
        start_service(service)
        time.sleep(1)  # Stagger starts
    
    print("\n" + "=" * 80)
    print("All services started. Press Ctrl+C to stop.")
    print("=" * 80)
    
    # Monitor services
    try:
        while True:
            time.sleep(1)
            
            # Check if any process died
            for service_name, process in list(processes.items()):
                if process.poll() is not None:
                    print(f"\n[{service_name}] Process died with code {process.returncode}")
    
    except KeyboardInterrupt:
        print("\n\nShutting down services...")
        
        # Kill all processes
        for service_name, process in processes.items():
            try:
                print(f"Stopping {service_name}...")
                process.terminate()
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
        
        print("All services stopped.")
        sys.exit(0)


if __name__ == "__main__":
    main()
