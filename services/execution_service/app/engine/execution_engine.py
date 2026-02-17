"""Execution engine - orchestrates order lifecycle."""

from typing import Dict, Optional, Tuple
from datetime import datetime
from uuid import uuid4
import json

from app.core.enums import OrderType, OrderSide, OrderStatus, PositionSide
from app.core.exceptions import (
    InsufficientBalanceError,
    OrderNotFoundError,
    InvalidOrderStatusError,
    StateConsistencyError,
)
from app.api.schemas import OrderRequest, OrderResponse, FillResponse
from app.brokers import Broker, PaperBroker, Fill
from app.state.account import Account
from app.state.positions import PositionManager, Position
from app.state.ledger import TradeLedger, LedgerEntry
from app.engine.idempotency import OrderValidator, IdempotencyManager


class Order:
    """Order object tracking full lifecycle."""

    def __init__(
        self,
        order_id: str,
        client_order_id: str,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: float,
        price: Optional[float] = None,
    ):
        """Initialize order.

        Args:
            order_id: Service-generated order ID
            client_order_id: Client order ID for idempotency
            symbol: Trading symbol
            side: Buy/Sell
            order_type: Market/Limit/Stop/TakeProfit
            quantity: Quantity
            price: Price for limit orders
        """
        self.order_id = order_id
        self.client_order_id = client_order_id
        self.symbol = symbol
        self.side = side
        self.order_type = order_type
        self.quantity = quantity
        self.price = price
        self.filled_qty = 0.0
        self.avg_price: Optional[float] = None
        self.fees = 0.0
        self.status = OrderStatus.RECEIVED
        self.created_at = datetime.utcnow()
        self.executed_at: Optional[datetime] = None
        self.fill: Optional[Fill] = None

    def to_response(self) -> OrderResponse:
        """Convert to response object.

        Returns:
            OrderResponse
        """
        return OrderResponse(
            order_id=self.order_id,
            client_order_id=self.client_order_id,
            symbol=self.symbol,
            side=self.side,
            order_type=self.order_type,
            quantity=self.quantity,
            price=self.price,
            filled_qty=self.filled_qty,
            avg_price=self.avg_price,
            status=self.status,
            fees=self.fees,
            timestamp=self.created_at,
            executed_at=self.executed_at,
        )

    def to_dict(self) -> Dict:
        """Convert to dict."""
        return {
            "order_id": self.order_id,
            "client_order_id": self.client_order_id,
            "symbol": self.symbol,
            "side": self.side.value,
            "order_type": self.order_type.value,
            "quantity": self.quantity,
            "price": self.price,
            "filled_qty": self.filled_qty,
            "avg_price": self.avg_price,
            "fees": self.fees,
            "status": self.status.value,
            "created_at": self.created_at.isoformat(),
            "executed_at": self.executed_at.isoformat() if self.executed_at else None,
        }


class ExecutionEngine:
    """Order execution engine."""

    def __init__(self, broker: Optional[Broker] = None):
        """Initialize execution engine.

        Args:
            broker: Broker instance (defaults to PaperBroker)
        """
        self.broker = broker or PaperBroker()
        self.account = Account(
            balance=100000.0,
            equity=100000.0,
            used_margin=0.0,
        )
        self.positions = PositionManager()
        self.ledger = TradeLedger()
        self.idempotency = IdempotencyManager()
        self._orders: Dict[str, Order] = {}

    async def execute_order(self, order_request: OrderRequest) -> Tuple[Order, Fill]:
        """Execute order lifecycle.

        Lifecycle: RECEIVED → VALIDATED → EXECUTED → RECORDED → ACKNOWLEDGED

        Args:
            order_request: Order submission request

        Returns:
            Tuple of (Order, Fill)

        Raises:
            Various execution errors
        """
        # Check idempotency first
        if self.idempotency.is_duplicate(order_request.client_order_id):
            original_order_id = self.idempotency.get_duplicate_order_id(
                order_request.client_order_id
            )
            if original_order_id and original_order_id in self._orders:
                original_order = self._orders[original_order_id]
                return (
                    original_order,
                    original_order.fill or Fill(
                        order_id=original_order.order_id,
                        symbol=original_order.symbol,
                        side=original_order.side,
                        filled_qty=original_order.filled_qty,
                        avg_price=original_order.avg_price or 0,
                        fees=original_order.fees,
                        status=original_order.status,
                        timestamp=original_order.executed_at or datetime.utcnow(),
                    ),
                )

        # Create order (RECEIVED)
        order = Order(
            order_id=str(uuid4()),
            client_order_id=order_request.client_order_id,
            symbol=order_request.symbol,
            side=order_request.side,
            order_type=order_request.order_type,
            quantity=order_request.quantity,
            price=order_request.price,
        )
        self._orders[order.order_id] = order

        # Validate (VALIDATED)
        OrderValidator.validate(order_request)
        order.status = OrderStatus.VALIDATED

        # Check balance
        if order.side == OrderSide.BUY:
            required_balance = (order.quantity * (order.price or 30000)) * 1.01  # +1% for fees
            if self.account.balance < required_balance:
                order.status = OrderStatus.REJECTED
                raise InsufficientBalanceError(
                    "Insufficient balance for order",
                    details={
                        "required": required_balance,
                        "available": self.account.balance,
                    },
                )

        # Execute with broker (EXECUTED)
        fill = await self.broker.execute(
            order_id=order.order_id,
            symbol=order.symbol,
            side=order.side,
            order_type=order.order_type,
            quantity=order.quantity,
            price=order.price,
        )
        order.status = OrderStatus.EXECUTED
        order.executed_at = datetime.utcnow()
        order.fill = fill
        order.filled_qty = fill.filled_qty
        order.avg_price = fill.avg_price
        order.fees = fill.fees

        # Update state
        self._update_state(order, fill)

        # Record in ledger (RECORDED)
        ledger_entry = LedgerEntry(
            order_id=order.order_id,
            client_order_id=order.client_order_id,
            symbol=order.symbol,
            side=order.side,
            quantity=order.filled_qty,
            price=order.avg_price or 0,
            fees=order.fees,
            status=OrderStatus.RECORDED,
        )
        self.ledger.record(ledger_entry)

        # Register for idempotency (ACKNOWLEDGED)
        order.status = OrderStatus.ACKNOWLEDGED
        self.idempotency.register(
            order.client_order_id,
            {
                "order_id": order.order_id,
                "fill": fill.to_dict(),
            },
        )

        return order, fill

    def _update_state(self, order: Order, fill: Fill) -> None:
        """Update account and positions after fill.

        Args:
            order: Executed order
            fill: Fill result
        """
        notional = fill.filled_qty * fill.avg_price

        if order.side == OrderSide.BUY:
            # Deduct from balance
            self.account.balance -= notional + fill.fees
            self.account.equity = self.account.balance

            # Open or increase position
            if self.positions.has_position(order.symbol, PositionSide.LONG):
                pos = self.positions.get_position(order.symbol, PositionSide.LONG)
                # Increase position
                new_qty = pos.quantity + fill.filled_qty
                new_entry_price = (
                    pos.quantity * pos.entry_price + fill.filled_qty * fill.avg_price
                ) / new_qty
                self.positions.close_position(order.symbol, PositionSide.LONG)
                self.positions.open_position(
                    order.symbol, PositionSide.LONG, new_qty, new_entry_price
                )
            else:
                self.positions.open_position(
                    order.symbol,
                    PositionSide.LONG,
                    fill.filled_qty,
                    fill.avg_price,
                )

        else:  # SELL
            # Add to balance
            self.account.balance += notional - fill.fees
            self.account.equity = self.account.balance

            # Open or increase short position
            if self.positions.has_position(order.symbol, PositionSide.SHORT):
                pos = self.positions.get_position(order.symbol, PositionSide.SHORT)
                # Increase position
                new_qty = pos.quantity + fill.filled_qty
                new_entry_price = (
                    pos.quantity * pos.entry_price + fill.filled_qty * fill.avg_price
                ) / new_qty
                self.positions.close_position(order.symbol, PositionSide.SHORT)
                self.positions.open_position(
                    order.symbol, PositionSide.SHORT, new_qty, new_entry_price
                )
            else:
                self.positions.open_position(
                    order.symbol,
                    PositionSide.SHORT,
                    fill.filled_qty,
                    fill.avg_price,
                )

    def get_order(self, order_id: str) -> Order:
        """Get order by ID.

        Args:
            order_id: Order ID

        Returns:
            Order object

        Raises:
            OrderNotFoundError: If not found
        """
        if order_id not in self._orders:
            raise OrderNotFoundError(f"Order not found: {order_id}")
        return self._orders[order_id]

    def reset_account(self, initial_balance: float = 100000.0) -> None:
        """Reset account to initial state.

        Args:
            initial_balance: Initial balance
        """
        self.account = Account(
            balance=initial_balance,
            equity=initial_balance,
            used_margin=0.0,
        )
        self.positions = PositionManager()
        self.ledger = TradeLedger()
        self.idempotency.clear()
        self._orders.clear()

    def get_stats(self) -> Dict:
        """Get engine statistics.

        Returns:
            Stats dict
        """
        ledger_stats = self.ledger.get_stats()
        return {
            "account": self.account.to_dict(),
            "positions": self.positions.to_dict(),
            "ledger": ledger_stats,
            "orders": len(self._orders),
            "broker": self.broker.get_stats() if hasattr(self.broker, "get_stats") else {},
        }
