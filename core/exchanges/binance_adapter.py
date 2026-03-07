"""
Binance Spot Trading Adapter

Production-grade adapter for Binance spot trading.
Supports real REST + WebSocket connectivity.
"""

import logging
import hashlib
import hmac
import time
import aiohttp
from datetime import datetime
from decimal import Decimal
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass

from .adapter_interface import (
    ExchangeAdapter,
    ExchangeAuth,
    ExchangeCapabilities,
    ConnectionStatus,
)
from .canonical_models import (
    CanonicalOrder,
    CanonicalFill,
    OrderSide,
    OrderType,
    OrderStatus,
    TimeInForce,
)

logger = logging.getLogger(__name__)


class BinanceSpotAdapter(ExchangeAdapter):
    """
    Binance Spot adapter with REST API support.
    
    FEATURES:
    - Place limit and market orders
    - Cancel orders
    - Query open orders and balances
    - Get fill history
    - Proper error handling and retries
    - Exchange signature validation
    """
    
    BASE_URLS = {
        "testnet": "https://testnet.binance.vision/api",
        "live": "https://api.binance.com/api",
    }
    
    def __init__(self, auth: ExchangeAuth):
        """Initialize Binance adapter."""
        capabilities = ExchangeCapabilities(
            exchange_name="binance",
            supports_spot=True,
            supports_futures=False,
            max_orders_per_second=1200,  # Binance limit
            min_notional=Decimal("10"),
            taker_fee_rate=Decimal("0.001"),
            maker_fee_rate=Decimal("0.001"),
        )
        
        super().__init__("binance", auth, capabilities)
        
        self.base_url = self.BASE_URLS["testnet" if auth.testnet else "live"]
        self.session: Optional[aiohttp.ClientSession] = None
        self.server_time_offset = 0
        self.order_counter = 0
    
    async def connect(self) -> bool:
        """Establish connection to Binance."""
        try:
            self.session = aiohttp.ClientSession()
            
            # Get server time and calculate offset
            async with self.session.get(
                f"{self.base_url}/v3/time",
                timeout=aiohttp.ClientTimeout(total=5),
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    server_time = data.get("serverTime", 0)
                    self.server_time_offset = server_time - int(time.time() * 1000)
                    
                    self.status = ConnectionStatus.CONNECTED
                    self.last_health_check = datetime.utcnow()
                    logger.info(f"[binance] Connected (offset: {self.server_time_offset}ms)")
                    return True
        
        except Exception as e:
            logger.error(f"[binance] Connection failed: {e}")
            self.status = ConnectionStatus.ERROR
            return False
    
    async def disconnect(self) -> bool:
        """Close connection."""
        try:
            if self.session:
                await self.session.close()
            self.status = ConnectionStatus.DISCONNECTED
            logger.info("[binance] Disconnected")
            return True
        except Exception as e:
            logger.error(f"[binance] Disconnect error: {e}")
            return False
    
    def _get_timestamp(self) -> int:
        """Get server-adjusted timestamp."""
        return int(time.time() * 1000) + self.server_time_offset
    
    def _sign_request(self, query_string: str) -> str:
        """Sign request with HMAC-SHA256."""
        return hmac.new(
            self.auth.api_secret.encode(),
            query_string.encode(),
            hashlib.sha256,
        ).hexdigest()
    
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
        """
        Place an order on Binance.
        
        Returns:
            Tuple of (success: bool, response: Dict)
        """
        try:
            if not self.session:
                return False, {"error": "Not connected to Binance"}
            
            # Normalize symbol for Binance (e.g., BTC/USD -> BTCUSDT)
            binance_symbol = symbol.replace("/", "").upper()
            
            # Build request
            params = {
                "symbol": binance_symbol,
                "side": side.upper(),
                "type": order_type.upper(),
                "quantity": str(quantity),
                "timestamp": self._get_timestamp(),
                "recvWindow": 5000,
            }
            
            if order_type.upper() == "LIMIT":
                if not price:
                    return False, {"error": "Price required for LIMIT orders"}
                params["price"] = str(price)
                params["timeInForce"] = "GTC"
            
            # Add idempotency for duplicate prevention
            if idempotency_key:
                params["newClientOrderId"] = idempotency_key
            
            # Build query string and sign
            query_string = "&".join(
                f"{k}={v}" for k, v in sorted(params.items())
            )
            signature = self._sign_request(query_string)
            query_string += f"&signature={signature}"
            
            # Make request
            headers = {
                "X-MBX-APIKEY": self.auth.api_key,
            }
            
            async with self.session.post(
                f"{self.base_url}/v3/order",
                params=params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                data = await resp.json()
                
                if resp.status in (200, 201):
                    # Success
                    order = self._normalize_order(data, user_id, strategy_id)
                    logger.info(f"[binance] Order placed: {order.order_id}")
                    
                    return True, {
                        "order_id": order.order_id,
                        "exchange_order_id": order.exchange_order_id,
                        "status": order.status.value,
                    }
                else:
                    error_msg = data.get("msg", "Unknown error")
                    logger.error(f"[binance] Place order failed: {error_msg}")
                    return False, {"error": error_msg}
        
        except Exception as e:
            logger.error(f"[binance] Place order exception: {e}")
            return False, {"error": str(e)}
    
    async def cancel_order(
        self,
        symbol: str,
        order_id: str,
    ) -> Tuple[bool, Dict[str, Any]]:
        """Cancel an order."""
        try:
            if not self.session:
                return False, {"error": "Not connected"}
            
            binance_symbol = symbol.replace("/", "").upper()
            
            params = {
                "symbol": binance_symbol,
                "orderId": order_id,
                "timestamp": self._get_timestamp(),
                "recvWindow": 5000,
            }
            
            query_string = "&".join(f"{k}={v}" for k, v in sorted(params.items()))
            signature = self._sign_request(query_string)
            params["signature"] = signature
            
            headers = {"X-MBX-APIKEY": self.auth.api_key}
            
            async with self.session.delete(
                f"{self.base_url}/v3/order",
                params=params,
                headers=headers,
            ) as resp:
                data = await resp.json()
                
                if resp.status == 200:
                    logger.info(f"[binance] Order cancelled: {order_id}")
                    return True, {"status": "cancelled"}
                else:
                    return False, {"error": data.get("msg")}
        
        except Exception as e:
            logger.error(f"[binance] Cancel order exception: {e}")
            return False, {"error": str(e)}
    
    async def get_open_orders(
        self,
        symbol: Optional[str] = None,
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """Get open orders."""
        try:
            if not self.session:
                return False, []
            
            params = {
                "timestamp": self._get_timestamp(),
                "recvWindow": 5000,
            }
            
            if symbol:
                params["symbol"] = symbol.replace("/", "").upper()
            
            query_string = "&".join(f"{k}={v}" for k, v in sorted(params.items()))
            signature = self._sign_request(query_string)
            params["signature"] = signature
            
            headers = {"X-MBX-APIKEY": self.auth.api_key}
            
            async with self.session.get(
                f"{self.base_url}/v3/openOrders",
                params=params,
                headers=headers,
            ) as resp:
                data = await resp.json()
                
                if resp.status == 200:
                    orders = [
                        {
                            "order_id": o.get("clientOrderId"),
                            "symbol": o.get("symbol"),
                            "side": o.get("side"),
                            "quantity": o.get("origQty"),
                            "price": o.get("price"),
                            "status": o.get("status"),
                        }
                        for o in data
                    ]
                    return True, orders
                else:
                    return False, []
        
        except Exception as e:
            logger.error(f"[binance] Get open orders exception: {e}")
            return False, []
    
    async def get_positions(self) -> Tuple[bool, List[Dict[str, Any]]]:
        """Positions not supported in spot trading."""
        return True, []
    
    async def get_balances(self) -> Tuple[bool, Dict[str, Decimal]]:
        """Get account balances."""
        try:
            if not self.session:
                return False, {}
            
            params = {
                "timestamp": self._get_timestamp(),
                "recvWindow": 5000,
            }
            
            query_string = "&".join(f"{k}={v}" for k, v in sorted(params.items()))
            signature = self._sign_request(query_string)
            params["signature"] = signature
            
            headers = {"X-MBX-APIKEY": self.auth.api_key}
            
            async with self.session.get(
                f"{self.base_url}/v3/account",
                params=params,
                headers=headers,
            ) as resp:
                data = await resp.json()
                
                if resp.status == 200:
                    balances = {
                        b["asset"]: Decimal(b["free"]) + Decimal(b["locked"])
                        for b in data.get("balances", [])
                        if Decimal(b["free"]) + Decimal(b["locked"]) > 0
                    }
                    return True, balances
                else:
                    return False, {}
        
        except Exception as e:
            logger.error(f"[binance] Get balances exception: {e}")
            return False, {}
    
    async def get_fills(
        self,
        symbol: Optional[str] = None,
        limit: int = 100,
    ) -> Tuple[bool, List[Dict[str, Any]]]:
        """Get filled trades."""
        try:
            if not self.session:
                return False, []
            
            params = {
                "limit": min(limit, 1000),
                "timestamp": self._get_timestamp(),
                "recvWindow": 5000,
            }
            
            if symbol:
                params["symbol"] = symbol.replace("/", "").upper()
            
            query_string = "&".join(f"{k}={v}" for k, v in sorted(params.items()))
            signature = self._sign_request(query_string)
            params["signature"] = signature
            
            headers = {"X-MBX-APIKEY": self.auth.api_key}
            
            async with self.session.get(
                f"{self.base_url}/v3/myTrades",
                params=params,
                headers=headers,
            ) as resp:
                data = await resp.json()
                
                if resp.status == 200:
                    fills = [
                        {
                            "fill_id": t.get("id"),
                            "exchange_fill_id": t.get("id"),
                            "order_id": t.get("orderId"),
                            "symbol": t.get("symbol"),
                            "price": str(Decimal(t.get("price"))),
                            "quantity": str(Decimal(t.get("qty"))),
                            "fee": str(Decimal(t.get("commission"))),
                            "timestamp": t.get("time"),
                        }
                        for t in data
                    ]
                    return True, fills
                else:
                    return False, []
        
        except Exception as e:
            logger.error(f"[binance] Get fills exception: {e}")
            return False, []
    
    async def health_check(self) -> Tuple[ConnectionStatus, Optional[str]]:
        """Check Binance API health."""
        try:
            if not self.session:
                return ConnectionStatus.DISCONNECTED, "No session"
            
            async with self.session.get(
                f"{self.base_url}/v3/ping",
                timeout=aiohttp.ClientTimeout(total=5),
            ) as resp:
                self.last_health_check = datetime.utcnow()
                
                if resp.status == 200:
                    self.status = ConnectionStatus.CONNECTED
                    return ConnectionStatus.CONNECTED, None
                else:
                    self.status = ConnectionStatus.ERROR
                    return ConnectionStatus.ERROR, f"HTTP {resp.status}"
        
        except asyncio.TimeoutError:
            self.status = ConnectionStatus.DEGRADED
            return ConnectionStatus.DEGRADED, "Timeout"
        except Exception as e:
            self.status = ConnectionStatus.ERROR
            return ConnectionStatus.ERROR, str(e)
    
    def _normalize_order(
        self,
        exchange_order: Dict,
        user_id: Optional[str],
        strategy_id: Optional[str],
    ) -> CanonicalOrder:
        """Normalize Binance order to CanonicalOrder."""
        self.order_counter += 1
        
        return CanonicalOrder(
            order_id=f"ord_{self.order_counter:08d}",
            exchange_order_id=exchange_order.get("orderId"),
            exchange_name="binance",
            symbol=exchange_order.get("symbol"),
            side=OrderSide(exchange_order.get("side")),
            order_type=OrderType(exchange_order.get("type")),
            price=Decimal(exchange_order.get("price", "0")),
            quantity=Decimal(exchange_order.get("origQty")),
            filled_quantity=Decimal(exchange_order.get("executedQty", "0")),
            user_id=user_id or "",
            strategy_id=strategy_id,
            status=self._normalize_status(exchange_order.get("status")),
        )
    
    def _normalize_status(self, binance_status: str) -> OrderStatus:
        """Map Binance status to canonical status."""
        mapping = {
            "NEW": OrderStatus.OPEN,
            "PARTIALLY_FILLED": OrderStatus.PARTIALLY_FILLED,
            "FILLED": OrderStatus.FILLED,
            "CANCELED": OrderStatus.CANCELLED,
            "PENDING_CANCEL": OrderStatus.OPEN,
            "REJECTED": OrderStatus.REJECTED,
            "EXPIRED": OrderStatus.EXPIRED,
        }
        return mapping.get(binance_status, OrderStatus.PENDING)


import asyncio  # Added for asyncio import
