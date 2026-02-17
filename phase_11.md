You are a senior exchange execution engineer.

Implement Phase 11 – Deterministic Execution Adapter for a crypto trading platform.

STRICT REQUIREMENTS:
- Exactly-once order submission
- Idempotent execution
- Deterministic behavior
- No silent failures
- Fail-safe defaults
- Separation of concerns

Implement:
1. ExecutionEngine (orchestrator)
2. ExecutionAdapter interface + mock adapter
3. Deterministic order ID generation
4. Idempotency registry for orders & fills
5. Fill reconciliation engine
6. ExecutionResult model
7. Failure-safe retry logic
8. Metrics (non-intrusive)
9. Full unit tests for edge cases

RULES:
- Never assume exchange responses
- Never resubmit without reconciliation
- Duplicate events must not change state
- Same input → same output
- Execution cannot bypass Risk Engine

DESIGN AS IF:
- Network is unreliable
- Exchange lies by omission
- Duplicate messages happen
- Billions are at risk

FINAL GOAL:
Safe, boring, deterministic execution.
