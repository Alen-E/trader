"""Exchange-specific models and events for Binance and Bybit adapters.

All monetary values use Decimal for precision.
All models are immutable and suitable for replay.
"""

from dataclasses import dataclass, field
from decimal import Decimal
from enum import Enum
from typing import Optional, Dict, Any
from datetime import datetime


class ExchangeOrderStatus(str, Enum):
    """Exchange-side order status."""
    PENDING = "PENDING"
    ACCEPTED = "ACCEPTED"
    PARTIALLY_FILLED = "PARTIALLY_FILLED"
    FILLED = "FILLED"
    REJECTED = "REJECTED"
    CANCELLED = "CANCELLED"


class ErrorSeverity(str, Enum):
    """Error severity levels."""
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"


@dataclass(frozen=True)
class ExchangeOrderPlacementEvent:
    """Order placement request to exchange.
    
    Attributes:
        order_id: Internal order ID
        exchange: Exchange name (BINANCE, BYBIT)
        symbol: Trading pair symbol (e.g., BTCUSDT)
        side: BUY or SELL
        order_type: LIMIT or MARKET
        quantity: Order quantity (Decimal)
        price: Order price for LIMIT orders (Decimal)
        timestamp: Request timestamp
        client_order_id: Client-generated order ID for idempotency
    """
    order_id: str
    exchange: str
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Decimal
    timestamp: datetime
    client_order_id: str


@dataclass(frozen=True)
class ExchangeOrderAcceptedEvent:
    """Order was accepted by exchange.
    
    Attributes:
        order_id: Internal order ID
        exchange_order_id: Exchange-assigned order ID
        exchange: Exchange name
        symbol: Trading pair symbol
        timestamp: Acceptance timestamp
        exchange_timestamp: Exchange timestamp
    """
    order_id: str
    exchange_order_id: str
    exchange: str
    symbol: str
    timestamp: datetime
    exchange_timestamp: datetime


@dataclass(frozen=True)
class ExchangeOrderRejectedEvent:
    """Order was rejected by exchange.
    
    Attributes:
        order_id: Internal order ID
        exchange_order_id: Exchange-assigned order ID (if any)
        exchange: Exchange name
        reason: Rejection reason
        error_code: Exchange error code
        timestamp: Rejection timestamp
    """
    order_id: str
    exchange_order_id: Optional[str]
    exchange: str
    reason: str
    error_code: str
    timestamp: datetime


@dataclass(frozen=True)
class ExchangeFillEvent:
    """Fill notification from exchange.
    
    This represents a single fill that may arrive multiple times (duplicates).
    The exchange_trade_id uniquely identifies a fill on the exchange.
    
    Attributes:
        order_id: Internal order ID
        exchange_order_id: Exchange-assigned order ID
        exchange_trade_id: Exchange trade/transaction ID (unique per fill)
        exchange: Exchange name
        symbol: Trading pair symbol
        filled_qty: Filled quantity (Decimal)
        filled_price: Filled price (Decimal)
        maker_qty: Quantity executed as maker (Decimal)
        taker_qty: Quantity executed as taker (Decimal)
        maker_fee: Fees paid as maker (Decimal)
        taker_fee: Fees paid as taker (Decimal)
        commission: Total commission (Decimal)
        is_maker: Whether this fill was as maker or taker
        timestamp: Fill timestamp from exchange
        trade_timestamp: Trade creation timestamp on exchange
        is_duplicate: Whether this is a duplicate fill event
    """
    order_id: str
    exchange_order_id: str
    exchange_trade_id: str
    exchange: str
    symbol: str
    filled_qty: Decimal
    filled_price: Decimal
    maker_qty: Decimal
    taker_qty: Decimal
    maker_fee: Decimal
    taker_fee: Decimal
    commission: Decimal
    is_maker: bool
    timestamp: datetime
    trade_timestamp: datetime
    is_duplicate: bool = False


@dataclass(frozen=True)
class ExchangeBalanceSnapshot:
    """Balance snapshot from exchange.
    
    Attributes:
        exchange: Exchange name
        asset: Asset symbol (e.g., BTC, USDT)
        free: Available balance (Decimal)
        locked: Locked balance (Decimal)
        total: Total balance (Decimal)
        timestamp: Snapshot timestamp
    """
    exchange: str
    asset: str
    free: Decimal
    locked: Decimal
    total: Decimal
    timestamp: datetime


@dataclass(frozen=True)
class ExchangePositionSnapshot:
    """Position snapshot from exchange (futures only).
    
    Attributes:
        exchange: Exchange name
        symbol: Trading pair symbol
        side: LONG or SHORT
        quantity: Position quantity (Decimal)
        entry_price: Average entry price (Decimal)
        mark_price: Current mark price (Decimal)
        liquidation_price: Liquidation price (Decimal)
        unrealized_pnl: Unrealized P&L (Decimal)
        margin_ratio: Margin ratio (Decimal)
        timestamp: Snapshot timestamp
    """
    exchange: str
    symbol: str
    side: str
    quantity: Decimal
    entry_price: Decimal
    mark_price: Decimal
    liquidation_price: Decimal
    unrealized_pnl: Decimal
    margin_ratio: Decimal
    timestamp: datetime


@dataclass(frozen=True)
class ExchangeError:
    """Exchange error event.
    
    Attributes:
        exchange: Exchange name
        error_type: Error type (NETWORK, TIMEOUT, VALIDATION, RATE_LIMIT, etc.)
        severity: Error severity (INFO, WARNING, ERROR, CRITICAL)
        message: Error message
        timestamp: Error timestamp
        details: Additional error details
    """
    exchange: str
    error_type: str
    severity: ErrorSeverity
    message: str
    timestamp: datetime
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class ExchangeHealthStatus:
    """Exchange health check status.
    
    Attributes:
        exchange: Exchange name
        status: HEALTHY, DEGRADED, or DOWN
        timestamp: Status timestamp
        websocket_connected: Whether WebSocket is connected
        rest_available: Whether REST API is available
        last_ping_ms: Last ping latency in milliseconds
        details: Additional status details
    """
    exchange: str
    status: str
    timestamp: datetime
    websocket_connected: bool
    rest_available: bool
    last_ping_ms: Optional[int] = None
    details: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class DeterminismCheckFailedEvent:
    """Determinism check failure - duplicate fill detected.
    
    Attributes:
        exchange_trade_id: Duplicate exchange trade ID
        exchange: Exchange name
        order_id: Order ID involved
        fill_id: Fill ID that was expected to be unique
        timestamp: Timestamp of detection
    """
    exchange_trade_id: str
    exchange: str
    order_id: str
    fill_id: str
    timestamp: datetime


@dataclass(frozen=True)
class SymbolPrecision:
    """Symbol precision information from exchange.
    
    Attributes:
        symbol: Trading pair symbol
        base_asset: Base asset symbol
        quote_asset: Quote asset symbol
        base_precision: Decimal places for base asset
        quote_precision: Decimal places for quote asset
        min_notional: Minimum notional value (Decimal)
        max_qty: Maximum quantity (Decimal)
        min_qty: Minimum quantity (Decimal)
        maker_fee: Maker fee rate (Decimal, e.g., 0.001 for 0.1%)
        taker_fee: Taker fee rate (Decimal, e.g., 0.001 for 0.1%)
    """
    symbol: str
    base_asset: str
    quote_asset: str
    base_precision: int
    quote_precision: int
    min_notional: Decimal
    max_qty: Decimal
    min_qty: Decimal
    maker_fee: Decimal
    taker_fee: Decimal
