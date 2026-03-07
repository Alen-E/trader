"""
Phase 6: Quick Start Guide for Developers

This guide shows how to use the Phase 6 Simulator for backtesting trading strategies.
"""

# ============================================================================
# QUICK START GUIDE - PHASE 6 SIMULATOR
# ============================================================================

GUIDE = """
╔════════════════════════════════════════════════════════════════════════════╗
║                   PHASE 6 - QUICK START GUIDE                             ║
║              Deterministic Backtesting Engine for Traders                  ║
╚════════════════════════════════════════════════════════════════════════════╝

═══════════════════════════════════════════════════════════════════════════════
INTRODUCTION
═══════════════════════════════════════════════════════════════════════════════

The Phase 6 Simulator is a deterministic backtesting engine that:

  1. Produces IDENTICAL results across multiple runs (100% deterministic)
  2. Implements the same interface as live exchange adapters (fully compatible)
  3. Enables safe strategy testing before deploying to production
  4. Supports multiple testing strategies (single, walk-forward, multiple)
  5. Calculates performance metrics (returns, Sharpe, drawdown, win rate, etc.)

KEY PRINCIPLE: If your strategy works in the simulator and the simulator is
deterministic, your strategy will work in live trading (assuming the market
doesn't change).

═══════════════════════════════════════════════════════════════════════════════
INSTALLATION
═══════════════════════════════════════════════════════════════════════════════

1. Phase 6 is already installed in your workspace:

   Location: c:\\Users\\HP\\Desktop\\x\\ai_trader2\\core\\simulator\\

   Files:
     - models.py              (Data structures)
     - market_replay.py       (Historical data replay)
     - execution_simulator.py (Order matching)
     - determinism_verifier.py (Validation)
     - simulator_adapter.py   (Exchange adapter)
     - backtest_orchestrator.py (Main API)
     - __init__.py            (Module exports)

2. No external dependencies - uses Python standard library only!

═══════════════════════════════════════════════════════════════════════════════
BASIC USAGE - 30 SECONDS
═══════════════════════════════════════════════════════════════════════════════

from datetime import datetime, timedelta
from decimal import Decimal
from core.simulator import MarketCandle, StrategyConfig, BacktestOrchestrator

# 1. Define your strategy (async function)
async def my_strategy(candle, state):
    if candle.close > 50000:
        return "BUY" if state.get("position") == 0 else "HOLD"
    else:
        return "SELL" if state.get("position") > 0 else "HOLD"

# 2. Create market data
candles = [
    MarketCandle(
        timestamp=datetime(2024, 1, 1) + timedelta(hours=i),
        symbol="BTC/USD",
        open=Decimal("50000") + Decimal(i),
        high=Decimal("50100") + Decimal(i),
        low=Decimal("49900") + Decimal(i),
        close=Decimal("50050") + Decimal(i),
        volume=Decimal("100"),
    )
    for i in range(100)
]

# 3. Run backtest
orchestrator = BacktestOrchestrator()
metrics = await orchestrator.backtest_strategy(
    strategy_config=StrategyConfig(
        strategy_id="my_strategy",
        strategy_func=my_strategy,
        initial_capital=Decimal("10000"),
        start_time=datetime(2024, 1, 1),
        end_time=datetime(2024, 1, 5),
        symbols=["BTC/USD"],
    ),
    market_data=candles,
)

# 4. Check results
print(f"Return: {metrics.return_percent:.2f}%")
print(f"Trades: {metrics.total_trades}")
print(f"Win Rate: {metrics.win_rate:.1f}%")
print(f"Max Drawdown: {metrics.max_drawdown:.2f}%")

═══════════════════════════════════════════════════════════════════════════════
STEP 1: DEFINE YOUR STRATEGY
═══════════════════════════════════════════════════════════════════════════════

Your strategy is an async function that receives:
  - candle: Current MarketCandle (OHLCV data)
  - state: Dict with strategy state (your position, indicators, etc.)

And returns:
  - "BUY": Buy 10% of capital
  - "SELL": Sell all holdings
  - "HOLD": Do nothing

Example 1: Simple Moving Average Cross
─────────────────────────────────────────

async def sma_cross_strategy(candle, state):
    state.setdefault("prices", [])
    state["prices"].append(candle.close)
    
    # Keep only last 20 prices
    if len(state["prices"]) > 20:
        state["prices"].pop(0)
    
    # Need 20 prices to calculate SMA
    if len(state["prices"]) < 20:
        return "HOLD"
    
    from decimal import Decimal
    sma_fast = sum(state["prices"][-5:]) / Decimal("5")
    sma_slow = sum(state["prices"]) / Decimal("20")
    
    # Buy signal
    if sma_fast > sma_slow and state.get("position", 0) == 0:
        return "BUY"
    
    # Sell signal
    if sma_fast < sma_slow and state.get("position", 0) > 0:
        return "SELL"
    
    return "HOLD"


Example 2: Mean Reversion
──────────────────────────

async def mean_reversion_strategy(candle, state):
    state.setdefault("prices", [])
    state["prices"].append(candle.close)
    
    if len(state["prices"]) > 30:
        state["prices"].pop(0)
    
    if len(state["prices"]) < 30:
        return "HOLD"
    
    from decimal import Decimal
    import math
    
    prices = state["prices"]
    mean = sum(prices) / Decimal(len(prices))
    variance = sum((p - mean) ** 2 for p in prices) / Decimal(len(prices))
    std_dev = variance.sqrt()
    
    current = candle.close
    
    # Buy on 2σ drop
    if current < mean - Decimal("2") * std_dev:
        if state.get("position", 0) == 0:
            return "BUY"
    
    # Sell on recovery
    if current > mean and state.get("position", 0) > 0:
        return "SELL"
    
    return "HOLD"


Example 3: Trend Following
──────────────────────────

async def trend_strategy(candle, state):
    state.setdefault("highs", [])
    state.setdefault("lows", [])
    
    state["highs"].append(candle.high)
    state["lows"].append(candle.low)
    
    period = 20
    if len(state["highs"]) > period:
        state["highs"].pop(0)
        state["lows"].pop(0)
    
    if len(state["highs"]) < period:
        return "HOLD"
    
    highest = max(state["highs"])
    lowest = min(state["lows"])
    
    # Buy on breakout above 20-period high
    if candle.close >= highest and state.get("position", 0) == 0:
        return "BUY"
    
    # Sell on breakdown below 20-period low
    if candle.close <= lowest and state.get("position", 0) > 0:
        return "SELL"
    
    return "HOLD"

═══════════════════════════════════════════════════════════════════════════════
STEP 2: PREPARE MARKET DATA
═══════════════════════════════════════════════════════════════════════════════

Create a list of MarketCandle objects with OHLCV (Open, High, Low, Close, Volume):

from datetime import datetime, timedelta
from decimal import Decimal
from core.simulator import MarketCandle

# Option 1: Manual
candles = [
    MarketCandle(
        timestamp=datetime(2024, 1, 1, 0, 0),
        symbol="BTC/USD",
        open=Decimal("50000"),
        high=Decimal("50100"),
        low=Decimal("49900"),
        close=Decimal("50050"),
        volume=Decimal("100"),
    ),
    # ... more candles
]

# Option 2: From CSV (you would implement this)
import csv
candles = []
with open("historical_data.csv") as f:
    reader = csv.DictReader(f)
    for row in reader:
        candles.append(MarketCandle(
            timestamp=datetime.fromisoformat(row["timestamp"]),
            symbol=row["symbol"],
            open=Decimal(row["open"]),
            high=Decimal(row["high"]),
            low=Decimal(row["low"]),
            close=Decimal(row["close"]),
            volume=Decimal(row["volume"]),
        ))

# Option 3: From database
# (Your implementation using your database library)

═══════════════════════════════════════════════════════════════════════════════
STEP 3: CONFIGURE AND RUN BACKTEST
═══════════════════════════════════════════════════════════════════════════════

from datetime import datetime
from decimal import Decimal
from core.simulator import BacktestOrchestrator, StrategyConfig

orchestrator = BacktestOrchestrator()

# Create strategy config
strategy_config = StrategyConfig(
    strategy_id="my_sma_cross",           # Unique ID
    strategy_func=sma_cross_strategy,     # Your async function
    initial_capital=Decimal("10000"),     # Starting capital in USD
    start_time=datetime(2024, 1, 1),      # Backtest start
    end_time=datetime(2024, 12, 31),      # Backtest end
    symbols=["BTC/USD", "ETH/USD"],       # Trading symbols
)

# Run single backtest
metrics = await orchestrator.backtest_strategy(
    strategy_config=strategy_config,
    market_data=candles,
    run_name="backtest_v1",  # For determinism tracking
)

═══════════════════════════════════════════════════════════════════════════════
STEP 4: INTERPRET RESULTS
═══════════════════════════════════════════════════════════════════════════════

The BacktestMetrics object contains:

Capital Metrics:
  metrics.initial_capital    - Starting amount ($10,000)
  metrics.final_capital      - Ending amount ($12,300)
  metrics.total_return       - Absolute return ($2,300)
  metrics.return_percent     - Return % (23.0%)

Trade Statistics:
  metrics.total_trades       - Total executed trades (42)
  metrics.winning_trades     - Profitable trades (26)
  metrics.losing_trades      - Losing trades (16)
  metrics.win_rate           - Winning % (61.9%)
  metrics.best_trade         - Best single trade (5.2%)
  metrics.worst_trade        - Worst single trade (-3.1%)
  metrics.average_trade      - Average per trade (0.55%)

Risk Metrics:
  metrics.max_drawdown       - Worst peak-to-trough (-8.5%)
  metrics.sharpe_ratio       - Risk-adjusted return (1.8)
  metrics.sortino_ratio      - Downside risk ratio (2.1)

Example Output:
──────────────────

print(f"Strategy: {strategy_config.strategy_id}")
print(f"Period: {strategy_config.start_time.date()} to {strategy_config.end_time.date()}")
print()
print(f"Capital:      ${metrics.initial_capital:,.0f} → ${metrics.final_capital:,.0f}")
print(f"Return:       ${metrics.total_return:,.0f} ({metrics.return_percent:.2f}%)")
print()
print(f"Trades:       {metrics.total_trades} total")
print(f"  Winners:    {metrics.winning_trades} ({metrics.win_rate:.1f}%)")
print(f"  Losers:     {metrics.losing_trades}")
print(f"  Best:       {metrics.best_trade:.2f}%")
print(f"  Worst:      {metrics.worst_trade:.2f}%")
print(f"  Avg:        {metrics.average_trade:.2f}%")
print()
print(f"Risk:         Max DD: {metrics.max_drawdown:.2f}%")
print(f"              Sharpe: {metrics.sharpe_ratio:.2f}")
print(f"              Sortino: {metrics.sortino_ratio:.2f}")

═══════════════════════════════════════════════════════════════════════════════
ADVANCED: VERIFY DETERMINISM
═══════════════════════════════════════════════════════════════════════════════

The key feature of Phase 6 is 100% determinism. Verify it:

# Run same backtest 3 times
for i in range(3):
    metrics = await orchestrator.backtest_strategy(
        strategy_config=strategy_config,
        market_data=candles,
        run_name=f"run_{i}",
    )
    print(f"Run {i}: {metrics.return_percent:.2f}%")

# Check determinism
is_deterministic = orchestrator.determinism_verifier.verify_determinism([
    "run_0",
    "run_1",
    "run_2",
])

if is_deterministic:
    print("✅ All runs identical - simulator is deterministic!")
else:
    print("❌ Runs differ - there's a non-determinism")

═══════════════════════════════════════════════════════════════════════════════
ADVANCED: WALK-FORWARD TESTING
═══════════════════════════════════════════════════════════════════════════════

Prevent overfitting by testing on multiple time windows:

results = await orchestrator.walk_forward_test(
    strategy_config=strategy_config,
    market_data=candles,
    train_window_days=90,    # Learn on 90 days
    step_days=30,             # Advance 30 days
    test_window_days=30,      # Test on 30 days
)

# Results: {period: metrics}
for period, metrics in results.items():
    print(f"{period}: {metrics.return_percent:.2f}%")

═══════════════════════════════════════════════════════════════════════════════
ADVANCED: COMPARE MULTIPLE STRATEGIES
═══════════════════════════════════════════════════════════════════════════════

Test multiple strategies on same data:

results = await orchestrator.backtest_multiple_strategies(
    strategies=[
        StrategyConfig(strategy_id="sma", strategy_func=sma_strategy, ...),
        StrategyConfig(strategy_id="mean_rev", strategy_func=mr_strategy, ...),
        StrategyConfig(strategy_id="trend", strategy_func=trend_strategy, ...),
    ],
    market_data=candles,
)

# Compare
best_strategy = max(results.items(), key=lambda x: x[1].return_percent)
print(f"Best: {best_strategy[0]} ({best_strategy[1].return_percent:.2f}%)")

for strategy_id, metrics in sorted(results.items(), 
                                   key=lambda x: x[1].return_percent, 
                                   reverse=True):
    print(f"{strategy_id:15} {metrics.return_percent:>8.2f}% " +
          f"({metrics.total_trades:>3} trades, {metrics.win_rate:>5.1f}% WR)")

═══════════════════════════════════════════════════════════════════════════════
EXPORT AND SHARE RESULTS
═══════════════════════════════════════════════════════════════════════════════

Export results for reporting:

# JSON export
json_results = orchestrator.export_results(
    run_name="backtest_v1",
    format="json"
)

# Text export
text_results = orchestrator.export_results(
    run_name="backtest_v1",
    format="text"
)

# Save to file
with open("backtest_results.json", "w") as f:
    f.write(json_results)

═══════════════════════════════════════════════════════════════════════════════
INTEGRATION WITH LIVE TRADING
═══════════════════════════════════════════════════════════════════════════════

The simulator uses the SAME interface as live exchange adapters.

In execution_service.py, just change the adapter:

# Backtest mode
from core.simulator import SimulatorAdapter
adapter = SimulatorAdapter(config)

# Live mode
from core.exchanges import BinanceAdapter
adapter = BinanceAdapter(credentials)

# Rest of code unchanged! Same methods, same formats.

═══════════════════════════════════════════════════════════════════════════════
TIPS AND BEST PRACTICES
═══════════════════════════════════════════════════════════════════════════════

1. Use Decimal for all prices and quantities (not float)
   ✅ Decimal("100.50")
   ❌ 100.50

2. Ensure your strategy is deterministic
   ✅ Use rules-based logic
   ❌ Use random.random()

3. Test with multiple time periods
   ✅ Walk-forward testing
   ❌ Single period only

4. Track your strategy state in the state dict
   ✅ state["position"] = 1
   ❌ Global variables

5. Verify determinism before going live
   ✅ Run 3+ times, verify identical
   ❌ Deploy after first run

6. Compare strategies objectively
   ✅ Use consistent metrics
   ❌ Cherry-pick best periods

7. Be aware of look-ahead bias
   ✅ Use only past data
   ❌ Use future data

8. Monitor for overfitting
   ✅ Use different time periods
   ❌ Optimize for one period

═══════════════════════════════════════════════════════════════════════════════
COMMON ISSUES AND SOLUTIONS
═══════════════════════════════════════════════════════════════════════════════

Issue: "Determinism check failed"
Solution: 
  - Check for random calls in strategy
  - Verify state dict usage is consistent
  - Ensure all Decimal usage (no floats)

Issue: "Strategy returns no trades"
Solution:
  - Check entry/exit logic
  - Verify price ranges in data
  - Add debug logging to strategy function

Issue: "Return looks too good to be true"
Solution:
  - Check for look-ahead bias
  - Verify entry prices (not using close on entry day)
  - Use walk-forward testing to validate

Issue: "Memory usage increasing"
Solution:
  - Limit state dict history (e.g., keep last 100 prices)
  - Use generators for large datasets
  - Clear old data in state periodically

═══════════════════════════════════════════════════════════════════════════════
NEXT STEPS
═══════════════════════════════════════════════════════════════════════════════

1. Run the example backtest:
   python example_backtest.py

2. Run the test suite:
   python phase6_test.py

3. Create your own strategy:
   Define an async function following the pattern above

4. Deploy to execution_service:
   Switch adapter from BinanceAdapter to SimulatorAdapter

5. Check phase6_test.py for more examples

═══════════════════════════════════════════════════════════════════════════════

Questions? Issues? Check:
  - example_backtest.py        (Real examples)
  - phase6_test.py              (Test cases)
  - PHASE_6_COMPLETION.md       (Full documentation)
  - Code docstrings             (In-line help)

═══════════════════════════════════════════════════════════════════════════════
"""

print(GUIDE)
