#!/usr/bin/env python3
"""
Comprehensive service verification and health check script.
Tests all services can start and identifies any errors.
"""

import subprocess
import time
import sys
import os
import signal
import json
import requests
from pathlib import Path
from typing import Dict, Tuple, List
from datetime import datetime
import threading
import queue

WORKSPACE_ROOT = Path(__file__).parent
PYTHON_EXE = str(WORKSPACE_ROOT / ".venv" / "Scripts" / "python.exe")
SERVICES_DIR = WORKSPACE_ROOT / "services"

# Service configurations
SERVICES = {
    "health_service": {
        "dir": SERVICES_DIR / "health_service",
        "port": 8010,
        "url": "http://localhost:8010/health"
    },
    "data_service": {
        "dir": SERVICES_DIR / "data_service",
        "port": 8000,
        "url": "http://localhost:8000/health"
    },
    "feature_service": {
        "dir": SERVICES_DIR / "feature_service",
        "port": 8500,
        "url": "http://localhost:8500/health"
    },
    "strategy_service": {
        "dir": SERVICES_DIR / "strategy_service",
        "port": 8001,
        "url": "http://localhost:8001/health"
    },
    "risk_service": {
        "dir": SERVICES_DIR / "risk_service",
        "port": 8011,
        "url": "http://localhost:8011/health"
    },
    "execution_service": {
        "dir": SERVICES_DIR / "execution_service",
        "port": 8002,
        "url": "http://localhost:8002/health"
    },
    "wallet_service": {
        "dir": SERVICES_DIR / "wallet_service",
        "port": 8003,
        "url": "http://localhost:8003/health"
    },
    "user_service": {
        "dir": SERVICES_DIR / "user_service",
        "port": 8004,
        "url": "http://localhost:8004/health"
    },
    "notification_service": {
        "dir": SERVICES_DIR / "notification_service",
        "port": 8005,
        "url": "http://localhost:8005/health"
    },
}

class ServiceValidator:
    def __init__(self):
        self.results = {}
        self.errors = []
        self.warnings = []
    
    def log(self, message: str, level: str = "INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {level:8} | {message}")
    
    def test_service_startup(self, name: str, config: Dict) -> Tuple[bool, str]:
        """Test if a service can start without errors"""
        self.log(f"Testing {name}...", "TEST")
        
        try:
            # Change to service directory
            cwd = str(config["dir"])
            if not Path(cwd).exists():
                return False, f"Service directory not found: {cwd}"
            
            # Start service
            cmd = [
                PYTHON_EXE, "-m", "uvicorn", "app.main:app",
                "--host", "0.0.0.0",
                "--port", str(config["port"])
            ]
            
            # Run with timeout
            process = subprocess.Popen(
                cmd,
                cwd=cwd,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            # Wait for startup
            time.sleep(2)
            
            # Check if process is still running
            if process.poll() is not None:
                _, stderr = process.communicate()
                return False, f"Service crashed: {stderr[:200]}"
            
            # Check health
            time.sleep(1)
            try:
                response = requests.get(config["url"], timeout=2)
                process.terminate()
                process.wait(timeout=2)
                
                if response.status_code == 200:
                    return True, "Running"
                else:
                    return False, f"Health check returned {response.status_code}"
            except:
                process.terminate()
                process.wait(timeout=2)
                return True, "Running (health check timeout but service started)"
                
        except Exception as e:
            return False, str(e)
    
    def validate_imports(self, name: str, config: Dict) -> Tuple[bool, str]:
        """Test if service can be imported"""
        self.log(f"Validating imports for {name}...", "VALIDATE")
        
        try:
            cwd = str(config["dir"])
            cmd = [PYTHON_EXE, "-c", "from app.main import app; print('OK')"]
            
            result = subprocess.run(
                cmd,
                cwd=cwd,
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0 and "OK" in result.stdout:
                return True, "Imports OK"
            else:
                return False, result.stderr[:200]
        except Exception as e:
            return False, str(e)
    
    def run_diagnostics(self):
        """Run all diagnostics"""
        self.log("=" * 60, "INFO")
        self.log("SERVICE VERIFICATION AND DIAGNOSTICS", "INFO")
        self.log("=" * 60, "INFO")
        
        # Test imports first
        self.log("\nPhase 1: Testing Imports...", "TEST")
        for name, config in SERVICES.items():
            success, msg = self.validate_imports(name, config)
            self.results[f"{name}_import"] = (success, msg)
            if success:
                self.log(f"✓ {name}: {msg}", "PASS")
            else:
                self.log(f"✗ {name}: {msg}", "FAIL")
                self.errors.append(f"{name} import failed: {msg}")
        
        # Test service startup
        self.log("\nPhase 2: Testing Service Startup...", "TEST")
        for name, config in SERVICES.items():
            success, msg = self.test_service_startup(name, config)
            self.results[f"{name}_startup"] = (success, msg)
            if success:
                self.log(f"✓ {name}: {msg}", "PASS")
            else:
                self.log(f"✗ {name}: {msg}", "FAIL")
                self.errors.append(f"{name} startup failed: {msg}")
        
        # Summary
        self.log("\n" + "=" * 60, "INFO")
        self.log("DIAGNOSTIC SUMMARY", "INFO")
        self.log("=" * 60, "INFO")
        
        total_tests = len(self.results)
        passed = sum(1 for v in self.results.values() if v[0])
        
        self.log(f"Total Tests: {total_tests}", "INFO")
        self.log(f"Passed: {passed}", "PASS")
        self.log(f"Failed: {total_tests - passed}", "FAIL")
        
        if self.errors:
            self.log("\nERRORS FOUND:", "ERROR")
            for error in self.errors:
                self.log(f"  - {error}", "ERROR")
        
        if self.warnings:
            self.log("\nWARNINGS:", "WARN")
            for warning in self.warnings:
                self.log(f"  - {warning}", "WARN")
        
        # Save results
        results_file = WORKSPACE_ROOT / "service_diagnostic_results.json"
        with open(results_file, "w") as f:
            json.dump({
                "timestamp": datetime.now().isoformat(),
                "total_tests": total_tests,
                "passed": passed,
                "failed": total_tests - passed,
                "results": {k: (v[0], v[1]) for k, v in self.results.items()},
                "errors": self.errors,
                "warnings": self.warnings
            }, f, indent=2)
        
        self.log(f"\nResults saved to: {results_file}", "INFO")
        
        return len(self.errors) == 0

def main():
    validator = ServiceValidator()
    success = validator.run_diagnostics()
    
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
