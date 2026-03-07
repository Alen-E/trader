#!/usr/bin/env python3
"""
Complete Service Manager - Start and monitor all AI Trader services
"""

import subprocess
import time
import sys
import os
import signal
import json
import requests
from pathlib import Path
from typing import Dict, List, Tuple
from datetime import datetime
import threading

WORKSPACE_ROOT = Path(__file__).parent
PYTHON_EXE = str(WORKSPACE_ROOT / ".venv" / "Scripts" / "python.exe")
SERVICES_DIR = WORKSPACE_ROOT / "services"

# Service configurations: (name, directory, port, startup_order)
SERVICES: Dict[str, Dict] = {
    "health_service": {
        "dir": SERVICES_DIR / "health_service",
        "port": 8010,
        "url": "http://localhost:8010/health",
        "order": 1
    },
    "data_service": {
        "dir": SERVICES_DIR / "data_service",
        "port": 8000,
        "url": "http://localhost:8000/health",
        "order": 2
    },
    "feature_service": {
        "dir": SERVICES_DIR / "feature_service",
        "port": 8500,
        "url": "http://localhost:8500/health",
        "order": 3
    },
    "strategy_service": {
        "dir": SERVICES_DIR / "strategy_service",
        "port": 8001,
        "url": "http://localhost:8001/health",
        "order": 4
    },
    "risk_service": {
        "dir": SERVICES_DIR / "risk_service",
        "port": 8011,
        "url": "http://localhost:8011/health",
        "order": 5
    },
    "execution_service": {
        "dir": SERVICES_DIR / "execution_service",
        "port": 8002,
        "url": "http://localhost:8002/health",
        "order": 6
    },
    "wallet_service": {
        "dir": SERVICES_DIR / "wallet_service",
        "port": 8003,
        "url": "http://localhost:8003/health",
        "order": 7
    },
    "user_service": {
        "dir": SERVICES_DIR / "user_service",
        "port": 8004,
        "url": "http://localhost:8004/health",
        "order": 8
    },
    "notification_service": {
        "dir": SERVICES_DIR / "notification_service",
        "port": 8005,
        "url": "http://localhost:8005/health",
        "order": 9
    },
}

class ServiceManager:
    def __init__(self):
        self.processes: Dict[str, subprocess.Popen] = {}
        self.service_health: Dict[str, bool] = {}
        self.startup_times: Dict[str, float] = {}
        self.errors: List[str] = []
    
    def log(self, service: str, message: str, level: str = "INFO"):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [{service:20}] {level:8} | {message}")
    
    def check_health(self, service: str) -> bool:
        """Check if a service is healthy"""
        try:
            url = SERVICES[service]["url"]
            response = requests.get(url, timeout=2)
            return response.status_code == 200
        except Exception:
            return False
    
    def wait_for_service(self, service: str, timeout: int = 30) -> bool:
        """Wait for a service to become healthy"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.check_health(service):
                elapsed = time.time() - start_time
                self.startup_times[service] = elapsed
                self.log(service, f"✓ Healthy ({elapsed:.2f}s)", "SUCCESS")
                return True
            time.sleep(0.5)
        return False
    
    def start_service(self, name: str) -> bool:
        """Start a single service"""
        config = SERVICES[name]
        self.log(name, "Starting...", "INFO")
        
        try:
            cmd = [
                PYTHON_EXE, "-m", "uvicorn", "app.main:app",
                "--host", "0.0.0.0",
                "--port", str(config["port"])
            ]
            
            process = subprocess.Popen(
                cmd,
                cwd=str(config["dir"]),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            self.processes[name] = process
            
            # Wait a bit then check if it's still running
            time.sleep(1)
            if process.poll() is not None:
                _, stderr = process.communicate()
                self.log(name, f"✗ Failed to start: {stderr[:100]}", "ERROR")
                self.errors.append(f"{name}: {stderr[:100]}")
                return False
            
            # Wait for health check
            if self.wait_for_service(name):
                self.service_health[name] = True
                return True
            else:
                self.log(name, "✗ Health check failed", "WARN")
                return False
                
        except Exception as e:
            self.log(name, f"✗ Error: {str(e)}", "ERROR")
            self.errors.append(f"{name}: {str(e)}")
            return False
    
    def start_all_services(self):
        """Start all services in order"""
        self.log("MAIN", "=" * 60, "INFO")
        self.log("MAIN", "AI TRADER PLATFORM - SERVICE MANAGER", "INFO")
        self.log("MAIN", "=" * 60, "INFO")
        
        # Sort services by startup order
        sorted_services = sorted(SERVICES.items(), key=lambda x: x[1]["order"])
        
        success_count = 0
        for name, _ in sorted_services:
            if self.start_service(name):
                success_count += 1
            time.sleep(1)  # Stagger startup
        
        self.log("MAIN", "=" * 60, "INFO")
        self.log("MAIN", f"Startup Complete: {success_count}/{len(SERVICES)} services running", "SUCCESS")
        self.log("MAIN", "=" * 60, "INFO")
        
        return success_count == len(SERVICES)
    
    def status_report(self):
        """Print status report"""
        self.log("MAIN", "\nService Status Report", "INFO")
        for name in sorted(SERVICES.keys()):
            if name in self.processes:
                running = self.processes[name].poll() is None
                status = "RUNNING" if running else "STOPPED"
                startup_time = f"({self.startup_times[name]:.2f}s)" if name in self.startup_times else ""
                self.log("STATUS", f"{name:30} {status:10} {startup_time}", "INFO")
        
        if self.errors:
            self.log("MAIN", "\nErrors encountered:", "ERROR")
            for error in self.errors:
                self.log("ERROR", error, "ERROR")
    
    def save_report(self):
        """Save startup report to file"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "services_running": len([p for p in self.processes.values() if p.poll() is None]),
            "services_total": len(SERVICES),
            "startup_times": self.startup_times,
            "errors": self.errors,
            "service_ports": {name: config["port"] for name, config in SERVICES.items()},
            "service_urls": {name: config["url"] for name, config in SERVICES.items()}
        }
        
        report_file = WORKSPACE_ROOT / "service_startup_report.json"
        with open(report_file, "w") as f:
            json.dump(report, f, indent=2)
        
        self.log("MAIN", f"Report saved to: {report_file}", "INFO")
    
    def shutdown_all(self):
        """Gracefully shutdown all services"""
        self.log("MAIN", "Shutting down services...", "INFO")
        for name, process in self.processes.items():
            try:
                process.terminate()
                process.wait(timeout=5)
                self.log(name, "Stopped", "INFO")
            except Exception as e:
                self.log(name, f"Error stopping: {e}", "ERROR")

def main():
    manager = ServiceManager()
    
    try:
        # Start all services
        success = manager.start_all_services()
        
        # Print status
        manager.status_report()
        
        # Save report
        manager.save_report()
        
        if success:
            manager.log("MAIN", "\n✓ ALL SERVICES STARTED SUCCESSFULLY", "SUCCESS")
            manager.log("MAIN", "Services are running. Press Ctrl+C to stop.", "INFO")
            # Keep running
            try:
                while True:
                    time.sleep(1)
            except KeyboardInterrupt:
                manager.log("MAIN", "Received shutdown signal", "INFO")
        else:
            manager.log("MAIN", "\n✗ SOME SERVICES FAILED TO START", "ERROR")
            return 1
        
    except Exception as e:
        manager.log("MAIN", f"Fatal error: {e}", "ERROR")
        return 1
    finally:
        manager.shutdown_all()
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
