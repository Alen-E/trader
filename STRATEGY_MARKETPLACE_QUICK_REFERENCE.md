# Strategy Marketplace - Quick Reference

## File Locations

```
c:\Users\HP\Desktop\x\ai_trader2\services\strategy_service\
├── app/marketplace/
│   ├── marketplace_models.py          (Events & data classes)
│   ├── strategy_base.py               (Abstract interface)
│   ├── strategy_registry.py           (Registry & versioning)
│   ├── signal_engine.py               (Signal execution)
│   ├── risk_manager.py                (Risk constraints)
│   ├── user_strategies.py             (Subscription mgmt)
│   ├── marketplace_db_schema.py       (Database schema)
│   └── __init__.py                    (Public API)
├── tests/
│   └── test_marketplace.py            (20 unit tests)
└── marketplace_smoke_test.py          (Integration test)
```

## Core Classes

### StrategyInterface
```python
class MyStrategy(StrategyInterface):
    def generate_signal(self, features, user_parameters, state=None):
        # Return: StrategySignal or None
```

### StrategyRegistry
```python
registry = StrategyRegistry()
registration, event = registry.register_strategy(StrategyClass, metadata)
registry.deprecate_strategy(strategy_id)
registry.get_strategy(strategy_id, version)
registry.list_strategies()
registry.search_by_symbols(["BTCUSDT"])
```

### SignalEngine
```python
engine = SignalEngine(registry, risk_manager)
engine.set_signal_generated_callback(callback)
engine.set_signal_skipped_callback(callback)
signal, skip_event = engine.execute_strategy(...)
engine.verify_determinism(strategy_id)
```

### RiskManager
```python
risk_mgr = RiskManager()
allocation, error = risk_mgr.allocate_strategy(...)
position, error = risk_mgr.open_position(...)
risk_mgr.close_position(subscription_id)
risk_mgr.calculate_user_total_risk(user_id)
```

### UserStrategyManager
```python
mgr = UserStrategyManager(registry, risk_manager)
subscription, event, error = mgr.subscribe(...)
subscription, event, error = mgr.pause_subscription(sub_id)
subscription, event, error = mgr.resume_subscription(sub_id)
subscription, event, error = mgr.stop_subscription(sub_id, final_pnl)
metrics = mgr.get_metrics(subscription_id)
```

## Common Enums

```python
# Signal types
SignalType.BUY
SignalType.SELL
SignalType.HOLD

# Subscription status
SubscriptionStatus.ACTIVE
SubscriptionStatus.PAUSED
SubscriptionStatus.STOPPED

# Signal origin
SignalOrigin.SCHEDULED
SignalOrigin.MANUAL
SignalOrigin.WEBHOOK

# Strategy status
StrategyStatus.REGISTERED
StrategyStatus.DEPRECATED
StrategyStatus.DISCONTINUED
```

## Events

```python
# Strategy lifecycle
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

# Performance
StrategyPerformanceUpdatedEvent
```

## Key Data Structures

```python
# Strategy metadata
StrategyBase(
    strategy_id="id",
    name="Name",
    version="1.0.0",
    supported_symbols=("BTC",),
    timeframe="1h",
)

# Risk constraints
RiskConstraint(
    max_allocation_per_user=Decimal("10000"),
    daily_loss_limit_pct=Decimal("-2.0"),
    max_position_cap=Decimal("50000"),
    max_concurrent_positions=10,
)

# Market features
StrategyFeatures(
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

# Generated signal
StrategySignal(
    signal_id="sig_123",
    strategy_id="strategy",
    user_id="user",
    symbol="BTCUSDT",
    signal_type=SignalType.BUY,
    confidence=Decimal("0.85"),
    entry_price=Decimal("50000"),
    stop_loss=Decimal("49000"),
    take_profit=Decimal("51000"),
    position_size=Decimal("1.0"),
)

# User subscription
UserStrategySubscription(
    subscription_id="sub_123",
    user_id="user",
    strategy_id="strategy",
    strategy_version="1.0.0",
    custom_parameters={"fast_ma": 10},
    allocation_amount=Decimal("5000"),
    status=SubscriptionStatus.ACTIVE,
    created_at=datetime.utcnow(),
    updated_at=datetime.utcnow(),
)
```

## Testing

```bash
# Run all tests
pytest tests/test_marketplace.py -v

# Run specific test class
pytest tests/test_marketplace.py::TestSignalEngine -v

# Run smoke tests
python marketplace_smoke_test.py

# Expected result: All 20 tests pass + 6/6 smoke tests pass
```

## Typical Workflow

```python
# 1. Setup
from app.marketplace import *

registry = StrategyRegistry()
risk_mgr = RiskManager()
signal_engine = SignalEngine(registry, risk_mgr)
sub_mgr = UserStrategyManager(registry, risk_mgr)

# 2. Register strategy
my_strategy_metadata = StrategyBase(
    strategy_id="my_strat",
    name="My Strategy",
    version="1.0.0",
    supported_symbols=("BTCUSDT",),
)
registry.register_strategy(MyStrategyClass, my_strategy_metadata)

# 3. Subscribe user
subscription, event, error = sub_mgr.subscribe(
    user_id="user_123",
    strategy_id="my_strat",
    strategy_version="1.0.0",
    allocation_amount=Decimal("5000"),
)

# 4. Generate signals
features = StrategyFeatures(...)
signal, skip_event = signal_engine.execute_strategy(
    subscription_id=subscription.subscription_id,
    user_id="user_123",
    strategy_id="my_strat",
    strategy_version="1.0.0",
    symbol="BTCUSDT",
    features=features,
    user_parameters=subscription.custom_parameters,
)

# 5. Process signal (in execution service)
if signal:
    # Place order, record execution
    pass

# 6. Track performance
metrics = sub_mgr.get_metrics(subscription.subscription_id)

# 7. Manage subscription lifecycle
sub_mgr.pause_subscription(subscription.subscription_id)
sub_mgr.resume_subscription(subscription.subscription_id)
sub_mgr.stop_subscription(subscription.subscription_id, final_pnl)
```

## Key Features

✓ Strategy versioning and deprecation  
✓ Per-user allocation constraints  
✓ Deterministic signal generation  
✓ Cooldown and deduplication  
✓ Risk position tracking  
✓ Daily loss limits  
✓ Full event emission  
✓ Replay-safe operations  
✓ Comprehensive test coverage  
✓ Production-ready schema  

## Error Handling

```python
# Subscriptions return (subscription, event, error)
if error:
    print(f"Subscription failed: {error}")

# Allocations return (record, error)
if error:
    print(f"Allocation failed: {error}")

# Strategy execution returns (signal, skip_event)
if not signal and skip_event:
    print(f"Signal skipped: {skip_event.reason}")
```

## Performance

- Signal generation: < 100ms
- Registry lookup: O(1)
- Risk checks: O(1)
- Event emission: Async-safe
- Test suite: ~0.14 seconds
- Smoke tests: ~1 second

## API Summary

| Method | Purpose |
|--------|---------|
| `registry.register_strategy()` | Add new strategy |
| `registry.deprecate_strategy()` | Mark as deprecated |
| `registry.get_strategy()` | Retrieve strategy |
| `registry.list_strategies()` | List all strategies |
| `signal_engine.execute_strategy()` | Generate signal |
| `signal_engine.verify_determinism()` | Check consistency |
| `risk_mgr.allocate_strategy()` | Create allocation |
| `risk_mgr.open_position()` | Open position |
| `risk_mgr.close_position()` | Close position |
| `sub_mgr.subscribe()` | Create subscription |
| `sub_mgr.pause_subscription()` | Pause sub |
| `sub_mgr.resume_subscription()` | Resume sub |
| `sub_mgr.stop_subscription()` | Stop sub |
