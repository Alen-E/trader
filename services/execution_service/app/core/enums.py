"""Enums for execution service."""

from enum import Enum


class OrderType(str, Enum):
    """Order type enumeration."""

    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    TAKE_PROFIT = "TAKE_PROFIT"


class OrderSide(str, Enum):
    """Order side enumeration."""

    BUY = "BUY"
    SELL = "SELL"


class OrderStatus(str, Enum):
    """Order status enumeration - follows lifecycle."""

    RECEIVED = "RECEIVED"
    VALIDATED = "VALIDATED"
    EXECUTED = "EXECUTED"
    RECORDED = "RECORDED"
    ACKNOWLEDGED = "ACKNOWLEDGED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class PositionSide(str, Enum):
    """Position side enumeration."""

    LONG = "LONG"
    SHORT = "SHORT"


class ExecutionMode(str, Enum):
    """Execution mode enumeration."""

    PAPER = "PAPER"
    LIVE = "LIVE"
