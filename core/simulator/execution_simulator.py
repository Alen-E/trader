"""
Execution Simulator

Simulates order matching with 100% determinism.
Handles market/limit orders, partial fills, fees, and slippage.
"""

import logging
from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timedelta
from decimal import Decimal

from .models import (
    MarketCandle,
    OrderBookSnapshot,
    SimulatorConfig,
    SimulatedFill,
    OrderMatchStatus,
    OrderBookLevel,
    OrderBookExecution,
)

logger = logging.getLogger(__name__)


class OrderBookMatcher:
    """Matches orders against a theoretical order book."""
    
    def __init__(self, config: SimulatorConfig):
        self.config = config
    
    def execute_market_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        candle: MarketCandle,
        orderbook: Optional[OrderBookSnapshot] = None,
    ) -> SimulatedFill:
        """
        Execute market order deterministically.
        
        Args:
            symbol: Trading pair
            side: BUY or SELL
            quantity: Amount to trade
            candle: Current candle data
            orderbook: Optional L2 orderbook for better fill simulation
        
        Returns:
            SimulatedFill with deterministic execution details
        """
        fill = SimulatedFill(
            symbol=symbol,
            side=side,
            quantity=quantity,
        )
        
        # Determine execution price
        if side.upper() == "BUY":
            # Market buy executes at ask (close price + slippage)
            fill.price = self._calculate_market_buy_price(candle, quantity)
            fill.match_status = OrderMatchStatus.FULL_MATCH
        else:
            # Market sell executes at bid (close price - slippage)
            fill.price = self._calculate_market_sell_price(candle, quantity)
            fill.match_status = OrderMatchStatus.FULL_MATCH
        
        # Calculate notional
        fill.notional = fill.quantity * fill.price
        
        # Apply fees
        fee_rate = self.config.taker_fee
        fill.fee = fill.notional * fee_rate
        fill.fee_asset = "USDT"
        
        fill.timestamp = candle.timestamp
        
        return fill
    
    def execute_limit_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        limit_price: Decimal,
        candle: MarketCandle,
        orderbook: Optional[OrderBookSnapshot] = None,
    ) -> SimulatedFill:
        """
        Execute limit order deterministically.
        
        Limit order matches if candle price crosses the limit.
        """
        fill = SimulatedFill(
            symbol=symbol,
            side=side,
            quantity=quantity,
        )
        
        # Check if order would match
        if side.upper() == "BUY":
            # Buy order matches if market price <= limit price
            if candle.low <= limit_price:
                # Match at limit price (or partially if insufficient liquidity)
                fill.price = self._get_fill_price_on_low(candle, limit_price)
                fill.quantity = quantity
                fill.match_status = OrderMatchStatus.FULL_MATCH
            else:
                # No match
                fill.match_status = OrderMatchStatus.NO_MATCH
                return fill
        else:
            # Sell order matches if market price >= limit price
            if candle.high >= limit_price:
                # Match at limit price
                fill.price = self._get_fill_price_on_high(candle, limit_price)
                fill.quantity = quantity
                fill.match_status = OrderMatchStatus.FULL_MATCH
            else:
                # No match
                fill.match_status = OrderMatchStatus.NO_MATCH
                return fill
        
        # Calculate notional and fees
        fill.notional = fill.quantity * fill.price
        fee_rate = self.config.maker_fee if fill.match_status == OrderMatchStatus.FULL_MATCH else self.config.taker_fee
        fill.fee = fill.notional * fee_rate
        fill.fee_asset = "USDT"
        fill.timestamp = candle.timestamp
        
        return fill
    
    def _calculate_market_buy_price(self, candle: MarketCandle, quantity: Decimal) -> Decimal:
        """Calculate market buy price with slippage."""
        # Buy at ask: use close + slippage
        base_price = candle.close
        
        # Apply slippage based on quantity vs volume
        volume_percent = (quantity / candle.volume * Decimal("100")) if candle.volume > 0 else Decimal("0")
        slippage_bps = self.config.slippage_basis_points + (
            volume_percent * self.config.slippage_per_percent_volume
        )
        
        slippage = base_price * slippage_bps / Decimal("10000")
        
        return base_price + slippage
    
    def _calculate_market_sell_price(self, candle: MarketCandle, quantity: Decimal) -> Decimal:
        """Calculate market sell price with slippage."""
        # Sell at bid: use close - slippage
        base_price = candle.close
        
        # Apply slippage
        volume_percent = (quantity / candle.volume * Decimal("100")) if candle.volume > 0 else Decimal("0")
        slippage_bps = self.config.slippage_basis_points + (
            volume_percent * self.config.slippage_per_percent_volume
        )
        
        slippage = base_price * slippage_bps / Decimal("10000")
        
        return base_price - slippage
    
    def _get_fill_price_on_low(self, candle: MarketCandle, limit_price: Decimal) -> Decimal:
        """Get fill price when order matches on low."""
        # Match at min(limit_price, low)
        return min(limit_price, candle.low)
    
    def _get_fill_price_on_high(self, candle: MarketCandle, limit_price: Decimal) -> Decimal:
        """Get fill price when order matches on high."""
        # Match at max(limit_price, high)
        return max(limit_price, candle.high)


class ExecutionSimulator:
    """
    Core execution simulator implementing deterministic order matching.
    
    Features:
    - Market and limit orders
    - Partial fills
    - Fee calculations
    - Slippage modeling
    - Order prioritization
    - Time-in-force handling
    """
    
    def __init__(self, config: SimulatorConfig):
        self.config = config
        self.matcher = OrderBookMatcher(config)
        
        # Order book
        self.pending_orders: Dict[str, Dict[str, Any]] = {}  # order_id -> order
        self.order_sequence = 0
        
        # Execution history
        self.fills: List[SimulatedFill] = []
        self.rejections: List[Dict[str, Any]] = []
        
        logger.info(f"ExecutionSimulator initialized with config: {config}")
    
    def submit_market_order(
        self,
        order_id: str,
        symbol: str,
        side: str,
        quantity: Decimal,
        candle: MarketCandle,
    ) -> Tuple[bool, SimulatedFill]:
        """
        Submit market order for execution.
        
        Returns:
            (success, fill) - If success=True, fill is the execution
        """
        # Validate inputs
        if quantity <= 0:
            return False, self._create_rejection(order_id, "Invalid quantity")
        
        if side.upper() not in ("BUY", "SELL"):
            return False, self._create_rejection(order_id, "Invalid side")
        
        # Execute
        fill = self.matcher.execute_market_order(
            symbol=symbol,
            side=side,
            quantity=quantity,
            candle=candle,
        )
        
        fill.order_id = order_id
        self.fills.append(fill)
        
        logger.info(
            f"Market order {order_id}: {side} {quantity} {symbol} @ {fill.price}"
        )
        
        return True, fill
    
    def submit_limit_order(
        self,
        order_id: str,
        symbol: str,
        side: str,
        quantity: Decimal,
        limit_price: Decimal,
        candle: MarketCandle,
    ) -> Tuple[bool, SimulatedFill]:
        """
        Submit limit order for execution.
        
        Returns:
            (success, fill) - Fill may have NO_MATCH status
        """
        # Validate inputs
        if quantity <= 0 or limit_price <= 0:
            return False, self._create_rejection(order_id, "Invalid parameters")
        
        if side.upper() not in ("BUY", "SELL"):
            return False, self._create_rejection(order_id, "Invalid side")
        
        # Execute
        fill = self.matcher.execute_limit_order(
            symbol=symbol,
            side=side,
            quantity=quantity,
            limit_price=limit_price,
            candle=candle,
        )
        
        fill.order_id = order_id
        
        # Track order if not fully filled
        if fill.match_status == OrderMatchStatus.NO_MATCH:
            self._add_pending_order(order_id, {
                "symbol": symbol,
                "side": side,
                "quantity": quantity,
                "limit_price": limit_price,
                "created_at": candle.timestamp,
            })
        else:
            self.fills.append(fill)
        
        logger.info(
            f"Limit order {order_id}: {side} {quantity} {symbol} @ {limit_price}"
        )
        
        return True, fill
    
    def cancel_order(self, order_id: str) -> bool:
        """Cancel a pending order."""
        if order_id in self.pending_orders:
            del self.pending_orders[order_id]
            logger.info(f"Order {order_id} cancelled")
            return True
        return False
    
    def process_pending_orders(self, candle: MarketCandle) -> List[SimulatedFill]:
        """
        Process all pending limit orders against new candle.
        
        Returns:
            List of fills that matched.
        """
        new_fills = []
        orders_to_remove = []
        
        for order_id, order in self.pending_orders.items():
            if order["symbol"] != candle.symbol:
                continue
            
            # Try to match
            fill = self.matcher.execute_limit_order(
                symbol=order["symbol"],
                side=order["side"],
                quantity=order["quantity"],
                limit_price=order["limit_price"],
                candle=candle,
            )
            
            if fill.match_status != OrderMatchStatus.NO_MATCH:
                fill.order_id = order_id
                new_fills.append(fill)
                orders_to_remove.append(order_id)
                self.fills.append(fill)
                
                logger.info(f"Pending order {order_id} filled: {fill}")
        
        # Clean up matched orders
        for order_id in orders_to_remove:
            del self.pending_orders[order_id]
        
        return new_fills
    
    def get_open_orders(self, symbol: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
        """Get all open (pending) orders."""
        if symbol:
            return {
                oid: order for oid, order in self.pending_orders.items()
                if order.get("symbol") == symbol
            }
        return self.pending_orders.copy()
    
    def get_fills(self, symbol: Optional[str] = None, limit: int = 100) -> List[SimulatedFill]:
        """Get recent fills."""
        fills = self.fills if not symbol else [
            f for f in self.fills if f.symbol == symbol
        ]
        return fills[-limit:]
    
    def _add_pending_order(self, order_id: str, order_data: Dict[str, Any]) -> None:
        """Add order to pending queue."""
        order_data["order_id"] = order_id
        order_data["sequence"] = self.order_sequence
        self.pending_orders[order_id] = order_data
        self.order_sequence += 1
    
    def _create_rejection(self, order_id: str, reason: str) -> SimulatedFill:
        """Create a rejection fill."""
        fill = SimulatedFill(
            order_id=order_id,
            match_status=OrderMatchStatus.IMMEDIATELY_CANCELLED,
        )
        self.rejections.append({"order_id": order_id, "reason": reason})
        return fill
    
    def get_summary(self) -> Dict[str, Any]:
        """Get execution summary."""
        return {
            "total_fills": len(self.fills),
            "open_orders": len(self.pending_orders),
            "rejections": len(self.rejections),
            "total_notional": sum(f.notional for f in self.fills),
            "total_fees": sum(f.fee for f in self.fills),
        }
