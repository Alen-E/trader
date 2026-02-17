# POST-CHAOS HARDENING - Engineer Testing Guide

**Purpose**: Verify idempotency enforcement and all hardening measures work correctly  
**Audience**: Engineers & QA  

---

## Part 1: Unit Testing

### Setup
```bash
cd services/execution_service
python -m pytest tests/test_idempotency.py -v
python -m pytest tests/test_kill_switch.py -v
```

### Test Classes

#### TestFillStore
Tests durable fill ID persistence.

```bash
pytest tests/test_idempotency.py::TestFillStore -v
```

**Tests:**
- ✅ Initialization
- ✅ Record first fill
- ✅ Record duplicate fill (rejected)
- ✅ Check if processed
- ✅ Get fills by order
- ✅ Cross-instance persistence

**Expected:** All pass ✅

#### TestIdempotencyManager
Tests exactly-once semantics enforcement.

```bash
pytest tests/test_idempotency.py::TestIdempotencyManager -v
```

**Tests:**
- ✅ Process fill first time
- ✅ Process duplicate fill
- ✅ Idempotency validation
- ✅ Get fills for order

**Expected:** All pass ✅

#### TestFillProcessor
Tests fill event orchestration.

```bash
pytest tests/test_idempotency.py::TestFillProcessor -v
```

**Tests:**
- ✅ Process fill accepted
- ✅ Process duplicate ignored
- ✅ Get stats

**Expected:** All pass ✅

#### TestExecutionEngineIdempotency
Tests integration with execution engine.

```bash
pytest tests/test_idempotency.py::TestExecutionEngineIdempotency -v
```

**Tests:**
- ✅ Engine has idempotency enabled
- ✅ Process fill event first time
- ✅ Process duplicate event (state unchanged)
- ✅ Get idempotency status

**Expected:** All pass ✅

#### TestKillSwitch
Tests kill switch functionality.

```bash
pytest tests/test_kill_switch.py::TestKillSwitch -v
```

**Tests:**
- ✅ Initialization
- ✅ Freeze trading
- ✅ Freeze idempotent
- ✅ Lock system
- ✅ Unlock with code
- ✅ Get status
- ✅ Get alerts

**Expected:** All pass ✅

---

## Part 2: Chaos Testing

### Full Chaos Suite
```bash
cd /path/to/project
pytest chaos/test_idempotency_chaos.py -v
```

### Individual Chaos Tests

#### Test 1: Duplicate Fills Don't Change Balance
```bash
pytest chaos/test_idempotency_chaos.py::test_chaos_duplicate_fills_dont_change_balance -v
```

**What it does:**
1. Creates execution engine with 10,000 starting balance
2. Processes fill (balance changes)
3. Processes same fill twice more (duplicates)
4. Verifies balance unchanged after duplicates

**Expected output:**
```
✓ PASSED: Duplicate fills do NOT change balance
```

**Verification:**
- Balance after 1st fill: 9975 (or similar, with fees)
- Balance after 2nd fill: 9975 (unchanged)
- Balance after 3rd fill: 9975 (unchanged)
- Duplicate count: 2 (tracked but ignored)

#### Test 2: Duplicate Fills Don't Change Position
```bash
pytest chaos/test_idempotency_chaos.py::test_chaos_duplicate_fills_dont_change_position -v
```

**What it does:**
1. Creates execution engine
2. Processes fill (creates ledger entry)
3. Processes duplicate 3 times
4. Verifies ledger has only 1 entry

**Expected output:**
```
✓ PASSED: Duplicate fills do NOT change position
```

**Verification:**
- Ledger entries after 1st fill: N (some baseline)
- Ledger entries after duplicates: N (unchanged)
- No new entries from duplicates

#### Test 3: Duplicate Fills Logged as WARN
```bash
pytest chaos/test_idempotency_chaos.py::test_chaos_duplicate_fills_logged_as_warn -v
```

**What it does:**
1. Creates execution engine with logging capture
2. Processes fill (first time)
3. Processes duplicate (second time)
4. Verifies no exception raised
5. Verifies only warnings logged

**Expected output:**
```
✓ PASSED: Duplicate fills logged as WARN, not ERROR
```

**Verification:**
- First fill: OK, returns True
- Second fill: OK, returns False (not exception)
- Logs show WARNING level, not ERROR

#### Test 4: Multiple Orders Independent Idempotency
```bash
pytest chaos/test_idempotency_chaos.py::test_chaos_multiple_orders_independent_idempotency -v
```

**What it does:**
1. Creates execution engine with 100k starting balance
2. Processes Order 1 fill
3. Processes Order 2 fill
4. Processes Order 1 fill again (duplicate)
5. Processes Order 2 fill again (duplicate)
6. Verifies each order's duplicates handled independently

**Expected output:**
```
✓ PASSED: Multiple orders have independent idempotency
```

**Verification:**
- After all: 2 duplicates detected
- Balance correct: (100k - Order1 - Order2)
- No cross-order interference

#### Test 5: Deterministic Recovery
```bash
pytest chaos/test_idempotency_chaos.py::test_chaos_deterministic_recovery -v
```

**What it does:**
1. Creates execution engine
2. Processes fill
3. Records balance and ledger count
4. Processes duplicate 5 times
5. Verifies state identical throughout

**Expected output:**
```
✓ PASSED: Deterministic recovery from duplicates
```

**Verification:**
- Balance constant: Before and after duplicates
- Ledger size constant: Before and after duplicates
- Deterministic: Running again produces same result

---

## Part 3: Integration Testing

### Manual Fill Processing

```python
# Start execution service
from services.execution_service.app.engine import ExecutionEngine
from services.execution_service.app.models import FillEvent
from services.execution_service.app.storage import IdempotencyManager, FillStore
from decimal import Decimal
from datetime import datetime

# Create engine with idempotency
store = FillStore("/tmp/test_fills.db")
mgr = IdempotencyManager(store)

class Config:
    starting_balance = Decimal("10000")
    max_risk_per_trade = 0.02
    max_open_positions = 5
    slippage_bps = 2
    taker_fee_rate = 0.001
    order_id_deterministic = True

engine = ExecutionEngine(Config(), mgr)

# Create fill event
fill = FillEvent(
    order_id="order-1",
    fill_id="fill-unique-1",
    exchange_trade_id="ext-1",
    filled_quantity=Decimal("0.5"),
    filled_price=Decimal("50000"),
    timestamp=datetime.utcnow(),
    notional_value=Decimal("25000")
)

# Process first time
was_processed_1, msg_1 = engine.process_fill_event(fill)
print(f"First: {was_processed_1}, {msg_1}")  # True, fill-unique-1
balance_1 = engine.balance
print(f"Balance: {balance_1}")

# Process duplicate
was_processed_2, msg_2 = engine.process_fill_event(fill)
print(f"Second: {was_processed_2}, {msg_2}")  # False, DUPLICATE
balance_2 = engine.balance
print(f"Balance: {balance_2}")

# Verify unchanged
assert balance_1 == balance_2, "Balance should not change on duplicate"
assert not was_processed_2, "Duplicate should be rejected"
print("✅ Idempotency verified!")
```

### Kill Switch Manual Test

```python
from services.execution_service.app.kill_switch import (
    KillSwitch, AlertSeverity
)

# Create kill switch
ks = KillSwitch()

# Verify starts RUNNING
assert ks.can_trade() is True
print("✅ Initially trading allowed")

# Freeze trading
ks.freeze("Test freeze", AlertSeverity.CRITICAL)
assert ks.can_trade() is False
print("✅ Trading frozen successfully")

# Get status
status = ks.get_status()
print(f"Status: {status}")
assert status["state"] == "FROZEN"

# Try to lock
ks.lock("Test lock", AlertSeverity.EMERGENCY)
assert ks.state.value == "LOCKED"
print("✅ System locked successfully")

# Get unlock code
unlock_code = ks.unlock_code
print(f"Unlock code: {unlock_code}")

# Try invalid unlock
success = ks.unlock("INVALID")
assert success is False
print("✅ Invalid unlock rejected")

# Unlock with correct code
success = ks.unlock(unlock_code, "engineer-123")
assert success is True
assert ks.can_trade() is True
print("✅ System unlocked successfully")
```

---

## Part 4: Deployment Gate Testing

### Run Deployment Gate
```bash
cd /path/to/project
python chaos/deployment_gate.py
```

**Expected output:**
```
================================================================================
🔥 CHAOS DEPLOYMENT GATE - Running Chaos Tests
================================================================================

... test output ...

================================================================================
✅ DEPLOYMENT GATE: PASS
🚀 Deployment is ALLOWED
================================================================================

✅ All chaos tests passed - deployment approved
```

### Test With Override
```bash
# Simulate failure
export CHAOS_GATE_OVERRIDE=true
python chaos/deployment_gate.py
```

**Expected output:**
```
⚠️  WARNING: CHAOS_GATE_OVERRIDE=true - Deployment allowed despite failures
This should only be used by SRE/Principal Engineer in emergencies
```

---

## Part 5: CI Workflow Testing

### Local Simulation
```bash
# Simulate what GitHub Actions does
python -m pytest chaos/test_chaos.py -v --tb=short
python -m pytest chaos/test_idempotency_chaos.py -v --tb=short
python chaos/deployment_gate.py
```

**Expected:**
- All tests pass: Exit 0
- Gate allows deployment: Exit 0

### Parse Results
```bash
# Check report
jq '.' chaos_test_report.json | head -30

# Count passes/failures
jq '{total: .total_scenarios, passed: .passed, failed: .failed}' chaos_test_report.json

# Find any violations
jq '.scenarios[] | select(.violations | length > 0) | {name, violations}' chaos_test_report.json
```

---

## Part 6: Regression Testing

### Run Everything Daily
```bash
# Complete test suite
./run_all_tests.sh

# Should output:
# - Unit tests: 44/44 ✅
# - Chaos tests: 9/9 ✅
# - Deployment gate: PASS ✅
```

### Before Each Deployment
```bash
# 1. Run unit tests
pytest services/execution_service/tests/test_*.py -v

# 2. Run chaos tests
pytest chaos/test_*.py -v

# 3. Run deployment gate
python chaos/deployment_gate.py

# 4. Check no regressions
git diff --no-color main...HEAD -- \
  services/execution_service/app/ | \
  grep -E "^[+-]" | wc -l
# Should be: reasonable number of lines changed
```

---

## Part 7: Performance Testing

### Throughput Test
```python
import time
from decimal import Decimal
from datetime import datetime

engine = ...  # Create engine
mgr = ...     # Create manager

# Generate 1000 unique fills
fills = []
for i in range(1000):
    fills.append(FillEvent(
        order_id=f"order-{i}",
        fill_id=f"fill-{i}",
        exchange_trade_id=f"ext-{i}",
        filled_quantity=Decimal("1.0"),
        filled_price=Decimal("50000"),
        timestamp=datetime.utcnow(),
        notional_value=Decimal("50000")
    ))

# Time processing
start = time.time()
for fill in fills:
    engine.process_fill_event(fill)
end = time.time()

throughput = len(fills) / (end - start)
print(f"Throughput: {throughput:.0f} fills/sec")

# Expected: > 1000 fills/sec (with SQLite)
# Typical: 2000-5000 fills/sec
```

### Database Query Performance
```python
import time

# Test duplicate detection speed
store = FillStore()

# Generate and insert fills
for i in range(10000):
    store.record_fill(f"order-{i}", f"fill-{i}", f"ext-{i}")

# Time duplicate detection
start = time.time()
for i in range(100):
    store.is_fill_processed(f"fill-{5000 + i}")  # Check last 100
end = time.time()

query_time_ms = (end - start) / 100 * 1000
print(f"Query time: {query_time_ms:.2f}ms per check")

# Expected: < 1ms per query (with index)
# Typical: 0.1-0.5ms per query
```

---

## Part 8: Edge Cases

### Test 1: Concurrent Duplicate Fills
```python
import threading

fills = []
errors = []

def process_fill(fill):
    try:
        was_processed, msg = engine.process_fill_event(fill)
        fills.append((was_processed, msg))
    except Exception as e:
        errors.append(e)

# Create fill event
fill = FillEvent(...)

# Process concurrently from 5 threads
threads = []
for i in range(5):
    t = threading.Thread(target=process_fill, args=(fill,))
    threads.append(t)
    t.start()

for t in threads:
    t.join()

# Expected:
# - No errors
# - Exactly 1 True (first processor)
# - 4 False (duplicates)
# - Balance changed exactly once
assert len(errors) == 0, f"Errors: {errors}"
assert sum(1 for p, _ in fills if p) == 1, "Exactly 1 should process"
assert sum(1 for p, _ in fills if not p) == 4, "Exactly 4 should be duplicate"
```

### Test 2: Interleaved Fills from Same Order
```python
# Order 1, Fill A
fill_a = FillEvent(order_id="order-1", fill_id="fill-a", ...)

# Order 1, Fill B (different fill)
fill_b = FillEvent(order_id="order-1", fill_id="fill-b", ...)

# Process A
result_a1 = engine.process_fill_event(fill_a)  # Should process
assert result_a1[0] is True

# Process B
result_b1 = engine.process_fill_event(fill_b)  # Should process
assert result_b1[0] is True

# Process A again (duplicate)
result_a2 = engine.process_fill_event(fill_a)  # Should reject
assert result_a2[0] is False

# Process B again (duplicate)
result_b2 = engine.process_fill_event(fill_b)  # Should reject
assert result_b2[0] is False

# Verify both fills recorded, no duplicates
fills_for_order = store.get_fills_by_order("order-1")
assert len(fills_for_order) == 2, "Should have exactly 2 fills"
```

### Test 3: Service Restart Simulation
```python
# First instance
store1 = FillStore("/tmp/fills_restart_test.db")
mgr1 = IdempotencyManager(store1)
engine1 = ExecutionEngine(Config(), mgr1)

# Process fill
fill = FillEvent(...)
engine1.process_fill_event(fill)
balance1 = engine1.balance

# "Restart" - create new instances with same database
store2 = FillStore("/tmp/fills_restart_test.db")
mgr2 = IdempotencyManager(store2)
engine2 = ExecutionEngine(Config(), mgr2)
balance2 = engine2.balance

# Process same fill again with new instance
result = engine2.process_fill_event(fill)

# Expected:
# - Duplicate detected (even after restart!)
# - Balance unchanged
# - State deterministically recovered
assert result[0] is False, "Should be duplicate"
assert engine2.balance == balance1, "Balance should match"
```

---

## Part 9: Continuous Integration

### GitHub Actions Simulation
```bash
# Install GitHub CLI (if not installed)
# brew install gh  # macOS
# apt-get install gh  # Linux

# Trigger workflow manually
gh workflow run chaos-deployment-gate.yml

# Wait for completion
gh run list

# Check results
gh run view <run-id> --log
```

### PR Validation
```bash
# Create test PR
git checkout -b test-chaos-pr
touch test_file.txt
git add test_file.txt
git commit -m "Test PR for chaos gate"
git push

# Go to GitHub and create PR
# Workflow should run automatically
# Gate should pass (all tests passing)
```

---

## Part 10: Acceptance Criteria

### All Tests Must Pass
- [ ] 44/44 unit tests passing
- [ ] 9/9 chaos scenarios passing
- [ ] Deployment gate allows deployment
- [ ] No regressions vs. main branch

### All Invariants Must Hold
- [ ] Capital conservation: 100% verified
- [ ] Idempotency: 100% verified
- [ ] Risk limits: 100% verified
- [ ] Determinism: 100% verified

### Production Readiness
- [ ] Documentation complete and reviewed
- [ ] No TODOs or FIXMEs in critical code
- [ ] Error handling comprehensive
- [ ] Logging comprehensive
- [ ] Performance acceptable (> 1000 fills/sec)

### Sign-Off
- [ ] Engineering lead review: ✅
- [ ] SRE team review: ✅
- [ ] Security review: ✅
- [ ] Ready for production: ✅

---

**Testing Guide Complete**  
For issues: File GitHub issue or contact engineering team
