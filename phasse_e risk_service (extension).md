Extend the Risk Service to support per-user risk management.

Implement:
- Max position size per user
- Daily loss limit
- Max leverage (future)
- Concurrent positions cap

Ensure:
- Risk service failure = fail-closed
- Every order references user_id
- Risk checks emit deterministic events

Events:
- UserRiskLimitBreachedEvent
