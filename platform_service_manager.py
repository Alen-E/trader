#!/usr/bin/env python3
"""Platform Service Manager - Start and monitor all microservices."""

import os
import sys
import time
import logging
import subprocess
import requests
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple
import signal
import atexit

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - [%(levelname)s] - %(message)s'
)
logger = logging.getLogger(__name__)

WORKSPACE_ROOT = Path(__file__).parent
SERVICES_DIR = WORKSPACE_ROOT / 'services'

# Service configuration: (port, requirements_file)
SERVICES_CONFIG = {
    'user_service': {'port': 8010},
    'wallet_service': {'port': 8011},
    'accounting_service': {'port': 8012},
    'fee_service': {'port': 8013},
    'risk_service': {'port': 8014},
    'notification_service': {'port': 8015},
    'audit_service': {'port': 8016},
    'execution_service': {'port': 8017},
    'strategy_service': {'port': 8020},
    'data_service': {'port': 8021},
    'feature_service': {'port': 8022},
    'backtest_service': {'port': 8023},
}

# Track running processes
running_processes: Dict[str, subprocess.Popen] = {}
service_status: Dict[str, str] = {}

def signal_handler(signum, frame):
    """Handle signals."""
    logger.info("\nInterrupt received. Cleaning up services...") 
    cleanup()
    sys.exit(0)

def cleanup():
    """Cleanup running processes."""
    logger.info("="*60)
    logger.info("SHUTTING DOWN SERVICES")
    logger.info("="*60)
    
    for service_name in list(running_processes.keys()):
        try:
            process = running_processes[service_name]
            logger.info(f"Stopping {service_name}...")
            process.terminate()
            
            # Wait for clean shutdown
            try:
                process.wait(timeout=5)
                logger.info(f"✓ {service_name} stopped")
            except subprocess.TimeoutExpired:
                logger.warning(f"Force killing {service_name}...")
                process.kill()
                process.wait()
        except Exception as e:
            logger.warning(f"Error stopping {service_name}: {e}")

def wait_for_service(port: int, timeout: int = 30) -> bool:
    """Wait for service to respond to health check."""
    start_time = time.time()
    while time.time() - start_time < timeout:
        try:
            response = requests.get(f'http://localhost:{port}/health', timeout=2)
            if response.status_code == 200:
                logger.debug(f"Service on port {port} is healthy")
                return True
        except requests.exceptions.ConnectionError:
            time.sleep(0.5)
        except Exception as e:
            logger.debug(f"Health check error: {e}")
            time.sleep(0.5)
    
    logger.warning(f"Service on port {port} did not respond after {timeout}s")
    return False

def start_service(service_name: str, config: Dict) -> bool:
    """Start a single service."""
    try:
        service_dir = SERVICES_DIR / service_name
        port = config['port']
        
        logger.info(f"Starting {service_name} on port {port}...")
        
        # Prepare command
        cmd = [
            sys.executable,
            '-m', 'uvicorn',
            'app.main:app',
            '--host', '0.0.0.0',
            '--port', str(port),
            '--log-level', 'info'
        ]
        
        # Start process
        process = subprocess.Popen(
            cmd,
            cwd=str(service_dir),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1  # Line buffering
        )
        
        running_processes[service_name] = process
        
        # Wait for service to be ready
        if wait_for_service(port, timeout=30):
            logger.info(f"✓ {service_name} started successfully")
            service_status[service_name] = 'RUNNING'
            return True
        else:
            logger.warning(f"⚠ {service_name} may not be fully ready")
            service_status[service_name] = 'UNCERTAIN'
            # Keep it running even if health check fails
            return True
    
    except Exception as e:
        logger.error(f"✗ Failed to start {service_name}: {e}")
        service_status[service_name] = 'FAILED'
        return False

def check_all_health() -> Tuple[int, int]:
    """Check health of all services."""
    logger.info("\n" + "="*60)
    logger.info("HEALTH CHECK")
    logger.info("="*60)
    
    healthy = 0
    unhealthy = 0
    
    for service_name, config in SERVICES_CONFIG.items():
        try:
            response = requests.get(
                f'http://localhost:{config["port"]}/health',
                timeout=5
            )
            
            if response.status_code == 200:
                logger.info(f"✓ {service_name:30s} HEALTHY")
                healthy += 1
            else:
                logger.warning(f"⚠ {service_name:30s} UNHEALTHY (status {response.status_code})")
                unhealthy += 1
        
        except requests.exceptions.ConnectionError:
            logger.warning(f"⚠ {service_name:30s} CONNECTION REFUSED")
            unhealthy += 1
        except Exception as e:
            logger.warning(f"⚠ {service_name:30s} ERROR ({str(e)[:40]})")
            unhealthy += 1
    
    logger.info(f"\nHealth Summary: {healthy} healthy, {unhealthy} unhealthy")
    return healthy, unhealthy

def start_all_services() -> bool:
    """Start all services."""
    logger.info("="*60)
    logger.info("STARTING MICROSERVICES")
    logger.info("="*60)
    logger.info(f"Total services to start: {len(SERVICES_CONFIG)}\n")
    
    success_count = 0
    failed_count = 0
    
    for service_name, config in SERVICES_CONFIG.items():
        if start_service(service_name, config):
            success_count += 1
        else:
            failed_count += 1
        
        # Stagger startup to avoid resource contention
        time.sleep(2)
    
    logger.info(f"\nStartup Summary:")
    logger.info(f"  ✓ Started: {success_count}/{len(SERVICES_CONFIG)}")
    logger.info(f"  ✗ Failed: {failed_count}/{len(SERVICES_CONFIG)}")
    
    return failed_count == 0

def print_status_report():
    """Print comprehensive status report."""
    logger.info("\n" + "="*60)
    logger.info("PLATFORM STATUS REPORT")
    logger.info("="*60)
    logger.info(f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    logger.info("Service Status:")
    for service_name in sorted(SERVICES_CONFIG.keys()):
        status = service_status.get(service_name, 'UNKNOWN')
        symbol = '✓' if status == 'RUNNING' else '⚠' if status == 'UNCERTAIN' else '✗'
        logger.info(f"  {symbol} {service_name:30s} {status}")
    
    running_count = sum(1 for s in service_status.values() if s == 'RUNNING')
    uncertain_count = sum(1 for s in service_status.values() if s == 'UNCERTAIN')
    failed_count = sum(1 for s in service_status.values() if s == 'FAILED')
    
    logger.info(f"\nSummary:")
    logger.info(f"  ✓ Running: {running_count}")
    logger.info(f"  ⚠ Uncertain: {uncertain_count}")
    logger.info(f"  ✗ Failed: {failed_count}")
    logger.info(f"  Total: {len(SERVICES_CONFIG)}")

def main():
    """Main execution."""
    logger.info("="*60)
    logger.info("AI TRADER MICROSERVICE PLATFORM")
    logger.info("="*60)
    logger.info(f"Starting at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
    
    # Setup signal handlers
    signal.signal(signal.SIGINT, signal_handler)
    atexit.register(cleanup)
    
    try:
        # Start all services
        all_started = start_all_services()
        
        # Give services time to fully initialize
        logger.info("\nWaiting for services to fully initialize...")
        time.sleep(5)
        
        # Check health
        healthy, unhealthy = check_all_health()
        
        # Print status report
        print_status_report()
        
        # Keep services running
        logger.info("\n" + "="*60)
        logger.info("SERVICES RUNNING")
        logger.info("="*60)
        logger.info("Press Ctrl+C to stop all services\n")
        
        # Monitor services
        while True:
            time.sleep(30)
            
            # Check if any processes have died
            for service_name, process in list(running_processes.items()):
                if process.poll() is not None:  # Process terminated
                    logger.warning(f"⚠ {service_name} has stopped (exit code: {process.returncode})")
                    del running_processes[service_name]
                    service_status[service_name] = 'STOPPED'
    
    except KeyboardInterrupt:
        logger.info("\nKeyboard interrupt received")
    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        logger.info(f"\nEnded at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

if __name__ == '__main__':
    main()
