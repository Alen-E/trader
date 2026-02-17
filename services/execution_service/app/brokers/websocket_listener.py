"""WebSocket listeners for real-time fill notifications.

Supports:
- Binance User Data Stream (WebSocket)
- Bybit Private Websocket
- Duplicate fill detection
- Determinism checks
- Event emission
"""

import asyncio
import json
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from typing import Callable, Optional, Any, Dict
from enum import Enum

import aiohttp
import websockets

from .models import (
    ExchangeFillEvent,
    DeterminismCheckFailedEvent,
    ExchangeError,
    ErrorSeverity,
)

logger = logging.getLogger(__name__)


class FillListener(ABC):
    """Abstract base class for WebSocket fill listeners."""
    
    def __init__(self, on_fill: Callable, on_error: Callable):
        """Initialize listener.
        
        Args:
            on_fill: Callback for fill events
            on_error: Callback for error events
        """
        self.on_fill = on_fill
        self.on_error = on_error
        self.is_running = False
        self.processed_fills: Dict[str, bool] = {}
    
    @abstractmethod
    async def connect(self) -> None:
        """Connect to WebSocket and start listening."""
        pass
    
    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect from WebSocket."""
        pass
    
    def _record_fill(self, exchange_trade_id: str) -> bool:
        """Record a processed fill.
        
        Returns:
            True if this is the first time seeing this fill, False if duplicate
        """
        if exchange_trade_id in self.processed_fills:
            return False
        
        self.processed_fills[exchange_trade_id] = True
        return True


class BinanceUserDataListener(FillListener):
    """Binance User Data Stream WebSocket listener.
    
    Handles real-time order updates and fills via UserData Stream.
    """
    
    # Binance WebSocket endpoints
    WS_BASEURL = "wss://stream.binance.com:9443"
    WS_TESTNET_BASEURL = "wss://stream.testnet.binance.vision:9443"
    REST_BASEURL = "https://api.binance.com"
    REST_TESTNET_BASEURL = "https://testnet.binance.vision"
    
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        on_fill: Callable,
        on_error: Callable,
        sandbox: bool = False
    ):
        """Initialize Binance listener.
        
        Args:
            api_key: Binance API key
            api_secret: Binance API secret (not used for WebSocket)
            on_fill: Callback for fill events
            on_error: Callback for error events
            sandbox: Whether to use testnet
        """
        super().__init__(on_fill, on_error)
        self.api_key = api_key
        self.sandbox = sandbox
        self.ws_url = self.WS_TESTNET_BASEURL if sandbox else self.WS_BASEURL
        self.rest_url = self.REST_TESTNET_BASEURL if sandbox else self.REST_BASEURL
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None
        self.listen_key: Optional[str] = None
    
    async def _get_listen_key(self) -> str:
        """Get UserData Stream listen key from Binance REST API.
        
        Returns:
            Listen key for WebSocket connection
        """
        try:
            url = f"{self.rest_url}/api/v3/userDataStream"
            headers = {"X-MBX-APIKEY": self.api_key}
            
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=headers, timeout=aiohttp.ClientTimeout(total=10)) as response:
                    if response.status == 200:
                        data = await response.json()
                        return data["listenKey"]
                    else:
                        raise Exception(f"Failed to get listen key: {response.status}")
        except Exception as e:
            logger.exception(f"Error getting listen key: {e}")
            raise
    
    async def connect(self) -> None:
        """Connect to Binance UserData Stream."""
        try:
            self.listen_key = await self._get_listen_key()
            logger.info(f"Got Binance listen key: {self.listen_key[:10]}...")
            
            ws_path = f"/ws/{self.listen_key}"
            ws_url = f"{self.ws_url}{ws_path}"
            
            logger.info(f"Connecting to Binance WebSocket: {ws_url}")
            
            async with websockets.connect(ws_url) as websocket:
                self.websocket = websocket
                self.is_running = True
                
                while self.is_running:
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=60)
                        data = json.loads(message)
                        
                        # Handle different message types
                        if data.get("e") == "executionReport":
                            await self._handle_execution_report(data)
                    
                    except asyncio.TimeoutError:
                        logger.warning("Binance WebSocket timeout - reconnecting...")
                        break
                    except Exception as e:
                        logger.exception(f"Error processing Binance message: {e}")
                        await self.on_error(ExchangeError(
                            exchange="BINANCE",
                            error_type="WEBSOCKET_PARSE_ERROR",
                            severity=ErrorSeverity.WARNING,
                            message=str(e),
                            timestamp=datetime.utcnow(),
                        ))
        
        except Exception as e:
            logger.exception(f"Error connecting to Binance WebSocket: {e}")
            await self.on_error(ExchangeError(
                exchange="BINANCE",
                error_type="WEBSOCKET_CONNECTION_ERROR",
                severity=ErrorSeverity.ERROR,
                message=str(e),
                timestamp=datetime.utcnow(),
            ))
    
    async def _handle_execution_report(self, data: Dict) -> None:
        """Handle Binance execution report (fill notification).
        
        Args:
            data: Execution report data
        """
        try:
            # Extract fill information
            if data.get("x") == "TRADE":  # Execution type is TRADE (fill)
                order_id = data.get("c")  # Client order ID or order ID
                exchange_order_id = str(data.get("i"))  # Order ID
                exchange_trade_id = str(data.get("t"))  # Trade ID
                symbol = data.get("s")
                side = data.get("S")
                
                filled_qty = Decimal(data.get("l", "0"))
                filled_price = Decimal(data.get("L", "0"))
                commission = Decimal(data.get("n", "0"))
                commission_asset = data.get("N", "USDT")
                
                # Determine if maker or taker
                is_maker = data.get("m", False)
                
                # Calculate maker/taker fees
                if is_maker:
                    maker_fee = commission
                    taker_fee = Decimal("0")
                else:
                    maker_fee = Decimal("0")
                    taker_fee = commission
                
                # Check for duplicates
                if not self._record_fill(exchange_trade_id):
                    logger.warning(f"Duplicate fill detected on Binance: {exchange_trade_id}")
                    await self.on_error(DeterminismCheckFailedEvent(
                        exchange_trade_id=exchange_trade_id,
                        exchange="BINANCE",
                        order_id=order_id,
                        fill_id=exchange_trade_id,
                        timestamp=datetime.utcnow(),
                    ))
                    return
                
                # Create fill event
                fill_event = ExchangeFillEvent(
                    order_id=order_id,
                    exchange_order_id=exchange_order_id,
                    exchange_trade_id=exchange_trade_id,
                    exchange="BINANCE",
                    symbol=symbol,
                    filled_qty=filled_qty,
                    filled_price=filled_price,
                    maker_qty=filled_qty if is_maker else Decimal("0"),
                    taker_qty=filled_qty if not is_maker else Decimal("0"),
                    maker_fee=maker_fee,
                    taker_fee=taker_fee,
                    commission=commission,
                    is_maker=is_maker,
                    timestamp=datetime.utcnow(),
                    trade_timestamp=datetime.fromtimestamp(int(data.get("T", time.time())) / 1000),
                    is_duplicate=False,
                )
                
                logger.info(f"Binance fill received: {exchange_trade_id} - {filled_qty} @ {filled_price}")
                await self.on_fill(fill_event)
        
        except Exception as e:
            logger.exception(f"Error handling Binance execution report: {e}")
            await self.on_error(ExchangeError(
                exchange="BINANCE",
                error_type="FILL_PROCESSING_ERROR",
                severity=ErrorSeverity.ERROR,
                message=str(e),
                timestamp=datetime.utcnow(),
            ))
    
    async def disconnect(self) -> None:
        """Disconnect from WebSocket."""
        self.is_running = False
        if self.websocket:
            await self.websocket.close()
        
        # Invalidate listen key
        if self.listen_key:
            try:
                url = f"{self.rest_url}/api/v3/userDataStream"
                headers = {"X-MBX-APIKEY": self.api_key}
                params = {"listenKey": self.listen_key}
                
                async with aiohttp.ClientSession() as session:
                    async with session.delete(url, params=params, headers=headers) as response:
                        if response.status == 200:
                            logger.info("Invalidated Binance listen key")
            except Exception as e:
                logger.warning(f"Error invalidating listen key: {e}")


class BybitPrivateListener(FillListener):
    """Bybit Private WebSocket listener.
    
    Handles real-time order updates and fills for Bybit accounts.
    """
    
    # Bybit WebSocket endpoints
    WS_MAINNET = "wss://stream.bybit.com/v5/private"
    WS_TESTNET = "wss://stream-testnet.bybit.com/v5/private"
    
    def __init__(
        self,
        api_key: str,
        api_secret: str,
        on_fill: Callable,
        on_error: Callable,
        testnet: bool = False
    ):
        """Initialize Bybit listener.
        
        Args:
            api_key: Bybit API key
            api_secret: Bybit API secret (used for authentication)
            on_fill: Callback for fill events
            on_error: Callback for error events
            testnet: Whether to use testnet
        """
        super().__init__(on_fill, on_error)
        self.api_key = api_key
        self.api_secret = api_secret
        self.ws_url = self.WS_TESTNET if testnet else self.WS_MAINNET
        self.websocket: Optional[websockets.WebSocketClientProtocol] = None
    
    def _generate_auth_signature(self, timestamp: int, nonce: str) -> str:
        """Generate authentication signature for Bybit WebSocket.
        
        Args:
            timestamp: Request timestamp
            nonce: Request nonce
            
        Returns:
            Auth signature
        """
        import hmac
        import hashlib
        
        payload = f"GET/realtime{timestamp}{nonce}"
        signature = hmac.new(
            self.api_secret.encode(),
            payload.encode(),
            hashlib.sha256
        ).hexdigest()
        
        return signature
    
    async def connect(self) -> None:
        """Connect to Bybit Private WebSocket."""
        try:
            logger.info(f"Connecting to Bybit WebSocket: {self.ws_url}")
            
            async with websockets.connect(self.ws_url) as websocket:
                self.websocket = websocket
                
                # Authenticate
                timestamp = int(datetime.utcnow().timestamp() * 1000)
                nonce = "12345"  # In production, use proper nonce generation
                signature = self._generate_auth_signature(timestamp, nonce)
                
                auth_message = {
                    "op": "auth",
                    "args": [self.api_key, timestamp, nonce, signature]
                }
                
                await websocket.send(json.dumps(auth_message))
                logger.info("Sent authentication message to Bybit")
                
                self.is_running = True
                
                while self.is_running:
                    try:
                        message = await asyncio.wait_for(websocket.recv(), timeout=60)
                        data = json.loads(message)
                        
                        # Handle different message types
                        if "topic" in data and "execution" in data.get("topic", ""):
                            await self._handle_execution(data)
                    
                    except asyncio.TimeoutError:
                        logger.warning("Bybit WebSocket timeout - reconnecting...")
                        break
                    except Exception as e:
                        logger.exception(f"Error processing Bybit message: {e}")
                        await self.on_error(ExchangeError(
                            exchange="BYBIT",
                            error_type="WEBSOCKET_PARSE_ERROR",
                            severity=ErrorSeverity.WARNING,
                            message=str(e),
                            timestamp=datetime.utcnow(),
                        ))
        
        except Exception as e:
            logger.exception(f"Error connecting to Bybit WebSocket: {e}")
            await self.on_error(ExchangeError(
                exchange="BYBIT",
                error_type="WEBSOCKET_CONNECTION_ERROR",
                severity=ErrorSeverity.ERROR,
                message=str(e),
                timestamp=datetime.utcnow(),
            ))
    
    async def _handle_execution(self, data: Dict) -> None:
        """Handle Bybit execution message (fill notification).
        
        Args:
            data: Execution message data
        """
        try:
            for execution in data.get("data", []):
                if execution.get("execType") == "Trade":  # This is a trade (fill)
                    order_id = execution.get("orderLinkId")
                    exchange_order_id = execution.get("orderId")
                    exchange_trade_id = execution.get("execId")
                    symbol = execution.get("symbol")
                    side = execution.get("side")
                    
                    filled_qty = Decimal(execution.get("execQty", "0"))
                    filled_price = Decimal(execution.get("execPrice", "0"))
                    commission = Decimal(execution.get("execFee", "0"))
                    
                    # Determine if maker or taker
                    fee_rate = execution.get("feeRate", "0")
                    # Bybit uses feeRate to indicate maker/taker
                    is_maker = float(fee_rate) < 0.001  # Maker fee is typically lower
                    
                    # Calculate maker/taker fees
                    if is_maker:
                        maker_fee = commission
                        taker_fee = Decimal("0")
                    else:
                        maker_fee = Decimal("0")
                        taker_fee = commission
                    
                    # Check for duplicates
                    if not self._record_fill(exchange_trade_id):
                        logger.warning(f"Duplicate fill detected on Bybit: {exchange_trade_id}")
                        await self.on_error(DeterminismCheckFailedEvent(
                            exchange_trade_id=exchange_trade_id,
                            exchange="BYBIT",
                            order_id=order_id,
                            fill_id=exchange_trade_id,
                            timestamp=datetime.utcnow(),
                        ))
                        continue
                    
                    # Create fill event
                    fill_event = ExchangeFillEvent(
                        order_id=order_id,
                        exchange_order_id=exchange_order_id,
                        exchange_trade_id=exchange_trade_id,
                        exchange="BYBIT",
                        symbol=symbol,
                        filled_qty=filled_qty,
                        filled_price=filled_price,
                        maker_qty=filled_qty if is_maker else Decimal("0"),
                        taker_qty=filled_qty if not is_maker else Decimal("0"),
                        maker_fee=maker_fee,
                        taker_fee=taker_fee,
                        commission=commission,
                        is_maker=is_maker,
                        timestamp=datetime.utcnow(),
                        trade_timestamp=datetime.fromtimestamp(int(execution.get("execTime", 0)) / 1000),
                        is_duplicate=False,
                    )
                    
                    logger.info(f"Bybit fill received: {exchange_trade_id} - {filled_qty} @ {filled_price}")
                    await self.on_fill(fill_event)
        
        except Exception as e:
            logger.exception(f"Error handling Bybit execution: {e}")
            await self.on_error(ExchangeError(
                exchange="BYBIT",
                error_type="FILL_PROCESSING_ERROR",
                severity=ErrorSeverity.ERROR,
                message=str(e),
                timestamp=datetime.utcnow(),
            ))
    
    async def disconnect(self) -> None:
        """Disconnect from WebSocket."""
        self.is_running = False
        if self.websocket:
            await self.websocket.close()
