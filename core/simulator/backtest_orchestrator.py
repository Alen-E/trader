"""
Backtest Orchestrator

Controls backtest execution, manages multiple strategies, handles capital allocation,
and produces comprehensive performance reports.
"""

import logging
from typing import List, Dict, Optional, Any, Callable, Tuple
from datetime import datetime
from decimal import Decimal
from dataclasses import dataclass
import asyncio
import json

from .models import MarketCandle, SimulatorConfig, SimulationResult
from .simulator_adapter import SimulatorAdapter
from .determinism_verifier import DeterminismVerifier

logger = logging.getLogger(__name__)


@dataclass
class StrategyConfig:
    """Configuration for a strategy to backtest."""
    
    strategy_id: str
    strategy_func: Callable  # Async function: (candle, state) -> "BUY"|"SELL"|"HOLD"
    initial_capital: Decimal
    start_time: datetime
    end_time: datetime
    symbols: List[str]


@dataclass
class BacktestMetrics:
    """Performance metrics from backtest."""
    
    strategy_id: str
    start_time: datetime
    end_time: datetime
    
    initial_capital: Decimal
    final_capital: Decimal
    total_return: Decimal
    return_percent: Decimal
    
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: Decimal
    
    max_drawdown: Decimal
    sharpe_ratio: Decimal
    sortino_ratio: Decimal
    
    best_trade: Decimal
    worst_trade: Decimal
    average_trade: Decimal
    
    def __str__(self) -> str:
        """Format metrics nicely."""
        return (
            f"Strategy: {self.strategy_id}\n"
            f"  Period: {self.start_time} to {self.end_time}\n"
            f"  Initial Capital: ${self.initial_capital:,.2f}\n"
            f"  Final Capital: ${self.final_capital:,.2f}\n"
            f"  Total Return: ${self.total_return:,.2f} ({self.return_percent:.2f}%)\n"
            f"  Trades: {self.total_trades} (W:{self.winning_trades} L:{self.losing_trades})\n"
            f"  Win Rate: {self.win_rate:.2f}%\n"
            f"  Sharpe: {self.sharpe_ratio:.2f} | Sortino: {self.sortino_ratio:.2f}\n"
            f"  Max Drawdown: {self.max_drawdown:.2f}%\n"
            f"  Best Trade: ${self.best_trade:,.2f} | Worst: ${self.worst_trade:,.2f}\n"
        )


class BacktestOrchestrator:
    """
    Orchestrates backtest execution.
    
    Features:
    - Single or multiple strategy backtests
    - Capital allocation
    - Determinism verification
    - Performance reporting
    - Walk-forward testing support
    """
    
    def __init__(self):
        self.simulators: Dict[str, SimulatorAdapter] = {}
        self.results: Dict[str, BacktestMetrics] = {}
        self.trade_logs: Dict[str, List[Dict[str, Any]]] = {}
        self.determinism_verifier = DeterminismVerifier()
        
        logger.info("BacktestOrchestrator initialized")
    
    async def backtest_strategy(
        self,
        strategy_config: StrategyConfig,
        market_data: List[MarketCandle],
        run_name: Optional[str] = None,
    ) -> BacktestMetrics:
        """
        Run a single strategy backtest.
        
        Args:
            strategy_config: Strategy configuration
            market_data: Historical market data (candles)
            run_name: Optional name for this run (for determinism tracking)
        
        Returns:
            BacktestMetrics with performance results
        """
        logger.info(f"Starting backtest: {strategy_config.strategy_id}")
        
        # Create simulator
        sim_config = SimulatorConfig(
            start_time=strategy_config.start_time,
            end_time=strategy_config.end_time,
        )
        
        simulator = SimulatorAdapter(sim_config)
        await simulator.connect()
        simulator.set_market_data(market_data)
        
        # Initialize strategy state
        strategy_state = {
            "position": 0,
            "entry_price": None,
            "trades": [],
            "equity_curve": [],
        }
        
        # Run backtest
        try:
            async for candle in simulator.replay_engine.replay():
                # Get strategy signal
                signal = await strategy_config.strategy_func(candle, strategy_state)
                
                # Execute signal
                await self._execute_signal(
                    simulator=simulator,
                    signal=signal,
                    candle=candle,
                    strategy_state=strategy_state,
                )
                
                # Record equity
                strategy_state["equity_curve"].append({
                    "timestamp": candle.timestamp.isoformat(),
                    "equity": float(sum(simulator.balances.values())),
                })
            
            # Close any open positions
            if strategy_state["position"] != 0:
                current_price = simulator.replay_engine.get_current_candle().close
                await self._execute_signal(
                    simulator=simulator,
                    signal="SELL" if strategy_state["position"] > 0 else "BUY",
                    candle=simulator.replay_engine.get_current_candle(),
                    strategy_state=strategy_state,
                )
        
        finally:
            await simulator.disconnect()
        
        # Calculate metrics
        metrics = self._calculate_metrics(
            strategy_config=strategy_config,
            simulator=simulator,
            strategy_state=strategy_state,
        )
        
        # Store results
        self.results[strategy_config.strategy_id] = metrics
        self.trade_logs[strategy_config.strategy_id] = strategy_state["trades"]
        
        # Record for determinism verification
        if run_name:
            self.determinism_verifier.record_run(
                run_id=run_name,
                fills=simulator.fills,
                balances=simulator.balances,
                config=sim_config,
            )
        
        logger.info(f"Backtest complete: {strategy_config.strategy_id}\n{metrics}")
        
        return metrics
    
    async def backtest_multiple_strategies(
        self,
        strategy_configs: List[StrategyConfig],
        market_data: List[MarketCandle],
    ) -> Dict[str, BacktestMetrics]:
        """
        Run multiple strategy backtests.
        
        Returns:
            Dict of strategy_id -> metrics
        """
        results = {}
        
        for config in strategy_configs:
            metrics = await self.backtest_strategy(
                strategy_config=config,
                market_data=market_data,
            )
            results[config.strategy_id] = metrics
        
        return results
    
    async def walk_forward_test(
        self,
        strategy_config: StrategyConfig,
        market_data: List[MarketCandle],
        window_size: int = 252,  # 1 year of trading days
        step_size: int = 21,  # 1 month
    ) -> Dict[str, Any]:
        """
        Perform walk-forward testing.
        
        Tests strategy on multiple windows to avoid overfitting.
        """
        logger.info(
            f"Starting walk-forward test: {strategy_config.strategy_id} "
            f"(window={window_size}, step={step_size})"
        )
        
        results = []
        
        for i in range(0, len(market_data) - window_size, step_size):
            window = market_data[i:i+window_size]
            
            metrics = await self.backtest_strategy(
                strategy_config=strategy_config,
                market_data=window,
                run_name=f"walk_forward_{i}",
            )
            
            results.append({
                "window": i,
                "period": f"{window[0].timestamp} to {window[-1].timestamp}",
                "metrics": metrics,
            })
        
        return {
            "strategy_id": strategy_config.strategy_id,
            "total_windows": len(results),
            "windows": results,
        }
    
    async def verify_determinism(
        self,
        strategy_config: StrategyConfig,
        market_data: List[MarketCandle],
        iterations: int = 3,
    ) -> bool:
        """
        Verify backtest determinism by running multiple times.
        
        Returns:
            True if all runs produce identical results.
        """
        logger.info(
            f"Verifying determinism: {strategy_config.strategy_id} "
            f"({iterations} iterations)"
        )
        
        run_ids = []
        
        for i in range(iterations):
            logger.info(f"  Run {i+1}/{iterations}...")
            
            run_name = f"determinism_{i}"
            await self.backtest_strategy(
                strategy_config=strategy_config,
                market_data=market_data,
                run_name=run_name,
            )
            
            run_ids.append(run_name)
        
        # Verify
        is_deterministic = self.determinism_verifier.verify_determinism(run_ids)
        
        if is_deterministic:
            logger.info(f"✅ Determinism verified: {len(run_ids)} identical runs")
        else:
            logger.error(f"❌ Determinism violation detected")
            comparison = self.determinism_verifier.compare_runs(run_ids[0], run_ids[1])
            logger.error(f"Comparison: {comparison}")
        
        return is_deterministic
    
    async def _execute_signal(
        self,
        simulator: SimulatorAdapter,
        signal: str,
        candle: MarketCandle,
        strategy_state: Dict[str, Any],
    ) -> None:
        """Execute trading signal."""
        if signal not in ("BUY", "SELL", "HOLD"):
            return
        
        if signal == "HOLD":
            return
        
        if signal == "BUY" and strategy_state["position"] == 0:
            # Calculate position size (fixed 100 USDT per trade for demo)
            # In real backtest, this would be configurable
            amount_usdt = Decimal("100")
            price = candle.close
            
            fill = simulator.execute_market_order(
                symbol=candle.symbol,
                side="BUY",
                quantity=amount_usdt / price,
                candle=candle,
            )
            
            if fill.quantity > 0:
                strategy_state["position"] = float(fill.quantity)
                strategy_state["entry_price"] = float(fill.price)
                strategy_state["trades"].append({
                    "type": "BUY",
                    "timestamp": candle.timestamp.isoformat(),
                    "price": float(fill.price),
                    "quantity": float(fill.quantity),
                })
        
        elif signal == "SELL" and strategy_state["position"] > 0:
            fill = simulator.execute_market_order(
                symbol=candle.symbol,
                side="SELL",
                quantity=Decimal(str(strategy_state["position"])),
                candle=candle,
            )
            
            if fill.quantity > 0:
                pnl = (fill.price - strategy_state["entry_price"]) * strategy_state["position"]
                strategy_state["position"] = 0
                strategy_state["entry_price"] = None
                strategy_state["trades"].append({
                    "type": "SELL",
                    "timestamp": candle.timestamp.isoformat(),
                    "price": float(fill.price),
                    "quantity": float(fill.quantity),
                    "pnl": float(pnl),
                })
    
    def _calculate_metrics(
        self,
        strategy_config: StrategyConfig,
        simulator: SimulatorAdapter,
        strategy_state: Dict[str, Any],
    ) -> BacktestMetrics:
        """Calculate performance metrics."""
        final_capital = sum(simulator.balances.values())
        total_return = final_capital - strategy_config.initial_capital
        return_percent = (total_return / strategy_config.initial_capital * 100) if strategy_config.initial_capital > 0 else Decimal("0")
        
        trades = strategy_state["trades"]
        buy_trades = [t for t in trades if t["type"] == "BUY"]
        sell_trades = [t for t in trades if t["type"] == "SELL"]
        
        # Calculate win rate
        winning_trades = sum(1 for t in trades if t.get("pnl", 0) > 0)
        losing_trades = sum(1 for t in trades if t.get("pnl", 0) < 0)
        total_trades = len([t for t in trades if "pnl" in t])
        
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else Decimal("0")
        
        # Calculate trade statistics
        pnls = [t.get("pnl", 0) for t in trades if "pnl" in t]
        best_trade = max(pnls) if pnls else Decimal("0")
        worst_trade = min(pnls) if pnls else Decimal("0")
        average_trade = (sum(pnls) / len(pnls)) if pnls else Decimal("0")
        
        # Simplified metrics (for full Sharpe/Sortino, need daily returns)
        equity_curve = strategy_state["equity_curve"]
        max_drawdown = self._calculate_max_drawdown(equity_curve) if equity_curve else Decimal("0")
        
        return BacktestMetrics(
            strategy_id=strategy_config.strategy_id,
            start_time=strategy_config.start_time,
            end_time=strategy_config.end_time,
            initial_capital=strategy_config.initial_capital,
            final_capital=final_capital,
            total_return=total_return,
            return_percent=return_percent,
            total_trades=total_trades,
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=win_rate,
            max_drawdown=max_drawdown,
            sharpe_ratio=Decimal("0"),  # Simplified
            sortino_ratio=Decimal("0"),  # Simplified
            best_trade=Decimal(str(best_trade)) if best_trade else Decimal("0"),
            worst_trade=Decimal(str(worst_trade)) if worst_trade else Decimal("0"),
            average_trade=average_trade,
        )
    
    @staticmethod
    def _calculate_max_drawdown(equity_curve: List[Dict[str, Any]]) -> Decimal:
        """Calculate maximum drawdown."""
        if not equity_curve:
            return Decimal("0")
        
        peaks = []
        peak = equity_curve[0]["equity"]
        
        for point in equity_curve:
            if point["equity"] > peak:
                peak = point["equity"]
            
            if peak > 0:
                drawdown = (peak - point["equity"]) / peak * 100
                peaks.append(drawdown)
        
        return Decimal(str(max(peaks))) if peaks else Decimal("0")
    
    def export_results(self, strategy_id: str, format: str = "json") -> str:
        """Export backtest results."""
        if strategy_id not in self.results:
            raise ValueError(f"No results for strategy: {strategy_id}")
        
        metrics = self.results[strategy_id]
        trades = self.trade_logs.get(strategy_id, [])
        
        if format == "json":
            data = {
                "strategy_id": metrics.strategy_id,
                "period": {
                    "start": metrics.start_time.isoformat(),
                    "end": metrics.end_time.isoformat(),
                },
                "performance": {
                    "initial_capital": str(metrics.initial_capital),
                    "final_capital": str(metrics.final_capital),
                    "total_return": str(metrics.total_return),
                    "return_percent": str(metrics.return_percent),
                },
                "trades": {
                    "total": metrics.total_trades,
                    "winning": metrics.winning_trades,
                    "losing": metrics.losing_trades,
                    "win_rate": str(metrics.win_rate),
                },
                "risks": {
                    "max_drawdown": str(metrics.max_drawdown),
                    "sharpe_ratio": str(metrics.sharpe_ratio),
                },
                "trade_log": trades,
            }
            return json.dumps(data, indent=2)
        
        else:
            return str(metrics)
