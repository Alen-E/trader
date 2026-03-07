"""Secure Binance Client for order execution and account management

Features:
- HMAC SHA256 signing
- Automatic retry with exponential backoff
- Testnet support
- Idempotency via clientOrderId
- Rate limiting handling (429)
- No key logging
"""

import asyncio
import hashlib
import hmac
import logging
import os
import time
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlencode

import aiohttp
from dotenv import load_dotenv

logger = logging.getLogger(__name__)

# Never log API keys
logging.getLogger("aiohttp").setLevel(logging.WARNING)


class BinanceClientError(Exception):
    """Binance client error"""
    pass


class BinanceClient:
    """Secure Binance REST API client"""
    
    # Endpoints
    PROD_URL = "https://api.binance.com"
    TESTNET_URL = "https://testnet.binance.vision"
    
    # API paths
    ENDPOINT_ORDER = "/api/v3/order"
    ENDPOINT_OPEN_ORDERS = "/api/v3/openOrders"
    ENDPOINT_ACCOUNT = "/api/v3/account"
    ENDPOINT_EXCHANGE_INFO = "/api/v3/exchangeInfo"
    ENDPOINT_PING = "/api/v3/ping"
    ENDPOINT_TIME = "/api/v3/time"
    
    # Retry settings
    MAX_RETRIES = 3
    RETRY_DELAY = 1.0  # Start with 1 second
    BACKOFF_FACTOR = 2.0  # Double each time
    
    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        testnet: bool = True,
        request_timeout: int = 30
    ):
        """Initialize Binance client.
        
        Args:
            api_key: Binance API key (from env if not provided)
            api_secret: Binance API secret (from env if not provided)
            testnet: Use testnet if True
            request_timeout: HTTP timeout in seconds
        """
        # Load from environment if not provided
        load_dotenv()
        
        self.api_key = api_key or os.getenv("BINANCE_API_KEY")
        self.api_secret = api_secret or os.getenv("BINANCE_SECRET_KEY")
        self.testnet = testnet or os.getenv("BINANCE_TESTNET", "false").lower() == "true"
        self.request_timeout = request_timeout
        
        # Validate keys are loaded
        if not self.api_key or not self.api_secret:
            raise BinanceClientError("BINANCE_API_KEY and BINANCE_SECRET_KEY not set")
        
        self.base_url = self.TESTNET_URL if self.testnet else self.PROD_URL
        self.session: Optional[aiohttp.ClientSession] = None
        
        logger.info(f"BinanceClient initialized (testnet={self.testnet})")
    
    async def _ensure_session(self) -> aiohttp.ClientSession:
        """Ensure async session exists"""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session
    
    async def close(self):
        """Close session"""
        if self.session and not self.session.closed:
            await self.session.close()
    
    def _sign_request(self, params: Dict) -> Dict:
        """Sign request with API secret using HMAC SHA256.
        
        Args:
            params: Request parameters
            
        Returns:
            Signed parameters with timestamp and signature
        """
        # Add timestamp
        params["timestamp"] = int(time.time() * 1000)
        
        # Create query string
        query_string = urlencode(sorted(params.items()))
        
        # Sign
        signature = hmac.new(
            self.api_secret.encode(),
            query_string.encode(),
            hashlib.sha256
        ).hexdigest()
        
        params["signature"] = signature
        return params
    
    async def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict] = None,
        signed: bool = True,
        retry: int = 0
    ) -> Dict:
        """Make HTTP request to Binance with retry logic.
        
        Args:
            method: HTTP method (GET, POST, DELETE)
            endpoint: API endpoint
            params: Request parameters
            signed: Whether to sign the request
            retry: Current retry attempt
            
        Returns:
            Response JSON
            
        Raises:
            BinanceClientError: If request fails
        """
        if params is None:
            params = {}
        
        # Sign if needed
        if signed:
            params = self._sign_request(params)
        
        url = f"{self.base_url}{endpoint}"
        headers = {"X-MBX-APIKEY": self.api_key}
        
        try:
            session = await self._ensure_session()
            
            async with session.request(
                method,
                url,
                params=params,
                headers=headers,
                timeout=aiohttp.ClientTimeout(total=self.request_timeout)
            ) as response:
                data = await response.json()
                
                # Handle rate limiting (429)
                if response.status == 429:
                    if retry < self.MAX_RETRIES:
                        wait_time = self.RETRY_DELAY * (self.BACKOFF_FACTOR ** retry)
                        logger.warning(f"Rate limited, retrying in {wait_time}s (attempt {retry + 1})")
                        await asyncio.sleep(wait_time)
                        return await self._request(method, endpoint, params, signed, retry + 1)
                    else:
                        raise BinanceClientError(f"Rate limited after {self.MAX_RETRIES} retries")
                
                # Check for errors
                if response.status >= 400:
                    error_code = data.get("code", "UNKNOWN")
                    error_msg = data.get("msg", "Unknown error")
                    logger.error(f"Binance API error {response.status}: {error_code} - {error_msg}")
                    raise BinanceClientError(f"{error_code}: {error_msg}")
                
                logger.debug(f"{method} {endpoint} → {response.status}")
                return data
        
        except asyncio.TimeoutError:
            if retry < self.MAX_RETRIES:
                wait_time = self.RETRY_DELAY * (self.BACKOFF_FACTOR ** retry)
                logger.warning(f"Request timeout, retrying in {wait_time}s")
                await asyncio.sleep(wait_time)
                return await self._request(method, endpoint, params, signed, retry + 1)
            else:
                raise BinanceClientError("Request timeout after retries")
        
        except aiohttp.ClientError as e:
            if retry < self.MAX_RETRIES:
                wait_time = self.RETRY_DELAY * (self.BACKOFF_FACTOR ** retry)
                logger.warning(f"Network error: {e}, retrying in {wait_time}s")
                await asyncio.sleep(wait_time)
                return await self._request(method, endpoint, params, signed, retry + 1)
            else:
                raise BinanceClientError(f"Network error: {e}")
    
    async def ping(self) -> bool:
        """Test API connection.
        
        Returns:
            True if connection successful
        """
        try:
            await self._request("GET", self.ENDPOINT_PING, {}, signed=False)
            logger.info("Binance connection OK")
            return True
        except Exception as e:
            logger.error(f"Binance connection failed: {e}")
            return False
    
    async def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: Decimal,
        price: Optional[Decimal] = None,
        client_order_id: Optional[str] = None,
        stop_price: Optional[Decimal] = None
    ) -> Dict:
        """Place an order.
        
        Args:
            symbol: Trading pair (e.g., BTCUSDT)
            side: BUY or SELL
            order_type: MARKET, LIMIT, STOP_LOSS, TAKE_PROFIT
            quantity: Order quantity
            price: Order price (required for LIMIT)
            client_order_id: Optional for idempotency
            stop_price: Stop price for stop orders
            
        Returns:
            Order response from Binance
        """
        params = {
            "symbol": symbol,
            "side": side.upper(),
            "type": order_type.upper(),
            "quantity": str(quantity),
            "newOrderRespType": "FULL"
        }
        
        if client_order_id:
            params["newClientOrderId"] = client_order_id
        
        if order_type.upper() == "LIMIT":
            params["price"] = str(price)
            params["timeInForce"] = "GTC"  # Good-Till-Cancelled
        
        if stop_price:
            params["stopPrice"] = str(stop_price)
        
        response = await self._request("POST", self.ENDPOINT_ORDER, params, signed=True)
        logger.info(f"Order placed: {symbol} {side} {quantity} @ {price or 'MARKET'}")
        return response
    
    async def cancel_order(
        self,
        symbol: str,
        order_id: Optional[str] = None,
        client_order_id: Optional[str] = None
    ) -> Dict:
        """Cancel an order.
        
        Args:
            symbol: Trading pair
            order_id: Exchange order ID
            client_order_id: Client order ID
            
        Returns:
            Cancellation response
        """
        params = {"symbol": symbol}
        
        if order_id:
            params["orderId"] = int(order_id)
        elif client_order_id:
            params["origClientOrderId"] = client_order_id
        else:
            raise BinanceClientError("Must provide order_id or client_order_id")
        
        response = await self._request("DELETE", self.ENDPOINT_ORDER, params, signed=True)
        logger.info(f"Order cancelled: {symbol} {order_id or client_order_id}")
        return response
    
    async def get_order(
        self,
        symbol: str,
        order_id: Optional[str] = None,
        client_order_id: Optional[str] = None
    ) -> Dict:
        """Get order details.
        
        Args:
            symbol: Trading pair
            order_id: Exchange order ID
            client_order_id: Client order ID
            
        Returns:
            Order details
        """
        params = {"symbol": symbol}
        
        if order_id:
            params["orderId"] = int(order_id)
        elif client_order_id:
            params["origClientOrderId"] = client_order_id
        else:
            raise BinanceClientError("Must provide order_id or client_order_id")
        
        return await self._request("GET", self.ENDPOINT_ORDER, params, signed=True)
    
    async def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict]:
        """Get all open orders.
        
        Args:
            symbol: Optional symbol filter
            
        Returns:
            List of open orders
        """
        params = {}
        if symbol:
            params["symbol"] = symbol
        
        return await self._request("GET", self.ENDPOINT_OPEN_ORDERS, params, signed=True)
    
    async def get_account(self) -> Dict:
        """Get account information and balances.
        
        Returns:
            Account info including balances
        """
        return await self._request("GET", self.ENDPOINT_ACCOUNT, {}, signed=True)
    
    async def get_exchange_info(self, symbol: Optional[str] = None) -> Dict:
        """Get exchange information (trading rules, precision, etc).
        
        Args:
            symbol: Optional symbol filter
            
        Returns:
            Exchange info
        """
        params = {}
        if symbol:
            params["symbol"] = symbol
        
        return await self._request("GET", self.ENDPOINT_EXCHANGE_INFO, params, signed=False)
    
    async def get_server_time(self) -> int:
        """Get server time in milliseconds.
        
        Returns:
            Server time (UTC millis)
        """
        data = await self._request("GET", self.ENDPOINT_TIME, {}, signed=False)
        return data.get("serverTime", int(time.time() * 1000))
