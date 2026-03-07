#!/usr/bin/env python
"""Audit all services for production readiness."""

import os
from pathlib import Path
import json

services_dir = Path(r'c:\Users\HP\Desktop\x\ai_trader2\services')

# Get all service directories
services = {}
for item in services_dir.iterdir():
    if item.is_dir() and not item.name.startswith('__'):
        # Check for main.py in multiple locations
        has_main = (item / 'app' / 'main.py').exists() or (item / 'main.py').exists() or (item / 'app.py').exists()
        
        # Check for database in multiple locations
        has_database = (item / 'app' / 'database.py').exists() or (item / 'database.py').exists() or (item / 'app' / 'db' / 'database.py').exists()
        
        # Check for routes in multiple locations
        has_routes = ((item / 'app' / 'routes.py').exists() or 
                      (item / 'app' / 'routes').is_dir() or
                      (item / 'app' / 'api').is_dir() or
                      (item / 'routes.py').exists())
        
        services[item.name] = {
                'path': str(item),
                'has_app': (item / 'app').exists(),
                'has_main': has_main,
                'has_database': has_database,
                'has_dockerfile': (item / 'Dockerfile').exists(),
                'has_requirements': (item / 'requirements.txt').exists(),
                'has_routes': has_routes,
                'has_models': (item / 'app' / 'models').is_dir() or (item / 'app' / 'models.py').exists() or (item / 'models.py').exists(),
                'has_schemas': (item / 'app' / 'schemas').is_dir() or (item / 'app' / 'schemas.py').exists() or (item / 'schemas.py').exists(),
                'has_tests': (item / 'tests').is_dir() or len(list(item.glob('test_*.py'))) > 0,
                'has_readme': (item / 'README.md').exists(),
                'structure': 'full_service' if (item / 'app').exists() or has_main else 'module_only'
            }

# Analyze and print
print("\n" + "="*100)
print("SERVICE IMPLEMENTATION ANALYSIS".center(100))
print("="*100)

full_services = []
incomplete_services = []
modules = []

for service_name in sorted(services.keys()):
    if service_name.startswith('__') or service_name == '__pycache__':
        continue
    
    info = services[service_name]
    
    if info['structure'] == 'module_only':
        modules.append(service_name)
        continue
    
    # Check completeness
    required_items = [
        ('main', info['has_main']),
        ('database', info['has_database']),
        ('routes', info['has_routes']),
        ('dockerfile', info['has_dockerfile']),
        ('requirements', info['has_requirements']),
    ]
    
    missing = [item[0] for item in required_items if not item[1]]
    has_all = len(missing) == 0
    
    if has_all:
        full_services.append(service_name)
        status = "[OK] COMPLETE"
    else:
        incomplete_services.append((service_name, missing))
        status = f"[INCOMPLETE] missing: {','.join(missing)}"
    
    print(f"{service_name:40} {status:50}", end="")
    
    # Show what it has
    components = []
    if info['has_models']: components.append('models')
    if info['has_schemas']: components.append('schemas')
    if info['has_tests']: components.append('tests')
    if info['has_readme']: components.append('readme')
    
    if components:
        print(f" [also has: {','.join(components)}]")
    else:
        print()

print("\n" + "="*100)
print("SUMMARY".center(100))
print("="*100)
print(f"Complete Services (all required components):   {len(full_services)}")
print(f"Incomplete Services (missing components):      {len(incomplete_services)}")
print(f"Module/Utility Directories:                    {len(modules)}")
print(f"Total Directories:                             {len(services)}")

if incomplete_services:
    print("\nINCOMPLETE SERVICES REQUIRING WORK:")
    print("-" * 100)
    for service_name, missing in incomplete_services:
        print(f"  • {service_name:40} missing: {', '.join(missing)}")

if modules:
    print("\nMODULE/UTILITY DIRECTORIES (not full services):")
    print("-" * 100)
    for mod in modules:
        print(f"  • {mod}")

print("\n" + "="*100)
