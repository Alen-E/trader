Implement a production-grade Performance Fee Engine.

REQUIREMENTS:
- Fees only on realized profits
- High-water mark per user
- No fee on losses
- Deterministic calculations

Implement:

1. Fee configuration:
   - performance_fee_pct
   - calculation_period (monthly)
   - settlement_mode (auto / on-withdrawal)

2. High-water mark tracking:
   - per user
   - persists across sessions

3. Fee calculation:
   - realized PnL only
   - fees = max(0, profit - HWM) * pct

4. Fee collection:
   - Deduct from user wallet
   - Credit platform fee wallet

5. Events:
   - FeeAccruedEvent
   - FeeCollectedEvent

6. Reporting:
   - User fee statements
   - Platform revenue summary
