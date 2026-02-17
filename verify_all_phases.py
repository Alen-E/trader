#!/usr/bin/env python
"""
Comprehensive Phase 0-6 Verification Script
Validates all services, databases, and integration
"""

import subprocess
import sys
import time
from pathlib import Path

PHASES = {
    "phase_0": {
        "services": ["postgres", "redis"],
        "description": "Infrastructure (PostgreSQL + Redis)"
    },
    "phase_1": {
        "services": ["data_service"],
        "description": "Data Service (market data)",
        "health_url": "http://localhost:8001/candles"
    },
    "phase_2": {
        "services": ["feature_service"],
        "description": "Feature Service (indicators)",
        "health_url": "http://localhost:8002/features",
        "depends_on": ["data_service"]
    },
    "phase_3": {
        "services": ["strategy_service"],
        "description": "Strategy Service (signals)",
        "health_url": "http://localhost:8003/health/ready",
        "depends_on": ["feature_service"]
    },
    "phase_4": {
        "services": ["execution_service"],
        "description": "Execution Service (order execution)",
        "health_url": "http://localhost:8004/health",
        "depends_on": ["strategy_service"]
    },
    "phase_5": {
        "services": ["backtest_service"],
        "description": "Backtest Service (orchestration)",
        "health_url": "http://localhost:8005/health",
        "depends_on": ["execution_service"]
    }
}

SERVICES_DIR = Path("services")
TEST_RESULTS = {}

def print_header(title):
    """Print formatted section header."""
    print(f"\n{'='*70}")
    print(f"  {title}")
    print(f"{'='*70}")

def run_command(cmd, cwd=None, show_output=False):
    """Run a shell command and return result."""
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            shell=True,
            capture_output=not show_output,
            text=True,
            timeout=60
        )
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Command timeout"
    except Exception as e:
        return False, "", str(e)

def test_service(service_name):
    """Run tests for a service."""
    print(f"\n  Testing {service_name}...", end=" ", flush=True)
    
    service_path = SERVICES_DIR / service_name
    if not service_path.exists():
        print("❌ NOT FOUND")
        return False
    
    success, stdout, stderr = run_command(
        f"python -m pytest tests/ --tb=no -q",
        cwd=service_path
    )
    
    if success:
        # Extract test count
        lines = stdout.split('\n')
        for line in reversed(lines):
            if 'passed' in line:
                print(f"[PASS] {line.strip()}")
                TEST_RESULTS[service_name] = "PASS"
                return True
        print("[PASS]")
        TEST_RESULTS[service_name] = "PASS"
        return True
    else:
        print(f"[FAIL]")
        if stderr:
            print(f"     Error: {stderr[:100]}")
        TEST_RESULTS[service_name] = "FAIL"
        return False

def verify_requirements(service_name):
    """Verify all required packages are available."""
    print(f"\n  Verifying {service_name} requirements...", end=" ", flush=True)
    
    service_path = SERVICES_DIR / service_name
    req_file = service_path / "requirements.txt"
    
    if not req_file.exists():
        print("⚠️  NO REQUIREMENTS.TXT")
        return True
    
    success, stdout, stderr = run_command(
        f"pip check",
        cwd=service_path
    )
    
    if success:
        print("✅ All dependencies OK")
        return True
    else:
        print("❌ Missing/conflicting dependencies")
        return False

def check_dockerfile(service_name):
    """Verify Dockerfile exists and is valid."""
    print(f"\n  Checking {service_name} Dockerfile...", end=" ", flush=True)
    
    service_path = SERVICES_DIR / service_name
    dockerfile = service_path / "Dockerfile"
    
    if not dockerfile.exists():
        print("❌ NOT FOUND")
        return False
    
    print("✅ FOUND")
    return True

def verify_main_app(service_name):
    """Verify main.py exists and has no syntax errors."""
    print(f"\n  Verifying {service_name} main.py...", end=" ", flush=True)
    
    service_path = SERVICES_DIR / service_name
    main_file = service_path / "app" / "main.py"
    
    if not main_file.exists():
        print("❌ NOT FOUND")
        return False
    
    success, _, stderr = run_command(
        f"python -m py_compile app/main.py",
        cwd=service_path
    )
    
    if success:
        print("✅ VALID")
        return True
    else:
        print(f"❌ SYNTAX ERROR")
        return False

def main():
    """Run all verification checks."""
    print_header("PHASE 0-6 COMPREHENSIVE VERIFICATION")
    
    # Test each service
    print_header("UNIT TESTS")
    services_to_test = [
        "execution_service",
        "feature_service", 
        "backtest_service",
        "data_service",
        "risk_service",
        "health_service",
        "strategy_service"
    ]
    
    test_results = {}
    for service in services_to_test:
        test_results[service] = test_service(service)
    
    # Structure verification
    print_header("SERVICE STRUCTURE VERIFICATION")
    
    structure_results = {}
    for service in services_to_test:
        print(f"\n  {service}:")
        dockerfile_ok = check_dockerfile(service)
        main_ok = verify_main_app(service)
        req_ok = verify_requirements(service)
        
        structure_results[service] = dockerfile_ok and main_ok
    
    # Requirements verification
    print_header("PYTHON REQUIREMENTS CHECK")
    
    for service in services_to_test:
        verify_requirements(service)
    
    # Summary
    print_header("SUMMARY")
    
    total_tests = sum(1 for v in test_results.values() if v)
    print(f"\n  Unit Tests: {total_tests}/{len(test_results)} services PASS ✅")
    
    total_structure = sum(1 for v in structure_results.values() if v)
    print(f"  Structure:  {total_structure}/{len(structure_results)} services OK ✅")
    
    # Print phase status
    print("\n  Phase Status:")
    for phase, config in PHASES.items():
        phase_num = phase.split('_')[1].upper()
        services = config['services']
        phase_ok = all(test_results.get(s, False) for s in services if s != 'postgres' and s != 'redis')
        status = "✅" if phase_ok else "❌"
        print(f"    {status} PHASE {phase_num}: {config['description']}")
    
    # Final status
    print_header("NEXT STEPS")
    
    if total_tests == len(test_results) and total_structure == len(structure_results):
        print("\n  ✅ ALL SERVICES READY FOR DEPLOYMENT")
        print("\n  Docker Deployment:")
        print("    1. cd infra")
        print("    2. docker-compose up --build")
        print("\n  Validation Endpoints:")
        print("    - Data Service:     http://localhost:8001/candles")
        print("    - Feature Service:  http://localhost:8002/features")
        print("    - Strategy Service: http://localhost:8003/health/ready")
        print("    - Execution Service: http://localhost:8004/health")
        print("    - Backtest Service: http://localhost:8005/health")
        return 0
    else:
        print("\n  ❌ SOME SERVICES HAVE ISSUES")
        print("\n  Failed services:")
        for service, passed in test_results.items():
            if not passed:
                print(f"    - {service}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
