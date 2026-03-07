"""
Phase 6: Deterministic Execution Simulator & Backtesting Engine

Core modules exported for use in trading platform.
"""

from .models import (
    MarketCandle,
    OrderBookLevel,
    OrderBookSnapshot,
    SimulatorConfig,
    SimulatedFill,
    OrderMatchStatus,
    LatencyModel,
    ReplayCheckpoint,
    SimulationResult,
)

from .market_replay import MarketReplayEngine

from .execution_simulator import (
    OrderBookMatcher,
    ExecutionSimulator,
)

from .determinism_verifier import (
    DeterminismVerifier,
    DeterminismTest,
)

from .simulator_adapter import SimulatorAdapter

from .backtest_orchestrator import (
    BacktestOrchestrator,
    StrategyConfig,
    BacktestMetrics,
)

__all__ = [
    # Models
    "MarketCandle",
    "OrderBookLevel",
    "OrderBookSnapshot",
    "SimulatorConfig",
    "SimulatedFill",
    "OrderMatchStatus",
    "LatencyModel",
    "ReplayCheckpoint",
    "SimulationResult",
    
    # Market Replay
    "MarketReplayEngine",
    
    # Execution
    "OrderBookMatcher",
    "ExecutionSimulator",
    
    # Determinism
    "DeterminismVerifier",
    "DeterminismTest",
    
    # Adapter
    "SimulatorAdapter",
    
    # Backtest
    "BacktestOrchestrator",
    "StrategyConfig",
    "BacktestMetrics",
]
