"""
Mock Exchange

For testing and integration validation without hitting real APIs.
"""

import logging
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Tuple, Any

from .adapter_interface import (
    ExchangeAdapter,
    ExchangeAuth,
    ExchangeCapabilities,
    ConnectionStatus,
)
from .canonical_models import (
    CanonicalOrder,
    CanonicalFill,
    CanonicalBalance,
    OrderSide,
    OrderType,
    OrderStatus,
    TimeInForce,
)

logger = logging.getLogger(__name__)


class MockExchange(ExchangeAdapter):
    """Mock exchange for testing."""
    
    def __init__(self):
        auth = ExchangeAuth(
            api_key="mock_key",
            api_secret="mock_secret",
            testnet=True,
        )
        capabilities = ExchangeCapabilities(
            exchange_name="mock",
            supports_spot=True,
            supports_futures=False,
            max_orders_per_second=1000,
            min_notional=Decimal("5"),
            taker_fee_rate=Decimal("0.001"),
        )
        super().__init__("mock", auth, capabilities)
        
        # Mock state
        self.orders: Dict[str, CanonicalOrder] = {}
        self.fills: List[CanonicalFill] = []
        self.balances: Dict[str, Decimal] = {
            "BTC": Decimal("10"),
            "ETH": Decimal("100"),
            "USDT": Decimal("100000"),
        }
        self.order_counter = 0
    
    async def connect(self) -> bool:
        """Mock connect."""
        self.status = ConnectionStatus.CONNECTED
        self.last_health_check = datetime.utcnow()
        logger.info("[mock] Connected")
        return True
    
    async def disconnect(self) -> bool:
        """Mock disconnect."""
        self.status = ConnectionStatus.DISCONNECTED
        logger.info("[mock] Disconnected")
        return True
    
    async def place_order(
        self,
        symbol: str,
        side: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        order_type: str = "LIMIT",
        user_id: Optional[str] = None,
        strategy_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Tuple[bool, Dict[str, Any]]:
        """Mock place order."""
        try:
            # Validate
            if side not in ("BUY", "SELL"):
                return False, {"error": f"Invalid side: {side}"}
            
            if quantity <= 0:
                return False, {"error": "Quantity must be positive"}
            
            if price and price <= 0:
                return False, {"error": "Price must be positive"}
            
            # Generate order ID
            self.order_counter += 1
            order_id = f"order_{self.order_counter:06d}"
            exchange_order_id = f"mock_{order_id}"
            
            # Create order
            order = CanonicalOrder(
                order_id=order_id,
                exchange_order_id=exchange_order_id,
                exchange_name="mock",
                symbol=symbol,
                side=OrderSide(side),
                order_type=OrderType(order_type),
                price=price or Decimal("0"),
                quantity=quantity,
                user_id=user_id or "",
                strategy_id=strategy_id,
                status=OrderStatus.OPEN,
            )
            
            self.orders[order_id] = order
            
            # For mock: instantly fill market orders
            if order_type == "MARKET":
                fill = CanonicalFill(
                    exchange_fill_id=f"fill_{self.order_counter}",
                    exchange_name="mock",
                    order_id=order_id,
                    exchange_order_id=exchange_order_id,
                    symbol=symbol,
                    side=OrderSide(side),
                    filled_quantity=quantity,
                    fill_price=price or Decimal("50000"),  # Mock price
                    fee_amount=quantity * (price or Decimal("50000")) * Decimal("0.001"),
                    fee_asset="USDT",
                    user_id=user_id or "",
                )
                self.fills.append(fill)
                
                # Update order
                filled_order = CanonicalOrder(
                    order_id=order_id,
                    exchange_order_id=exchange_order_id,
                    exchange_name="mock",
                    symbol=symbol,
                    side=OrderSide(side),
                    order_type=OrderType(order_type),
                    price=price or Decimal("0"),
                    quantity=quantity,
                    filled_quantity=quantity,
                    average_fill_price=price or Decimal("50000"),
                    user_id=user_id or "",
                    strategy_id=strategy_id,
                    status=OrderStatus.FILLED,
                    filled_at=datetime.utcnow(),
                    fee_paid=fill.fee_amount,
                )
                self.orders[order_id] = filled_order
            
            logger.info(f"[mock] Order placed: {order_id}")
            
            return True, {
                "order_id": order.order_id,
                "exchange_order_id": exchange_order_id,
                "status": order.status.value,
            }
        
        except Exception as e:
            logger.error(f"[mock] Place order failed: {e}")
            return False, {"error": str(e)}
    
    async def cancel_order(
        self,
        symbol: str,
        order_id: str,
    ) -> Tuple[bool, Dict[str, Any]]:
        """Mock cancel order."""
        try:
            if order_id not in self.orders:
                return False, {"error": f"Order not found: {order_id}"}
            
            order = self.orders[order_id]
            if order.is_closed():
                return False, {"error": f"Cannot cancel closed order: {order.status}"}
            
            # Update order status
            cancelled_order = CanonicalOrder(
                order_id=order_id,
                exchange_order_id=order.exchange_order_id,
                exchange_name="mock",
                symbol=symbol,
                side=order.side,
                order_type=order.order_type,
                price=order.price,
                quantity=order.quantity,
                filled_quantity=order.filled_quantity,
                average_fill_price=order.average_fill_price,
                user_id=order.user_id,
                strategy_id=order.strategy_id,
                status=OrderStatus.CANCELLED,
                updated_at=datetime.utcnow(),
            )
            self.orders[order_id] = cancelled_order
            
            logger.info(f"[mock] Order cancelled: {order_id}")
            return True, {"status": "cancelled"}
        
        except Exception as e:
            logger.error(f"[mock] Cancel order failed: {e}")
            return False, {"error": str(e)}
    
    async def get_open_orders(
        self,
        symbol: Optional[str] = None,
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """Mock get open orders."""
        try:
            orders = [
                o for o in self.orders.values()
                if not o.is_closed() and (symbol is None or o.symbol == symbol)
            ]
            
            return True, [
                {
                    "order_id": o.order_id,
                    "symbol": o.symbol,
                    "side": o.side.value,
                    "quantity": str(o.quantity),
                    "filled_quantity": str(o.filled_quantity),
                    "price": str(o.price),
                    "status": o.status.value,
                }
                for o in orders
            ]
        
        except Exception as e:
            logger.error(f"[mock] Get open orders failed: {e}")
            return False, []
    
    async def get_positions(self) -> Tuple[bool, List[Dict[str, Any]]]:
        """Mock get positions (not supported)."""
        return True, []
    
    async def get_balances(self) -> Tuple[bool, Dict[str, Decimal]]:
        """Mock get balances."""
        try:
            return True, self.balances.copy()
        except Exception as e:
            logger.error(f"[mock] Get balances failed: {e}")
            return False, {}
    
    async def get_fills(
        self,
        symbol: Optional[str] = None,
        limit: int = 100,
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """Mock get fills."""
        try:
            fills = [
                f for f in self.fills[-limit:]
                if symbol is None or f.symbol == symbol
            ]
            
            return True, [
                {
                    "fill_id": f.fill_id,
                    "exchange_fill_id": f.exchange_fill_id,
                    "order_id": f.order_id,
                    "symbol": f.symbol,
                    "side": f.side.value,
                    "filled_quantity": str(f.filled_quantity),
                    "fill_price": str(f.fill_price),
                    "fee_amount": str(f.fee_amount),
                    "timestamp": f.timestamp.isoformat(),
                }
                for f in fills
            ]
        
        except Exception as e:
            logger.error(f"[mock] Get fills failed: {e}")
            return False, []
    
    async def health_check(self) -> Tuple[ConnectionStatus, Optional[str]]:
        """Mock health check."""
        self.last_health_check = datetime.utcnow()
        return ConnectionStatus.CONNECTED, None
    
    def simulate_fill(
        self,
        order_id: str,
        filled_quantity: Decimal,
        fill_price: Decimal,
    ) -> bool:
        """Simulate a fill event (for testing)."""
        if order_id not in self.orders:
            return False
        
        order = self.orders[order_id]
        
        # Create fill
        fill = CanonicalFill(
            exchange_fill_id=f"fill_{len(self.fills)}",
            exchange_name="mock",
            order_id=order_id,
            exchange_order_id=order.exchange_order_id,
            symbol=order.symbol,
            side=order.side,
            filled_quantity=filled_quantity,
            fill_price=fill_price,
            fee_amount=filled_quantity * fill_price * Decimal("0.001"),
            user_id=order.user_id,
        )
        self.fills.append(fill)
        
        # Update order
        total_filled = order.filled_quantity + filled_quantity
        avg_price = (
            (order.filled_quantity * order.average_fill_price + filled_quantity * fill_price) /
            total_filled
        ) if total_filled > 0 else Decimal("0")
        
        new_status = (
            OrderStatus.FILLED if total_filled >= order.quantity
            else OrderStatus.PARTIALLY_FILLED
        )
        
        updated_order = CanonicalOrder(
            order_id=order_id,
            exchange_order_id=order.exchange_order_id,
            exchange_name="mock",
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            price=order.price,
            quantity=order.quantity,
            filled_quantity=total_filled,
            average_fill_price=avg_price,
            user_id=order.user_id,
            strategy_id=order.strategy_id,
            status=new_status,
            fee_paid=order.fee_paid + fill.fee_amount,
            filled_at=datetime.utcnow() if new_status == OrderStatus.FILLED else order.filled_at,
        )
        self.orders[order_id] = updated_order
        
        return True
