#!/usr/bin/env python3
"""
Quick validation script to ensure all services are ready to run
Run this before starting the complete_service_manager.py
"""

import subprocess
import sys
from pathlib import Path

def check_python_env():
    """Verify Python environment is set up"""
    venv_path = Path(".venv")
    if not venv_path.exists():
        print("✗ Virtual environment not found!")
        return False
    print("✓ Python virtual environment found")
    return True

def check_service_directories():
    """Verify all service directories exist"""
    services = [
        "health_service", "data_service", "feature_service", 
        "strategy_service", "risk_service", "execution_service",
        "wallet_service", "user_service", "notification_service"
    ]
    
    all_exist = True
    for service in services:
        path = Path("services") / service
        if path.exists():
            print(f"✓ {service}")
        else:
            print(f"✗ {service} - NOT FOUND")
            all_exist = False
    
    return all_exist

def check_service_imports():
    """Check all services can import app.main"""
    services = [
        "health_service", "data_service", "feature_service",
        "strategy_service", "risk_service", "execution_service",
        "wallet_service", "user_service", "notification_service"
    ]
    
    all_ok = True
    for service in services:
        path = Path("services") / service
        result = subprocess.run(
            [".venv/Scripts/python.exe", "-c", "from app.main import app"],
            cwd=str(path),
            capture_output=True,
            timeout=5
        )
        if result.returncode == 0:
            print(f"✓ {service:30} - Imports OK")
        else:
            print(f"✗ {service:30} - Import failed")
            all_ok = False
    
    return all_ok

def main():
    print("=" * 60)
    print("AI TRADER PLATFORM - PRE-STARTUP VALIDATION")
    print("=" * 60)
    
    print("\n1. Checking Python environment...")
    if not check_python_env():
        return 1
    
    print("\n2. Checking service directories...")
    if not check_service_directories():
        return 1
    
    print("\n3. Checking service imports...")
    if not check_service_imports():
        return 1
    
    print("\n" + "=" * 60)
    print("✓ ALL CHECKS PASSED - READY TO START SERVICES")
    print("=" * 60)
    print("\nTo start all services, run:")
    print("  python complete_service_manager.py")
    print("\nServices will start on the following ports:")
    print("  health_service:      8010")
    print("  data_service:        8000")
    print("  feature_service:     8500")
    print("  strategy_service:    8001")
    print("  risk_service:        8011")
    print("  execution_service:   8002")
    print("  wallet_service:      8003")
    print("  user_service:        8004")
    print("  notification_service:8005")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
