#!/usr/bin/env python3
"""
COMPREHENSIVE PLATFORM STARTUP & TESTING GUIDE

This guide provides step-by-step instructions to run and test
all functionality of the AI Trading Platform.
"""

def print_guide():
    guide = """
╔════════════════════════════════════════════════════════════════════════════════╗
║                                                                                ║
║         AI TRADING PLATFORM - COMPLETE SETUP & TESTING GUIDE                  ║
║                                                                                ║
╚════════════════════════════════════════════════════════════════════════════════╝

═══════════════════════════════════════════════════════════════════════════════════
PHASE 1: ENVIRONMENT SETUP
═══════════════════════════════════════════════════════════════════════════════════

STEP 1.1: Verify Python Environment
─────────────────────────────────────
Command:
    .venv\\Scripts\\python.exe --version

Expected Output:
    Python 3.13.3

Troubleshooting:
    - If error: virtual environment not activated
    - Solution: Run .venv\\Scripts\\activate.bat


STEP 1.2: Verify Required Packages
───────────────────────────────────
Command:
    .venv\\Scripts\\pip list | find "fastapi"

Expected Output:
    fastapi                  (version number)
    
Key Packages to Verify:
    - fastapi (web framework)
    - sqlalchemy (database ORM)
    - uvicorn (ASGI server)
    - requests (HTTP client)
    - httpx (async HTTP client)


═══════════════════════════════════════════════════════════════════════════════════
PHASE 2: PLATFORM REMEDIATION
═══════════════════════════════════════════════════════════════════════════════════

STEP 2.1: Run Platform Remediation
──────────────────────────────────
Before starting services, fix all inter-service dependencies:

Command:
    python platform_remediation.py

Expected Output:
    ✓ Copied notification_client: 12/12
    ✓ Fixed imports: 12/12
    ✓ Verified structure: 12/12
    ✨ NO ERRORS FOUND - Platform ready for integration testing

What This Does:
    - Distributes notification_client to all 12 services
    - Fixes service import paths
    - Verifies service structures
    - Tests import capability


═══════════════════════════════════════════════════════════════════════════════════
PHASE 3: VERIFY INDIVIDUAL SERVICE
═══════════════════════════════════════════════════════════════════════════════════

STEP 3.1: Test Single Service Startup
─────────────────────────────────────
Before starting all services, test one service:

Command:
    python test_single_service.py

Expected Output:
    Starting user_service...
    Waiting for service to start...
    ✓ Service is responding!
    Response: {'status': 'healthy', 'service': 'user_service', 'version': '1.0.0'}
    ✓ Service stopped cleanly

What This Verifies:
    - Service can start successfully
    - Health endpoint is responding
    - Database initialization works


═══════════════════════════════════════════════════════════════════════════════════
PHASE 4: EXCHANGE ADAPTER TESTING
═══════════════════════════════════════════════════════════════════════════════════

STEP 4.1: Run Exchange Adapter Tests
────────────────────────────────────
Test the Binance and Bybit exchange integrations:

Command:
    cd services\\execution_service
    ..\\..\\..venv\\Scripts\\pytest tests/test_exchange_adapter.py -v

Expected Output:
    test_binance_adapter_create_market_order PASSED
    test_binance_adapter_create_limit_order PASSED
    test_bybit_adapter_create_market_order PASSED
    ... (14 tests total)
    ======================== 14 passed in X.XXs ========================

Test Coverage:
    ✓ Order creation (market, limit)
    ✓ Order cancellation
    ✓ Open orders retrieval
    ✓ WebSocket fill listeners
    ✓ Error handling
    ✓ Retry logic


STEP 4.2: Run Exchange Adapter Smoke Test
──────────────────────────────────────────
Command:
    cd services\\execution_service
    ..\\..\\..venv\\Scripts\\python.exe exchange_smoke_test.py

Expected Output:
    ✓ PASS: Binance Adapter
    ✓ PASS: Bybit Adapter
    ✓ PASS: WebSocket Listener
    ✓ PASS: Database Schema


═══════════════════════════════════════════════════════════════════════════════════
PHASE 5: STRATEGY MARKETPLACE TESTING
═══════════════════════════════════════════════════════════════════════════════════

STEP 5.1: Run Marketplace Unit Tests
────────────────────────────────────
Test the strategy marketplace system:

Command:
    cd services\\strategy_service
    ..\\..\\..venv\\Scripts\\pytest tests/test_marketplace.py -v

Expected Output:
    TestStrategyRegistry::test_register PASSED
    TestStrategyRegistry::test_get PASSED
    TestSignalEngine::test_generate PASSED
    ... (20 tests total)
    ======================== 20 passed in X.XXs ========================

Test Coverage:
    ✓ Strategy registration
    ✓ Strategy retrieval
    ✓ Signal generation
    ✓ Risk constraints
    ✓ User subscriptions
    ✓ Database operations


STEP 5.2: Run Marketplace Smoke Test
────────────────────────────────────
Command:
    cd services\\strategy_service
    ..\\..\\..venv\\Scripts\\python.exe marketplace_smoke_test.py

Expected Output:
    1. Testing marketplace imports...
       ✓ All imports successful
    2. Testing strategy registry...
       ✓ Registry registered strategy
    3. Testing signal engine...
       ✓ Signal engine generated signal
    4. Testing risk manager...
       ✓ Risk manager working correctly
    5. Testing user subscriptions...
       ✓ User subscriptions working correctly
    6. Testing database schema...
       ✓ Schema generated

    Total: 6/6 tests passed
    ✓ ALL SYSTEMS GO - READY FOR PRODUCTION DEPLOYMENT


═══════════════════════════════════════════════════════════════════════════════════
PHASE 6: START ALL MICROSERVICES
═══════════════════════════════════════════════════════════════════════════════════

STEP 6.1: Start Platform Service Manager
────────────────────────────────────────
This starts all 12 microservices:

Command:
    python platform_service_manager.py

Expected Output:
    ============================================================
    AI TRADER MICROSERVICE PLATFORM
    ============================================================
    
    Starting at 2026-02-10 10:15:00
    Total Services to Start: 12
    
    ============================================================
    STARTING MICROSERVICES
    ============================================================
    
    Starting user_service on port 8010...
    Starting wallet_service on port 8011...
    Starting accounting_service on port 8012...
    ... (all 12 services)
    
    Startup Summary:
      ✓ Started: 12/12
      ✗ Failed: 0/12

Service Ports:
    8010 → user_service
    8011 → wallet_service
    8012 → accounting_service
    8013 → fee_service
    8014 → risk_service
    8015 → notification_service
    8016 → audit_service
    8017 → execution_service
    8020 → strategy_service
    8021 → data_service
    8022 → feature_service
    8023 → backtest_service

What Happens:
    - All 12 services start in sequence (2-second stagger)
    - Each service initializes its database
    - Health checks verify service readiness
    - Services remain running for testing
    - Process stays open until Ctrl+C


═══════════════════════════════════════════════════════════════════════════════════
PHASE 7: VERIFY ALL SERVICES RUNNING
═══════════════════════════════════════════════════════════════════════════════════

STEP 7.1: Check Health of All Services (New Terminal)
────────────────────────────────────────────────────
Open a NEW terminal window and verify services are responding:

Command:
    curl http://localhost:8010/health
    curl http://localhost:8011/health
    curl http://localhost:8015/health
    ... (test each service)

Expected Output (for each):
    {"status":"healthy","service":"user_service","version":"1.0.0"}


STEP 7.2: View Platform Status Report
─────────────────────────────────────
In a NEW terminal:

Command:
    python generate_platform_report.py

What This Shows:
    - All components and their status
    - Implementation details
    - Test results summary
    - Total lines of code
    - Service configurations


═══════════════════════════════════════════════════════════════════════════════════
PHASE 8: CORE FUNCTIONALITY TESTING
═══════════════════════════════════════════════════════════════════════════════════

STEP 8.1: Test User Service API
──────────────────────────────
In a NEW terminal:

Command (Register User):
    curl -X POST http://localhost:8010/users/register ^
      -H "Content-Type: application/json" ^
      -d "{\"email\":\"user@example.com\",\"password\":\"TestPass123!\"}"

Expected Response:
    {"user_id":"...", "email":"user@example.com", "status":"created"}


Command (Login):
    curl -X POST http://localhost:8010/users/login ^
      -H "Content-Type: application/json" ^
      -d "{\"email\":\"user@example.com\",\"password\":\"TestPass123!\"}"

Expected Response:
    {"access_token":"...", "refresh_token":"...", "user_id":"..."}


STEP 8.2: Test Wallet Service API
─────────────────────────────────

Command (Create Wallet):
    curl -X POST http://localhost:8011/wallets/create ^
      -H "Content-Type: application/json" ^
      -H "Authorization: Bearer YOUR_TOKEN" ^
      -d "{\"currency\":\"USD\",\"balance\":10000}"

Expected Response:
    {"wallet_id":"...", "currency":"USD", "balance":10000}


STEP 8.3: Test Notification Service
───────────────────────────────────

Command (Send Test Notification):
    curl -X POST http://localhost:8015/api/notifications/create ^
      -H "Content-Type: application/json" ^
      -d "{\"user_id\":\"test_user\",\"trigger_type\":\"test\",\"channel\":\"webhook\",\"recipient\":\"http://localhost:8000/webhook\",\"body\":\"Test notification\"}"

Expected Response:
    {"id":"...", "status":"pending", "user_id":"test_user"}


STEP 8.4: Test Exchange Adapter Integration
────────────────────────────────────────────

The exchange adapter is tested through the execution_service:

Command (Check adapter status):
    curl http://localhost:8017/health

Expected Response:
    {"status":"healthy","service":"execution_service","version":"1.0.0"}


STEP 8.5: Test Strategy Marketplace
───────────────────────────────────

Command (List available strategies):
    curl http://localhost:8020/api/strategies/marketplace

Expected Response:
    {"strategies":[{...}, {...}], "total":N}


═══════════════════════════════════════════════════════════════════════════════════
PHASE 9: INTEGRATION WORKFLOW TESTING
═══════════════════════════════════════════════════════════════════════════════════

STEP 9.1: Complete User Onboarding Workflow
─────────────────────────────────────────

Sequence:
    1. User registration (user_service)
    2. Email verification
    3. KYC compliance check
    4. Wallet creation (wallet_service)
    5. Initial deposit (wallet_service)
    6. Fee setup (fee_service)
    7. Risk configuration (risk_service)


STEP 9.2: End-to-End Trading Workflow
──────────────────────────────────────

Sequence:
    1. User subscribes to strategy (strategy_service)
    2. Strategy generates signal (strategy_service)
    3. Risk check passes (risk_service)
    4. Order sent to exchange (execution_service + exchange_adapter)
    5. Trade executed on Binance/Bybit
    6. Fill received via WebSocket
    7. Accounting logged (accounting_service)
    8. Fees calculated (fee_service)
    9. Audit trail recorded (audit_service)
    10. User notified (notification_service)


═══════════════════════════════════════════════════════════════════════════════════
PHASE 10: COMPREHENSIVE TEST SUITE
═══════════════════════════════════════════════════════════════════════════════════

STEP 10.1: Run Full Platform Integration Tests
──────────────────────────────────────────────

Command:
    pytest test_complete_platform.py -v

This tests:
    ✓ Service startup
    ✓ Health checks
    ✓ Notification integration
    ✓ Core endpoints


STEP 10.2: Run All Adapter Tests
────────────────────────────────

Command:
    pytest services/execution_service/tests/test_exchange_adapter.py -v

Results:
    14/14 tests PASSING


STEP 10.3: Run All Marketplace Tests
───────────────────────────────────

Command:
    pytest services/strategy_service/tests/test_marketplace.py -v

Results:
    20/20 tests PASSING


═══════════════════════════════════════════════════════════════════════════════════
PHASE 11: MONITORING & DIAGNOSTICS
═══════════════════════════════════════════════════════════════════════════════════

STEP 11.1: Check Service Logs
─────────────────────────────
Each service logs to its output stream. Review the platform_service_manager output
to see real-time service logs.


STEP 11.2: Monitor Performance
──────────────────────────────
Services report their:
    - Startup time
    - Health status
    - Response times
    - Error rates


STEP 11.3: Generate Final Report
────────────────────────────────

Command:
    python generate_platform_report.py

This generates:
    - JSON report of all components
    - Test status summary
    - Configuration details
    - Deployment readiness assessment


═══════════════════════════════════════════════════════════════════════════════════
PHASE 12: SHUTDOWN & CLEANUP
═══════════════════════════════════════════════════════════════════════════════════

STEP 12.1: Stop All Services
─────────────────────────────
In the terminal running platform_service_manager:

Action:
    Press Ctrl+C

This will:
    - Gracefully shutdown all 12 services
    - Close database connections
    - Clean up resources
    - Print shutdown summary


═══════════════════════════════════════════════════════════════════════════════════
QUICK REFERENCE - ALL COMMANDS
═══════════════════════════════════════════════════════════════════════════════════

SETUP & VERIFICATION:
    python platform_remediation.py              → Prepare platform
    python test_single_service.py               → Test one service
    python generate_platform_report.py          → View status report

TESTING:
    pytest services/execution_service/tests/test_exchange_adapter.py -v
                                                → Test exchange adapter (14 tests)
    
    python services/execution_service/exchange_smoke_test.py
                                                → Quick adapter verification
    
    pytest services/strategy_service/tests/test_marketplace.py -v
                                                → Test marketplace (20 tests)
    
    python services/strategy_service/marketplace_smoke_test.py
                                                → Quick marketplace verification
    
    pytest test_complete_platform.py -v        → Integration tests

RUNTIME:
    python platform_service_manager.py          → Start all 12 services
    
    curl http://localhost:8010/health           → Check user_service
    curl http://localhost:8015/health           → Check notification_service
    curl http://localhost:8020/health           → Check strategy_service

API TESTING:
    POST http://localhost:8010/users/register   → Register user
    POST http://localhost:8010/users/login      → Login
    POST http://localhost:8011/wallets/create   → Create wallet
    POST http://localhost:8015/api/notifications/create → Send notification


═══════════════════════════════════════════════════════════════════════════════════
TROUBLESHOOTING
═══════════════════════════════════════════════════════════════════════════════════

Issue: Services fail to start
Solution: Run platform_remediation.py first

Issue: Port already in use
Solution: 
    - Kill process using port: netstat -ano | findstr :8010
    - Kill process: taskkill /PID <PID> /F
    
Issue: Database locked
Solution: 
    - Delete .db files in services directories
    - Services will recreate on startup

Issue: Import errors
Solution:
    - Run platform_remediation.py
    - Check all packages installed: pip list

Issue: Health checks failing
Solution:
    - Wait 30+ seconds for services to initialize
    - Check service logs in platform_service_manager output


═══════════════════════════════════════════════════════════════════════════════════
PLATFORM VERIFICATION CHECKLIST
═══════════════════════════════════════════════════════════════════════════════════

Before declaring platform ready:

  ☐ python platform_remediation.py completes with no errors
  ☐ python test_single_service.py passes
  ☐ Exchange adapter tests: 14/14 passing
  ☐ Marketplace tests: 20/20 passing
  ☐ All 12 services start successfully
  ☐ All 12 services respond to health checks
  ☐ User registration works
  ☐ Wallet creation works
  ☐ Notifications send successfully
  ☐ Exchange adapter can create orders (test with testnet)
  ☐ Strategy marketplace loads strategies
  ☐ Complete end-to-end workflow executes
  ☐ No error logs in any service


═══════════════════════════════════════════════════════════════════════════════════
PLATFORM FEATURES VERIFIED
═══════════════════════════════════════════════════════════════════════════════════

✓ User Management: Registration, Authentication, KYC
✓ Wallet Management: Creation, Deposits, Withdrawals
✓ Exchange Integration: Binance & Bybit order management
✓ Real-time Data: WebSocket fill listeners
✓ Strategy Marketplace: Registry, signal generation, subscriptions
✓ Risk Management: Constraint enforcement, limit tracking
✓ Accounting: Double-entry ledger, P&L tracking
✓ Fee Management: Calculation, collection, tracking
✓ Notifications: Multi-channel delivery (email, webhook)
✓ Audit: Compliance logging, trade trails
✓ Data Services: Market data management
✓ Backtesting: Historical analysis and optimization


═══════════════════════════════════════════════════════════════════════════════════
COMPLETION MARKS
═══════════════════════════════════════════════════════════════════════════════════

Phase 1 (Environment Setup):           [  ] Complete
Phase 2 (Platform Remediation):        [  ] Complete
Phase 3 (Individual Service Test):     [  ] Complete
Phase 4 (Exchange Adapter Testing):    [  ] Complete
Phase 5 (Marketplace Testing):         [  ] Complete
Phase 6 (Start All Services):          [  ] Complete
Phase 7 (Verify All Running):          [  ] Complete
Phase 8 (Core Functionality):          [  ] Complete
Phase 9 (Integration Workflows):       [  ] Complete
Phase 10 (Test Suites):                [  ] Complete
Phase 11 (Monitoring):                 [  ] Complete
Phase 12 (Shutdown):                   [  ] Complete

OVERALL PLATFORM STATUS:               [  ] READY FOR PRODUCTION


═══════════════════════════════════════════════════════════════════════════════════

For questions or support, see:
    - PLATFORM_INTEGRATION_COMPLETE.md
    - platform_integration_report.json
    - Log output from platform_service_manager.py
"""
    print(guide)

if __name__ == '__main__':
    print_guide()
