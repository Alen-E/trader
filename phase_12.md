You are a principal trading platform engineer.

Implement Phase 12 – Production Readiness & Operations for a crypto trading system.

REQUIREMENTS:
- Kill switch with immediate effect
- Capital guardrails (hard limits)
- Shadow trading mode
- Paper trading gate
- Canary deployment logic
- Full observability (metrics, logs, alerts)
- Deterministic audit replay
- Incident runbooks
- Fail-safe defaults everywhere

RULES:
- Capital safety > uptime
- All failures halt trading
- All actions auditable
- No silent degradation
- Manual override always possible

DESIGN FOR:
- Exchange outages
- Network partitions
- Duplicate events
- Human error
- Regulatory scrutiny

FINAL STATE:
A system safe enough to trade real money without supervision.
