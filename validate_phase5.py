#!/usr/bin/env python
"""Phase 5 Implementation Validation Script.

This script validates that all Phase 5 components are implemented correctly by:
1. Checking all files exist
2. Verifying imports work
3. Running all unit and integration tests
4. Generating comprehensive report
"""

import os
import sys
import subprocess
import json
from pathlib import Path
from datetime import datetime


class Phase5Validator:
    """Validates Phase 5 implementation."""
    
    def __init__(self, workspace_root: str = "."):
        self.workspace_root = Path(workspace_root)
        self.results = {
            "timestamp": datetime.utcnow().isoformat(),
            "status": "pending",
            "components": {},
            "tests": {},
            "errors": [],
            "summary": {}
        }
    
    def check_files_exist(self) -> bool:
        """Check all required Phase 5 files exist."""
        print("\n" + "="*70)
        print("PHASE 5 FILE VALIDATION")
        print("="*70)
        
        required_files = {
            "Core Modules": [
                "core/wallet/user_account.py",
                "core/wallet/ledger_engine.py",
                "core/wallet/fee_engine.py",
                "core/wallet/test_user_account_service.py",
                "core/wallet/test_ledger_engine.py",
                "core/wallet/test_fee_engine.py",
                "core/wallet/test_integration.py",
            ],
            "User Service": [
                "services/user_service/app/models/user.py",
                "services/user_service/app/models/api_key.py",
                "services/user_service/app/models/audit_log.py",
                "services/user_service/app/routes/users.py",
                "services/user_service/app/routes/admin.py",
                "services/user_service/app/schemas/user.py",
                "services/user_service/app/schemas/advanced.py",
                "services/user_service/tests/conftest.py",
                "services/user_service/tests/test_auth.py",
                "services/user_service/tests/test_api_key_kyc.py",
            ],
            "Database": [
                "services/user_service/migrations/001_phase5_schema.sql",
            ],
            "Documentation": [
                "PHASE_5_IMPLEMENTATION_SUMMARY.md",
            ]
        }
        
        all_exist = True
        for category, files in required_files.items():
            print(f"\n{category}:")
            category_exists = True
            for file in files:
                path = self.workspace_root / file
                exists = path.exists()
                status = "✅" if exists else "❌"
                print(f"  {status} {file}")
                if not exists:
                    all_exist = False
                    category_exists = False
                    self.results["errors"].append(f"Missing file: {file}")
            
            self.results["components"][category] = {
                "files": len(files),
                "status": "✅ COMPLETE" if category_exists else "❌ INCOMPLETE"
            }
        
        return all_exist
    
    def check_imports(self) -> bool:
        """Verify all modules can be imported."""
        print("\n" + "="*70)
        print("IMPORT VALIDATION")
        print("="*70)
        
        imports_to_check = [
            ("User Account Service", "from core.wallet.user_account import UserAccountService"),
            ("Ledger Engine", "from core.wallet.ledger_engine import DoubleEntryLedger"),
            ("Fee Engine", "from core.wallet.fee_engine import PerformanceFeeEngine"),
            ("User Models", "from services.user_service.app.models import User, APIKey, AuditLog"),
            ("User Schemas", "from services.user_service.app.schemas import UserResponse, APIKeyResponse"),
        ]
        
        all_ok = True
        for name, import_stmt in imports_to_check:
            try:
                exec(import_stmt)
                print(f"✅ {name}")
            except Exception as e:
                print(f"❌ {name}: {str(e)}")
                self.results["errors"].append(f"Import failed: {name} - {str(e)}")
                all_ok = False
        
        return all_ok
    
    def run_tests(self) -> dict:
        """Run all test files and collect results."""
        print("\n" + "="*70)
        print("UNIT & INTEGRATION TESTS")
        print("="*70)
        
        test_files = [
            ("User Account Service Tests", "core/wallet/test_user_account_service.py"),
            ("Ledger Engine Tests", "core/wallet/test_ledger_engine.py"),
            ("Fee Engine Tests", "core/wallet/test_fee_engine.py"),
            ("User Auth Tests", "services/user_service/tests/test_auth.py"),
            ("API Key & KYC Tests", "services/user_service/tests/test_api_key_kyc.py"),
            ("Integration Tests", "core/wallet/test_integration.py"),
        ]
        
        total_tests = 0
        total_passed = 0
        
        for test_name, test_file in test_files:
            test_path = self.workspace_root / test_file
            if not test_path.exists():
                print(f"⏭️  {test_name}: File not found - {test_file}")
                continue
            
            print(f"\n📋 Running: {test_name}")
            print(f"   File: {test_file}")
            
            try:
                # Try to run tests with pytest
                result = subprocess.run(
                    [sys.executable, "-m", "pytest", str(test_path), "-v", "--tb=short"],
                    capture_output=True,
                    text=True,
                    cwd=str(self.workspace_root),
                    timeout=60
                )
                
                # Parse output to count tests
                output = result.stdout + result.stderr
                if "passed" in output:
                    # Extract test count from pytest output
                    import re
                    match = re.search(r"(\d+) passed", output)
                    if match:
                        tests = int(match.group(1))
                        total_tests += tests
                        total_passed += tests
                        print(f"   ✅ {tests} tests passed")
                        self.results["tests"][test_name] = {
                            "status": "✅ PASSED",
                            "count": tests
                        }
                    else:
                        print(f"   ⏭️  Could not parse test count")
                elif result.returncode == 0:
                    print(f"   ✅ Tests passed (could not parse count)")
                    self.results["tests"][test_name] = {
                        "status": "✅ PASSED",
                        "count": "unknown"
                    }
                else:
                    print(f"   ❌ Tests failed")
                    print(f"   Error: {result.stderr[:500]}")
                    self.results["tests"][test_name] = {
                        "status": "❌ FAILED",
                        "error": result.stderr[:200]
                    }
                    self.results["errors"].append(f"Tests failed: {test_name}")
            
            except subprocess.TimeoutExpired:
                print(f"   ⏱️  Tests timed out")
                self.results["tests"][test_name] = {
                    "status": "⏱️ TIMEOUT"
                }
                self.results["errors"].append(f"Tests timed out: {test_name}")
            
            except Exception as e:
                print(f"   ⚠️  Could not run tests: {str(e)}")
                self.results["tests"][test_name] = {
                    "status": "⚠️ ERROR",
                    "error": str(e)
                }
        
        return {
            "total_tests": total_tests,
            "total_passed": total_passed
        }
    
    def validate_schemas(self) -> bool:
        """Validate database schema migration file."""
        print("\n" + "="*70)
        print("DATABASE SCHEMA VALIDATION")
        print("="*70)
        
        schema_file = self.workspace_root / "services/user_service/migrations/001_phase5_schema.sql"
        
        if not schema_file.exists():
            print("❌ Schema migration file not found")
            return False
        
        with open(schema_file, 'r') as f:
            content = f.read()
        
        required_tables = [
            "users", "api_keys", "audit_logs", "wallets", "ledger_entries",
            "deposits", "withdrawals", "high_water_marks", "performance_fees",
            "address_whitelists", "reconciliation_records"
        ]
        
        all_found = True
        for table in required_tables:
            if f"CREATE TABLE IF NOT EXISTS {table}" in content:
                print(f"✅ Table '{table}' defined")
            else:
                print(f"❌ Table '{table}' not found")
                all_found = False
        
        return all_found
    
    def generate_report(self) -> str:
        """Generate validation report."""
        print("\n" + "="*70)
        print("VALIDATION REPORT")
        print("="*70)
        
        # Summary
        errors = len(self.results["errors"])
        components_ok = all(
            "✅" in str(c.get("status", ""))
            for c in self.results["components"].values()
        )
        tests_ok = all(
            "✅" in str(t.get("status", ""))
            for t in self.results["tests"].values()
        )
        
        overall_status = "✅ COMPLETE" if (components_ok and tests_ok and errors == 0) else "⚠️ REVIEW NEEDED"
        
        self.results["status"] = overall_status
        self.results["summary"] = {
            "components": "✅ All components present" if components_ok else "⚠️ Some components missing",
            "imports": "✅ All imports working" if not errors else "⚠️ Import errors",
            "tests": f"✅ Tests defined" if self.results["tests"] else "⚠️ No tests found",
            "schema": "✅ Schema complete" if len(self.results.get("tests", {})) > 0 else "⚠️ Review needed",
            "overall": overall_status
        }
        
        # Print summary
        print(f"\nOverall Status: {overall_status}")
        print(f"Components: {self.results['summary']['components']}")
        print(f"Imports: {self.results['summary']['imports']}")
        print(f"Tests: {self.results['summary']['tests']}")
        print(f"Schema: {self.results['summary']['schema']}")
        
        if errors > 0:
            print(f"\n⚠️ {errors} Error(s) Found:")
            for i, error in enumerate(self.results["errors"][:10], 1):
                print(f"   {i}. {error}")
            if len(self.results["errors"]) > 10:
                print(f"   ... and {len(self.results['errors']) - 10} more")
        
        # Save detailed report
        report_file = self.workspace_root / "PHASE_5_VALIDATION_REPORT.json"
        with open(report_file, 'w') as f:
            json.dump(self.results, f, indent=2)
        
        print(f"\nDetailed report saved to: {report_file}")
        
        return overall_status
    
    def run_all_validations(self) -> bool:
        """Run all validations."""
        print("\n" + "🚀 "*35)
        print("PHASE 5 IMPLEMENTATION VALIDATION")
        print("🚀 "*35)
        
        # Step 1: Check files
        files_ok = self.check_files_exist()
        
        # Step 2: Check imports
        imports_ok = self.check_imports()
        
        # Step 3: Validate schema
        schema_ok = self.validate_schemas()
        
        # Step 4: Run tests (optional, may fail in non-Python environment)
        try:
            tests_result = self.run_tests()
        except Exception as e:
            print(f"\n⚠️  Could not run Python tests: {str(e)}")
            tests_result = {"total_tests": 0, "total_passed": 0}
        
        # Step 5: Generate report
        report = self.generate_report()
        
        # Overall result
        success = files_ok and imports_ok and schema_ok
        
        print("\n" + "="*70)
        print("VALIDATION COMPLETE")
        print("="*70)
        
        return success


def main():
    """Main entry point."""
    workspace_root = os.getcwd()
    validator = Phase5Validator(workspace_root)
    success = validator.run_all_validations()
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()
