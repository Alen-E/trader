"""Binance WebSocket Market Data Client

Streams real-time market data from Binance:
- Klines (candlesticks)
- Tickers (price updates)
- Depth snapshots

Features:
- Auto-reconnect on disconnect
- Heartbeat monitoring
- Re-subscription on reconnect
- Throttling for high-frequency updates
"""

import asyncio
import json
import logging
import time
from typing import Callable, Dict, List, Optional, Set
from datetime import datetime

import websockets
from websockets.exceptions import ConnectionClosed

logger = logging.getLogger(__name__)


class WebSocketError(Exception):
    """WebSocket error"""
    pass


class BinanceWebSocket:
    """Binance WebSocket client for market data"""
    
    TESTNET_URL = "wss://testnet.binance.vision/ws"
    PROD_URL = "wss://stream.binance.com:9443/ws"
    
    def __init__(
        self,
        testnet: bool = True,
        heartbeat_interval: int = 30,
        reconnect_delay: int = 5,
        max_reconnect_attempts: int = 10
    ):
        """Initialize WebSocket client.
        
        Args:
            testnet: Use testnet if True
            heartbeat_interval: Seconds between heartbeats
            reconnect_delay: Seconds to wait before reconnecting
            max_reconnect_attempts: Max reconnection attempts
        """
        self.url = self.TESTNET_URL if testnet else self.PROD_URL
        self.testnet = testnet
        self.heartbeat_interval = heartbeat_interval
        self.reconnect_delay = reconnect_delay
        self.max_reconnect_attempts = max_reconnect_attempts
        
        self.ws = None
        self.subscriptions: Set[str] = set()  # Active stream names
        self.handlers: Dict[str, Callable] = {}  # Event handlers
        self.running = False
        self.reconnect_count = 0
        self.last_heartbeat = None
        
        logger.info(f"BinanceWebSocket initialized (testnet={testnet})")
    
    async def connect(self):
        """Connect to WebSocket and maintain connection.
        
        Raises:
            WebSocketError: If unable to connect
        """
        while self.running and self.reconnect_count < self.max_reconnect_attempts:
            try:
                logger.info(f"Connecting to Binance WebSocket ({self.url})")
                async with websockets.connect(self.url) as ws:
                    self.ws = ws
                    self.reconnect_count = 0
                    logger.info("✓ WebSocket connected")
                    
                    # Re-subscribe to streams on reconnect
                    if self.subscriptions:
                        await self._resubscribe()
                    
                    # Listen for messages
                    await self._listen()
            
            except ConnectionClosed:
                logger.warning("WebSocket disconnected")
                await self._handle_disconnect()
            
            except Exception as e:
                logger.error(f"WebSocket error: {e}")
                await self._handle_disconnect()
    
    async def _listen(self):
        """Listen for WebSocket messages.
        
        Raises:
            ConnectionClosed: If connection drops
        """
        heartbeat_task = asyncio.create_task(self._heartbeat())
        listen_task = asyncio.create_task(self._message_loop())
        
        try:
            # Wait for either heartbeat or message loop to fail
            done, pending = await asyncio.wait(
                [heartbeat_task, listen_task],
                return_when=asyncio.FIRST_EXCEPTION
            )
            
            # Check for exceptions
            for task in done:
                if task.exception():
                    raise task.exception()
        
        finally:
            heartbeat_task.cancel()
            listen_task.cancel()
    
    async def _message_loop(self):
        """Process incoming messages.
        
        Raises:
            ConnectionClosed: If connection drops
        """
        async for message in self.ws:
            try:
                data = json.loads(message)
                await self._handle_message(data)
            except json.JSONDecodeError:
                logger.warning(f"Invalid JSON: {message}")
            except Exception as e:
                logger.error(f"Message handling error: {e}")
    
    async def _handle_message(self, data: Dict):
        """Handle incoming message.
        
        Args:
            data: Message data
        """
        event_type = data.get("e")
        stream = data.get("stream", "")
        
        # Update heartbeat
        self.last_heartbeat = time.time()
        
        # Call registered handler
        if stream in self.handlers:
            try:
                handler = self.handlers[stream]
                if asyncio.iscoroutinefunction(handler):
                    await handler(data)
                else:
                    handler(data)
            except Exception as e:
                logger.error(f"Handler error for {stream}: {e}")
    
    async def _heartbeat(self):
        """Monitor connection health with periodic pings.
        
        Raises:
            ConnectionClosed: If heartbeat fails
        """
        while True:
            await asyncio.sleep(self.heartbeat_interval)
            
            # Check if we've received data recently
            if self.last_heartbeat is None:
                self.last_heartbeat = time.time()
                continue
            
            time_since_last = time.time() - self.last_heartbeat
            if time_since_last > self.heartbeat_interval * 2:
                logger.warning(f"No data for {time_since_last:.0f}s, reconnecting")
                raise ConnectionClosed(None, None)
    
    async def _resubscribe(self):
        """Re-subscribe to all active streams after reconnection.
        
        Raises:
            WebSocketError: If subscription fails
        """
        for stream in list(self.subscriptions):
            try:
                logger.info(f"Re-subscribing to {stream}")
                await self.subscribe(stream)
            except Exception as e:
                logger.error(f"Failed to re-subscribe to {stream}: {e}")
    
    async def _handle_disconnect(self):
        """Handle disconnection with exponential backoff.
        
        Raises:
            WebSocketError: If max retries exceeded
        """
        if self.reconnect_count >= self.max_reconnect_attempts:
            raise WebSocketError(f"Max reconnection attempts ({self.max_reconnect_attempts}) exceeded")
        
        self.reconnect_count += 1
        wait_time = self.reconnect_delay * (2 ** (self.reconnect_count - 1))
        logger.info(f"Reconnecting in {wait_time}s (attempt {self.reconnect_count}/{self.max_reconnect_attempts})")
        
        await asyncio.sleep(wait_time)
    
    async def subscribe(
        self,
        stream: str,
        handler: Optional[Callable] = None
    ):
        """Subscribe to a stream.
        
        Args:
            stream: Stream identifier (kline, ticker, depth, etc)
            handler: Optional async callback for messages
        """
        self.subscriptions.add(stream)
        
        if handler:
            self.handlers[stream] = handler
        
        # Send subscription if connected
        if self.ws and not self.ws.closed:
            subscribe_msg = {
                "method": "SUBSCRIBE",
                "params": [stream],
                "id": int(time.time() * 1000)
            }
            await self.ws.send(json.dumps(subscribe_msg))
            logger.info(f"Subscribed to {stream}")
    
    async def unsubscribe(self, stream: str):
        """Unsubscribe from a stream.
        
        Args:
            stream: Stream identifier
        """
        self.subscriptions.discard(stream)
        self.handlers.pop(stream, None)
        
        if self.ws and not self.ws.closed:
            unsubscribe_msg = {
                "method": "UNSUBSCRIBE",
                "params": [stream],
                "id": int(time.time() * 1000)
            }
            await self.ws.send(json.dumps(unsubscribe_msg))
            logger.info(f"Unsubscribed from {stream}")
    
    async def start(self):
        """Start WebSocket client.
        
        Runs until stop() is called.
        """
        self.running = True
        self.last_heartbeat = time.time()
        
        try:
            await self.connect()
        finally:
            await self.stop()
    
    async def stop(self):
        """Stop WebSocket client.
        
        Closes connection and cleanup.
        """
        self.running = False
        
        if self.ws and not self.ws.closed:
            await self.ws.close()
        
        logger.info("WebSocket client stopped")
    
    # ============================================================
    # CONVENIENCE METHODS FOR COMMON STREAMS
    # ============================================================
    
    async def subscribe_klines(
        self,
        symbol: str,
        interval: str = "1m",
        handler: Optional[Callable] = None
    ):
        """Subscribe to klines (candlesticks).
        
        Args:
            symbol: Trading pair (lowercase, e.g., btcusdt)
            interval: Timeframe (1m, 5m, 15m, 1h, etc)
            handler: Callback for kline data
        """
        stream = f"{symbol}@kline_{interval}"
        await self.subscribe(stream, handler)
    
    async def subscribe_tickers(
        self,
        symbols: List[str],
        handler: Optional[Callable] = None
    ):
        """Subscribe to ticker updates.
        
        Args:
            symbols: List of trading pairs (lowercase)
            handler: Callback for ticker data
        """
        for symbol in symbols:
            stream = f"{symbol}@ticker"
            await self.subscribe(stream, handler)
    
    async def subscribe_depth(
        self,
        symbol: str,
        update_speed: str = "100ms",
        handler: Optional[Callable] = None
    ):
        """Subscribe to depth snapshots.
        
        Args:
            symbol: Trading pair
            update_speed: Update frequency (100ms, 1000ms)
            handler: Callback for depth data
        """
        stream = f"{symbol}@depth@{update_speed}"
        await self.subscribe(stream, handler)


# ============================================================
# EXAMPLE USAGE
# ============================================================

async def example_kline_handler(data: Dict):
    """Example handler for kline data.
    
    Args:
        data: Kline event data
    """
    if data.get("e") == "kline":
        k = data.get("k", {})
        symbol = k.get("s")
        close = k.get("c")
        volume = k.get("v")
        
        print(f"[KLINE] {symbol}: {close} (Volume: {volume})")


async def example_usage():
    """Example: Subscribe to Bitcoin klines"""
    client = BinanceWebSocket(testnet=True)
    
    # Subscribe to 1-minute klines
    await client.subscribe_klines("btcusdt", "1m", example_kline_handler)
    
    # Start listening
    await client.start()


if __name__ == "__main__":
    asyncio.run(example_usage())
