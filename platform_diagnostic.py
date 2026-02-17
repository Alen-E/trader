#!/usr/bin/env python3
"""Platform Diagnostic - Identify and report all platform issues."""

import sys
import os
import traceback
from pathlib import Path
from importlib import import_module

def diagnose_platform():
    """Run comprehensive platform diagnostics."""
    
    print("\n" + "="*80)
    print("PLATFORM COMPREHENSIVE DIAGNOSTIC")
    print("="*80 + "\n")
    
    workspace_root = Path(__file__).parent
    services_dir = workspace_root / 'services'
    
    # Test 1: Check directory structure
    print("[1/5] DIRECTORY STRUCTURE VERIFICATION")
    print("-" * 80)
    
    required_dirs = [
        'services/user_service/app',
        'services/wallet_service/app',
        'services/notification_service/app',
        'services/ai_dataset',
    ]
    
    all_dirs_exist = True
    for dir_path in required_dirs:
        full_path = workspace_root / dir_path
        if full_path.exists():
            print(f"  [OK] {dir_path}")
        else:
            print(f"  [FAIL] {dir_path} - MISSING")
            all_dirs_exist = False
    
    print()
    
    # Test 2: Check critical Python files
    print("[2/5] CRITICAL FILES VERIFICATION")
    print("-" * 80)
    
    critical_files = [
        'services/user_service/app/main.py',
        'services/ai_dataset/dataset_builder.py',
        'services/ai_dataset/ml_training_row.py',
        'test_dataset_builder.py',
        'test_integration_dataset_builder.py',
    ]
    
    all_files_exist = True
    for file_path in critical_files:
        full_path = workspace_root / file_path
        if full_path.exists():
            print(f"  [OK] {file_path}")
        else:
            print(f"  [FAIL] {file_path} - MISSING")
            all_files_exist = False
    
    print()
    
    # Test 3: Check imports in dataset builder components
    print("[3/5] DATASET BUILDER COMPONENT IMPORTS")
    print("-" * 80)
    
    components_to_test = [
        ('services.ai_dataset.ml_training_row', 'MLTrainingRow'),
        ('services.ai_dataset.data_joiners', 'DeterministicJoiner'),
        ('services.ai_dataset.missing_data_handler', 'MissingDataHandler'),
        ('services.ai_dataset.exporters', 'DatasetExporter'),
        ('services.ai_dataset.dataset_builder', 'DatasetBuilder'),
    ]
    
    import_errors = []
    for module_name, class_name in components_to_test:
        try:
            mod = import_module(module_name)
            cls = getattr(mod, class_name)
            print(f"  [OK] {module_name}.{class_name}")
        except Exception as e:
            error_msg = str(e)[:100]
            print(f"  [FAIL] {module_name}.{class_name} - {error_msg}")
            import_errors.append((module_name, class_name, str(e)))
    
    print()
    
    # Test 4: Check service main.py files for syntax errors
    print("[4/5] SERVICE MAIN.PY SYNTAX CHECK")
    print("-" * 80)
    
    services = [
        'user_service',
        'wallet_service',
        'notification_service',
        'accounting_service',
        'audit_service',
    ]
    
    syntax_errors = []
    for service in services:
        main_file = services_dir / service / 'app' / 'main.py'
        if main_file.exists():
            try:
                with open(main_file, 'r') as f:
                    code = f.read()
                compile(code, str(main_file), 'exec')
                print(f"  [OK] {service}/app/main.py")
            except SyntaxError as e:
                error_msg = f"Line {e.lineno}: {e.msg}"
                print(f"  [FAIL] {service}/app/main.py - {error_msg}")
                syntax_errors.append((service, error_msg))
        else:
            print(f"  [MISSING] {service}/app/main.py")
    
    print()
    
    # Test 5: Check dataset builder functions are properly implemented
    print("[5/5] DATASET BUILDER FUNCTION IMPLEMENTATION")
    print("-" * 80)
    
    try:
        from services.ai_dataset.dataset_builder import DatasetBuilder
        import inspect
        
        builder_methods = [
            'add_market_bars',
            'add_indicators',
            'add_strategy_signals',
            'join_all_sources',
            'handle_missing_data',
            'build_training_rows',
            'create_batches',
            'to_dataframe',
            'split_dataset',
            'export_dataset',
        ]
        
        for method_name in builder_methods:
            if hasattr(DatasetBuilder, method_name):
                method = getattr(DatasetBuilder, method_name)
                
                # Check if method is not just a stub
                source = inspect.getsource(method)
                lines = [l.strip() for l in source.split('\n') if l.strip() and not l.strip().startswith('#')]
                
                if len(lines) > 5:  # More than just docstring and pass
                    print(f"  [OK] DatasetBuilder.{method_name} - implemented")
                else:
                    print(f"  [WARN] DatasetBuilder.{method_name} - may be incomplete")
            else:
                print(f"  [FAIL] DatasetBuilder.{method_name} - MISSING")
    
    except Exception as e:
        print(f"  [ERROR] Cannot check DatasetBuilder methods: {str(e)[:100]}")
    
    print("\n" + "="*80)
    print("DIAGNOSTIC SUMMARY")
    print("="*80 + "\n")
    
    issues = []
    
    if not all_dirs_exist:
        issues.append("Missing required directories")
    
    if not all_files_exist:
        issues.append("Missing critical Python files")
        
    if import_errors:
        issues.append(f"{len(import_errors)} import errors in components")
    
    if syntax_errors:
        issues.append(f"{len(syntax_errors)} syntax errors in service files")
    
    if issues:
        print("ISSUES FOUND:")
        for i, issue in enumerate(issues, 1):
            print(f"  {i}. {issue}")
    else:
        print("NO MAJOR ISSUES FOUND - Platform structure appears correct!")
        print("\nAll critical components are in place and importable.")
        print("Platform is ready for testing and operation.")
    
    print("\n" + "="*80 + "\n")
    
    return len(issues) == 0


if __name__ == '__main__':
    success = diagnose_platform()
    sys.exit(0 if success else 1)
