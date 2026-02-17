You are a senior exchange risk-engine engineer.

Implement Phase 10 – Deterministic Risk Engine for a crypto trading platform.

STRICT REQUIREMENTS:
- Deterministic execution only
- Fail-closed behavior
- No external calls
- No state mutation
- No randomness
- Explicit auditability

Implement:
1. DeterministicRiskEngine.evaluate(command, state)
2. RiskLimits as immutable configuration
3. Exposure & margin calculations (spot + futures)
4. Modular risk checks (position, leverage, margin, drawdown, concentration)
5. RiskDecision object with full explanations
6. Capital safety invariants (fatal on violation)
7. Futures funding & liquidation logic
8. Fixed-precision math
9. Full unit test suite

RULES:
- Every rejection must explain WHY
- No silent failures
- Risk engine failure = halt trading
- Risk cannot be bypassed by AI, strategy, or execution

FINAL GUARANTEE:
No order reaches execution unless Phase 10 explicitly approves it.

Build as if billions of dollars depend on it.
