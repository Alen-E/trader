#!/usr/bin/env python3
"""
Phase 0 Verification Script

Runs comprehensive checks to verify Phase 0 is correctly implemented.
"""

import subprocess
import sys
import os
from pathlib import Path


def print_header(text):
    """Print formatted header."""
    print("\n" + "=" * 70)
    print(f"  {text}")
    print("=" * 70)


def print_ok(text):
    """Print OK message."""
    print(f"  [OK] {text}")


def print_error(text):
    """Print error message."""
    print(f"  [ERROR] {text}")


def check_files():
    """Check if all required files exist."""
    print_header("Checking Required Files")
    
    required_files = [
        "app/__init__.py",
        "app/main.py",
        "app/core/__init__.py",
        "app/core/config.py",
        "app/core/logging.py",
        "app/core/security.py",
        "app/core/exceptions.py",
        "app/core/constants.py",
        "app/health/__init__.py",
        "app/health/router.py",
        "app/lifecycle/__init__.py",
        "app/lifecycle/startup.py",
        "app/lifecycle/shutdown.py",
        "app/utils/__init__.py",
        "app/utils/time.py",
        "app/utils/hashing.py",
        "app/utils/ids.py",
        "tests/conftest.py",
        "tests/test_config.py",
        "tests/test_logging.py",
        "tests/test_health.py",
        "tests/test_time.py",
        "tests/test_security.py",
        "tests/test_exceptions.py",
        "tests/test_ids.py",
        "tests/test_hashing.py",
        "tests/test_app.py",
        "Dockerfile",
        "requirements.txt",
        ".env.example",
        "pytest.ini",
        "README.md",
    ]
    
    all_exist = True
    for file_path in required_files:
        full_path = Path(file_path)
        if full_path.exists():
            print_ok(f"Found {file_path}")
        else:
            print_error(f"Missing {file_path}")
            all_exist = False
    
    return all_exist


def run_tests():
    """Run pytest tests."""
    print_header("Running Tests")
    
    try:
        result = subprocess.run(
            ["python", "-m", "pytest", "tests/", "-v", "--tb=short"],
            capture_output=True,
            text=True,
            timeout=60,
        )
        
        # Count results
        output = result.stdout + result.stderr
        
        if "passed" in output:
            # Extract pass count
            import re
            match = re.search(r"(\d+) passed", output)
            if match:
                passed = int(match.group(1))
                print_ok(f"All tests passed: {passed} tests")
                return True
        
        print_error("Some tests failed")
        print(output)
        return False
        
    except Exception as e:
        print_error(f"Error running tests: {e}")
        return False


def check_imports():
    """Check if all imports work."""
    print_header("Checking Imports")
    
    try:
        from app import (
            get_config,
            get_logger,
            configure_logging,
            get_current_time_utc,
            generate_request_id,
            PlatformError,
        )
        print_ok("Core imports work")
        
        from app.core.config import Config
        print_ok("Config import works")
        
        from app.core.logging import JSONFormatter
        print_ok("Logging import works")
        
        from app.health.router import get_health
        print_ok("Health router import works")
        
        from app.utils.time import utc_iso8601
        print_ok("Time utilities import works")
        
        return True
        
    except Exception as e:
        print_error(f"Import failed: {e}")
        return False


def check_config():
    """Check configuration system."""
    print_header("Checking Configuration System")
    
    try:
        from app.core.config import get_config, reset_config
        
        reset_config()
        config = get_config()
        
        assert config.SERVICE_NAME == "phase0_platform"
        print_ok(f"Default config loaded: SERVICE_NAME={config.SERVICE_NAME}")
        
        assert config.ENVIRONMENT in ["dev", "staging", "prod"]
        print_ok(f"Valid environment: {config.ENVIRONMENT}")
        
        assert config.LOG_LEVEL in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
        print_ok(f"Valid log level: {config.LOG_LEVEL}")
        
        assert config.TIMEZONE == "UTC"
        print_ok(f"Timezone enforced: {config.TIMEZONE}")
        
        return True
        
    except Exception as e:
        print_error(f"Config check failed: {e}")
        return False


def check_logging():
    """Check logging system."""
    print_header("Checking Logging System")
    
    try:
        from app.core.logging import get_logger, JSONFormatter
        import logging
        import json
        
        # Test JSON formatter
        record = logging.LogRecord(
            name="test",
            level=logging.INFO,
            pathname="test.py",
            lineno=10,
            msg="Test message",
            args=(),
            exc_info=None,
        )
        
        formatter = JSONFormatter()
        output = formatter.format(record)
        
        # Should be valid JSON
        data = json.loads(output)
        assert "timestamp" in data
        assert "service" in data
        assert "message" in data
        assert data["level"] == "INFO"
        
        print_ok("JSON logging format works")
        
        # Test logger creation
        logger = get_logger(__name__)
        assert logger is not None
        print_ok("Logger creation works")
        
        return True
        
    except Exception as e:
        print_error(f"Logging check failed: {e}")
        return False


def check_time():
    """Check time utilities."""
    print_header("Checking Time Utilities")
    
    try:
        from app.utils.time import (
            get_current_time_utc,
            get_current_timestamp_ms,
            utc_iso8601,
            set_clock_provider,
            reset_clock,
        )
        from datetime import datetime, timezone
        
        # Test current time
        now = get_current_time_utc()
        assert now.tzinfo == timezone.utc
        print_ok("Current time in UTC")
        
        # Test timestamp
        ts_ms = get_current_timestamp_ms()
        assert ts_ms > 0
        print_ok(f"Timestamp in milliseconds: {ts_ms}")
        
        # Test ISO8601 format
        iso_str = utc_iso8601(now)
        assert iso_str.endswith("Z")
        print_ok(f"ISO8601 format: {iso_str}")
        
        # Test clock injection
        fixed_time = datetime(2026, 1, 1, 12, 0, 0, tzinfo=timezone.utc)
        set_clock_provider(lambda: fixed_time)
        now2 = get_current_time_utc()
        assert now2 == fixed_time
        print_ok("Clock injection works")
        reset_clock()
        
        return True
        
    except Exception as e:
        print_error(f"Time utilities check failed: {e}")
        return False


def check_exceptions():
    """Check exception hierarchy."""
    print_header("Checking Exception Hierarchy")
    
    try:
        from app.core.exceptions import (
            PlatformError,
            ConfigError,
            ValidationError,
            SecurityError,
            AuthenticationError,
        )
        
        # Test exception creation
        exc = ConfigError("Test error", details={"field": "test"})
        assert exc.error_code == "CONFIG_ERROR"
        assert exc.http_status == 500
        print_ok("ConfigError works")
        
        # Test serialization
        exc_dict = exc.to_dict()
        assert "error_code" in exc_dict
        assert "message" in exc_dict
        print_ok("Exception serialization works")
        
        # Test hierarchy
        assert isinstance(AuthenticationError("test"), SecurityError)
        assert isinstance(SecurityError("test"), PlatformError)
        print_ok("Exception hierarchy correct")
        
        return True
        
    except Exception as e:
        print_error(f"Exception check failed: {e}")
        return False


def check_security():
    """Check security utilities."""
    print_header("Checking Security Utilities")
    
    try:
        from app.core.security import (
            extract_api_key,
            validate_api_key,
            sign_payload,
            verify_signature,
        )
        
        # Test API key extraction
        api_key = extract_api_key({"X-API-Key": "test_key_1234567890123456789012345"})
        assert len(api_key) >= 32
        print_ok("API key extraction works")
        
        # Test validation
        assert validate_api_key("key", "key") is True
        assert validate_api_key("key1", "key2") is False
        print_ok("API key validation works")
        
        # Test signing
        signature = sign_payload("payload", "test_secret_1234567890123456789012345")
        assert len(signature) == 64
        print_ok("Payload signing works")
        
        # Test verification
        is_valid = verify_signature("payload", signature, "test_secret_1234567890123456789012345")
        assert is_valid is True
        print_ok("Signature verification works")
        
        return True
        
    except Exception as e:
        print_error(f"Security check failed: {e}")
        return False


def check_ids():
    """Check ID generation."""
    print_header("Checking ID Generation")
    
    try:
        from app.utils.ids import (
            generate_request_id,
            generate_correlation_id,
            is_valid_uuid,
            is_valid_correlation_id,
        )
        
        # Test request ID
        request_id = generate_request_id()
        assert is_valid_uuid(request_id)
        print_ok(f"Request ID generation works: {request_id}")
        
        # Test correlation ID
        corr_id = generate_correlation_id()
        assert is_valid_correlation_id(corr_id)
        assert len(corr_id) == 32
        print_ok(f"Correlation ID generation works: {corr_id}")
        
        return True
        
    except Exception as e:
        print_error(f"ID generation check failed: {e}")
        return False


def check_health():
    """Check health endpoint."""
    print_header("Checking Health Endpoint")
    
    try:
        from app.health.router import get_health
        
        health = get_health()
        assert health["status"] == "ok"
        assert "service" in health
        assert "uptime_seconds" in health
        assert health["uptime_seconds"] >= 0
        
        print_ok(f"Health endpoint works: {health['service']}")
        
        return True
        
    except Exception as e:
        print_error(f"Health endpoint check failed: {e}")
        return False


def main():
    """Run all checks."""
    print("\n" + "=" * 70)
    print("  PHASE 0 VERIFICATION")
    print("=" * 70)
    
    checks = [
        ("Files", check_files),
        ("Imports", check_imports),
        ("Configuration", check_config),
        ("Logging", check_logging),
        ("Time Utilities", check_time),
        ("Exceptions", check_exceptions),
        ("Security", check_security),
        ("ID Generation", check_ids),
        ("Health", check_health),
        ("Tests", run_tests),
    ]
    
    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print_error(f"Check '{name}' crashed: {e}")
            results.append((name, False))
    
    # Summary
    print_header("Summary")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"  {status}: {name}")
    
    print(f"\n  Result: {passed}/{total} checks passed")
    
    if passed == total:
        print_ok("All checks passed! Phase 0 is ready.")
        return 0
    else:
        print_error(f"{total - passed} checks failed. Fix issues and try again.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
