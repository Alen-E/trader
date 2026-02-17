#!/usr/bin/env python3
"""CI Deployment Gate - Validates chaos test results before allowing deployment.

This script is the HARD DEPLOYMENT BLOCKER.

Rules:
1. Runs all chaos tests
2. Parses chaos_test_report.json
3. BLOCKS deployment if:
   - Any CRITICAL invariant fails
   - Idempotency violation detected
   - Risk bypass detected
4. Requires manual override only by SRE/Principal Engineer

Exit codes:
  0 = All tests passed, deployment allowed
  1 = Tests failed, deployment BLOCKED
  2 = Invalid configuration
"""

import sys
import json
import subprocess
from pathlib import Path
from typing import Tuple, List
from datetime import datetime


class ChaosDeploymentGate:
    """Enforces chaos testing as mandatory deployment gate."""
    
    # Critical violations that block deployment
    BLOCKING_VIOLATIONS = {
        "CRITICAL: Idempotency violation",
        "CRITICAL: Risk bypass",
        "CRITICAL: Capital loss detected",
        "CRITICAL: Fund freeze failure",
    }
    
    def __init__(self, chaos_tests_dir: str, report_path: str):
        """Initialize deployment gate.
        
        Args:
            chaos_tests_dir: Directory containing chaos tests
            report_path: Path to write chaos_test_report.json
        """
        self.chaos_tests_dir = Path(chaos_tests_dir)
        self.report_path = Path(report_path)
        self.timestamp = datetime.utcnow().isoformat()
    
    def run_chaos_tests(self) -> Tuple[int, str]:
        """Run all chaos tests.
        
        Returns:
            Tuple of (return_code, output)
        """
        print("=" * 80)
        print("🔥 CHAOS DEPLOYMENT GATE - Running Chaos Tests")
        print("=" * 80)
        print(f"Timestamp: {self.timestamp}")
        print(f"Tests directory: {self.chaos_tests_dir}")
        print()
        
        # Run pytest on chaos tests
        cmd = [
            "python", "-m", "pytest",
            str(self.chaos_tests_dir),
            "-v",
            "--tb=short",
            "--capture=no"
        ]
        
        print(f"Command: {' '.join(cmd)}")
        print()
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout
            )
            return result.returncode, result.stdout + result.stderr
        except subprocess.TimeoutExpired:
            return 1, "ERROR: Chaos tests timed out (>600s)"
        except Exception as e:
            return 2, f"ERROR: Failed to run tests: {e}"
    
    def parse_report(self) -> dict:
        """Parse chaos test report.
        
        Returns:
            Report dict, or empty dict if not found
        """
        if not self.report_path.exists():
            print(f"⚠ Report not found at {self.report_path}")
            return {}
        
        try:
            with open(self.report_path) as f:
                report = json.load(f)
            return report
        except Exception as e:
            print(f"ERROR: Failed to parse report: {e}")
            return {}
    
    def check_invariants(self, report: dict) -> Tuple[bool, List[str]]:
        """Check for blocking violations in report.
        
        Args:
            report: Parsed chaos test report
            
        Returns:
            Tuple of (all_passed, list_of_violations)
        """
        violations = []
        
        if not report:
            return False, ["No report found"]
        
        # Check overall pass/fail
        total_scenarios = report.get("total_scenarios", 0)
        failed_scenarios = report.get("failed", 0)
        
        if failed_scenarios > 0:
            print(f"❌ {failed_scenarios}/{total_scenarios} scenarios FAILED")
        else:
            print(f"✅ All {total_scenarios}/{total_scenarios} scenarios PASSED")
        
        # Check each scenario for blocking violations
        for scenario in report.get("scenarios", []):
            scenario_name = scenario.get("name", "unknown")
            violations_in_scenario = scenario.get("violations", [])
            
            for violation in violations_in_scenario:
                # Check if violation is in blocking list
                for blocking_pattern in self.BLOCKING_VIOLATIONS:
                    if blocking_pattern in violation:
                        violations.append(
                            f"BLOCKED: {scenario_name} - {violation}"
                        )
        
        # Check for idempotency violations specifically
        scenario_results = {s["name"]: s for s in report.get("scenarios", [])}
        
        if "execution_duplicate_fill" in scenario_results:
            scenario = scenario_results["execution_duplicate_fill"]
            if scenario.get("violations"):
                violations.append(
                    f"CRITICAL: Idempotency test failed - {scenario['violations']}"
                )
        
        return len(violations) == 0, violations
    
    def format_report(self, passed: bool, violations: List[str]) -> str:
        """Format deployment gate report.
        
        Args:
            passed: Whether all checks passed
            violations: List of violations found
            
        Returns:
            Formatted report string
        """
        lines = []
        lines.append("")
        lines.append("=" * 80)
        
        if passed:
            lines.append("✅ DEPLOYMENT GATE: PASS")
            lines.append("🚀 Deployment is ALLOWED")
        else:
            lines.append("❌ DEPLOYMENT GATE: BLOCK")
            lines.append("🛑 Deployment is BLOCKED")
            lines.append("")
            lines.append("Violations:")
            for v in violations:
                lines.append(f"  - {v}")
        
        lines.append("=" * 80)
        lines.append("")
        
        return "\n".join(lines)
    
    def gate(self) -> int:
        """Run deployment gate.
        
        Returns:
            0 if deployment allowed, 1 if blocked, 2 if error
        """
        # Run chaos tests
        test_return_code, test_output = self.run_chaos_tests()
        
        print()
        print("Chaos test output:")
        print(test_output[-500:] if len(test_output) > 500 else test_output)
        print()
        
        # Parse report
        report = self.parse_report()
        
        # Check invariants
        passed, violations = self.check_invariants(report)
        
        # Format and print report
        report_text = self.format_report(passed, violations)
        print(report_text)
        
        # Determine exit code
        if not passed or test_return_code != 0:
            print("📋 Deployment blocked by chaos gate")
            print()
            print("To override (SRE/Principal Engineer only):")
            print("  export CHAOS_GATE_OVERRIDE=true")
            print("  ./deploy.sh")
            return 1
        
        print("📋 All chaos tests passed - deployment approved")
        return 0


def main():
    """Main entry point."""
    import os
    
    # Check for override
    if os.getenv("CHAOS_GATE_OVERRIDE") == "true":
        print("⚠️  WARNING: CHAOS_GATE_OVERRIDE=true - Deployment allowed despite failures")
        print("This should only be used by SRE/Principal Engineer in emergencies")
        return 0
    
    # Determine paths
    chaos_dir = os.getenv(
        "CHAOS_TESTS_DIR",
        "chaos"
    )
    report_file = os.getenv(
        "CHAOS_REPORT_PATH",
        "chaos_test_report.json"
    )
    
    # Run gate
    gate = ChaosDeploymentGate(chaos_dir, report_file)
    return gate.gate()


if __name__ == "__main__":
    sys.exit(main())
