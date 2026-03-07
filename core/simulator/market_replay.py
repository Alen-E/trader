"""
Market Replay Engine

Deterministically replays historical market data tick-by-tick or candle-by-candle.
Drives the entire simulation clock forward with guaranteed ordering.
"""

import logging
from typing import List, Optional, Dict, Any, AsyncIterator
from datetime import datetime, timedelta
from decimal import Decimal
import asyncio

from .models import MarketCandle, OrderBookSnapshot, SimulatorConfig, ReplayCheckpoint

logger = logging.getLogger(__name__)


class MarketReplayEngine:
    """
    Replays historical market data deterministically.
    
    Key features:
    - Deterministic time ordering
    - Support for pause/resume/rewind
    - Checkpoint/restore capability
    - No data race conditions
    """
    
    def __init__(self, config: SimulatorConfig):
        """Initialize replay engine."""
        self.config = config
        self.candles: List[MarketCandle] = []
        self.orderbook_snapshots: Dict[str, List[OrderBookSnapshot]] = {}
        
        self.current_index = 0
        self.current_time = config.start_time
        self.is_paused = False
        self.speed_multiplier = 1.0
        
        # State tracking
        self.events_emitted = 0
        self.checkpoints: Dict[int, ReplayCheckpoint] = {}
        
        logger.info(
            f"MarketReplayEngine initialized: "
            f"range=[{config.start_time}, {config.end_time}]"
        )
    
    def add_candles(self, candles: List[MarketCandle]) -> None:
        """Load historical candles."""
        # Validate ordering
        for i in range(1, len(candles)):
            if candles[i].timestamp <= candles[i-1].timestamp:
                raise ValueError(
                    f"Candles must be time-ordered. "
                    f"Candle {i}: {candles[i].timestamp} <= "
                    f"Candle {i-1}: {candles[i-1].timestamp}"
                )
        
        self.candles = sorted(candles, key=lambda c: c.timestamp)
        logger.info(f"Loaded {len(self.candles)} candles")
    
    def add_orderbook_snapshots(
        self,
        symbol: str,
        snapshots: List[OrderBookSnapshot]
    ) -> None:
        """Load order book snapshots."""
        # Validate ordering
        for i in range(1, len(snapshots)):
            if snapshots[i].timestamp <= snapshots[i-1].timestamp:
                raise ValueError(
                    f"Orderbook snapshots must be time-ordered"
                )
        
        self.orderbook_snapshots[symbol] = sorted(
            snapshots,
            key=lambda s: s.timestamp
        )
        logger.info(
            f"Loaded {len(snapshots)} order book snapshots for {symbol}"
        )
    
    async def replay(self) -> AsyncIterator[MarketCandle]:
        """
        Replay candles one by one.
        
        Yields:
            MarketCandle objects in deterministic time order.
        """
        if not self.candles:
            logger.warning("No candles to replay")
            return
        
        self.current_index = 0
        self.current_time = self.config.start_time
        
        for candle in self.candles:
            # Check time bounds
            if candle.timestamp > self.config.end_time:
                break
            
            # Handle pause
            while self.is_paused:
                await asyncio.sleep(0.01)
            
            self.current_time = candle.timestamp
            self.events_emitted += 1
            
            yield candle
            
            self.current_index += 1
            
            # Apply speed multiplier if needed
            if self.speed_multiplier < 1.0:
                await asyncio.sleep(0.01 * self.speed_multiplier)
    
    def get_current_candle(self) -> Optional[MarketCandle]:
        """Get the current candle (or None if at end)."""
        if self.current_index < len(self.candles):
            return self.candles[self.current_index]
        return None
    
    def get_candles_window(
        self,
        look_back: int = 100,
        symbol: Optional[str] = None
    ) -> List[MarketCandle]:
        """
        Get a window of historical candles for analysis.
        
        Args:
            look_back: Number of candles to return.
            symbol: Symbol filter (if candles have different symbols).
        
        Returns:
            List of historical candles (never includes future data).
        """
        if self.current_index < 1:
            return []
        
        start = max(0, self.current_index - look_back)
        end = self.current_index
        
        window = self.candles[start:end]
        
        if symbol:
            window = [c for c in window if c.symbol == symbol]
        
        return window
    
    def peek_ahead(self, steps: int = 1) -> Optional[MarketCandle]:
        """
        Peek ahead at future data (for testing look-ahead bias).
        
        Note: Using this in a strategy is look-ahead bias!
        """
        future_index = self.current_index + steps
        if future_index < len(self.candles):
            return self.candles[future_index]
        return None
    
    def get_orderbook_at_time(
        self,
        symbol: str,
        timestamp: datetime
    ) -> Optional[OrderBookSnapshot]:
        """Get the orderbook snapshot at or before a timestamp."""
        if symbol not in self.orderbook_snapshots:
            return None
        
        snapshots = self.orderbook_snapshots[symbol]
        
        # Binary search for the snapshot
        best = None
        for snapshot in snapshots:
            if snapshot.timestamp <= timestamp:
                best = snapshot
            else:
                break
        
        return best
    
    def pause(self) -> None:
        """Pause replay."""
        self.is_paused = True
        logger.info(f"Replay paused at index {self.current_index}")
    
    def resume(self) -> None:
        """Resume from pause."""
        self.is_paused = False
        logger.info(f"Replay resumed at index {self.current_index}")
    
    def rewind(self, index: int = 0) -> None:
        """Rewind to an earlier point."""
        if index < 0 or index >= len(self.candles):
            raise ValueError(f"Invalid rewind index: {index}")
        
        self.current_index = index
        self.current_time = self.candles[index].timestamp
        logger.info(f"Rewound to index {index}, time {self.current_time}")
    
    def fast_forward(self, days: int = 1) -> None:
        """Fast-forward by N days."""
        target_time = self.current_time + timedelta(days=days)
        
        # Find the candle at or after target time
        for i, candle in enumerate(self.candles):
            if candle.timestamp >= target_time:
                self.current_index = i
                self.current_time = candle.timestamp
                logger.info(f"Fast-forwarded to time {self.current_time}")
                return
        
        logger.warning(f"Could not fast-forward {days} days (end of data)")
    
    def save_checkpoint(self, balances: Dict[str, Decimal]) -> ReplayCheckpoint:
        """Save checkpoint for later restoration."""
        checkpoint = ReplayCheckpoint(
            candle_index=self.current_index,
            timestamp=self.current_time,
            balances=balances.copy(),
            open_orders={},
            trades_history=[],
        )
        
        self.checkpoints[self.current_index] = checkpoint
        logger.info(f"Checkpoint saved at index {self.current_index}")
        
        return checkpoint
    
    def restore_checkpoint(self, checkpoint_index: int) -> ReplayCheckpoint:
        """Restore from a saved checkpoint."""
        if checkpoint_index not in self.checkpoints:
            raise ValueError(f"No checkpoint at index {checkpoint_index}")
        
        checkpoint = self.checkpoints[checkpoint_index]
        self.current_index = checkpoint.candle_index
        self.current_time = checkpoint.timestamp
        
        logger.info(f"Restored checkpoint at index {checkpoint_index}")
        
        return checkpoint
    
    def get_progress(self) -> Dict[str, Any]:
        """Get replay progress."""
        total = len(self.candles)
        progress = (self.current_index / total * 100) if total > 0 else 0
        
        return {
            "current_index": self.current_index,
            "total_candles": total,
            "progress_percent": progress,
            "current_time": self.current_time,
            "is_paused": self.is_paused,
            "events_emitted": self.events_emitted,
        }
    
    def get_symbol_coverage(self) -> Dict[str, int]:
        """Get count of candles per symbol."""
        coverage = {}
        for candle in self.candles:
            coverage[candle.symbol] = coverage.get(candle.symbol, 0) + 1
        return coverage
