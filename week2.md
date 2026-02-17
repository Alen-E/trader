
## **Week 2 – Deterministic Execution, Replay & Recovery (Production Grade)**

---

### ROLE & CONTEXT

You are a **principal trading-systems engineer** building a **production crypto trading platform**.

The platform already has:

* Capital-safe execution
* Idempotent fills
* Double-entry ledger
* Risk fail-closed behavior
* Chaos testing with invariant enforcement

Your task is to **add deterministic execution, replayability, and recovery** without breaking existing safety guarantees.

This is **NOT** a backtest toy.
This must behave correctly under:

* Crashes
* Restarts
* Out-of-order messages
* Partial fills
* Replay

---

## 🎯 WEEK 2 OBJECTIVES

Implement a **deterministic execution control plane** with:

1. Event sequencing
2. Event sourcing & replay
3. State snapshots
4. Determinism validation
5. Kill-switch governance

---

## 🧱 REQUIRED ARCHITECTURE

### New Modules (MANDATORY)

```
control_plane/
├── events/
│   ├── base.py                 # DeterministicEvent interface
│   ├── types.py                # OrderPlaced, FillReceived, RiskApproved, etc.
│   └── serializer.py           # Canonical JSON serialization
│
├── sequencing/
│   ├── sequence_generator.py   # Monotonic global sequence
│   └── ordering.py             # sequence > timestamp > event_id
│
├── replay/
│   ├── replay_engine.py        # Event replay executor
│   ├── replay_context.py       # REPLAY_MODE behavior control
│   └── determinism_validator.py
│
├── snapshot/
│   ├── snapshot_manager.py     # Persist/restore system snapshots
│   ├── snapshot_schema.py      # Typed snapshot definitions
│   └── snapshot_hash.py        # Hash for determinism check
│
├── governance/
│   ├── kill_switch.py          # Trading halt/resume logic
│   └── health_gate.py          # Determinism + risk + ledger validation
│
└── tests/
    ├── test_replay_determinism.py
    ├── test_restart_recovery.py
    ├── test_out_of_order_events.py
    └── test_kill_switch.py
```

---

## 🧾 EVENT MODEL (STRICT)

Every event MUST contain:

```python
event_id: UUID
event_type: Enum
sequence: int              # monotonic, global
event_time: datetime
payload: dict
source_service: str
```

### Rules

* Sequence is assigned **once**
* Ordering is **sequence-first**
* Timestamps are informational only
* No mutation after persistence

---

## 🔁 REPLAY MODE REQUIREMENTS

Introduce:

```bash
REPLAY_MODE=true
```

When enabled:

* ❌ No exchange calls
* ❌ No network IO
* ❌ No randomness
* ✅ Only event replay
* ✅ Deterministic ordering
* ✅ Same balances, same PnL, same state

Replay must:

* Rebuild ledger
* Rebuild positions
* Rebuild open orders
* Rebuild risk state
* Rebuild strategy state

---

## 📸 SNAPSHOT SYSTEM

### Snapshot must include:

* Ledger balances
* Open positions
* Open orders
* Risk limits
* Strategy internal state
* Last processed sequence number

Snapshots must be:

* Hashable
* Immutable
* Versioned
* Restorable

---

## 🔍 DETERMINISM VALIDATION

Implement:

```python
hash(before_state) == hash(after_state)
```

Failure results in:

* CRITICAL log
* Kill-switch activation
* Trading permanently halted until manual override

---

## 🛑 KILL SWITCH GOVERNANCE

Trading is allowed ONLY if:

* Ledger is balanced
* Risk service healthy
* Determinism validation passes
* No invariant violations present

Kill-switch behavior:

* Fail-closed
* Idempotent
* Logged
* Auditable

---

## ⚠️ ERROR HANDLING RULES

* No silent failures
* Every exception logged with context
* All replay errors treated as CRITICAL
* Partial recovery forbidden

---

## 📈 PERFORMANCE REQUIREMENTS

* Replay must be O(n) events
* Snapshot restore must be O(1)
* No DataFrame copies
* No global mutable state

---

## 🧪 REQUIRED TESTS

Implement tests that verify:

* Replay produces identical balances
* Restart mid-fill recovers correctly
* Out-of-order events reorder deterministically
* Kill-switch halts execution immediately
* Hash mismatch triggers shutdown

---

## 🔐 SAFETY CONSTRAINTS (NON-NEGOTIABLE)

* Capital invariants must NEVER be violated
* Risk checks cannot be bypassed
* Idempotency must survive replay
* Same inputs → same outputs ALWAYS

---

## 📚 DOCUMENTATION

Produce:

* `DETERMINISTIC_EXECUTION.md`
* Replay runbook
* Recovery procedures
* Incident response checklist

---

## 🧠 FINAL INSTRUCTION TO COPILOT

Do NOT:

* Simplify logic
* Skip edge cases
* Assume “happy paths”
* Use randomness

This system must behave correctly under **real exchange failures, restarts, and audits**.

Implement **production-grade deterministic execution** suitable for **institutional trading systems**.

