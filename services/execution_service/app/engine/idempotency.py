"""Order validation and idempotency."""

import hashlib
from typing import Dict, Tuple, Optional
from datetime import datetime

from app.core.enums import OrderType, OrderSide
from app.core.exceptions import (
    OrderValidationError,
    InvalidSymbolError,
    IdempotencyError,
)
from app.api.schemas import OrderRequest


class OrderValidator:
    """Validate orders."""

    VALID_SYMBOLS = {
        "BTCUSDT",
        "ETHUSDT",
        "BNBUSDT",
        "XRPUSDT",
        "ADAUSDT",
        "DOGEUSDT",
    }

    @classmethod
    def validate(cls, order: OrderRequest) -> None:
        """Validate order.

        Args:
            order: Order to validate

        Raises:
            OrderValidationError: If validation fails
        """
        # Symbol
        if order.symbol not in cls.VALID_SYMBOLS:
            raise InvalidSymbolError(
                f"Invalid symbol: {order.symbol}",
                details={"valid_symbols": list(cls.VALID_SYMBOLS)},
            )

        # Quantity
        if order.quantity <= 0:
            raise OrderValidationError(
                "Quantity must be positive",
                details={"quantity": order.quantity},
            )

        # Price validation based on order type
        if order.order_type == OrderType.LIMIT and order.price is None:
            raise OrderValidationError(
                "LIMIT orders require price",
                details={"order_type": "LIMIT"},
            )

        if order.price is not None and order.price <= 0:
            raise OrderValidationError(
                "Price must be positive",
                details={"price": order.price},
            )

        # Time in force validation
        valid_tif = ["GTC", "IOC", "FOK"]
        if order.time_in_force not in valid_tif:
            raise OrderValidationError(
                f"Invalid time_in_force: {order.time_in_force}",
                details={"valid": valid_tif},
            )

        # Conflicting flags
        if order.post_only and order.time_in_force != "GTC":
            raise OrderValidationError(
                "post_only requires GTC time_in_force",
                details={
                    "post_only": order.post_only,
                    "time_in_force": order.time_in_force,
                },
            )


class IdempotencyManager:
    """Manage idempotent order execution."""

    def __init__(self):
        """Initialize idempotency manager."""
        self._registry: Dict[str, Dict] = {}

    def register(self, client_order_id: str, result: Dict) -> None:
        """Register order result.

        Args:
            client_order_id: Client order ID
            result: Execution result
        """
        self._registry[client_order_id] = {
            "result": result,
            "timestamp": datetime.utcnow(),
        }

    def get(self, client_order_id: str) -> Optional[Dict]:
        """Get previous result for client_order_id.

        Args:
            client_order_id: Client order ID

        Returns:
            Previous result or None
        """
        if client_order_id in self._registry:
            return self._registry[client_order_id]["result"]
        return None

    def is_duplicate(self, client_order_id: str) -> bool:
        """Check if order ID was already processed.

        Args:
            client_order_id: Client order ID

        Returns:
            True if duplicate
        """
        return client_order_id in self._registry

    def get_duplicate_order_id(self, client_order_id: str) -> Optional[str]:
        """Get order_id for duplicate client_order_id.

        Args:
            client_order_id: Client order ID

        Returns:
            Original order_id or None
        """
        if client_order_id in self._registry:
            return self._registry[client_order_id]["result"].get("order_id")
        return None

    def clear(self) -> None:
        """Clear all registrations."""
        self._registry.clear()

    def get_stats(self) -> Dict:
        """Get idempotency stats.

        Returns:
            Stats dict
        """
        return {
            "registered_orders": len(self._registry),
            "client_order_ids": list(self._registry.keys()),
        }
