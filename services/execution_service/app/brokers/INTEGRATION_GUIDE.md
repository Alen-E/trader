# Exchange Adapter Integration Guide

## Integrating Exchange Adapters with Execution Service

This guide shows how to integrate the exchange adapters with the main execution service for live trading.

## Configuration

### Environment Variables

```bash
# Exchange configuration
EXCHANGE_PRIMARY=BINANCE          # Primary exchange (BINANCE or BYBIT)
EXCHANGE_SECONDARY=BYBIT           # Secondary/fallback exchange
EXECUTION_MODE=LIVE                # LIVE or PAPER
ENABLE_LIVE_TRADING=true           # Enable live trading (safety switch)

# Binance configuration
BINANCE_API_KEY=your_api_key
BINANCE_API_SECRET=your_api_secret
BINANCE_SANDBOX=false              # Use sandbox/testnet

# Bybit configuration
BYBIT_API_KEY=your_api_key
BYBIT_API_SECRET=your_api_secret
BYBIT_TESTNET=false                # Use testnet

# WebSocket configuration
ENABLE_WEBSOCKET_FILLS=true        # Enable real-time fill notifications
WEBSOCKET_RECONNECT_ATTEMPTS=5     # Number of reconnection attempts
WEBSOCKET_RECONNECT_DELAY_MS=1000  # Delay between reconnection attempts

# Request configuration
REQUEST_TIMEOUT_SECONDS=10         # HTTP request timeout
RETRY_MAX_ATTEMPTS=3               # Number of retries for failed requests
RETRY_BACKOFF_FACTOR=2.0           # Exponential backoff multiplier
RETRY_INITIAL_DELAY_MS=100         # Initial retry delay

# Risk configuration
ORDER_TIMEOUT_SECONDS=300          # Max time to wait for order confirmation
BALANCE_SYNC_INTERVAL_SECONDS=60   # How often to sync balances
HEALTH_CHECK_INTERVAL_SECONDS=30   # How often to check exchange health
```

### Configuration File (.env.live)

```env
# BINANCE (Production)
EXCHANGE_PRIMARY=BINANCE
BINANCE_API_KEY=${BINANCE_API_KEY}
BINANCE_API_SECRET=${BINANCE_API_SECRET}
BINANCE_SANDBOX=false

# BYBIT (Fallback)
EXCHANGE_SECONDARY=BYBIT
BYBIT_API_KEY=${BYBIT_API_KEY}
BYBIT_API_SECRET=${BYBIT_API_SECRET}
BYBIT_TESTNET=false

# WebSocket
ENABLE_WEBSOCKET_FILLS=true

# Safety
ENABLE_LIVE_TRADING=true
EXECUTION_MODE=LIVE
```

## Integration Code

### 1. Initialize Exchange Adapters in the Execution Service

File: `app/engine/execution_engine.py`

```python
from app.brokers import BinanceAdapter, BybitAdapter
from app.brokers.websocket_listener import BinanceUserDataListener, BybitPrivateListener

class ExecutionEngine:
    def __init__(self, config, exchange_config=None):
        """Initialize execution engine with exchange adapters."""
        self.config = config
        self.exchange_config = exchange_config or {}
        
        # Initialize primary exchange adapter
        self.primary_exchange = self._init_primary_exchange()
        
        # Initialize secondary exchange adapter (optional)
        self.secondary_exchange = self._init_secondary_exchange() if config.EXCHANGE_SECONDARY else None
        
        # Initialize WebSocket listeners
        self.fill_listeners = []
        if config.ENABLE_WEBSOCKET_FILLS:
            self._init_fill_listeners()
    
    def _init_primary_exchange(self):
        """Initialize primary exchange adapter."""
        exchange_type = self.exchange_config.get("primary", "BINANCE")
        
        if exchange_type == "BINANCE":
            return BinanceAdapter(
                api_key=self.exchange_config.get("binance_api_key"),
                api_secret=self.exchange_config.get("binance_api_secret"),
                sandbox=self.exchange_config.get("binance_sandbox", False),
                request_timeout_seconds=self.exchange_config.get("request_timeout_seconds", 10)
            )
        elif exchange_type == "BYBIT":
            return BybitAdapter(
                api_key=self.exchange_config.get("bybit_api_key"),
                api_secret=self.exchange_config.get("bybit_api_secret"),
                testnet=self.exchange_config.get("bybit_testnet", False),
                request_timeout_seconds=self.exchange_config.get("request_timeout_seconds", 10)
            )
        else:
            raise ValueError(f"Unknown exchange: {exchange_type}")
    
    def _init_secondary_exchange(self):
        """Initialize secondary exchange adapter (optional)."""
        exchange_type = self.exchange_config.get("secondary")
        if not exchange_type:
            return None
        
        if exchange_type == "BINANCE":
            return BinanceAdapter(
                api_key=self.exchange_config.get("binance_api_key"),
                api_secret=self.exchange_config.get("binance_api_secret"),
                sandbox=self.exchange_config.get("binance_sandbox", False),
            )
        elif exchange_type == "BYBIT":
            return BybitAdapter(
                api_key=self.exchange_config.get("bybit_api_key"),
                api_secret=self.exchange_config.get("bybit_api_secret"),
                testnet=self.exchange_config.get("bybit_testnet", False),
            )
    
    def _init_fill_listeners(self):
        """Initialize WebSocket listeners for real-time fills."""
        exchange_type = self.exchange_config.get("primary", "BINANCE")
        
        if exchange_type == "BINANCE":
            listener = BinanceUserDataListener(
                api_key=self.exchange_config.get("binance_api_key"),
                api_secret=self.exchange_config.get("binance_api_secret"),
                on_fill=self._handle_fill_event,
                on_error=self._handle_exchange_error,
                sandbox=self.exchange_config.get("binance_sandbox", False)
            )
            self.fill_listeners.append(listener)
```

### 2. Handle Fill Events

```python
async def _handle_fill_event(self, fill_event):
    """Process fill event from exchange."""
    logger.info(f"Fill received: {fill_event.exchange_trade_id}")
    
    try:
        # Record in database
        self.idempotency.record_fill(
            exchange=fill_event.exchange,
            order_id=fill_event.order_id,
            fill_id=fill_event.exchange_trade_id,
            timestamp_ms=int(fill_event.timestamp.timestamp() * 1000)
        )
        
        # Update ledger
        self.ledger.record_fill(
            order_id=fill_event.order_id,
            fill_id=fill_event.exchange_trade_id,
            quantity=fill_event.filled_qty,
            price=fill_event.filled_price,
            commission=fill_event.commission,
            is_maker=fill_event.is_maker
        )
        
        # Update position
        self.update_position(fill_event)
        
        # Emit event
        self.emit_event("fill_received", {
            "order_id": fill_event.order_id,
            "fill_id": fill_event.exchange_trade_id,
            "quantity": str(fill_event.filled_qty),
            "price": str(fill_event.filled_price)
        })
    
    except Exception as e:
        logger.exception(f"Error processing fill: {e}")
        await self._handle_exchange_error(ExchangeError(
            exchange=fill_event.exchange,
            error_type="FILL_PROCESSING_ERROR",
            severity=ErrorSeverity.CRITICAL,
            message=str(e),
            timestamp=datetime.utcnow()
        ))

async def _handle_exchange_error(self, error_event):
    """Process error event from exchange."""
    logger.error(f"{error_event.exchange} error: {error_event.message}")
    
    # Log to database
    self.database.log_exchange_error(error_event)
    
    # Take action based on severity
    if error_event.severity == ErrorSeverity.CRITICAL:
        # Halt trading
        self.halt_trading(reason=f"Critical error from {error_event.exchange}: {error_event.message}")
    elif error_event.severity == ErrorSeverity.ERROR:
        # Emit warning
        self.emit_event("exchange_error", {
            "exchange": error_event.exchange,
            "error_type": error_event.error_type,
            "message": error_event.message
        })
```

### 3. Place Orders on Exchange

```python
async def submit_order_to_exchange(self, order_request):
    """Submit order to exchange."""
    try:
        # Create placement event
        from app.brokers import ExchangeOrderPlacementEvent
        
        placement_event = ExchangeOrderPlacementEvent(
            order_id=order_request.order_id,
            exchange=self.primary_exchange.exchange_name,
            symbol=order_request.symbol,
            side=order_request.side,
            order_type=order_request.order_type,
            quantity=order_request.quantity,
            price=order_request.price,
            timestamp=order_request.timestamp,
            client_order_id=order_request.client_order_id
        )
        
        # Submit to exchange
        success, result = await self.primary_exchange.place_order(placement_event)
        
        if success:
            exchange_order_id = result
            
            # Record in database
            self.database.record_order_placement(
                internal_order_id=order_request.order_id,
                exchange=self.primary_exchange.exchange_name,
                exchange_order_id=exchange_order_id,
                status="ACCEPTED"
            )
            
            # Emit event
            self.emit_event("order_placed", {
                "order_id": order_request.order_id,
                "exchange_order_id": exchange_order_id,
                "exchange": self.primary_exchange.exchange_name
            })
            
            logger.info(f"Order placed: {order_request.order_id} → {exchange_order_id}")
            return True, exchange_order_id
        
        else:
            error_msg = result
            
            # Record rejection
            self.database.record_order_rejection(
                internal_order_id=order_request.order_id,
                exchange=self.primary_exchange.exchange_name,
                reason=error_msg
            )
            
            # Emit event
            self.emit_event("order_rejected", {
                "order_id": order_request.order_id,
                "exchange": self.primary_exchange.exchange_name,
                "reason": error_msg
            })
            
            logger.warning(f"Order rejected: {error_msg}")
            return False, error_msg
    
    except Exception as e:
        logger.exception(f"Error submitting order: {e}")
        self.emit_event("order_submission_error", {
            "order_id": order_request.order_id,
            "error": str(e)
        })
        return False, str(e)
```

### 4. Synchronize State on Startup

```python
async def startup_sync(self):
    """Synchronize state with exchange on startup."""
    logger.info("Starting exchange state synchronization...")
    
    try:
        # Check exchange health
        status = await self.primary_exchange.health_check()
        logger.info(f"Exchange health: {status.status}")
        
        if status.status != "HEALTHY":
            raise RuntimeError(f"Exchange {status.exchange} is not healthy")
        
        # Sync balances
        balances = await self.primary_exchange.sync_balances()
        logger.info(f"Synced {len(balances)} balances")
        for balance in balances:
            logger.info(f"  {balance.asset}: {balance.total}")
        
        # Sync open orders
        orders = await self.primary_exchange.sync_open_orders()
        logger.info(f"Synced {len(orders)} open orders")
        for order in orders:
            logger.info(f"  {order['symbol']}: {order['side']} {order['quantity']} @ {order['price']}")
        
        # Load symbol precisions
        symbols = set(o["symbol"] for o in orders)
        for symbol in symbols:
            precision = await self.primary_exchange.get_symbol_precision(symbol)
            logger.info(f"Loaded precision for {symbol}")
        
        # Start WebSocket listeners
        if self.fill_listeners:
            for listener in self.fill_listeners:
                asyncio.create_task(listener.connect())
                logger.info(f"Started {listener.__class__.__name__}")
        
        logger.info("✓ Exchange state synchronization complete")
    
    except Exception as e:
        logger.exception(f"Error during startup sync: {e}")
        raise
```

### 5. Periodic Health Checks

```python
async def periodic_health_checks(self):
    """Periodically check exchange health."""
    while True:
        try:
            # Check primary exchange
            status = await self.primary_exchange.health_check()
            
            if status.status != "HEALTHY":
                logger.warning(f"Primary exchange unhealthy: {status.details}")
                self.emit_event("exchange_health_warning", {
                    "exchange": status.exchange,
                    "status": status.status
                })
            
            # Sync balances
            balances = await self.primary_exchange.sync_balances()
            
            # Verify against ledger
            ledger_balance = self.ledger.get_balance()
            self._verify_balances(balances, ledger_balance)
            
            # Wait before next check
            await asyncio.sleep(self.exchange_config.get("health_check_interval_seconds", 30))
        
        except Exception as e:
            logger.exception(f"Error in health check: {e}")
            await asyncio.sleep(5)

def _verify_balances(self, exchange_balances, ledger_balance):
    """Verify exchange balances match ledger."""
    for balance in exchange_balances:
        ledger_amt = ledger_balance.get(balance.asset, Decimal("0"))
        exchange_total = balance.total
        
        if ledger_amt != exchange_total:
            logger.warning(f"Balance mismatch for {balance.asset}")
            logger.warning(f"  Ledger: {ledger_amt}")
            logger.warning(f"  Exchange: {exchange_total}")
            
            self.emit_event("balance_mismatch", {
                "asset": balance.asset,
                "ledger_balance": str(ledger_amt),
                "exchange_balance": str(exchange_total),
                "discrepancy": str(exchange_total - ledger_amt)
            })
```

## Testing the Integration

### 1. Test with Sandbox/Testnet

```bash
# Set environment variables for testnet
export BINANCE_SANDBOX=true
export BYBIT_TESTNET=true
export ENABLE_LIVE_TRADING=false

# Run tests
pytest tests/test_integration_exchange.py -v
```

### 2. Integration Test Script

```python
# test_integration_exchange.py
import asyncio
from app.engine.execution_engine import ExecutionEngine
from app.core.config import config

async def test_exchange_integration():
    """Test exchange adapter integration."""
    
    # Create execution engine with exchange config
    engine = ExecutionEngine(
        config=config,
        exchange_config={
            "primary": "BINANCE",
            "secondary": "BYBIT",
            "binance_api_key": "test_key",
            "binance_api_secret": "test_secret",
            "binance_sandbox": True,
            "bybit_api_key": "test_key",
            "bybit_api_secret": "test_secret",
            "bybit_testnet": True,
        }
    )
    
    # Test startup sync
    await engine.startup_sync()
    
    # Test health check
    status = await engine.primary_exchange.health_check()
    assert status.status == "HEALTHY"
    
    # Test balance sync
    balances = await engine.primary_exchange.sync_balances()
    assert len(balances) > 0
    
    # Test symbol precision
    precision = await engine.primary_exchange.get_symbol_precision("BTCUSDT")
    assert precision.symbol == "BTCUSDT"
    
    print("✓ All integration tests passed")

asyncio.run(test_exchange_integration())
```

## Monitoring & Operations

### Health Dashboard

```bash
# Check exchange health
curl http://localhost:8014/health/exchange

# Response
{
    "exchange": "BINANCE",
    "status": "HEALTHY",
    "latency_ms": 45,
    "websocket_connected": true,
    "last_fill": "2026-02-09T12:35:45.123Z",
    "orders_open": 5,
    "balances": {
        "BTC": "1.5",
        "USDT": "10000"
    }
}
```

### Logs

```bash
# Watch exchange-related logs
tail -f logs/execution_service.log | grep -i exchange

# Watch fill notifications
tail -f logs/execution_service.log | grep -i "fill received"

# Watch errors
tail -f logs/execution_service.log | grep -i "error" | grep -i exchange
```

### Database Queries

```sql
-- Check order status
SELECT * FROM exchange_order_mapping 
WHERE internal_order_id = 'order_uuid' 
ORDER BY created_at DESC;

-- Check fill processing
SELECT * FROM processed_fills 
WHERE internal_order_id = 'order_uuid' 
ORDER BY fill_timestamp_ms DESC;

-- Check for duplicates
SELECT exchange_trade_id, COUNT(*) as count 
FROM processed_fills 
GROUP BY exchange_trade_id 
HAVING count > 1;

-- Check exchange errors
SELECT * FROM exchange_health_log 
WHERE status != 'HEALTHY' 
ORDER BY checked_at DESC 
LIMIT 20;
```

## Troubleshooting

### Order Not Appearing on Exchange

1. Check order placement response in logs
2. Verify exchange_order_id in database
3. Query exchange API directly (manual check)
4. Review for rate limiting errors

### Fills Not Being Received

1. Check WebSocket connection status
2. Verify in processed_fills table
3. Check for duplicate fill detection
4. Review for authentication errors

### Balance Mismatch

1. Run balance sync
2. Compare ledger vs exchange
3. Check for missing fills
4. Verify fee calculations

### High Latency

1. Check network connectivity
2. Monitor exchange status
3. Check API rate limits
4. Review log latency metrics

## References

- Exchange Adapter Guide: [EXCHANGE_ADAPTER_GUIDE.md](EXCHANGE_ADAPTER_GUIDE.md)
- Binance API Docs: https://binance-docs.github.io/apidocs/
- Bybit API Docs: https://bybit-exchange.github.io/docs/intro
