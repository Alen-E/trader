"""Bybit Exchange Adapter implementation.

Supports:
- Spot trading (REST API)
- Futures trading (prepared but not enabled)
- Order cancellation
- Balance synchronization
- Symbol precision and fees
- Health checks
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


class BybitAdapter(ExchangeAdapter):
    """Bybit Exchange Adapter for spot trading.
    
    Implements REST API integration for order placement, cancellation,
    and account synchronization.
    
    Base URLs:
    - Production: https://api.bybit.com
    - Testnet: https://api-testnet.bybit.com
    """
    
    # API endpoints
    BASE_URL = "https://api.bybit.com"
    TESTNET_URL = "https://api-testnet.bybit.com"
    
    # API version and endpoints
    V5_PREFIX = "/v5"
    
    # Endpoints
    ENDPOINT_ORDER = f"{V5_PREFIX}/order/create"
    ENDPOINT_CANCEL_ORDER = f"{V5_PREFIX}/order/cancel"
    ENDPOINT_OPEN_ORDERS = f"{V5_PREFIX}/order/realtime"
    ENDPOINT_ACCOUNT = f"{V5_PREFIX}/account/wallet-balance"
    ENDPOINT_INSTRUMENTS = f"{V5_PREFIX}/market/instruments-info"
    ENDPOINT_PING = f"{V5_PREFIX}/market/time"
    
    # Trading category
    CATEGORY_SPOT = "spot"
    CATEGORY_LINEAR = "linear"  # Futures
    
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        testnet: bool = False,
        request_timeout_seconds: int = 10
    ):
        """Initialize Bybit adapter.
        
        Args:
            api_key: Bybit API key
            api_secret: Bybit API secret
            testnet: Whether to use testnet
            request_timeout_seconds: HTTP request timeout
        """
        super().__init__("BYBIT", api_key, api_secret, testnet)
        self.base_url = self.TESTNET_URL if testnet else self.BASE_URL
        self.request_timeout = request_timeout_seconds
        self.session: Optional[aiohttp.ClientSession] = None
        self._exchange_info_cache: Dict = {}
        self._last_price_cache: Dict[str, Decimal] = {}
        
        logger.info(f"BybitAdapter initialized (testnet={testnet})")
    
    async def _ensure_session(self) -> aiohttp.ClientSession:
        """Ensure aiohttp session exists.
        
        Returns:
            ClientSession instance
        """
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    def _generate_signature(
        self,
        timestamp: int,
        params: Dict,
        method: str = "POST"
    ) -> str:
        """Generate Bybit API signature.
        
        Args:
            timestamp: Request timestamp
            params: Request parameters
            method: HTTP method
            
        Returns:
            Signature string
        """
        # Sort parameters
        sorted_params = sorted(params.items())
        param_str = "&".join([f"{k}={v}" for k, v in sorted_params])
        
        payload = f"{method}{self.ENDPOINT_ORDER}{param_str}{timestamp}"
        
        signature = hmac.new(
            self.api_secret.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return signature
    
    async def place_order(
        self,
        event: ExchangeOrderPlacementEvent
    ) -> Tuple[bool, str]:
        """Place an order on Bybit.
        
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
            
            timestamp = int(time.time() * 1000)
            
            # Prepare request
            params = {
                "category": self.CATEGORY_SPOT,
                "symbol": event.symbol,
                "side": event.side.lower(),
                "orderType": event.order_type.lower(),
                "qty": str(event.quantity),
                "clientOrderId": event.client_order_id,
            }
            
            if event.order_type.upper() == "LIMIT":
                params["price"] = str(event.price)
                params["timeInForce"] = "GTC"
            
            # Create JSON body
            import json
            body = json.dumps(params)
            
            # Sign request
            param_str = urlencode(params)
            payload = f"POST{self.ENDPOINT_ORDER}{param_str}{timestamp}"
            
            signature = hmac.new(
                self.api_secret.encode(),
                payload.encode(),
                hashlib.sha256
            ).hexdigest()
            
            url = f"{self.base_url}{self.ENDPOINT_ORDER}"
            headers = {
                "X-BAPI-SIGN": signature,
                "X-BAPI-API-KEY": self.api_key,
                "X-BAPI-TIMESTAMP": str(timestamp),
                "X-BAPI-RECV-WINDOW": "5000",
                "Content-Type": "application/json"
            }
            
            session = await self._ensure_session()
            
            async with session.post(
                url,
                data=body,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=self.request_timeout)
            ) as response:
                data = await response.json()
                
                if data.get("retCode") == 0:
                    result = data.get("result", {})
                    exchange_order_id = result.get("orderId")
                    logger.info(
                        f"Order placed on Bybit: {event.order_id} → {exchange_order_id}"
                    )
                    return True, str(exchange_order_id)
                else:
                    error_msg = data.get("retMsg", "Unknown error")
                    logger.error(f"Order placement failed on Bybit: {error_msg}")
                    return False, error_msg
        
        except asyncio.TimeoutError:
            logger.error("Order placement timeout on Bybit")
            return False, "REQUEST_TIMEOUT"
        except Exception as e:
            logger.exception(f"Error placing order on Bybit: {e}")
            return False, f"NETWORK_ERROR: {str(e)}"
    
    async def cancel_order(
        self,
        order_id: str,
        exchange_order_id: str,
        symbol: str
    ) -> Tuple[bool, str]:
        """Cancel an order on Bybit.
        
        Args:
            order_id: Internal order ID
            exchange_order_id: Bybit order ID
            symbol: Trading pair symbol
            
        Returns:
            Tuple of (success: bool, message: str)
        """
        try:
            timestamp = int(time.time() * 1000)
            
            params = {
                "category": self.CATEGORY_SPOT,
                "symbol": symbol,
                "orderId": exchange_order_id,
            }
            
            # Sign request
            param_str = urlencode(params)
            payload = f"POST{self.ENDPOINT_CANCEL_ORDER}{param_str}{timestamp}"
            
            signature = hmac.new(
                self.api_secret.encode(),
                payload.encode(),
                hashlib.sha256
            ).hexdigest()
            
            url = f"{self.base_url}{self.ENDPOINT_CANCEL_ORDER}"
            headers = {
                "X-BAPI-SIGN": signature,
                "X-BAPI-API-KEY": self.api_key,
                "X-BAPI-TIMESTAMP": str(timestamp),
                "X-BAPI-RECV-WINDOW": "5000",
                "Content-Type": "application/json"
            }
            
            import json
            body = json.dumps(params)
            
            session = await self._ensure_session()
            
            async with session.post(
                url,
                data=body,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=self.request_timeout)
            ) as response:
                data = await response.json()
                
                if data.get("retCode") == 0:
                    logger.info(f"Order cancelled on Bybit: {exchange_order_id}")
                    return True, "CANCELLED"
                else:
                    error_msg = data.get("retMsg", "Unknown error")
                    logger.error(f"Order cancellation failed: {error_msg}")
                    return False, error_msg
        
        except Exception as e:
            logger.exception(f"Error cancelling order on Bybit: {e}")
            return False, f"ERROR: {str(e)}"
    
    async def sync_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        """Get open orders from Bybit.
        
        Args:
            symbol: Optional symbol to filter by
            
        Returns:
            List of open orders
        """
        try:
            timestamp = int(time.time() * 1000)
            
            params = {
                "category": self.CATEGORY_SPOT,
            }
            if symbol:
                params["symbol"] = symbol
            
            # Sign request
            param_str = urlencode(params)
            payload = f"GET{self.ENDPOINT_OPEN_ORDERS}{param_str}{timestamp}"
            
            signature = hmac.new(
                self.api_secret.encode(),
                payload.encode(),
                hashlib.sha256
            ).hexdigest()
            
            url = f"{self.base_url}{self.ENDPOINT_OPEN_ORDERS}"
            headers = {
                "X-BAPI-SIGN": signature,
                "X-BAPI-API-KEY": self.api_key,
                "X-BAPI-TIMESTAMP": str(timestamp),
                "X-BAPI-RECV-WINDOW": "5000",
            }
            
            session = await self._ensure_session()
            
            async with session.get(
                url,
                params=params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=self.request_timeout)
            ) as response:
                data = await response.json()
                
                if data.get("retCode") == 0:
                    orders = []
                    for order in data.get("result", {}).get("list", []):
                        orders.append({
                            "order_id": order["orderId"],
                            "symbol": order["symbol"],
                            "side": order["side"],
                            "price": Decimal(order["price"]),
                            "quantity": Decimal(order["qty"]),
                            "filled_qty": Decimal(order.get("cumExecQty", "0")),
                            "status": order["orderStatus"],
                        })
                    logger.info(f"Synced {len(orders)} open orders from Bybit")
                    return orders
                else:
                    logger.error(f"Failed to sync open orders: {data.get('retMsg')}")
                    return []
        
        except Exception as e:
            logger.exception(f"Error syncing open orders: {e}")
            return []
    
    async def sync_positions(self, symbol: Optional[str] = None) -> List[ExchangePositionSnapshot]:
        """Get positions from Bybit (for futures trading).
        
        Bybit spot trading doesn't use positions. This would be used for futures.
        
        Returns:
            Empty list (Bybit spot trading doesn't support positions)
        """
        # Bybit spot trading doesn't use positions
        return []
    
    async def sync_balances(self) -> List[ExchangeBalanceSnapshot]:
        """Get account balances from Bybit.
        
        Returns:
            List of balance snapshots
        """
        try:
            timestamp = int(time.time() * 1000)
            
            params = {
                "accountType": "SPOT",
            }
            
            # Sign request
            param_str = urlencode(params)
            payload = f"GET{self.ENDPOINT_ACCOUNT}{param_str}{timestamp}"
            
            signature = hmac.new(
                self.api_secret.encode(),
                payload.encode(),
                hashlib.sha256
            ).hexdigest()
            
            url = f"{self.base_url}{self.ENDPOINT_ACCOUNT}"
            headers = {
                "X-BAPI-SIGN": signature,
                "X-BAPI-API-KEY": self.api_key,
                "X-BAPI-TIMESTAMP": str(timestamp),
                "X-BAPI-RECV-WINDOW": "5000",
            }
            
            session = await self._ensure_session()
            
            async with session.get(
                url,
                params=params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=self.request_timeout)
            ) as response:
                data = await response.json()
                
                if data.get("retCode") == 0:
                    balances = []
                    now = datetime.utcnow()
                    
                    for coin_info in data.get("result", {}).get("coin", []):
                        asset = coin_info["coin"]
                        free = Decimal(coin_info.get("walletBalance", "0"))
                        locked = Decimal(coin_info.get("locked", "0"))
                        total = free + locked
                        
                        if total > 0:  # Only include non-zero balances
                            balances.append(ExchangeBalanceSnapshot(
                                exchange="BYBIT",
                                asset=asset,
                                free=free,
                                locked=locked,
                                total=total,
                                timestamp=now
                            ))
                    
                    logger.info(f"Synced {len(balances)} balances from Bybit")
                    return balances
                else:
                    logger.error(f"Failed to sync balances: {data.get('retMsg')}")
                    return []
        
        except Exception as e:
            logger.exception(f"Error syncing balances: {e}")
            return []
    
    async def get_symbol_precision(self, symbol: str) -> SymbolPrecision:
        """Get symbol precision and fees from Bybit.
        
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
                    min_notional=Decimal("1"),
                    max_qty=Decimal("1000000"),
                    min_qty=Decimal("0.00001"),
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
                min_notional=Decimal("1"),
                max_qty=Decimal("1000000"),
                min_qty=Decimal("0.00001"),
                maker_fee=Decimal("0.001"),
                taker_fee=Decimal("0.001"),
            )
    
    async def _load_exchange_info(self) -> None:
        """Load exchange info from Bybit.
        
        Caches symbol precisions and fees.
        """
        try:
            # Bybit uses different endpoint for instrument info
            url = f"{self.base_url}{self.ENDPOINT_INSTRUMENTS}"
            params = {"category": self.CATEGORY_SPOT}
            
            session = await self._ensure_session()
            
            async with session.get(
                url,
                params=params,
                timeout=aiohttp.ClientTimeout(total=self.request_timeout)
            ) as response:
                data = await response.json()
                
                if data.get("retCode") == 0:
                    for symbol_data in data.get("result", {}).get("list", []):
                        symbol = symbol_data["symbol"]
                        
                        # Parse Bybit instrument info
                        base_precision = int(symbol_data.get("basePrecision", 8))
                        quote_precision = int(symbol_data.get("quotePrecision", 8))
                        
                        # Get price filter info
                        price_filter = symbol_data.get("priceFilter", {})
                        min_price = Decimal(price_filter.get("minPrice", "0"))
                        max_price = Decimal(price_filter.get("maxPrice", "1000000"))
                        
                        # Get lot size filter
                        lot_size_filter = symbol_data.get("lotSizeFilter", {})
                        min_qty = Decimal(lot_size_filter.get("minOrderQty", "0.00001"))
                        max_qty = Decimal(lot_size_filter.get("maxOrderQty", "1000000"))
                        
                        # Calculate min notional
                        min_notional = min_qty * min_price
                        if min_notional < Decimal("1"):
                            min_notional = Decimal("1")
                        
                        # Maker/taker fees (Bybit default)
                        maker_fee = Decimal("0.001")  # 0.1%
                        taker_fee = Decimal("0.001")  # 0.1%
                        
                        self._exchange_info_cache[symbol] = SymbolPrecision(
                            symbol=symbol,
                            base_asset=symbol_data["baseCoin"],
                            quote_asset=symbol_data["quoteCoin"],
                            base_precision=base_precision,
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
        """Perform health check on Bybit connectivity.
        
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
                    data = await response.json()
                    if data.get("retCode") == 0:
                        self._is_connected = True
                        return ExchangeHealthStatus(
                            exchange="BYBIT",
                            status="HEALTHY",
                            timestamp=datetime.utcnow(),
                            websocket_connected=False,  # REST only
                            rest_available=True,
                            last_ping_ms=elapsed_ms,
                            details={"latency_ms": elapsed_ms}
                        )
                
                self._is_connected = False
                return ExchangeHealthStatus(
                    exchange="BYBIT",
                    status="DOWN",
                    timestamp=datetime.utcnow(),
                    websocket_connected=False,
                    rest_available=False,
                    details={"status_code": response.status}
                )
        
        except asyncio.TimeoutError:
            self._is_connected = False
            return ExchangeHealthStatus(
                exchange="BYBIT",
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
                exchange="BYBIT",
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
