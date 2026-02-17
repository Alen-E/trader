#!/usr/bin/env python3
"""Run exchange adapter tests."""

import sys
import asyncio
import pytest

# Add path
sys.path.insert(0, '/Volumes/workspace/services/execution_service')

def main():
    """Main entry point."""
    exit_code = pytest.main([
        'tests/test_exchange_adapters.py',
        '-v',
        '--tb=short',
        '-x'  # Stop on first failure
    ])
    return exit_code

if __name__ == '__main__':
    sys.exit(main())
