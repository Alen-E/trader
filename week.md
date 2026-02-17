

## Capital Safety Lockdown (Week 1: Day 1 → Day 5)

You are a **senior backend engineer specializing in financial trading systems**.

Your task is to **fully implement Week-1 Capital Safety Lockdown** across the existing AI crypto trading platform.
This work is **production-grade, safety-critical, and must pass chaos testing**.

---

## 🚨 NON-NEGOTIABLE SYSTEM RULES

1. **Capital must never increase due to duplicate events**
2. **Balances must be derived from ledger events**
3. **Execution must be idempotent**
4. **Risk service failure must halt trading**
5. **No silent failure is allowed**
6. **All changes must be backward-compatible**
7. **All logic must be deterministic**

If any invariant cannot be enforced, **fail closed**.

---

# 📅 DAY 1 — Execution Idempotency (CRITICAL)

## Objective

Prevent duplicate exchange fills from affecting balances or PnL.

---

### 1️⃣ Introduce Fill Idempotency Keys

Every fill **must** be uniquely identified by:

```
(exchange, order_id, fill_id)
```

---

### 2️⃣ Execution Service Changes

Modify **execution service** logic so that:

#### On receiving a fill:

```
IF (exchange, order_id, fill_id) already exists:
    - LOG idempotency hit (WARN)
    - DO NOT apply balance or PnL
    - ACK event safely
ELSE:
    - Apply fill
    - Persist idempotency record
```

---

### 3️⃣ Redis Fast-Path Guard

* Use Redis SETNX with TTL
* Key format:

```
exec:fill:{exchange}:{order_id}:{fill_id}
```

If Redis fails:

* Fall back to database uniqueness check

---

### 4️⃣ Database Source-of-Truth Constraint (MANDATORY)

Add a **hard uniqueness constraint**:

```sql
UNIQUE (exchange, order_id, fill_id)
```

This must exist in:

* execution fills table
* ledger reference table (if separate)

**Never rely on application logic alone.**

---

### 5️⃣ Logging Requirements

Log structured JSON:

```json
{
  "event": "duplicate_fill_detected",
  "exchange": "...",
  "order_id": "...",
  "fill_id": "...",
  "action": "ignored"
}
```

---

# 📅 DAY 2 — Double-Entry Ledger Hardening

## Objective

Balances must be **computed**, not stored.

---

### 1️⃣ Ledger Design Rules

* Ledger is **append-only**
* No UPDATE
* No DELETE
* Every balance = SUM(debits) - SUM(credits)

---

### 2️⃣ Ledger Events per Fill

For every fill, insert **two ledger rows**:

| Entry Type | Debit              | Credit            |
| ---------- | ------------------ | ----------------- |
| Asset      | User asset account | Exchange          |
| Cash       | Exchange           | User cash account |

---

### 3️⃣ Fee Handling (MANDATORY)

Fees must:

* Be separate ledger entries
* Never be netted implicitly

Fee example:

```
DEBIT: User cash
CREDIT: Exchange fee account
```

---

### 4️⃣ Ledger Replay Guarantee

Implement:

* `replay_ledger(start_time, end_time)`
* Rebuild balances from genesis

---

# 📅 DAY 3 — Runtime Invariant Enforcement

## Objective

Violations must halt trading immediately.

---

### 1️⃣ Invariant Guard Layer

Implement runtime guards that:

| Invariant            | Behavior          |
| -------------------- | ----------------- |
| Negative balance     | ABORT transaction |
| Duplicate fill       | IGNORE            |
| Risk service down    | HOLD              |
| Missing ledger entry | ABORT             |

---

### 2️⃣ Global Kill Switch

If any **CRITICAL invariant fails**:

* Disable trading engine
* Emit CRITICAL alert
* Require manual reset

---

### 3️⃣ Fail-Closed Defaults

If any dependency fails:

* No trade
* No execution
* No state mutation

---

# 📅 DAY 4 — Chaos Validation

## Objective

Prove correctness under failure.

---

### 1️⃣ Re-run All Chaos Scenarios

Ensure:

```
Violations = 0
```

Especially validate:

* Duplicate fill scenario
* Out-of-order fills
* Partial fills

---

### 2️⃣ Add New Chaos Scenario

Create scenario:

```
10 duplicate fills
Out-of-order delivery
Same fill_id
```

Expected:

* Balance unchanged
* Ledger unchanged
* Idempotency logs emitted

---

# 📅 DAY 5 — Phase Lock & CI Gate

## Objective

Prevent regressions forever.

---

### 1️⃣ Phase Lock Document

Create:

```
PHASE_7_LOCKED.md
```

Include:

* Guaranteed invariants
* Forbidden behaviors
* Failure handling rules
* Recovery requirements

---

### 2️⃣ CI Enforcement

Add CI checks:

* Ledger uniqueness constraint exists
* Chaos tests must pass
* Idempotency tests required

CI must **block merges** on failure.

---

# 🧪 Testing Requirements

* Unit tests for:

  * Duplicate fill rejection
  * Ledger correctness
  * Fee accounting
* Integration tests:

  * Execution → Ledger → Balance
* Chaos tests:

  * Duplicate fill scenario must PASS

---

# 📈 Observability

* Structured JSON logs
* Trace ID propagation
* Metrics:

  * duplicate_fills_detected
  * invariant_failures
  * ledger_events/sec

---

# 🛑 Forbidden Actions

❌ Updating balances directly
❌ Netting fees silently
❌ Ignoring duplicate fills
❌ Trading when risk service is down
❌ Silent recovery

---

# ✅ Final Acceptance Criteria

* Duplicate fill chaos test passes
* Ledger replay produces same balances
* No negative balances possible
* CI blocks unsafe changes
* Phase 7 marked immutable

