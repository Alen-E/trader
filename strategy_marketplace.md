You are implementing a Strategy Marketplace for a multi-user,
event-driven crypto trading platform.

CORE PRINCIPLES:
- Strategies are pure functions
- No direct execution or wallet access
- Per-user isolation
- Deterministic output

Implement:

1. Strategy base interface:
   - name
   - version
   - supported_symbols
   - timeframe
   - parameters_schema
   - generate_signal(features, state) -> BUY/SELL/HOLD

2. StrategyRegistry:
   - register_strategy()
   - list_strategies()
   - get_strategy(strategy_id)
   - versioning support

3. UserStrategySubscription:
   - user_id
   - strategy_id
   - custom_parameters
   - allocation_amount
   - status (ACTIVE / PAUSED / STOPPED)

4. Signal Engine:
   - Executes strategies per user
   - Enforces cooldowns
   - Prevents duplicate signals per candle
   - Emits StrategySignalGeneratedEvent

5. Risk Binding:
   - Strategy risk profile
   - Max allocation per user
   - Daily loss limits
   - Position caps

6. Events:
   - StrategyRegisteredEvent
   - StrategySubscribedEvent
   - StrategyActivatedEvent
   - StrategyPausedEvent
   - StrategySignalGeneratedEvent

7. Determinism:
   - Same inputs → same signal
   - Replay-safe execution

8. Observability:
   - Strategy performance metrics
   - Signal frequency
   - Win/loss tracking

All code must:
- Be fully typed
- Emit events only
- Be safe for replay
- Support multiple users concurrently
