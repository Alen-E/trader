# Phase 3 Quick Reference

**Status:** ✅ COMPLETE | **Tests:** 7/7 pass | **Safety:** Fail-closed

---

## What Phase 3 Does

Phase 3 is the **Online AI Advisory Engine** - a read-only layer that advises trading decisions without ever placing orders or mutating state.

**Core Principle:** AI scores trades, rules execute them.

---

## Five Key Components

### 1. **Feature Snapshot Builder**
Builds live inference features matching Phase 1 training schema.
```python
snapshot = builder.build_snapshot(timestamp, symbol, market_data, indicators)
```

### 2. **AI Advisory Engine**
Loads APPROVED models from Phase 2 registry and runs deterministic inference.
```python
advisory, event = engine.get_advisory(strategy_id, symbol, model_id, snapshot)
```

### 3. **Advisory Signal Contract**
Immutable advisory (frozen dataclass) with confidence, expected return, risk multiplier.
```
AIAdvisorySignal(
    action: ALLOW/ALLOW_REDUCED/NEUTRAL/WARN/BLOCK
    confidence_score: 0.0-1.0
    risk_multiplier: Position sizing factor
)
```

### 4. **Rule Combiner**
Merges AI advisory with rule signals. **Rules always dominate.**
```python
combined = combiner.combine_signals(rule_signal, ai_advisory)
# AI can reduce position size or block, never create trades
```

### 5. **Determinism Guards**
Enforce deterministic behavior with validations and fail-closed policy.
```python
guard.validate_deterministic_input(...)
guard.check_model_approval_status(...)
```

---

## Integration Pattern

```python
# 1. Build feature snapshot
snapshot = SnapshotBuilder().build_snapshot(...)

# 2. Get AI advisory
advisory, event = AIAdvisoryEngine().get_advisory(
    strategy_id, symbol, model_id, snapshot
)

# 3. Get rule signal from existing strategy
rule_signal = strategy.generate_signal(...)

# 4. Combine (rules dominate)
combined = RuleCombiner().combine_signals(rule_signal, advisory)

# 5. Apply to trade
if combined.should_execute:
    size = base_size * combined.position_multiplier
```

---

## Safety Guarantees

| Requirement | Implementation |
|-------------|-----------------|
| **AI cannot place orders** | Only generates signals, no order API access |
| **AI cannot mutate state** | Read-only operations only |
| **AI cannot bypass risk** | Risk engine applied AFTER rules + AI |
| **Fail-closed policy** | Errors → NEUTRAL advisory, system continues |
| **Deterministic** | Fixed seeds, sequential numbering |
| **Auditable** | All operations logged as events |
| **Rules dominate** | AI can only reduce, never create |

---

## Testing

All 7 tests pass:
- Feature snapshot generation ✅
- Feature validation ✅
- Advisory signal creation ✅
- Rule combining ✅
- Determinism guards ✅
- Event generation ✅
- End-to-end flow ✅

---

## File Locations

```
ai_advisory/
├── features/           # Feature building & validation
├── engine/             # Advisory engine & signals
├── integration/        # Rule combining
├── events/             # Deterministic events
├── guards/             # Determinism enforcement
└── test_advisory_engine.py  # 7 passing tests
```

---

## Key Classes

| Class | Purpose |
|-------|---------|
| `FeatureSnapshot` | Immutable feature snapshot (25 indicators) |
| `FeatureSnapshotBuilder` | Builds snapshots from market data |
| `FeatureValidator` | Validates snapshot quality & hash |
| `AIAdvisorySignal` | Immutable advisory (frozen dataclass) |
| `AIAdvisoryEngine` | Main inference engine (model loading + inference) |
| `RuleSignal` | Signal from rule engine |
| `RuleCombiner` | Combines rule + AI (rules dominate) |
| `DeterminismGuard` | Enforces deterministic behavior |
| `AIAdvisoryGeneratedEvent` | Event when advisory generated |
| `AIAdvisorySkippedEvent` | Event when advisory neutral |

---

## Integration Checklist

- [x] Feature matching Phase 1 schema
- [x] Model registry firewall (APPROVED only)
- [x] Feature hash validation
- [x] Deterministic inference (fixed seeds)
- [x] Event logging (all operations)
- [x] Rule combining (rules dominate)
- [x] Error handling (fail-closed)
- [x] Position sizing modification
- [x] Immutable contracts
- [x] Sequence tracking

---

## Running Tests

```bash
python ai_advisory/test_advisory_engine.py
# Output: 7 passed, 0 failed ✓
```

---

## Next: Integration with Phase 0

Phase 3 integrates with existing platform via:

1. **Model Registry**: Loads APPROVED models from Phase 2
2. **Event Store**: Logs all operations as deterministic events
3. **Strategy Engine**: Combines with existing rule signals
4. **Risk Engine**: Operates on combined signals

---

**READY FOR DEPLOYMENT** ✅

Phase 3 provides AI advisory without breaking safety, determinism, or auditability.
