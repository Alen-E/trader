"""Binance Exchange Adapter implementation.

Supports:
- Spot trading (REST only for order placement)
- Order cancellation
- Balance synchronization
- Symbol precision and fees
- Health checks
- WebSocket fill subscriptions (future enhancement)
"""

import asyncio
import logging
import hashlib
import hmac
import time
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from urllib.parse import urlencode

import aiohttp

from .exchange_adapter import ExchangeAdapter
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


class BinanceAdapter(ExchangeAdapter):
    """Binance Exchange Adapter for spot trading.
    
    Implements REST API integration for order placement, cancellation,
    and account synchronization.
    
    Base URLs:
    - Production: https://api.binance.com
    - Sandbox: https://testnet.binance.vision
    """
    
    # API endpoints
    BASE_URL = "https://api.binance.com"
    SANDBOX_URL = "https://testnet.binance.vision"
    
    # Endpoints
    ENDPOINT_ORDER = "/api/v3/order"
    ENDPOINT_OPEN_ORDERS = "/api/v3/openOrders"
    ENDPOINT_ACCOUNT = "/api/v3/account"
    ENDPOINT_EXCHANGE_INFO = "/api/v3/exchangeInfo"
    ENDPOINT_PING = "/api/v3/ping"
    
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        sandbox: bool = False,
        request_timeout_seconds: int = 10
    ):
        """Initialize Binance adapter.
        
        Args:
            api_key: Binance API key
            api_secret: Binance API secret
            sandbox: Whether to use sandbox/testnet
            request_timeout_seconds: HTTP request timeout
        """
        super().__init__("BINANCE", api_key, api_secret, sandbox)
        self.base_url = self.SANDBOX_URL if sandbox else self.BASE_URL
        self.request_timeout = request_timeout_seconds
        self.session: Optional[aiohttp.ClientSession] = None
        self._exchange_info_cache: Dict = {}
        self._last_price_cache: Dict[str, Decimal] = {}
        
        logger.info(f"BinanceAdapter initialized (sandbox={sandbox})")
    
    async def _ensure_session(self) -> aiohttp.ClientSession:
        """Ensure aiohttp session exists.
        
        Returns:
            ClientSession instance
        """
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    def _sign_request(self, params: Dict) -> Dict:
        """Sign request with API secret.
        
        Args:
            params: Request parameters
            
        Returns:
            Parameters with timestamp and signature added
        """
        params["timestamp"] = int(time.time() * 1000)
        query_string = urlencode(params)
        # Remove timestamp for signing, we'll add it back
        params_copy = dict(params)
        del params_copy["timestamp"]
        
        query_string = urlencode(params_copy)
        query_string += f"&timestamp={params['timestamp']}"
        
        signature = hmac.new(
            self.api_secret.encode(),
            query_string.encode(),
            hashlib.sha256
        ).hexdigest()
        
        params["signature"] = signature
        return params
    
    async def place_order(
        self,
        event: ExchangeOrderPlacementEvent
    ) -> Tuple[bool, str]:
        """Place an order on Binance.
        
        Args:
            event: ExchangeOrderPlacementEvent with order details
            
        Returns:
            Tuple of (success: bool, result: str)
        """
        try:
            # Validate precision
            valid, msg = self._validate_precision(
                event.symbol,
                event.quantity,
                event.price
            )
            if not valid:
                logger.error(f"Precision validation failed for {event.symbol}: {msg}")
                return False, msg
            
            # Prepare request
            params = {
                "symbol": event.symbol,
                "side": event.side.upper(),
                "type": event.order_type.upper(),
                "quantity": str(event.quantity),
                "clientOrderId": event.client_order_id,
                "newOrderRespType": "FULL",
            }
            
            if event.order_type.upper() == "LIMIT":
                params["price"] = str(event.price)
                params["timeInForce"] = "GTC"  # Good-Till-Cancelled
            
            # Sign and send
            signed_params = self._sign_request(params)
            
            url = f"{self.base_url}{self.ENDPOINT_ORDER}"
            headers = {"X-MBX-APIKEY": self.api_key}
            
            session = await self._ensure_session()
            
            async with session.post(
                url,
                params=signed_params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=self.request_timeout)
            ) as response:
                data = await response.json()
                
                if response.status == 200:
                    exchange_order_id = data.get("orderId")
                    logger.info(
                        f"Order placed on Binance: {event.order_id} → {exchange_order_id}"
                    )
                    return True, str(exchange_order_id)
                else:
                    error_code = data.get("code", "UNKNOWN")
                    error_msg = data.get("msg", "Unknown error")
                    logger.error(
                        f"Order placement failed on Binance: {error_code} - {error_msg}"
                    )
                    return False, f"{error_code}: {error_msg}"
        
        except asyncio.TimeoutError:
            logger.error("Order placement timeout on Binance")
            return False, "REQUEST_TIMEOUT"
        except Exception as e:
            logger.exception(f"Error placing order on Binance: {e}")
            return False, f"NETWORK_ERROR: {str(e)}"
    
    async def cancel_order(
        self,
        order_id: str,
        exchange_order_id: str,
        symbol: str
    ) -> Tuple[bool, str]:
        """Cancel an order on Binance.
        
        Args:
            order_id: Internal order ID (not used in API call)
            exchange_order_id: Binance order ID
            symbol: Trading pair symbol
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            params = {
                "symbol": symbol,
                "orderId": int(exchange_order_id),
            }
            
            signed_params = self._sign_request(params)
            
            url = f"{self.base_url}{self.ENDPOINT_ORDER}"
            headers = {"X-MBX-APIKEY": self.api_key}
            
            session = await self._ensure_session()
            
            async with session.delete(
                url,
                params=signed_params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=self.request_timeout)
            ) as response:
                data = await response.json()
                
                if response.status == 200:
                    logger.info(f"Order cancelled on Binance: {exchange_order_id}")
                    return True, "CANCELLED"
                else:
                    error_msg = data.get("msg", "Unknown error")
                    logger.error(f"Order cancellation failed: {error_msg}")
                    return False, error_msg
        
        except Exception as e:
            logger.exception(f"Error cancelling order on Binance: {e}")
            return False, f"ERROR: {str(e)}"
    
    async def sync_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        """Get open orders from Binance.
        
        Args:
            symbol: Optional symbol to filter by
            
        Returns:
            List of open orders
        """
        try:
            params = {}
            if symbol:
                params["symbol"] = symbol
            
            signed_params = self._sign_request(params)
            
            url = f"{self.base_url}{self.ENDPOINT_OPEN_ORDERS}"
            headers = {"X-MBX-APIKEY": self.api_key}
            
            session = await self._ensure_session()
            
            async with session.get(
                url,
                params=signed_params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=self.request_timeout)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    orders = []
                    for order in data:
                        orders.append({
                            "order_id": str(order["orderId"]),
                            "symbol": order["symbol"],
                            "side": order["side"],
                            "price": Decimal(order["price"]),
                            "quantity": Decimal(order["origQty"]),
                            "filled_qty": Decimal(order["executedQty"]),
                            "status": order["status"],
                        })
                    logger.info(f"Synced {len(orders)} open orders from Binance")
                    return orders
                else:
                    logger.error(f"Failed to sync open orders: {response.status}")
                    return []
        
        except Exception as e:
            logger.exception(f"Error syncing open orders: {e}")
            return []
    
    async def sync_positions(self, symbol: Optional[str] = None) -> List[ExchangePositionSnapshot]:
        """Get positions from Binance (not applicable for spot trading).
        
        Returns:
            Empty list (Binance spot trading doesn't support positions)
        """
        # Binance spot trading doesn't use positions
        return []
    
    async def sync_balances(self) -> List[ExchangeBalanceSnapshot]:
        """Get account balances from Binance.
        
        Returns:
            List of balance snapshots
        """
        try:
            params = {}
            signed_params = self._sign_request(params)
            
            url = f"{self.base_url}{self.ENDPOINT_ACCOUNT}"
            headers = {"X-MBX-APIKEY": self.api_key}
            
            session = await self._ensure_session()
            
            async with session.get(
                url,
                params=signed_params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=self.request_timeout)
            ) as response:
                data = await response.json()
                
                if response.status == 200:
                    balances = []
                    now = datetime.utcnow()
                    
                    for balance in data.get("balances", []):
                        asset = balance["asset"]
                        free = Decimal(balance["free"])
                        locked = Decimal(balance["locked"])
                        total = free + locked
                        
                        if total > 0:  # Only include non-zero balances
                            balances.append(ExchangeBalanceSnapshot(
                                exchange="BINANCE",
                                asset=asset,
                                free=free,
                                locked=locked,
                                total=total,
                                timestamp=now
                            ))
                    
                    logger.info(f"Synced {len(balances)} balances from Binance")
                    return balances
                else:
                    logger.error(f"Failed to sync balances: {response.status}")
                    return []
        
        except Exception as e:
            logger.exception(f"Error syncing balances: {e}")
            return []
    
    async def get_symbol_precision(self, symbol: str) -> SymbolPrecision:
        """Get symbol precision and fees from Binance.
        
        Args:
            symbol: Trading pair symbol
            
        Returns:
            SymbolPrecision object
        """
        try:
            # Load exchange info if not cached
            if not self._exchange_info_cache:
                await self._load_exchange_info()
            
            symbol_info = self._exchange_info_cache.get(symbol)
            if not symbol_info:
                logger.warning(f"Symbol {symbol} not found in exchange info")
                # Return defaults
                return SymbolPrecision(
                    symbol=symbol,
                    base_asset=symbol[:3],
                    quote_asset=symbol[3:],
                    base_precision=8,
                    quote_precision=8,
                    min_notional=Decimal("10"),
                    max_qty=Decimal("1000000"),
                    min_qty=Decimal("0.0001"),
                    maker_fee=Decimal("0.001"),  # 0.1%
                    taker_fee=Decimal("0.001"),  # 0.1%
                )
            
            return symbol_info
        
        except Exception as e:
            logger.exception(f"Error getting symbol precision: {e}")
            # Return defaults
            return SymbolPrecision(
                symbol=symbol,
                base_asset=symbol[:3],
                quote_asset=symbol[3:],
                base_precision=8,
                quote_precision=8,
                min_notional=Decimal("10"),
                max_qty=Decimal("1000000"),
                min_qty=Decimal("0.0001"),
                maker_fee=Decimal("0.001"),
                taker_fee=Decimal("0.001"),
            )
    
    async def _load_exchange_info(self) -> None:
        """Load exchange info from Binance.
        
        Caches symbol precisions and fees.
        """
        try:
            url = f"{self.base_url}{self.ENDPOINT_EXCHANGE_INFO}"
            
            session = await self._ensure_session()
            
            async with session.get(
                url,
                timeout=aiohttp.ClientTimeout(total=self.request_timeout)
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    
                    # Get maker/taker fees from commission structure
                    maker_fee = Decimal(data.get("makerCommission", 10)) / Decimal("10000")
                    taker_fee = Decimal(data.get("takerCommission", 10)) / Decimal("10000")
                    
                    for symbol_data in data.get("symbols", []):
                        symbol = symbol_data["symbol"]
                        
                        # Find LOT_SIZE and PRICE_FILTER
                        base_precision = 8
                        quote_precision = 8
                        min_qty = Decimal("0.0001")
                        max_qty = Decimal("1000000")
                        min_notional = Decimal("10")
                        
                        for filter_info in symbol_data.get("filters", []):
                            if filter_info["filterType"] == "LOT_SIZE":
                                min_qty = Decimal(filter_info["minQty"])
                                max_qty = Decimal(filter_info["maxQty"])
                            elif filter_info["filterType"] == "MIN_NOTIONAL":
                                min_notional = Decimal(filter_info["minNotional"])
                            elif filter_info["filterType"] == "PRICE_FILTER":
                                # Infer precision from tickSize
                                tick_size = filter_info["tickSize"]
                                quote_precision = len(tick_size.rstrip("0").split(".")[-1])
                        
                        # Get base asset precision
                        base_asset_precision = 0
                        for asset in data.get("coins", []):
                            if asset["coin"] == symbol_data["baseAsset"]:
                                base_asset_precision = asset.get("networkList", [{}])[0].get("withdrawIntegerMultiple", 8)
                                break
                        
                        self._exchange_info_cache[symbol] = SymbolPrecision(
                            symbol=symbol,
                            base_asset=symbol_data["baseAsset"],
                            quote_asset=symbol_data["quoteAsset"],
                            base_precision=base_asset_precision or 8,
                            quote_precision=quote_precision,
                            min_notional=min_notional,
                            max_qty=max_qty,
                            min_qty=min_qty,
                            maker_fee=maker_fee,
                            taker_fee=taker_fee,
                        )
                    
                    logger.info(f"Cached exchange info for {len(self._exchange_info_cache)} symbols")
        
        except Exception as e:
            logger.exception(f"Error loading exchange info: {e}")
    
    async def health_check(self) -> ExchangeHealthStatus:
        """Perform health check on Binance connectivity.
        
        Returns:
            ExchangeHealthStatus object
        """
        try:
            start_time = time.time()
            
            url = f"{self.base_url}{self.ENDPOINT_PING}"
            session = await self._ensure_session()
            
            async with session.get(
                url,
                timeout=aiohttp.ClientTimeout(total=5)
            ) as response:
                elapsed_ms = int((time.time() - start_time) * 1000)
                
                if response.status == 200:
                    self._is_connected = True
                    return ExchangeHealthStatus(
                        exchange="BINANCE",
                        status="HEALTHY",
                        timestamp=datetime.utcnow(),
                        websocket_connected=False,  # REST only
                        rest_available=True,
                        last_ping_ms=elapsed_ms,
                        details={"latency_ms": elapsed_ms}
                    )
                else:
                    self._is_connected = False
                    return ExchangeHealthStatus(
                        exchange="BINANCE",
                        status="DOWN",
                        timestamp=datetime.utcnow(),
                        websocket_connected=False,
                        rest_available=False,
                        details={"status_code": response.status}
                    )
        
        except asyncio.TimeoutError:
            self._is_connected = False
            return ExchangeHealthStatus(
                exchange="BINANCE",
                status="DOWN",
                timestamp=datetime.utcnow(),
                websocket_connected=False,
                rest_available=False,
                details={"error": "TIMEOUT"}
            )
        except Exception as e:
            self._is_connected = False
            logger.exception(f"Health check failed: {e}")
            return ExchangeHealthStatus(
                exchange="BINANCE",
                status="DOWN",
                timestamp=datetime.utcnow(),
                websocket_connected=False,
                rest_available=False,
                details={"error": str(e)}
            )
    
    async def disconnect(self) -> None:
        """Close aiohttp session."""
        if self.session and not self.session.closed:
            await self.session.close()
        await super().disconnect()
