"""
Phase 6: Example Backtest - Real-World Strategy

This example demonstrates:
1. Loading historical market data
2. Implementing a trading strategy
3. Running a backtest
4. Analyzing results
5. Verifying determinism across multiple runs
"""

import asyncio
import logging
from datetime import datetime, timedelta
from decimal import Decimal
import json
from typing import Dict, Any

from core.simulator import (
    MarketCandle,
    SimulatorConfig,
    BacktestOrchestrator,
    StrategyConfig,
)

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format='%(levelname)s: %(message)s')


# ============================================================================
# STRATEGY 1: Simple Moving Average Crossover
# ============================================================================

class SimpleMovingAverageCrossover:
    """
    SMA crossover strategy:
    - BUY when fast SMA crosses above slow SMA
    - SELL when fast SMA crosses below slow SMA
    - Position size: 10% of capital at risk
    """
    
    def __init__(self, fast_period: int = 5, slow_period: int = 20):
        self.fast_period = fast_period
        self.slow_period = slow_period
        self.price_history = []
        self.fast_sma = None
        self.slow_sma = None
        self.prev_fast_sma = None
        self.prev_slow_sma = None
    
    async def __call__(self, candle: MarketCandle, state: Dict[str, Any]) -> str:
        """
        Execute strategy logic for each candle.
        
        Args:
            candle: Current market candle
            state: Strategy state dict
            
        Returns:
            Signal: "BUY", "SELL", or "HOLD"
        """
        # Add price to history
        self.price_history.append(candle.close)
        
        # Keep only needed history
        if len(self.price_history) > self.slow_period:
            self.price_history.pop(0)
        
        # Wait for enough data
        if len(self.price_history) < self.slow_period:
            return "HOLD"
        
        # Calculate SMAs
        self.prev_fast_sma = self.fast_sma
        self.prev_slow_sma = self.slow_sma
        
        self.fast_sma = sum(self.price_history[-self.fast_period:]) / Decimal(self.fast_period)
        self.slow_sma = sum(self.price_history) / Decimal(len(self.price_history))
        
        # Generate signals
        if self.prev_fast_sma and self.prev_slow_sma:
            # Fast crosses above slow
            if self.prev_fast_sma <= self.prev_slow_sma and self.fast_sma > self.slow_sma:
                if state.get("position", 0) == 0:
                    return "BUY"
            
            # Fast crosses below slow
            if self.prev_fast_sma >= self.prev_slow_sma and self.fast_sma < self.slow_sma:
                if state.get("position", 0) > 0:
                    return "SELL"
        
        return "HOLD"


# ============================================================================
# STRATEGY 2: Volatility Mean Reversion
# ============================================================================

class VolatilityMeanReversion:
    """
    Mean reversion with volatility filter:
    - BUY when price drops 2 std devs below SMA
    - SELL when price returns to SMA
    - Only trade when volatility is elevated
    """
    
    def __init__(self, period: int = 20):
        self.period = period
        self.price_history = []
    
    async def __call__(self, candle: MarketCandle, state: Dict[str, Any]) -> str:
        """Execute volatility mean reversion strategy."""
        
        self.price_history.append(candle.close)
        if len(self.price_history) > self.period:
            self.price_history.pop(0)
        
        if len(self.price_history) < self.period:
            return "HOLD"
        
        # Calculate statistics
        prices = list(self.price_history)
        mean = sum(prices) / Decimal(len(prices))
        variance = sum((p - mean) ** 2 for p in prices) / Decimal(len(prices))
        std_dev = variance.sqrt()
        
        current_price = candle.close
        
        # BUY on extreme dip
        if current_price < mean - Decimal("2") * std_dev:
            if state.get("position", 0) == 0:
                return "BUY"
        
        # SELL when price recovers
        if current_price > mean and state.get("position", 0) > 0:
            return "SELL"
        
        return "HOLD"


# ============================================================================
# MARKET DATA GENERATOR - Synthetic Data for Demo
# ============================================================================

def generate_synthetic_market_data(
    symbol: str,
    start_time: datetime,
    num_candles: int,
    trend: str = "uptrend",
    volatility: float = 0.02,
) -> list[MarketCandle]:
    """
    Generate synthetic market data for backtesting.
    
    Args:
        symbol: Symbol name (e.g., "BTC/USD")
        start_time: Start datetime
        num_candles: Number of candles to generate
        trend: "uptrend", "downtrend", or "sideways"
        volatility: Candle volatility (0-1)
        
    Returns:
        List of MarketCandle objects
    """
    import random
    random.seed(42)  # For determinism in demo
    
    candles = []
    price = Decimal("50000")
    
    for i in range(num_candles):
        # Trend drift
        if trend == "uptrend":
            drift = Decimal("10")
        elif trend == "downtrend":
            drift = Decimal("-10")
        else:
            drift = Decimal("0")
        
        # Random walk
        change = (Decimal(random.gauss(0, float(volatility))) + drift / Decimal("1000")) * price
        
        open_price = price
        close_price = open_price + change
        high_price = max(open_price, close_price) * Decimal(f"{1 + volatility}")
        low_price = min(open_price, close_price) * Decimal(f"{1 - volatility}")
        
        candle = MarketCandle(
            timestamp=start_time + timedelta(hours=i),
            symbol=symbol,
            open=open_price,
            high=high_price,
            low=low_price,
            close=close_price,
            volume=Decimal(f"{10000 + random.random() * 5000}"),
        )
        
        candles.append(candle)
        price = close_price
    
    return candles


# ============================================================================
# BACKTEST RUNNER
# ============================================================================

async def run_example_backtest():
    """Run example backtest with SMA crossover strategy."""
    
    print("\n" + "╔" + "="*78 + "╗")
    print("║" + " "*20 + "PHASE 6 BACKTEST ENGINE - EXAMPLE RUN" + " "*21 + "║")
    print("╚" + "="*78 + "╝\n")
    
    # ========================================================================
    # SETUP
    # ========================================================================
    
    print("SETUP")
    print("-" * 80)
    
    # Configuration
    start_time = datetime(2024, 1, 1, 0, 0, 0)
    end_time = start_time + timedelta(days=30)
    num_candles = 30 * 24  # 30 days of hourly data
    
    print(f"Period: {start_time} to {end_time}")
    print(f"Interval: Hourly ({num_candles} candles)")
    print(f"Symbol: BTC/USD")
    print(f"Initial Capital: $10,000\n")
    
    # ========================================================================
    # GENERATE MARKET DATA
    # ========================================================================
    
    print("GENERATING MARKET DATA")
    print("-" * 80)
    
    market_data = generate_synthetic_market_data(
        symbol="BTC/USD",
        start_time=start_time,
        num_candles=num_candles,
        trend="uptrend",
        volatility=0.02,
    )
    
    print(f"Generated {len(market_data)} candles")
    print(f"Price range: ${market_data[0].close:.2f} → ${market_data[-1].close:.2f}\n")
    
    # ========================================================================
    # BACKTEST STRATEGY
    # ========================================================================
    
    print("RUNNING BACKTEST: Simple Moving Average Crossover")
    print("-" * 80)
    
    orchestrator = BacktestOrchestrator()
    
    strategy = SimpleMovingAverageCrossover(fast_period=5, slow_period=20)
    
    strategy_config = StrategyConfig(
        strategy_id="sma_crossover",
        strategy_func=strategy,
        initial_capital=Decimal("10000"),
        start_time=start_time,
        end_time=end_time,
        symbols=["BTC/USD"],
    )
    
    metrics = await orchestrator.backtest_strategy(
        strategy_config=strategy_config,
        market_data=market_data,
        run_name="example_run_1",
    )
    
    print(f"✅ Backtest completed\n")
    
    # ========================================================================
    # RESULTS
    # ========================================================================
    
    print("RESULTS")
    print("-" * 80)
    print(f"Initial Capital:     ${metrics.initial_capital:,.2f}")
    print(f"Final Capital:       ${metrics.final_capital:,.2f}")
    print(f"Total Return:        ${metrics.total_return:,.2f}")
    print(f"Return %:            {metrics.return_percent:.2f}%")
    print(f"\nTrade Statistics:")
    print(f"  Total Trades:      {metrics.total_trades}")
    print(f"  Winning Trades:    {metrics.winning_trades} ({metrics.win_rate:.1f}%)")
    print(f"  Losing Trades:     {metrics.losing_trades}")
    print(f"  Best Trade:        {metrics.best_trade:.2f}%")
    print(f"  Worst Trade:       {metrics.worst_trade:.2f}%")
    print(f"  Avg Trade:         {metrics.average_trade:.2f}%")
    print(f"\nRisk Metrics:")
    print(f"  Max Drawdown:      {metrics.max_drawdown:.2f}%")
    print(f"  Sharpe Ratio:      {metrics.sharpe_ratio:.2f}")
    print(f"  Sortino Ratio:     {metrics.sortino_ratio:.2f}")
    print()
    
    # ========================================================================
    # DETERMINISM VERIFICATION
    # ========================================================================
    
    print("DETERMINISM VERIFICATION")
    print("-" * 80)
    print("Running strategy 2 more times to verify identical results...\n")
    
    run_metrics = [metrics]
    
    for run_num in range(2, 4):
        print(f"Run {run_num}/3...", end="", flush=True)
        
        strategy = SimpleMovingAverageCrossover(fast_period=5, slow_period=20)
        strategy_config.strategy_func = strategy
        
        metrics = await orchestrator.backtest_strategy(
            strategy_config=strategy_config,
            market_data=market_data,
            run_name=f"example_run_{run_num}",
        )
        
        run_metrics.append(metrics)
        print(f" ✓ Return: {metrics.return_percent:.2f}%")
    
    # Verify all runs are identical
    is_deterministic = orchestrator.determinism_verifier.verify_determinism([
        "example_run_1",
        "example_run_2",
        "example_run_3",
    ])
    
    if is_deterministic:
        print("\n✅ SUCCESS: All 3 runs produced identical results!")
        print("   The simulator is 100% deterministic.\n")
    else:
        print("\n❌ FAILURE: Runs produced different results!")
        print("   There is a non-determinism in the simulator.\n")
    
    # ========================================================================
    # STRATEGY COMPARISON
    # ========================================================================
    
    print("STRATEGY COMPARISON")
    print("-" * 80)
    
    # Test mean reversion strategy
    print("Running Volatility Mean Reversion strategy...", end="", flush=True)
    
    strategy2 = VolatilityMeanReversion(period=20)
    strategy_config2 = StrategyConfig(
        strategy_id="mean_reversion",
        strategy_func=strategy2,
        initial_capital=Decimal("10000"),
        start_time=start_time,
        end_time=end_time,
        symbols=["BTC/USD"],
    )
    
    metrics2 = await orchestrator.backtest_strategy(
        strategy_config=strategy_config2,
        market_data=market_data,
        run_name="mean_reversion_run",
    )
    
    print("\n")
    print(f"SMA Crossover:       {run_metrics[0].return_percent:>8.2f}% | Trades: {run_metrics[0].total_trades:>3}")
    print(f"Mean Reversion:      {metrics2.return_percent:>8.2f}% | Trades: {metrics2.total_trades:>3}")
    print()
    
    # ========================================================================
    # EXPORT RESULTS
    # ========================================================================
    
    print("EXPORTING RESULTS")
    print("-" * 80)
    
    results_json = orchestrator.export_results("example_run_1", format="json")
    print(f"Results exported to JSON")
    
    # Show sample of exported data
    if isinstance(results_json, dict):
        print(f"  - Strategy ID: {results_json.get('strategy_id')}")
        print(f"  - Run Duration: {results_json.get('num_candles')} candles")
        print(f"  - Final Return: {results_json.get('metrics', {}).get('return_percent', 'N/A'):.2f}%")
    
    print("\n" + "="*80)
    print("✅ EXAMPLE BACKTEST COMPLETE")
    print("="*80 + "\n")


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    asyncio.run(run_example_backtest())
