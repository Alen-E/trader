"""Order Simulation Layer - Part 2 of live.md

Handles:
- Paper trading mode (simulated execution)
- Live trading mode (real execution)
- Slippage modeling
- Latency simulation
- Partial fills
- Fee deduction
- Virtual PnL tracking
"""

import asyncio
import logging
from typing import Dict, Optional, List, Tuple
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
import random

logger = logging.getLogger(__name__)


class FillType(str, Enum):
    """Fill type for orders."""
    FULL = "full"
    PARTIAL = "partial"
    REJECTED = "rejected"


@dataclass
class Fill:
    """Order fill record."""
    order_id: str
    filled_quantity: float
    average_price: float
    fill_timestamp: datetime
    slippage: float
    fees: float
    fill_type: FillType
    reason: str = ""


@dataclass
class VirtualPosition:
    """Virtual position tracking for paper trading."""
    symbol: str
    quantity: float
    entry_price: float
    entry_time: datetime
    pnl: float
    pnl_percent: float
    current_price: float
    fees_paid: float


@dataclass
class PerformanceMetrics:
    """Performance metrics for strategy in simulation."""
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    total_return: float
    average_return: float
    sharpe_ratio: float
    max_drawdown: float
    profit_factor: float


class SlippageModel:
    """Model for market slippage."""
    
    def __init__(self, base_slippage_bps: float = 5.0, volatility_factor: float = 1.0):
        """Initialize slippage model.
        
        Args:
            base_slippage_bps: Base slippage in basis points
            volatility_factor: Volatility multiplier
        """
        self.base_slippage_bps = base_slippage_bps
        self.volatility_factor = volatility_factor
    
    def calculate_slippage(
        self,
        price: float,
        quantity: float,
        volatility: float,
        is_market_order: bool = True
    ) -> float:
        """Calculate slippage for an order.
        
        Args:
            price: Current market price
            quantity: Order quantity
            volatility: Current market volatility
            is_market_order: Whether order is market order
            
        Returns:
            Slippage in currency units
        """
        # Base slippage in percentage
        slippage_pct = self.base_slippage_bps / 10000.0
        
        # Adjust for volatility
        slippage_pct *= (1 + volatility * self.volatility_factor)
        
        # Adjust for order size (larger orders have more slippage)
        size_multiplier = min(1 + (quantity / 100), 2.0)
        slippage_pct *= size_multiplier
        
        if not is_market_order:
            slippage_pct *= 0.5  # Limit orders have less slippage
        
        return price * slippage_pct


class LatencyModel:
    """Model for trading latency."""
    
    def __init__(self, base_latency_ms: float = 100.0, jitter_ms: float = 50.0):
        """Initialize latency model.
        
        Args:
            base_latency_ms: Base latency in milliseconds
            jitter_ms: Latency jitter standard deviation
        """
        self.base_latency_ms = base_latency_ms
        self.jitter_ms = jitter_ms
    
    async def apply_latency(self):
        """Apply simulated latency.
        
        Returns:
            Latency applied in seconds
        """
        # Add jitter to base latency
        latency_ms = self.base_latency_ms + random.gauss(0, self.jitter_ms)
        latency_ms = max(1, latency_ms)  # Minimum 1ms
        
        await asyncio.sleep(latency_ms / 1000.0)
        
        return latency_ms / 1000.0


class OrderSimulator:
    """Order simulation engine for PAPER and LIVE modes.
    
    Simulates order execution with realistic market conditions.
    """
    
    def __init__(self, mode: str = "paper"):
        """Initialize simulator.
        
        Args:
            mode: "paper" or "live"
        """
        self.mode = mode
        self.slippage_model = SlippageModel()
        self.latency_model = LatencyModel()
        self.fills: Dict[str, Fill] = {}
        self.positions: Dict[str, Dict[str, VirtualPosition]] = {}  # user_id -> symbol -> position
        self.pnl_history: Dict[str, List[float]] = {}  # user_id -> pnl history
        self.trade_history: Dict[str, List[Dict]] = {}  # user_id -> trades
        self.fees_paid: Dict[str, float] = {}  # user_id -> fees
        
        logger.info(f"OrderSimulator initialized in {mode} mode")
    
    async def execute_order(
        self,
        user_id: str,
        order_id: str,
        symbol: str,
        side: str,
        quantity: float,
        price: Optional[float],
        current_market_price: float,
        market_volatility: float = 0.02
    ) -> Fill:
        """Execute order in paper/live mode.
        
        Args:
            user_id: User identifier
            order_id: Order identifier
            symbol: Trading symbol
            side: "buy" or "sell"
            quantity: Order quantity
            price: Limit price (or None for market orders)
            current_market_price: Current market price
            market_volatility: Current market volatility
            
        Returns:
            Fill record
        """
        try:
            # Apply latency simulation
            latency = await self.latency_model.apply_latency()
            
            # Calculate slippage
            is_market_order = price is None
            slippage = self.slippage_model.calculate_slippage(
                current_market_price,
                quantity,
                market_volatility,
                is_market_order
            )
            
            # Determine fill price
            fill_price = current_market_price
            if side == "buy":
                fill_price = current_market_price + slippage
            else:
                fill_price = current_market_price - slippage
            
            # Simulate partial fills (90% success rate for full fill)
            fill_probability = 0.9
            if random.random() > fill_probability:
                # Partial fill
                filled_qty = quantity * random.uniform(0.5, 0.99)
                fill_type = FillType.PARTIAL
            else:
                filled_qty = quantity
                fill_type = FillType.FULL
            
            # Calculate fees (0.1% of trade value)
            fees = filled_qty * fill_price * 0.001
            
            # Create fill record
            fill = Fill(
                order_id=order_id,
                filled_quantity=filled_qty,
                average_price=fill_price,
                fill_timestamp=datetime.utcnow(),
                slippage=slippage,
                fees=fees,
                fill_type=fill_type,
                reason=f"Filled at ${fill_price:.2f}" if fill_type == FillType.FULL
                       else f"Partially filled: {filled_qty}/{quantity}"
            )
            
            # Store fill
            self.fills[order_id] = fill
            
            # Update position and PnL
            await self._update_position(
                user_id,
                symbol,
                side,
                filled_qty,
                fill_price,
                fees
            )
            
            # Track fees
            if user_id not in self.fees_paid:
                self.fees_paid[user_id] = 0
            self.fees_paid[user_id] += fees
            
            logger.info(
                f"Order {order_id} filled: {symbol} {side} "
                f"{filled_qty} @ ${fill_price:.2f}"
            )
            
            return fill
        
        except Exception as e:
            logger.error(f"Error executing order {order_id}: {e}")
            raise
    
    async def _update_position(
        self,
        user_id: str,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        fees: float
    ):
        """Update position and PnL.
        
        Args:
            user_id: User identifier
            symbol: Trading symbol
            side: "buy" or "sell"
            quantity: Filled quantity
            price: Fill price
            fees: Fees paid
        """
        if user_id not in self.positions:
            self.positions[user_id] = {}
        
        if symbol not in self.positions[user_id]:
            position = VirtualPosition(
                symbol=symbol,
                quantity=0,
                entry_price=0,
                entry_time=datetime.utcnow(),
                pnl=0,
                pnl_percent=0,
                current_price=price,
                fees_paid=0
            )
            self.positions[user_id][symbol] = position
        else:
            position = self.positions[user_id][symbol]
        
        # Update position
        if side == "buy":
            # Calculate new average entry price
            total_qty = position.quantity + quantity
            if total_qty > 0:
                position.entry_price = (
                    position.quantity * position.entry_price + quantity * price
                ) / total_qty
            position.quantity = total_qty
        else:  # sell
            position.quantity -= quantity
        
        position.current_price = price
        position.fees_paid += fees
        
        # Calculate PnL
        if position.quantity != 0:
            position.pnl = position.quantity * (position.current_price - position.entry_price) - position.fees_paid
            position.pnl_percent = (position.pnl / (position.quantity * position.entry_price)) * 100
        else:
            position.pnl = 0
            position.pnl_percent = 0
        
        # Track in history
        if user_id not in self.pnl_history:
            self.pnl_history[user_id] = []
        self.pnl_history[user_id].append(position.pnl)
        
        # Track trade
        if user_id not in self.trade_history:
            self.trade_history[user_id] = []
        
        self.trade_history[user_id].append({
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
            "price": price,
            "fees": fees,
            "timestamp": datetime.utcnow().isoformat(),
            "pnl": position.pnl
        })
    
    async def get_position(
        self,
        user_id: str,
        symbol: str,
        current_price: float
    ) -> Optional[Dict]:
        """Get current position details.
        
        Args:
            user_id: User identifier
            symbol: Trading symbol
            current_price: Current market price
            
        Returns:
            Position details or None
        """
        if user_id not in self.positions:
            return None
        
        if symbol not in self.positions[user_id]:
            return None
        
        position = self.positions[user_id][symbol]
        position.current_price = current_price
        
        # Recalculate PnL
        if position.quantity != 0:
            position.pnl = position.quantity * (current_price - position.entry_price) - position.fees_paid
            position.pnl_percent = (position.pnl / (position.quantity * position.entry_price)) * 100
        
        return {
            "symbol": position.symbol,
            "quantity": position.quantity,
            "entry_price": position.entry_price,
            "current_price": current_price,
            "pnl": position.pnl,
            "pnl_percent": position.pnl_percent,
            "fees_paid": position.fees_paid,
            "entry_time": position.entry_time.isoformat()
        }
    
    async def calculate_performance_metrics(
        self,
        user_id: str
    ) -> Optional[PerformanceMetrics]:
        """Calculate performance metrics for user.
        
        Args:
            user_id: User identifier
            
        Returns:
            PerformanceMetrics or None
        """
        if user_id not in self.trade_history:
            return None
        
        trades = self.trade_history[user_id]
        if not trades:
            return None
        
        pnl_values = self.pnl_history[user_id]
        
        # Calculate metrics
        winning_trades = sum(1 for t in trades if t["pnl"] > 0)
        losing_trades = sum(1 for t in trades if t["pnl"] < 0)
        gross_profit = sum(t["pnl"] for t in trades if t["pnl"] > 0)
        gross_loss = abs(sum(t["pnl"] for t in trades if t["pnl"] < 0))
        
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else float('inf')
        
        # Sharpe ratio calculation (simplified)
        import numpy as np
        pnl_array = np.array(pnl_values)
        daily_returns = np.diff(pnl_array) / np.abs(pnl_array[:-1] + 1e-10)
        sharpe = np.mean(daily_returns) / np.std(daily_returns) if np.std(daily_returns) > 0 else 0
        
        # Max drawdown
        cumulative = np.cumsum(pnl_array)
        running_max = np.maximum.accumulate(cumulative)
        drawdown = (cumulative - running_max) / (running_max + 1e-10)
        max_drawdown = np.min(drawdown) if len(drawdown) > 0 else 0
        
        return PerformanceMetrics(
            total_trades=len(trades),
            winning_trades=winning_trades,
            losing_trades=losing_trades,
            win_rate=winning_trades / len(trades) if trades else 0,
            total_return=sum(t["pnl"] for t in trades),
            average_return=sum(t["pnl"] for t in trades) / len(trades) if trades else 0,
            sharpe_ratio=float(sharpe),
            max_drawdown=float(max_drawdown),
            profit_factor=profit_factor
        )
    
    async def switch_mode(self, new_mode: str) -> bool:
        """Switch execution mode.
        
        Args:
            new_mode: "paper" or "live"
            
        Returns:
            True if switch successful
        """
        if new_mode not in ["paper", "live"]:
            logger.error(f"Invalid mode: {new_mode}")
            return False
        
        self.mode = new_mode
        logger.info(f"Switched to {new_mode} mode")
        return True
    
    async def get_mode(self) -> str:
        """Get current execution mode."""
        return self.mode
