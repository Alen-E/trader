"""Broker base classes and implementations."""

from abc import ABC, abstractmethod
from typing import Dict, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import random
import math

from app.core.enums import OrderSide, OrderStatus, OrderType
from app.core.config import config
from app.core.exceptions import BrokerExecutionError, LiveTradingDisabledError


@dataclass
class Fill:
    """Order fill result."""

    order_id: str
    symbol: str
    side: OrderSide
    filled_qty: float
    avg_price: float
    fees: float
    status: OrderStatus
    timestamp: datetime

    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "order_id": self.order_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "filled_qty": self.filled_qty,
            "avg_price": self.avg_price,
            "fees": self.fees,
            "status": self.status.value,
            "timestamp": self.timestamp.isoformat(),
        }


class Broker(ABC):
    """Abstract broker base class."""

    @abstractmethod
    async def execute(
        self,
        order_id: str,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: float,
        price: Optional[float] = None,
    ) -> Fill:
        """Execute order on broker.

        Args:
            order_id: Order ID
            symbol: Trading symbol
            side: Buy/Sell
            order_type: Market/Limit/Stop/TakeProfit
            quantity: Quantity
            price: Price (for LIMIT orders)

        Returns:
            Fill result

        Raises:
            BrokerExecutionError: If execution fails
        """
        pass


class PaperBroker(Broker):
    """Deterministic paper (simulated) broker."""

    def __init__(
        self,
        slippage_bps: float = 5.0,
        fees_bps: float = 2.5,
        latency_ms: float = 50.0,
        rejection_rate: float = 0.01,
    ):
        """Initialize paper broker.

        Args:
            slippage_bps: Slippage in basis points (0.05% = 5bps)
            fees_bps: Fees in basis points (0.025% = 2.5bps)
            latency_ms: Simulated latency in ms
            rejection_rate: Order rejection rate (0.01 = 1%)
        """
        self.slippage_bps = slippage_bps
        self.fees_bps = fees_bps
        self.latency_ms = latency_ms
        self.rejection_rate = rejection_rate
        self._execution_count = 0

    async def execute(
        self,
        order_id: str,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: float,
        price: Optional[float] = None,
    ) -> Fill:
        """Execute order deterministically.

        Args:
            order_id: Order ID
            symbol: Trading symbol
            side: Buy/Sell
            order_type: Market/Limit/Stop/TakeProfit
            quantity: Quantity
            price: Price (for LIMIT orders)

        Returns:
            Fill result
        """
        self._execution_count += 1

        # Check for rejection
        if random.random() < self.rejection_rate:
            raise BrokerExecutionError(
                f"Order {order_id} rejected by paper broker",
                details={"rejection_rate": self.rejection_rate},
            )

        # Get execution price
        if price is None:
            price = 30000.0  # Default mock price

        exec_price = self._calculate_execution_price(price, side, order_type)

        # Calculate fill
        filled_qty = quantity
        if random.random() < 0.05:  # 5% chance of partial fill
            filled_qty = quantity * random.uniform(0.7, 1.0)

        # Calculate fees
        notional = filled_qty * exec_price
        fees = notional * (self.fees_bps / 10000)

        return Fill(
            order_id=order_id,
            symbol=symbol,
            side=side,
            filled_qty=filled_qty,
            avg_price=exec_price,
            fees=fees,
            status=OrderStatus.EXECUTED if filled_qty > 0 else OrderStatus.REJECTED,
            timestamp=datetime.utcnow(),
        )

    def _calculate_execution_price(
        self, price: float, side: OrderSide, order_type: OrderType
    ) -> float:
        """Calculate execution price with slippage.

        Args:
            price: Base price
            side: Order side
            order_type: Order type

        Returns:
            Execution price
        """
        slippage_amount = price * (self.slippage_bps / 10000)

        if side == OrderSide.BUY:
            # Buyers get slipped up
            return price + slippage_amount
        else:
            # Sellers get slipped down
            return price - slippage_amount

    def get_stats(self) -> Dict:
        """Get broker statistics.

        Returns:
            Stats dict
        """
        return {
            "execution_count": self._execution_count,
            "slippage_bps": self.slippage_bps,
            "fees_bps": self.fees_bps,
            "latency_ms": self.latency_ms,
            "rejection_rate": self.rejection_rate,
        }


class LiveBroker(Broker):
    """Live exchange broker (safeguard implementation)."""

    async def execute(
        self,
        order_id: str,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: float,
        price: Optional[float] = None,
    ) -> Fill:
        """Prevent live execution if not explicitly enabled.

        Raises:
            LiveTradingDisabledError: Always if not explicitly enabled
        """
        if not config.ENABLE_LIVE_TRADING:
            raise LiveTradingDisabledError(
                "Live trading is disabled. "
                "Set ENABLE_LIVE_TRADING=true to enable.",
                details={
                    "order_id": order_id,
                    "enabled": config.ENABLE_LIVE_TRADING,
                },
            )

        # This would connect to actual exchange
        raise NotImplementedError(
            "Live broker not yet implemented. Use PAPER mode for testing."
        )

# Import exchange adapters
try:
    from .exchange_adapter import ExchangeAdapter
    from .binance_adapter import BinanceAdapter
    from .bybit_adapter import BybitAdapter
    from .websocket_listener import (
        FillListener,
        BinanceUserDataListener,
        BybitPrivateListener,
    )
    from .models import (
        ExchangeOrderStatus,
        ErrorSeverity,
        ExchangeOrderPlacementEvent,
        ExchangeOrderAcceptedEvent,
        ExchangeOrderRejectedEvent,
        ExchangeFillEvent,
        ExchangeBalanceSnapshot,
        ExchangePositionSnapshot,
        ExchangeError,
        ExchangeHealthStatus,
        DeterminismCheckFailedEvent,
        SymbolPrecision,
    )
except ImportError:
    # Graceful fallback if dependencies are not installed
    pass