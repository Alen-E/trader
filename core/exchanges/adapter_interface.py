"""
Exchange Adapter Interface

All exchanges (Binance, Bybit, Kraken) must implement this interface.
Guarantees:
- Stateless operations
- Deterministic responses
- Canonical order/fill normalization
- No exchange-specific logic leaks
"""

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from enum import Enum
from typing import Dict, List, Optional, Any, Tuple

logger = logging.getLogger(__name__)


class ExecutionMode(str, Enum):
    """Execution backend type."""
    SIMULATOR = "simulator"
    LIVE = "live"
    DRY_RUN = "dry_run"
    BACKTEST = "backtest"


class ConnectionStatus(str, Enum):
    """Exchange connection status."""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    DEGRADED = "degraded"
    ERROR = "error"


@dataclass
class ExchangeCapabilities:
    """Exchange capabilities and limits."""
    
    exchange_name: str
    supports_spot: bool = True
    supports_futures: bool = True
    supports_margin: bool = False
    max_orders_per_second: int = 100
    min_notional: Decimal = Decimal("5")  # Minimum order size in USD
    max_orders_per_day: int = 50000
    taker_fee_rate: Decimal = Decimal("0.001")  # 0.1%
    maker_fee_rate: Decimal = Decimal("0.001")  # 0.1%
    supported_symbols: List[str] = None  # None = all symbols
    
    def __post_init__(self):
        if self.supported_symbols is None:
            self.supported_symbols = []


@dataclass
class ExchangeAuth:
    """Exchange credentials holder (never serialized)."""
    
    api_key: str
    api_secret: str
    passphrase: Optional[str] = None  # For exchanges that require it (e.g. OKX)
    testnet: bool = False
    
    def __repr__(self):
        """Never show credentials in logs."""
        return f"ExchangeAuth(testnet={self.testnet})"


class ExchangeAdapter(ABC):
    """
    Abstract base class for all exchange adapters.
    
    INVARIANTS:
    - Stateless: All state is in caller
    - Deterministic: Same input = same output
    - Normalized: All responses are CanonicalOrder/CanonicalFill
    - Safe: All errors are observable and logged
    """
    
    def __init__(
        self,
        exchange_name: str,
        auth: ExchangeAuth,
        capabilities: ExchangeCapabilities,
    ):
        self.exchange_name = exchange_name
        self.auth = auth
        self.capabilities = capabilities
        self.status = ConnectionStatus.DISCONNECTED
        self.last_health_check: Optional[datetime] = None
        
    @abstractmethod
    async def connect(self) -> bool:
        """
        Establish connection to exchange.
        
        Returns:
            True if successful, False otherwise.
        """
        pass
    
    @abstractmethod
    async def disconnect(self) -> bool:
        """
        Cleanly disconnect from exchange.
        
        Returns:
            True if successful.
        """
        pass
    
    @abstractmethod
    async def place_order(
        self,
        symbol: str,
        side: str,  # "BUY" or "SELL"
        quantity: Decimal,
        price: Optional[Decimal] = None,
        order_type: str = "LIMIT",
        user_id: Optional[str] = None,
        strategy_id: Optional[str] = None,
        idempotency_key: Optional[str] = None,
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Place order on exchange.
        
        Returns:
            Tuple of (success: bool, response: Dict)
            - If success: response is CanonicalOrder dict
            - If failed: response has "error" key
        """
        pass
    
    @abstractmethod
    async def cancel_order(
        self,
        symbol: str,
        order_id: str,
    ) -> Tuple[bool, Dict[str, Any]]:
        """
        Cancel order on exchange.
        
        Returns:
            Tuple of (success: bool, response: Dict)
        """
        pass
    
    @abstractmethod
    async def get_open_orders(
        self,
        symbol: Optional[str] = None,
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """
        Get all open orders for a symbol (or all symbols if None).
        
        Returns:
            Tuple of (success: bool, orders: List[CanonicalOrder dict])
        """
        pass
    
    @abstractmethod
    async def get_positions(self) -> Tuple[bool, List[Dict[str, Any]]]:
        """
        Get all open positions (futures only).
        
        Returns:
            Tuple of (success: bool, positions: List[Dict])
        """
        pass
    
    @abstractmethod
    async def get_balances(self) -> Tuple[bool, Dict[str, Decimal]]:
        """
        Get current account balances.
        
        Returns:
            Tuple of (success: bool, balances: Dict[asset -> amount])
        """
        pass
    
    @abstractmethod
    async def get_fills(
        self,
        symbol: Optional[str] = None,
        limit: int = 100,
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """
        Get recent fills (executed orders).
        
        Returns:
            Tuple of (success: bool, fills: List[CanonicalFill dict])
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> Tuple[ConnectionStatus, Optional[str]]:
        """
        Check exchange connectivity and API health.
        
        Returns:
            Tuple of (status: ConnectionStatus, error_message: Optional[str])
        """
        pass
    
    def get_capabilities(self) -> ExchangeCapabilities:
        """Get exchange capabilities."""
        return self.capabilities
    
    def is_connected(self) -> bool:
        """Check if currently connected."""
        return self.status == ConnectionStatus.CONNECTED
    
    def _log_request(
        self,
        operation: str,
        params: Dict[str, Any],
        result: str,
    ) -> None:
        """Log adapter operation (never logs credentials)."""
        safe_params = {k: v for k, v in params.items() if k not in ("api_key", "secret")}
        logger.info(
            f"[{self.exchange_name}] {operation}: "
            f"{safe_params} → {result}"
        )
    
    def _log_error(
        self,
        operation: str,
        error: str,
    ) -> None:
        """Log adapter error."""
        logger.error(f"[{self.exchange_name}] {operation} failed: {error}")
