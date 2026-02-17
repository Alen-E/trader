# POST-CHAOS HARDENING - Operator Quick Reference

**Last Updated**: 2026-01-16  
**Status**: PRODUCTION READY  

---

## 🚀 Quick Start

### Verify System Health
```bash
# Check kill switch status
curl http://api.trading.internal/kill-switch/status

# Check idempotency stats
curl http://api.trading.internal/execution/idempotency/status

# Check chaos gate status
python chaos/deployment_gate.py
```

### Monitor Fill Processing
```bash
# Check for duplicate fills (should be 0)
grep "DUPLICATE FILL" /var/log/execution_service.log | wc -l

# Check for warnings (low is good)
grep "WARN" /var/log/execution_service.log | tail -20

# Check balance drift (should be 0)
curl http://api.trading.internal/execution/balance/audit
```

---

## ⚠️ If Trading is Frozen

### 1. Check Why
```bash
# Get kill switch status
curl http://api.trading.internal/kill-switch/status | jq '.freeze_reason'

# Get last alert
curl http://api.trading.internal/kill-switch/alerts | jq '.[-1]'

# Check logs for violations
grep "CRITICAL\|EMERGENCY" /var/log/execution_service.log | tail -10
```

### 2. Investigate
- **Idempotency violation?** → Check duplicate fills in logs
- **Capital loss?** → Check ledger audit trail
- **Risk breach?** → Check risk service and limits
- **Service crash?** → Check crash logs and recovery

### 3. Resolve
```bash
# If minor issue and safe to resume:
# 1. Fix the underlying issue
# 2. SRE signs off
# 3. Get unlock code:

curl -X POST http://api.trading.internal/kill-switch/unlock \
  -H "Content-Type: application/json" \
  -d '{
    "unlock_code": "A1B2C3D4E5F6G7H8",
    "engineer_id": "sre-alice-123"
  }'

# 4. Verify trading resumed
curl http://api.trading.internal/kill-switch/status | jq '.can_trade'
```

---

## 🔒 System Locked - Emergency Response

**If system shows STATE = LOCKED:**

### Immediate Actions
1. **DO NOT override without approval**
2. **Call Principal Engineer**
3. **Get SRE Lead approval**
4. **Investigate root cause** (don't just unlock)

### With Approval - Unlock
```bash
# Get unlock code from Principal Engineer
UNLOCK_CODE="..."

# Unlock system
curl -X POST http://api.trading.internal/kill-switch/unlock \
  -H "Content-Type: application/json" \
  -d '{
    "unlock_code": "'$UNLOCK_CODE'",
    "engineer_id": "sre-'$USER'-'$(date +%s)'"
  }'

# Verify
curl http://api.trading.internal/kill-switch/status
```

### Post-Unlock
```bash
# Monitor closely for next 30 minutes
watch -n 5 'curl http://api.trading.internal/kill-switch/status | jq'

# Check for re-freeze
grep "TRADING_FREEZE\|SYSTEM_LOCKED" /var/log/execution_service.log | tail -5

# File incident report
# Include: root cause, freeze duration, impact, prevention
```

---

## 🧪 Running Chaos Tests

### Full Suite
```bash
# Run all chaos tests
pytest chaos/test_*.py -v --tb=short

# Run deployment gate
python chaos/deployment_gate.py

# Expected: All pass, exit code 0
```

### Specific Scenarios
```bash
# Just idempotency tests
pytest chaos/test_idempotency_chaos.py -v

# Just execution service tests
pytest chaos/test_execution.py -v

# Just one test
pytest chaos/test_idempotency_chaos.py::test_chaos_duplicate_fills_dont_change_balance -v
```

### Check Report
```bash
# Parse test results
jq '.total_scenarios, .passed, .failed' chaos_test_report.json

# Check violations
jq '.scenarios[] | select(.violations != []) | {name, violations}' chaos_test_report.json

# Check specific scenario
jq '.scenarios[] | select(.name=="execution_duplicate_fill")' chaos_test_report.json
```

---

## 📊 Monitoring Dashboard

### Key Metrics to Watch
```
1. Fill Processing
   - Fills per second: Should be stable
   - Duplicate fills: Should be 0 (or very low)
   - Failed fills: Should match rejection rate

2. Capital Safety
   - Balance drift: Should be 0
   - Position count: Should match trades
   - PnL accuracy: Should be within 0.01%

3. System Health
   - Kill switch state: Should be RUNNING
   - Frozen events: Should be 0 (or rare)
   - Alert count: Should be low

4. Deployment Gate
   - Test pass rate: Should be 100%
   - Blocking violations: Should be 0
   - Override frequency: Should be rare
```

### Alert Thresholds
- ⚠️ **WARNING**: Duplicate fills > 5 in 1 minute
- 🔴 **CRITICAL**: Any balance drift > $1
- 🔴 **EMERGENCY**: Fill loss or capital loss detected
- 🛑 **FREEZE**: Any CRITICAL invariant fails
- 🔒 **LOCK**: Any EMERGENCY invariant fails

---

## 🐛 Troubleshooting

### Issue: Duplicate Fills Detected (But State Correct)
```
Root Cause: Message queue retry or network resend
Solution: 
  - Check message logs
  - Verify idempotency handling worked
  - Duplicate count should match retries
  - Balance should be unchanged ✅
Action: Normal - no action needed
```

### Issue: Balance Drift Detected
```
Root Cause: Possible race condition or ledger corruption
Solution:
  1. Stop trading (kill switch should auto-freeze)
  2. Check ledger audit trail
  3. Verify all fills recorded correctly
  4. Investigate database integrity
Action: Requires investigation before resume
```

### Issue: Kill Switch Won't Unlock
```
Root Cause: Invalid unlock code or wrong state
Solution:
  1. Verify unlock code is correct
  2. Check system state (might be LOCKED not FROZEN)
  3. For LOCKED: Need unlock_code + engineer_id
  4. For FROZEN: Check if invariant still violated
Action:
  - Get new unlock code from Principal Engineer
  - Verify invariant is actually fixed
  - Then unlock
```

### Issue: Deployment Gate Blocking PR
```
Root Cause: Chaos test failure
Solution:
  1. Run tests locally: pytest chaos/
  2. Check failures in detail: jq '.scenarios[] | select(.status=="FAILED")'
  3. Fix the violation
  4. Re-run gate: python chaos/deployment_gate.py
Action: Fix issue in code, don't override gate
```

---

## 📝 Audit & Compliance

### Important Logs
```bash
# Fill events (all fills processed)
grep "Fill recorded\|Duplicate fill\|Fill approved" /var/log/execution_service.log

# Kill switch events (all freezes/locks)
grep "TRADING_FREEZE\|SYSTEM_LOCKED\|SYSTEM_UNLOCKED" /var/log/execution_service.log

# Balance changes (audit trail)
grep "Balance updated" /var/log/execution_service.log

# Invariant violations (capital safety)
grep "Invariant violation\|CRITICAL\|EMERGENCY" /var/log/execution_service.log
```

### Compliance Queries
```bash
# Daily report: were there any violations?
grep "$(date +%Y-%m-%d)" /var/log/execution_service.log | \
  grep "CRITICAL\|EMERGENCY\|VIOLATION" | wc -l
# Should be: 0

# Weekly report: total duplicate fills handled safely
grep "$(date -d '7 days ago' +%Y-%m-%d)" /var/log/execution_service.log | \
  grep "Duplicate fill" | wc -l
# Should be: low (< 10 per week)

# Monthly report: any manual overrides?
grep "CHAOS_GATE_OVERRIDE\|SYSTEM_UNLOCKED" /var/log/execution_service.log | \
  grep "$(date +%Y-%m)" | jq '.engineer_id'
# Should be: rare, fully documented
```

---

## 🔗 Key URLs & Resources

### APIs
- Kill Switch Status: `GET /api/kill-switch/status`
- Execution Health: `GET /api/execution/health`
- Idempotency Stats: `GET /api/execution/idempotency/status`
- Balance Audit: `GET /api/execution/balance/audit`

### Documentation
- [POST_CHAOS_HARDENING.md](POST_CHAOS_HARDENING.md) - Full technical docs
- [CHAOS_TEST_REPORT.md](CHAOS_TEST_REPORT.md) - Original chaos findings
- [IMPLEMENTATION_COMPLETE.md](IMPLEMENTATION_COMPLETE.md) - Summary

### Code
- Fill Store: `services/execution_service/app/storage/fill_store.py`
- Kill Switch: `services/execution_service/app/kill_switch.py`
- Deployment Gate: `chaos/deployment_gate.py`

### Contacts
- On-Call SRE: [Slack: #sre-on-call]
- Principal Engineer: [Email: principal-eng@company]
- Platform Team: [Slack: #platform-team]

---

## ✅ Pre-Flight Checklist

**Before Starting Trading Each Day:**

- [ ] Kill switch status = RUNNING
- [ ] Can trade = true
- [ ] Alert count = 0 (or expected)
- [ ] Last freeze/lock > 24 hours ago (or none)
- [ ] Duplicate fills from yesterday < 5
- [ ] Balance drift = 0
- [ ] All chaos tests passing: `python chaos/deployment_gate.py` = 0
- [ ] Database integrity: `sqlite3 /tmp/fills.db "SELECT COUNT(*) FROM fills"`
- [ ] Recent logs clean: No CRITICAL or EMERGENCY in last hour

**If Any Item Fails:**
1. Stop trading
2. Investigate root cause
3. Get SRE approval before resume
4. Document in incident log

---

## 📞 Emergency Contacts

**Kill Switch Activated?**
1. SRE On-Call: [number]
2. Principal Engineer: [number]
3. CEO/Board: [number] (if capital loss)

**Deployment Emergency?**
1. Platform Lead: [email]
2. Release Manager: [email]
3. Escalation: [process]

---

**Last Updated**: 2026-01-16  
**For Help**: File GitHub issue or contact SRE team  
**Emergency**: See contacts above
