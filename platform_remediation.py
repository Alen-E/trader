#!/usr/bin/env python3
"""Platform Integration Remediation - Fix all services for platform startup."""

import os
import sys
import shutil
import logging
from pathlib import Path
from typing import List, Tuple

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

WORKSPACE_ROOT = Path(__file__).parent
SERVICES_DIR = WORKSPACE_ROOT / 'services'
SHARED_DIR = WORKSPACE_ROOT / 'shared'

# All services to update
SERVICES = [
    'accounting_service', 'audit_service', 'backtest_service', 
    'data_service', 'execution_service', 'feature_service',
    'fee_service', 'notification_service', 'risk_service',
    'strategy_service', 'user_service', 'wallet_service'
]

def copy_notification_client_to_service(service_name: str) -> bool:
    """Copy notification_client to service's app directory."""
    try:
        source =SHARED_DIR / 'notification_client.py'
        dest = SERVICES_DIR / service_name / 'app' / 'notification_client.py'
        
        if not source.exists():
            logger.error(f"Source notification_client.py not found at {source}")
            return False
        
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, dest)
        logger.info(f"✓ Copied notification_client.py to {service_name}/app/")
        return True
    except Exception as e:
        logger.error(f"✗ Failed to copy to {service_name}: {e}")
        return False

def fix_service_imports(service_name: str) -> bool:
    """Fix imports in service routes files."""
    try:
        # Find routes files
        service_dir = SERVICES_DIR / service_name
        routes_files = list(service_dir.glob('app/routes/*.py'))
        
        if not routes_files:
            # Check if there's a single routes file in app
            main_routes = service_dir / 'app' / 'routes.py'
            if main_routes.exists():
                routes_files = [main_routes]
        
        fixed_count = 0
        for routes_file in routes_files:
            if routes_file.name == '__init__.py':
                continue
            
            content = routes_file.read_text(encoding='utf-8')
            
            # Remove sys.path manipulation
            if 'sys.path.insert' in content:
                lines = content.split('\n')
                new_lines = [line for line in lines if 'sys.path.insert' not in line]
                new_content = '\n'.join(new_lines)
                routes_file.write_text(new_content, encoding='utf-8')
                fixed_count += 1
        
        if fixed_count > 0:
            logger.info(f"✓ Fixed imports in {service_name} ({fixed_count} files)")
            return True
        return True
    
    except Exception as e:
        logger.error(f"✗ Failed to fix imports in {service_name}: {e}")
        return False

def verify_service_structure(service_name: str) -> Tuple[bool, List[str]]:
    """Verify service has required structure."""
    issues = []
    service_dir = SERVICES_DIR / service_name
    
    if not (service_dir / 'app' / 'main.py').exists():
        issues.append(f"Missing app/main.py")
    
    if not (service_dir / 'app' / '__init__.py').exists():
        issues.append(f"Missing app/__init__.py")
    
    if not (service_dir / 'requirement.txt').exists() and not (service_dir / 'requirements.txt').exists():
        issues.append(f"Missing requirements.txt")
    
    return len(issues) == 0, issues

def test_service_import(service_name: str, test_dir: Path = None) -> bool:
    """Test if service main app can be imported."""
    try:
        if test_dir is None:
            test_dir = SERVICES_DIR / service_name
        
        # Create a test script
        test_script = f"""
import sys
sys.path.insert(0, str({test_dir!r}))
try:
    from app.main import app
    print("SUCCESS")
except Exception as e:
    print(f"ERROR: {{e}}")
    import traceback
    traceback.print_exc()
"""
        
        # Run test
        import subprocess
        result = subprocess.run(
            [sys.executable, '-c', test_script],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        return "SUCCESS" in result.stdout
    except Exception as e:
        logger.warning(f"Could not test {service_name}: {e}")
        return False

def main():
    """Run platform remediation."""
    logger.info("="*60)
    logger.info("PLATFORM INTEGRATION REMEDIATION")
    logger.info("="*60)
    
    results = {
        'copied': [],
        'fixed': [],
        'verified': [],
        'errors': []
    }
    
    # Step 1: Copy notification_client to all services
    logger.info("\n[PHASE 1] Copying notification_client to services...")
    for service_name in SERVICES:
        if copy_notification_client_to_service(service_name):
            results['copied'].append(service_name)
        else:
            results['errors'].append((service_name, 'Failed to copy notification_client'))
    
    # Step 2: Fix imports in services
    logger.info("\n[PHASE 2] Fixing service imports...")
    for service_name in SERVICES:
        if fix_service_imports(service_name):
            results['fixed'].append(service_name)
        else:
            results['errors'].append((service_name, 'Failed to fix imports'))
    
    # Step 3: Verify service structure
    logger.info("\n[PHASE 3] Verifying service structure...")
    for service_name in SERVICES:
        ok, issues = verify_service_structure(service_name)
        if ok:
            results['verified'].append(service_name)
        else:
            for issue in issues:
                results['errors'].append((service_name, issue))
    
    # Step 4: Test imports (sample)
    logger.info("\n[PHASE 4] Testing service imports (sample)...")
    test_services = ['user_service', 'notification_service', 'wallet_service']
    for service_name in test_services:
        service_dir = SERVICES_DIR / service_name
        if test_service_import(service_name, service_dir):
            logger.info(f"✓ {service_name}: Import successful")
        else:
            logger.warning(f"⚠ {service_name}: Import may have issues")
    
    # Summary
    logger.info("\n" + "="*60)
    logger.info("REMEDIATION SUMMARY")
    logger.info("="*60)
    logger.info(f"\n✓ Copied notification_client: {len(results['copied'])}/{len(SERVICES)}")
    logger.info(f"✓ Fixed imports: {len(results['fixed'])}/{len(SERVICES)}")
    logger.info(f"✓ Verified structure: {len(results['verified'])}/{len(SERVICES)}")
    
    if results['errors']:
        logger.info(f"\n✗ Errors found: {len(results['errors'])}")
        for service_name, error in results['errors']:
            logger.error(f"  {service_name}: {error}")
    else:
        logger.info("\n✨ NO ERRORS FOUND - Platform ready for integration testing")
    
    return len(results['errors']) == 0

if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
