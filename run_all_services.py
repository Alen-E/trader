#!/usr/bin/env python3
"""
Master integration and startup script for AI_trader2 platform
Handles all services: Phase 0, Data, Feature, Strategy, Risk, Execution, Health
"""

import subprocess
import time
import sys
import os
import signal
import json
from pathlib import Path
from typing import List, Dict, Tuple
import requests
from datetime import datetime

# Configuration
WORKSPACE_ROOT = Path(__file__).parent
PYTHON_EXE = str(WORKSPACE_ROOT / ".venv" / "Scripts" / "python.exe")
SERVICES_DIR = WORKSPACE_ROOT / "services"
PHASE0_DIR = WORKSPACE_ROOT / "phase0_platform"

# Service configurations: (name, directory, port, startup_command)
SERVICES = {
    "phase0": {
        "dir": PHASE0_DIR,
        "port": 8000,
        "cmd": [PYTHON_EXE, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"],
        "health_url": "http://localhost:8000/health"
    },
    "data": {
        "dir": SERVICES_DIR / "data_service",
        "port": 8001,
        "cmd": [PYTHON_EXE, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"],
        "health_url": "http://localhost:8001/health"
    },
    "feature": {
        "dir": SERVICES_DIR / "feature_service",
        "port": 8002,
        "cmd": [PYTHON_EXE, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8002"],
        "health_url": "http://localhost:8002/health"
    },
    "strategy": {
        "dir": SERVICES_DIR / "strategy_service",
        "port": 8003,
        "cmd": [PYTHON_EXE, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8003"],
        "health_url": "http://localhost:8003/health"
    },
    "risk": {
        "dir": SERVICES_DIR / "risk_service",
        "port": 8004,
        "cmd": [PYTHON_EXE, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8004"],
        "health_url": "http://localhost:8004/health"
    },
    "execution": {
        "dir": SERVICES_DIR / "execution_service",
        "port": 8005,
        "cmd": [PYTHON_EXE, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8005"],
        "health_url": "http://localhost:8005/health"
    },
    "health": {
        "dir": SERVICES_DIR / "health_service",
        "port": 8006,
        "cmd": [PYTHON_EXE, "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8006"],
        "health_url": "http://localhost:8006/health"
    },
}

class ServiceManager:
    """Manages multiple services startup and monitoring"""
    
    def __init__(self):
        self.processes: Dict[str, subprocess.Popen] = {}
        self.service_health: Dict[str, bool] = {}
        self.startup_times: Dict[str, float] = {}
        
    def log(self, service: str, message: str, level: str = "INFO"):
        """Log with timestamp and service name"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] [{service:12}] {level:8} | {message}")
    
    def check_health(self, service: str) -> bool:
        """Check if a service is healthy"""
        try:
            url = SERVICES[service]["health_url"]
            response = requests.get(url, timeout=2)
            return response.status_code == 200
        except Exception as e:
            return False
    
    def wait_for_service(self, service: str, timeout: int = 30) -> bool:
        """Wait for a service to become healthy"""
        start_time = time.time()
        while time.time() - start_time < timeout:
            if self.check_health(service):
                elapsed = time.time() - start_time
                self.startup_times[service] = elapsed
                self.log(service, f"✓ Service healthy (startup: {elapsed:.2f}s)", "SUCCESS")
                return True
            time.sleep(0.5)
        
        self.log(service, f"✗ Failed to become healthy after {timeout}s", "ERROR")
        return False
    
    def start_service(self, service: str, wait_healthy: bool = True) -> bool:
        """Start a single service"""
        self.log(service, f"Starting service...", "INFO")
        
        service_config = SERVICES[service]
        service_dir = service_config["dir"]
        
        if not service_dir.exists():
            self.log(service, f"Service directory not found: {service_dir}", "ERROR")
            return False
        
        try:
            # Change to service directory and start
            process = subprocess.Popen(
                service_config["cmd"],
                cwd=str(service_dir),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                creationflags=subprocess.CREATE_NEW_CONSOLE if sys.platform == "win32" else 0
            )
            
            self.processes[service] = process
            self.log(service, f"Process started (PID: {process.pid})", "INFO")
            
            # Wait for service to be healthy
            if wait_healthy:
                if self.wait_for_service(service):
                    self.service_health[service] = True
                    return True
                else:
                    self.log(service, "Failed health check", "ERROR")
                    return False
            else:
                time.sleep(1)
                self.service_health[service] = True
                return True
                
        except Exception as e:
            self.log(service, f"Failed to start: {str(e)}", "ERROR")
            return False
    
    def stop_service(self, service: str):
        """Stop a single service"""
        if service in self.processes:
            process = self.processes[service]
            try:
                process.terminate()
                process.wait(timeout=5)
                self.log(service, "Service stopped", "INFO")
            except subprocess.TimeoutExpired:
                process.kill()
                self.log(service, "Service killed", "WARNING")
            except Exception as e:
                self.log(service, f"Error stopping: {str(e)}", "ERROR")
    
    def start_all_services(self, services: List[str] = None) -> bool:
        """Start all services"""
        if services is None:
            services = list(SERVICES.keys())
        
        print("\n" + "="*80)
        print("STARTING AI_TRADER2 PLATFORM SERVICES")
        print("="*80 + "\n")
        
        all_started = True
        for service in services:
            if not self.start_service(service):
                all_started = False
            time.sleep(1)  # Stagger starts
        
        return all_started
    
    def stop_all_services(self):
        """Stop all services"""
        print("\n" + "="*80)
        print("STOPPING ALL SERVICES")
        print("="*80 + "\n")
        
        for service in list(self.processes.keys()):
            self.stop_service(service)
    
    def health_report(self) -> Dict[str, Dict]:
        """Generate health report for all services"""
        report = {
            "timestamp": datetime.now().isoformat(),
            "services": {}
        }
        
        for service in SERVICES.keys():
            health = self.check_health(service)
            report["services"][service] = {
                "healthy": health,
                "port": SERVICES[service]["port"],
                "startup_time_sec": self.startup_times.get(service, None),
                "url": f"http://localhost:{SERVICES[service]['port']}"
            }
        
        return report
    
    def print_summary(self):
        """Print startup summary"""
        report = self.health_report()
        
        print("\n" + "="*80)
        print("PLATFORM STATUS SUMMARY")
        print("="*80 + "\n")
        
        healthy_count = 0
        for service, info in report["services"].items():
            status = "✓ HEALTHY" if info["healthy"] else "✗ OFFLINE"
            startup_time = f"({info['startup_time_sec']:.2f}s)" if info['startup_time_sec'] else ""
            print(f"  {service:12} | Port {info['port']} | {status} {startup_time}")
            if info["healthy"]:
                healthy_count += 1
        
        print(f"\n  Total: {healthy_count}/{len(SERVICES)} services healthy")
        print("\n" + "="*80 + "\n")
        
        return healthy_count == len(SERVICES)

def main():
    """Main entry point"""
    manager = ServiceManager()
    
    # Ensure venv exists
    if not Path(PYTHON_EXE).exists():
        print(f"ERROR: Python executable not found: {PYTHON_EXE}")
        print("Please run: python -m venv .venv")
        sys.exit(1)
    
    # Parse arguments
    services_to_start = sys.argv[1:] if len(sys.argv) > 1 else list(SERVICES.keys())
    
    # Validate service names
    for service in services_to_start:
        if service not in SERVICES:
            print(f"ERROR: Unknown service: {service}")
            print(f"Available: {', '.join(SERVICES.keys())}")
            sys.exit(1)
    
    try:
        # Start services
        all_started = manager.start_all_services(services_to_start)
        
        # Print summary
        all_healthy = manager.print_summary()
        
        if not all_healthy:
            print("WARNING: Some services failed to start or are unhealthy")
            print("Check logs in the service windows for more details")
            print("\nHowever, services will continue running...\n")
        
        # Keep running until interrupted
        print("Services are running. Press Ctrl+C to stop...\n")
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\n\nShutdown signal received...")
        manager.stop_all_services()
        print("All services stopped")
        sys.exit(0)

if __name__ == "__main__":
    main()
