
## Phase 8 – Deterministic State Machine & Reducers

```
You are a senior exchange-core engineer building a production-grade,
event-sourced, deterministic trading engine.

GOAL:
Implement Phase 8 – Deterministic State Machine & Reducers.

NON-NEGOTIABLE PRINCIPLES:
- Determinism above all
- Event sourcing only (events are the source of truth)
- State is a pure function of ordered events
- Reducers must be pure functions (no side effects)
- Replay of the same events must always yield the same state hash
- Any non-deterministic behavior is a critical bug

────────────────────────────────────────
1. STATE MODEL
────────────────────────────────────────
Create a frozen (immutable) TradingState dataclass with:
- balances: Dict[str, float]
- positions: Dict[str, float]
- open_orders: Dict[str, dict]
- realized_pnl: float
- sequence: int

Rules:
- frozen=True
- No default mutable arguments
- No timestamps
- No randomness
- All updates must use dataclasses.replace()

────────────────────────────────────────
2. REDUCER DESIGN
────────────────────────────────────────
Implement pure reducers for these events:
- ORDER_PLACED
- FILL_RECEIVED
- POSITION_OPENED
- POSITION_CLOSED
- BALANCE_UPDATED
- LEDGER_ENTRY_CREATED

Rules:
- Reducers accept (state, event) and return NEW state
- Reducers MUST NOT mutate input state
- Reducers MUST NOT:
  - log
  - call databases
  - call APIs
  - access clocks
  - raise unless state corruption is detected
- Every reducer increments state.sequence by exactly 1

────────────────────────────────────────
3. REDUCER REGISTRY
────────────────────────────────────────
Create a strict REDUCERS dict:
- Key: EventType
- Value: reducer function

Rules:
- Missing reducer = RuntimeError
- No default reducer
- No silent ignores

────────────────────────────────────────
4. DETERMINISTIC STATE MACHINE
────────────────────────────────────────
Implement StateMachine with:
- apply(event): applies exactly one event
- apply_all(events): applies ordered list of events
- Deterministic behavior guaranteed

Rules:
- Events must be applied in deterministic order
- No try/except masking errors
- Fail fast on inconsistency

────────────────────────────────────────
5. STATE HASHING
────────────────────────────────────────
Implement canonical hashing:
- JSON serialization
- sort_keys=True
- separators=(",", ":")
- SHA-256 hash

Used for:
- Replay verification
- Snapshot integrity
- Determinism checks

────────────────────────────────────────
6. SNAPSHOT SYSTEM
────────────────────────────────────────
Implement StateSnapshot dataclass with:
- sequence
- state_hash
- state

Rules:
- Snapshot is DERIVED, never authoritative
- Snapshot mismatch = rebuild from event log

────────────────────────────────────────
7. TESTING REQUIREMENTS (DO NOT SKIP)
────────────────────────────────────────
Generate unit tests for:
- Deterministic replay (same events → same hash)
- Reducer purity (input state unchanged)
- Snapshot restore correctness
- Missing reducer failure
- Order invariance (sequence enforced)

────────────────────────────────────────
8. STYLE & SAFETY
────────────────────────────────────────
- Explicit imports only
- Type hints everywhere
- No wildcard imports
- Clear docstrings
- Raise RuntimeError on invariants violation
- Code must be readable by auditors

────────────────────────────────────────
FINAL CHECK:
If the same event log is replayed 1000 times on different machines,
the final state hash MUST be identical.

This is an exchange-core system. Write accordingly.
```

---

## 🔥 How to Use This Prompt (Important)

1. Open your repo root (or `/state/phase8/README.md`)
2. Paste **this entire prompt**
3. Open a new file like:

   * `state/base.py`
   * `state/reducers.py`
   * `engine/state_machine.py`
4. Let Copilot autocomplete **section by section**

⚠️ **Do NOT let Copilot “optimize” determinism away**

---

## ✅ What You’ll Have After Phase 8

You will now own:

* Exchange-grade event sourcing
* Crash-safe replay
* Verifiable audit trail
* AI-safe training foundation
* Multi-node deterministic execution

This is **rare-level engineering**.

