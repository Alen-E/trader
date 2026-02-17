"""Abstract Exchange Adapter base class for Binance and Bybit.

This class defines the interface that all exchange adapters must implement.
All operations are deterministic, idempotent, and produce events.

Core principle: Exchange is NOT the source of truth.
The Ledger is authoritative.
"""

import asyncio
import logging
from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from enum import Enum

from .models import (
    ExchangeOrderPlacementEvent,
    ExchangeOrderAcceptedEvent,
    ExchangeOrderRejectedEvent,
    ExchangeFillEvent,
    ExchangeBalanceSnapshot,
    ExchangePositionSnapshot,
    ExchangeError,
    ExchangeHealthStatus,
    ErrorSeverity,
    SymbolPrecision,
)

logger = logging.getLogger(__name__)


class ExchangeAdapter(ABC):
    """Abstract base class for exchange adapters.
    
    All exchange adapters must inherit from this class and implement
    the abstract methods. This ensures consistent behavior across
    different exchange implementations.
    
    Key principles:
    1. Exchange is NOT the source of truth
    2. Ledger is authoritative
    3. All actions produce events
    4. Idempotency is mandatory
    5. Operations fail-closed on error
    """
    
    def __init__(self, exchange_name: str, api_key: str, api_secret: str, sandbox: bool = False):
        """Initialize exchange adapter.
        
        Args:
            exchange_name: Name of exchange (BINANCE, BYBIT, etc.)
            api_key: Exchange API key (encrypted in production)
            api_secret: Exchange API secret (encrypted in production)
            sandbox: Whether to use sandbox/testnet environment
        """
        self.exchange_name = exchange_name.upper()
        self.api_key = api_key
        self.api_secret = api_secret
        self.sandbox = sandbox
        self.symbol_precisions: Dict[str, SymbolPrecision] = {}
        self.processed_fills: Dict[str, bool] = {}  # exchange_trade_id -> processed
        self._is_connected = False
        
        logger.info(
            f"{self.exchange_name} adapter initialized "
            f"(sandbox={sandbox})"
        )
    
    @abstractmethod
    async def place_order(
        self,
        event: ExchangeOrderPlacementEvent
    ) -> Tuple[bool, str]:
        """Place an order on the exchange.
        
        This method sends an order to the exchange and returns the
        exchange order ID or rejection reason.
        
        Args:
            event: ExchangeOrderPlacementEvent with order details
            
        Returns:
            Tuple of (success: bool, result: str)
            - If success: result is exchange_order_id
            - If failed: result is rejection reason
        """
        pass
    
    @abstractmethod
    async def cancel_order(
        self,
        order_id: str,
        exchange_order_id: str,
        symbol: str
    ) -> Tuple[bool, str]:
        """Cancel an order on the exchange.
        
        Args:
            order_id: Internal order ID
            exchange_order_id: Exchange-assigned order ID
            symbol: Trading pair symbol
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        pass
    
    @abstractmethod
    async def sync_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        """Retrieve all open orders from exchange.
        
        This method should return all orders that are currently open
        on the exchange, allowing the system to reconcile with internal state.
        
        Args:
            symbol: Optional symbol to filter by. If None, get all orders.
            
        Returns:
            List of open order dictionaries with keys:
            - order_id: Exchange order ID
            - symbol: Trading pair
            - side: BUY or SELL
            - price: Order price
            - quantity: Order quantity
            - filled_qty: Quantity already filled
            - status: Order status
        """
        pass
    
    @abstractmethod
    async def sync_positions(self, symbol: Optional[str] = None) -> List[ExchangePositionSnapshot]:
        """Retrieve all open positions from exchange (futures only).
        
        Args:
            symbol: Optional symbol to filter by
            
        Returns:
            List of position snapshots
        """
        pass
    
    @abstractmethod
    async def sync_balances(self) -> List[ExchangeBalanceSnapshot]:
        """Retrieve all account balances from exchange.
        
        Fetches the current balance for all assets in the exchange account.
        Results should be cached and compared against ledger state.
        
        Returns:
            List of balance snapshots
        """
        pass
    
    @abstractmethod
    async def get_symbol_precision(self, symbol: str) -> SymbolPrecision:
        """Get symbol precision and fees from exchange.
        
        Args:
            symbol: Trading pair symbol
            
        Returns:
            SymbolPrecision object with precision and fee info
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> ExchangeHealthStatus:
        """Perform health check on exchange connectivity.
        
        This should test:
        1. REST API availability
        2. WebSocket connectivity
        3. Latency
        
        Returns:
            ExchangeHealthStatus object
        """
        pass
    
    async def subscribe_to_fills(self) -> None:
        """Subscribe to fill events via WebSocket.
        
        This method should start a WebSocket connection and continuously
        emit FillReceivedEvent for any fills that occur.
        
        Default implementation raises NotImplementedError.
        Override in subclasses that support WebSocket.
        """
        raise NotImplementedError(
            f"{self.exchange_name} does not support WebSocket fills"
        )
    
    def is_connected(self) -> bool:
        """Check if adapter is connected to exchange.
        
        Returns:
            True if adapter is connected, False otherwise
        """
        return self._is_connected
    
    async def disconnect(self) -> None:
        """Disconnect from exchange (close WebSocket, etc.)."""
        self._is_connected = False
        logger.info(f"{self.exchange_name} adapter disconnected")
    
    # Utility methods
    
    def _validate_precision(self, symbol: str, quantity: Decimal, price: Decimal) -> Tuple[bool, str]:
        """Validate that quantity and price meet exchange precision requirements.
        
        Args:
            symbol: Trading pair symbol
            quantity: Order quantity
            price: Order price
            
        Returns:
            Tuple of (valid: bool, message: str)
        """
        if symbol not in self.symbol_precisions:
            return False, f"Symbol {symbol} precision not loaded"
        
        prec = self.symbol_precisions[symbol]
        
        # Check minimum quantity
        if quantity < prec.min_qty:
            return False, f"Quantity {quantity} below minimum {prec.min_qty}"
        
        # Check maximum quantity
        if quantity > prec.max_qty:
            return False, f"Quantity {quantity} above maximum {prec.max_qty}"
        
        # Check minimum notional
        notional = quantity * price
        if notional < prec.min_notional:
            return False, f"Notional {notional} below minimum {prec.min_notional}"
        
        return True, "OK"
    
    def _record_fill(self, exchange_trade_id: str) -> bool:
        """Record that a fill has been processed to detect duplicates.
        
        Args:
            exchange_trade_id: Exchange trade ID
            
        Returns:
            True if this is the first time seeing this fill, False if duplicate
        """
        if exchange_trade_id in self.processed_fills:
            logger.warning(
                f"Duplicate fill detected on {self.exchange_name}: "
                f"{exchange_trade_id}"
            )
            return False
        
        self.processed_fills[exchange_trade_id] = True
        return True
    
    def _get_fee_rate(self, is_maker: bool, symbol: str) -> Decimal:
        """Get fee rate for a fill.
        
        Args:
            is_maker: Whether the fill was as maker or taker
            symbol: Trading pair symbol
            
        Returns:
            Fee rate as Decimal (e.g., 0.001 for 0.1%)
        """
        if symbol not in self.symbol_precisions:
            # Default to 0.1% if precision not loaded
            return Decimal("0.001")
        
        prec = self.symbol_precisions[symbol]
        return prec.maker_fee if is_maker else prec.taker_fee
    
    async def retry_with_backoff(
        self,
        func,
        max_retries: int = 3,
        initial_delay_ms: float = 100,
        max_delay_ms: float = 5000,
        backoff_factor: float = 2.0
    ):
        """Retry a function with exponential backoff.
        
        Args:
            func: Async function to retry
            max_retries: Maximum number of retries
            initial_delay_ms: Initial delay in milliseconds
            max_delay_ms: Maximum delay in milliseconds
            backoff_factor: Backoff multiplier after each failure
            
        Returns:
            Result of func() if successful
            
        Raises:
            Last exception if all retries exhausted
        """
        delay_ms = initial_delay_ms
        last_exception = None
        
        for attempt in range(max_retries + 1):
            try:
                return await func()
            except Exception as e:
                last_exception = e
                if attempt < max_retries:
                    logger.warning(
                        f"{self.exchange_name} attempt {attempt + 1}/{max_retries + 1} failed: {e}. "
                        f"Retrying in {delay_ms}ms..."
                    )
                    await asyncio.sleep(delay_ms / 1000.0)
                    delay_ms = min(delay_ms * backoff_factor, max_delay_ms)
                else:
                    logger.error(f"{self.exchange_name} all retries exhausted: {e}")
        
        raise last_exception
