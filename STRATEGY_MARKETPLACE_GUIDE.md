# Strategy Marketplace - Implementation Guide

## Overview

The Strategy Marketplace is a complete, production-ready system for registering, managing, and executing trading strategies on behalf of multiple users. It provides:

- **Strategy Registration** with versioning support
- **User Subscriptions** with custom parameters
- **Signal Generation Engine** with determinism guarantees
- **Risk Management** with allocation and position caps
- **Event-Driven Architecture** for full observability
- **Replay-Safe Execution** for idempotency

## Quick Start

### 1. Register a Strategy

```python
from app.marketplace import StrategyBase, StrategyInterface, StrategyRegistry

class MyStrategy(StrategyInterface):
    def generate_signal(self, features, user_parameters, state=None):
        # Your trading logic here
        if features.close > features.ma_20:
            return StrategySignal(
                signal_id="sig_123",
                strategy_id=self.strategy_id,
                user_id="user_001",
                symbol=features.symbol,
                signal_type=SignalType.BUY,
                confidence=Decimal("0.85"),
                entry_price=features.close,
                stop_loss=features.low,
                take_profit=features.close * Decimal("1.05"),
                position_size=Decimal("1.0"),
            )
        return None

# Register the strategy
registry = StrategyRegistry()

metadata = StrategyBase(
    strategy_id="my_strategy_001",
    name="My Trading Strategy",
    version="1.0.0",
    supported_symbols=("BTCUSDT", "ETHUSDT"),
    timeframe="1h",
)

registration, event = registry.register_strategy(MyStrategy, metadata)
```

### 2. Subscribe User to Strategy

```python
from app.marketplace import UserStrategyManager, RiskManager

risk_mgr = RiskManager()
strategy_mgr = UserStrategyManager(registry, risk_mgr)

subscription, event, error = strategy_mgr.subscribe(
    user_id="user_001",
    strategy_id="my_strategy_001",
    strategy_version="1.0.0",
    allocation_amount=Decimal("5000"),
    custom_parameters={"fast_ma": 10, "slow_ma": 50},
)

if error:
    print(f"Subscription failed: {error}")
else:
    print(f"Subscribed: {subscription.subscription_id}")
```

### 3. Execute Strategy and Generate Signals

```python
from app.marketplace import SignalEngine, StrategyFeatures

signal_engine = SignalEngine(registry, risk_mgr)

features = StrategyFeatures(
    symbol="BTCUSDT",
    close=Decimal("50000"),
    high=Decimal("50500"),
    low=Decimal("49500"),
    open_price=Decimal("49800"),
    volume=Decimal("1000"),
    timestamp=datetime.utcnow(),
    ma_20=Decimal("49500"),
    ma_50=Decimal("48000"),
)

signal, skip_event = signal_engine.execute_strategy(
    subscription_id=subscription.subscription_id,
    user_id="user_001",
    strategy_id="my_strategy_001",
    strategy_version="1.0.0",
    symbol="BTCUSDT",
    features=features,
    user_parameters={"fast_ma": 10, "slow_ma": 50},
)

if signal:
    print(f"Signal generated: {signal.signal_type} @ {signal.entry_price}")
else:
    print(f"Signal skipped: {skip_event.reason}")
```

## Architecture

### Core Components

#### 1. **StrategyInterface** (Abstract Base Class)
- Defines the contract for all strategies
- Requires: `generate_signal(features, user_parameters, state)`
- Provides: Parameter validation, feature hashing, determinism verification

#### 2. **StrategyRegistry**
- Manages strategy registration and versioning
- Features:
  - Semantic versioning (1.0.0, 1.1.0, 2.0.0)
  - Deprecation tracking
  - Search by symbol support
  - Event emission (StrategyRegisteredEvent, StrategyDeprecatedEvent)

#### 3. **SignalEngine**
- Executes strategies and generates trading signals
- Guarantees:
  - **Determinism**: Same inputs → same signal
  - **Cooldown Enforcement**: Prevents duplicate signals within time window
  - **Per-Candle Deduplication**: Only 1 signal per candle per symbol
  - **Replay-Safe**: Idempotent operations
  - **Event Emission**: Full observability

#### 4. **RiskManager**
- Enforces risk constraints and limits
- Manages:
  - Per-user allocation caps
  - Daily loss limits
  - Position size caps
  - Concurrent position limits
  - P&L tracking

#### 5. **UserStrategyManager**
- Manages user subscriptions to strategies
- Lifecycle:
  - ACTIVE → PAUSED → ACTIVE (resume)
  - ACTIVE → STOPPED (permanent)
  - Tracks custom parameters
  - Tracks allocation amounts
  - Updates performance metrics

### Event Model

All operations emit immutable events for full auditability:

```python
# Strategy registration
StrategyRegisteredEvent
StrategyDeprecatedEvent

# User subscriptions
StrategySubscribedEvent
StrategyActivatedEvent
StrategyPausedEvent
StrategyStoppedEvent

# Signal generation
StrategySignalGeneratedEvent
StrategySignalSkippedEvent

# Performance tracking
StrategyPerformanceUpdatedEvent
```

### Data Models

#### StrategyFeatures
Market data passed to strategies:
```python
StrategyFeatures(
    symbol="BTCUSDT",
    close=Decimal("50000"),
    high=Decimal("50500"),
    low=Decimal("49500"),
    open_price=Decimal("49800"),
    volume=Decimal("1000"),
    timestamp=datetime.utcnow(),
    ma_20=Decimal("49500"),  # Optional
    ma_50=Decimal("48000"),  # Optional
    rsi=Decimal("65"),       # Optional
)
```

#### StrategySignal
Output from strategy execution:
```python
StrategySignal(
    signal_id="sig_123",
    strategy_id="my_strategy",
    user_id="user_001",
    symbol="BTCUSDT",
    signal_type=SignalType.BUY,
    confidence=Decimal("0.85"),  # 0.0-1.0
    entry_price=Decimal("50000"),
    stop_loss=Decimal("49000"),
    take_profit=Decimal("51000"),
    position_size=Decimal("1.0"),
    reason="Fast MA crossed above slow MA",
)
```

## Risk Management

### Constraints

```python
RiskConstraint(
    max_allocation_per_user=Decimal("10000"),      # USD per strategy
    daily_loss_limit_pct=Decimal("-2.0"),          # -2% per day max
    max_position_cap=Decimal("50000"),             # USD notional value
    max_concurrent_positions=10,                   # Number of open positions
)
```

### Allocation Flow

1. User request to subscribe comes with allocation amount
2. Risk manager validates:
   - Amount ≤ max_allocation_per_user
   - Current daily loss ≤ daily_loss_limit_pct
3. Allocation recorded in AllocationRecord
4. Risk state updated

### Position Management

1. Strategy generates BUY signal
2. Risk manager validates position:
   - Concurrent positions < max_concurrent_positions
   - Notional value ≤ max_position_cap
3. Position opened and tracked
4. Mark-to-market updates on every candle
5. Position closed when SELL signal generated or manually

## Determinism & Replay-Safety

### Key Guarantees

1. **Deterministic Execution**: Same market features + parameters → identical signal
2. **Replay-Safe**: Executing same signal twice produces same result
3. **Idempotency**: No duplicate fills or orders

### Implementation

- Input features hashed (SHA256) on entry
- Output signal hashed on exit
- Hashes recorded in `DeterminismCheckRecord`
- Verification: Check input/output hash pairs for consistency

```python
# Verify strategy determinism
is_deterministic, message = signal_engine.verify_determinism(
    strategy_id="my_strategy",
    sample_size=100
)
```

## Database Schema

The marketplace includes complete SQL schema with:

- `strategies` - Strategy registry and versioning
- `user_strategy_subscriptions` - User subscription records
- `strategy_signals` - Generated signals log
- `executed_signals` - Which signals were executed
- `signal_pnl` - Trade outcomes and profitability
- `subscription_metrics` - Performance tracking
- `determinism_records` - Execution verification
- `strategy_leaderboard` - Performance rankings
- `user_risk_allocation` - Risk tracking
- `daily_user_risk_snapshot` - Compliance snapshots

Access via:
```python
from app.marketplace import get_marketplace_schema_sql, get_marketplace_migration_sql

schema = get_marketplace_schema_sql()
migration = get_marketplace_migration_sql()
```

## Testing

Run comprehensive test suite:

```bash
# Unit tests
pytest tests/test_marketplace.py -v

# Smoke tests
python marketplace_smoke_test.py
```

Test coverage includes:
- Strategy registration and versioning
- Signal generation and determinism
- Cooldown and deduplication
- Risk enforcement
- User subscriptions
- Parameter validation
- Event emission
- Database schema

## Best Practices

### Strategy Implementation

1. **Pure Functions**: No side effects, no external calls
2. **Fast Execution**: Complete in < 100ms
3. **Deterministic**: Same inputs always produce same output
4. **Safe Parameters**: Validate all user inputs
5. **Clear Reasoning**: Provide actionable signal reasons

### Risk Management

1. **Conservative Limits**: Start with tight constraints
2. **Daily Resets**: Limits reset at market open
3. **Monitoring**: Check daily risk snapshots
4. **Escalation**: Alert on limit breaches
5. **Manual Intervention**: Quick stop procedures

### Observability

1. **Event Capture**: Log all events to primary datastore
2. **Real-Time Dashboards**: Monitor signal generation
3. **Performance Tracking**: Weekly returns analysis
4. **Leaderboard Updates**: Ranking by performance
5. **Compliance Reports**: Daily risk snapshots

## Integration Points

### With Execution Service

```python
# When signal generated, execution service:
# 1. Validates allocation is still available
# 2. Places order
# 3. Records in executed_signals table
# 4. Reports fills back to marketplace
```

### With Risk Service

```python
# Risk service subscribes to events:
# - StrategySignalGeneratedEvent → validate position size
# - StrategyStoppedEvent → release allocation
```

### With Notification Service

```python
# Notify users of:
# - New opportunities (signals generated)
# - Portfolio updates (fills, closures)
# - Performance alerts (daily summaries)
# - Risk warnings (limit breaches)
```

## Production Deployment Checklist

- [ ] All 20 unit tests passing
- [ ] Smoke test passing (6/6 components)
- [ ] Database schema applied
- [ ] Event bus configured and tested
- [ ] Risk limits reviewed with compliance
- [ ] Notification templates deployed
- [ ] Monitoring and alerting configured
- [ ] Runbooks documented
- [ ] Disaster recovery tested
- [ ] Performance load tested

## Support

For issues or questions regarding the Strategy Marketplace:

1. Check test files for usage examples
2. Review API documentation in docstrings
3. Run smoke tests to verify system health
4. Check logs for error details

## License

This implementation is part of the AI Trader Platform.
