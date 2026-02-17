Phase 9 – Deterministic Command Engine
You are a principal exchange-core engineer building a deterministic,
auditable, AI-compatible command execution layer for a trading platform.

GOAL:
Implement Phase 9 – Command Engine.

This layer:
- Accepts COMMANDS (intent)
- Validates them deterministically
- Emits EVENTS (facts)
- Never mutates state directly

────────────────────────────────────────
1. COMMAND CONCEPT
────────────────────────────────────────
Define a base Command interface with:
- command_id (UUID)
- command_type (Enum)
- source (user | strategy | ai | system)
- payload (Dict[str, Any])
- requested_sequence (int | None)

Rules:
- Commands are NOT replayed
- Commands are NOT state
- Commands are evaluated against current state
- Commands produce ZERO or MORE events

────────────────────────────────────────
2. COMMAND TYPES
────────────────────────────────────────
Implement these command types:
- PlaceOrderCommand
- CancelOrderCommand
- ClosePositionCommand
- AdjustRiskLimitsCommand
- ActivateKillSwitchCommand
- DeactivateKillSwitchCommand

Rules:
- Commands are immutable
- Payload must be validated strictly
- Missing fields = RuntimeError

────────────────────────────────────────
3. COMMAND VALIDATION
────────────────────────────────────────
Implement deterministic validators:
- validate_command(command, state)

Validation rules:
- No randomness
- No clocks
- No external calls
- Same input → same result

Examples:
- Cannot place order if kill-switch active
- Cannot close non-existent position
- Cannot exceed risk limits
- Cannot cancel filled order

Validation returns:
- Success
- OR deterministic rejection reason

────────────────────────────────────────
4. COMMAND HANDLERS
────────────────────────────────────────
Each command handler:
- Accepts (command, state)
- Emits a LIST of DeterministicEvents
- Never mutates state
- Never calls reducers
- Never writes to DB

Handlers include:
- handle_place_order
- handle_cancel_order
- handle_close_position
- handle_kill_switch

Rules:
- Event sequence must be strictly increasing
- Use next_sequence = state.sequence + N
- All events must be explicit

────────────────────────────────────────
5. COMMAND → EVENT TRANSLATION
────────────────────────────────────────
Commands translate into events such as:
- ORDER_PLACED
- RISK_REJECTED
- KILL_SWITCH_ACTIVATED
- POSITION_CLOSED

Rules:
- No implicit behavior
- No side effects
- One command can emit multiple events
- Rejections are EVENTS, not exceptions

────────────────────────────────────────
6. COMMAND BUS
────────────────────────────────────────
Implement a deterministic CommandBus:
- dispatch(command, state)
- validate
- route to handler
- return ordered list of events

Rules:
- No async
- No queues
- No retries
- Deterministic routing only

────────────────────────────────────────
7. ERROR & SAFETY MODEL
────────────────────────────────────────
Rules:
- Validation failures emit rejection events
- Invariant violations raise RuntimeError
- Never partially emit events
- Either all events emitted or none

────────────────────────────────────────
8. TESTING REQUIREMENTS
────────────────────────────────────────
Generate unit tests for:
- Same command + same state → same events
- Kill-switch enforcement
- Risk rejection determinism
- AI command vs human command parity
- Invalid commands produce rejection events
- No state mutation during handling

────────────────────────────────────────
9. STYLE & AUDITABILITY
────────────────────────────────────────
- Explicit typing everywhere
- No wildcard imports
- Frozen dataclasses
- Clear docstrings
- Auditors must follow command → event flow linearly

────────────────────────────────────────
FINAL GUARANTEE:
Commands are non-deterministic INPUTS.
Events are deterministic FACTS.
State is a pure function of EVENTS.

If this separation is violated, the system is incorrect.

Build accordingly.

✅ What Phase 9 Gives You

After Phase 9, your platform has:

✔ Institutional-grade intent → fact separation
✔ Deterministic AI + human decision integration
✔ Replay-safe decision logic
✔ Exchange-style risk gating
✔ Kill-switch that cannot be bypassed
✔ A foundation for regulatory audit & forensic replay

This is the same architecture class used by major exchanges.