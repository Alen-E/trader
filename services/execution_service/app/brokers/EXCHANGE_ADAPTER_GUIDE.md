# Exchange Adapter Implementation Guide

## Overview

The Exchange Adapter implementation provides a production-grade, deterministic interface for trading on Binance and Bybit. It enforces:

- **Idempotency**: Exactly-once fill semantics
- **Determinism**: No infinite duplicates or lost fills
- **Fail-Closed**: Errors block orders, never lose state
- **Ledger Authority**: Exchange is NOT the source of truth

## Architecture

### Core Components

```
ExchangeAdapter (abstract base)
├── BinanceAdapter (REST + optional WebSocket)
├── BybitAdapter (REST + optional WebSocket)
└── Models & Events
    ├── ExchangeOrderPlacementEvent
    ├── ExchangeFillEvent
    ├── ExchangeBalanceSnapshot
    └── ExchangeError
```

### Design Principles

1. **Exchange is NOT the source of truth**: The ledger maintains the authoritative state of all transactions.
2. **All actions produce events**: Order placements, cancellations, fills, and errors all emit events.
3. **Idempotency is mandatory**: The same operation can be replayed safely without side effects.
4. **Fail-closed on error**: Network failures block orders; we never execute without confirmation.

## Usage Guide

### Initialization

#### Binance Adapter
```python
from app.brokers import BinanceAdapter

adapter = BinanceAdapter(
    api_key="your_binance_api_key",
    api_secret="your_binance_api_secret",
    sandbox=True,  # Use testnet for testing
    request_timeout_seconds=10
)
```

#### Bybit Adapter
```python
from app.brokers import BybitAdapter

adapter = BybitAdapter(
    api_key="your_bybit_api_key",
    api_secret="your_bybit_api_secret",
    testnet=True,  # Use testnet for testing
    request_timeout_seconds=10
)
```

### Health Checks

```python
status = await adapter.health_check()

if status.status == "HEALTHY":
    print(f"Connected to {status.exchange}")
    print(f"Latency: {status.last_ping_ms}ms")
else:
    print(f"Exchange DOWN: {status.details}")
```

### Symbol Precision

Before placing orders, load symbol precision:

```python
# Load for a specific symbol
precision = await adapter.get_symbol_precision("BTCUSDT")

print(f"Min quantity: {precision.min_qty}")
print(f"Min notional: {precision.min_notional}")
print(f"Maker fee: {precision.maker_fee * 100}%")
```

### Placing Orders

```python
from app.brokers import ExchangeOrderPlacementEvent
from datetime import datetime
from decimal import Decimal
import uuid

event = ExchangeOrderPlacementEvent(
    order_id=str(uuid.uuid4()),
    exchange="BINANCE",
    symbol="BTCUSDT",
    side="BUY",
    order_type="LIMIT",
    quantity=Decimal("0.1"),
    price=Decimal("30000"),
    timestamp=datetime.utcnow(),
    client_order_id=str(uuid.uuid4())
)

success, result = await adapter.place_order(event)

if success:
    exchange_order_id = result
    print(f"Order placed: {exchange_order_id}")
else:
    error_message = result
    print(f"Order rejected: {error_message}")
```

### Cancelling Orders

```python
success, message = await adapter.cancel_order(
    order_id="internal_order_123",
    exchange_order_id="binance_order_456",
    symbol="BTCUSDT"
)

if success:
    print(f"Order cancelled: {message}")
else:
    print(f"Cancellation failed: {message}")
```

### Synchronizing State

#### Balances
```python
balances = await adapter.sync_balances()

for balance in balances:
    print(f"{balance.asset}: {balance.free} free, {balance.locked} locked")
```

#### Open Orders
```python
orders = await adapter.sync_open_orders(symbol="BTCUSDT")

for order in orders:
    print(f"Order {order['order_id']}: {order['status']}")
    print(f"  Price: {order['price']}, Qty: {order['quantity']}")
    print(f"  Filled: {order['filled_qty']}")
```

### Real-Time Fill Notifications

Both adapters support WebSocket-based fill notifications:

```python
from app.brokers import BinanceUserDataListener

async def handle_fill(fill_event):
    print(f"Fill received: {fill_event.exchange_trade_id}")
    print(f"  Qty: {fill_event.filled_qty} @ {fill_event.filled_price}")
    print(f"  Fee: {fill_event.commission}")

async def handle_error(error_event):
    print(f"Error: {error_event.error_type} - {error_event.message}")

listener = BinanceUserDataListener(
    api_key="your_key",
    api_secret="your_secret",
    on_fill=handle_fill,
    on_error=handle_error,
    sandbox=True
)

# Start listening
await listener.connect()
```

## Event Models

### ExchangeOrderPlacementEvent
Sent to the adapter to place an order.

```python
{
    "order_id": "internal_order_123",
    "exchange": "BINANCE",
    "symbol": "BTCUSDT",
    "side": "BUY",
    "order_type": "LIMIT",
    "quantity": Decimal("0.1"),
    "price": Decimal("30000"),
    "timestamp": datetime(2026, 2, 9, 12, 0, 0),
    "client_order_id": "client_123"
}
```

### ExchangeFillEvent
Emitted when a fill is received from the exchange.

```python
{
    "order_id": "internal_order_123",
    "exchange_order_id": "binance_order_456",
    "exchange_trade_id": "trade_789",  # Unique fill identifier
    "exchange": "BINANCE",
    "symbol": "BTCUSDT",
    "filled_qty": Decimal("0.1"),
    "filled_price": Decimal("30000"),
    "maker_qty": Decimal("0.1"),
    "taker_qty": Decimal("0"),
    "maker_fee": Decimal("3"),      # BTC
    "taker_fee": Decimal("0"),
    "commission": Decimal("3"),      # BTC
    "is_maker": True,
    "timestamp": datetime.utcnow(),
    "trade_timestamp": datetime(2026, 2, 9, 12, 1, 0),
    "is_duplicate": False
}
```

### ExchangeError
Emitted on errors.

```python
{
    "exchange": "BINANCE",
    "error_type": "NETWORK_ERROR",  # NETWORK_ERROR, TIMEOUT, VALIDATION_ERROR, etc.
    "severity": ErrorSeverity.ERROR,
    "message": "Connection refused",
    "timestamp": datetime.utcnow(),
    "details": {}
}
```

### DeterminismCheckFailedEvent
Emitted when a duplicate fill is detected.

```python
{
    "exchange_trade_id": "trade_789",
    "exchange": "BINANCE",
    "order_id": "internal_order_123",
    "fill_id": "trade_789",
    "timestamp": datetime.utcnow()
}
```

## Idempotency & Determinism

### Fill Deduplication

The adapter automatically detects duplicate fills using the `exchange_trade_id`:

```python
# Same trade received twice
fill1_event = FillEvent(exchange_trade_id="trade_123", ...)
fill2_event = FillEvent(exchange_trade_id="trade_123", ...)

# First fill is processed
await adapter.on_fill(fill1_event)  # ✓ Processed

# Duplicate is ignored
await adapter.on_fill(fill2_event)  # ✗ Duplicate detected → DeterminismCheckFailedEvent
```

### Order ID Mapping

Internal order IDs are mapped to exchange order IDs for reconciliation:

```
Internal: order_uuid_123
  ↓
Exchange (Binance): 9876543210
  ↓
Stored in: exchange_order_mapping table
```

## Database Schema

### exchange_order_mapping
Tracks the relationship between internal and exchange order IDs.

```sql
CREATE TABLE exchange_order_mapping (
    internal_order_id TEXT UNIQUE,
    exchange TEXT,
    exchange_order_id TEXT,
    symbol TEXT,
    side TEXT,
    quantity DECIMAL,
    price DECIMAL,
    status TEXT,  -- PENDING, ACCEPTED, REJECTED
    placement_timestamp_ms INTEGER,
    UNIQUE(exchange, exchange_order_id)
);
```

### processed_fills
Tracks processed fills for idempotency enforcement.

```sql
CREATE TABLE processed_fills (
    exchange TEXT,
    exchange_trade_id TEXT,
    internal_order_id TEXT,
    filled_qty DECIMAL,
    filled_price DECIMAL,
    is_maker BOOLEAN,
    fill_timestamp_ms INTEGER,
    UNIQUE(exchange, exchange_trade_id)
);
```

### symbol_precision
Caches symbol precision and fees from the exchange.

```sql
CREATE TABLE symbol_precision (
    exchange TEXT,
    symbol TEXT,
    base_precision INTEGER,
    quote_precision INTEGER,
    min_notional DECIMAL,
    max_qty DECIMAL,
    min_qty DECIMAL,
    maker_fee DECIMAL,
    taker_fee DECIMAL,
    UNIQUE(exchange, symbol)
);
```

## Error Handling

### Retry Logic

The adapter implements exponential backoff for transient failures:

```python
# Automatic retry with exponential backoff
# Initial delay: 100ms
# Max delay: 5000ms
# Backoff factor: 2x
result = await adapter.retry_with_backoff(
    func=order_placement_func,
    max_retries=3,
    initial_delay_ms=100,
    max_delay_ms=5000,
    backoff_factor=2.0
)
```

### Error Types

| Error Type | Cause | Action |
|-----------|-------|--------|
| NETWORK_ERROR | Connection refused | Retry with backoff |
| TIMEOUT | Request timeout | Retry with backoff |
| VALIDATION_ERROR | Invalid symbol/amount | Block order |
| RATE_LIMIT | Too many requests | Retry with backoff |
| INSUFFICIENT_BALANCE | Not enough funds | Block order |
| SYMBOL_NOT_FOUND | Symbol not supported | Block order |
| WEBSOCKET_CONNECTION_ERROR | WebSocket failed | Reconnect |
| DUPLICATE_FILL | Same fill received twice | Emit DeterminismCheckFailedEvent |

## Security

### API Key Management

- Store API keys in encrypted form
- Use environment variables for development
- Rotate keys regularly
- Use read-only API keys when possible

### Permissions

Minimal required permissions:
- **Spot trading**: READ, SPOT, FUTURES (for market data)
- **No**: WITHDRAWAL, ACCOUNT_TRANSFER
- **No**: IP restrictions (allow from your servers only)

## Testing

### Unit Tests
```bash
pytest tests/test_exchange_adapters.py -v
```

### Integration Tests (Testnet)
```bash
pytest tests/test_exchange_adapters.py::TestBinanceAdapter -v -s
```

### WebSocket Testing
```python
# Test fill notifications on testnet
async def test_fills():
    listener = BinanceUserDataListener(
        api_key="testnet_key",
        api_secret="testnet_secret",
        on_fill=print_fill,
        on_error=print_error,
        sandbox=True
    )
    await listener.connect()
    # Place test orders and observe fills
```

## Performance Characteristics

| Operation | Latency | Notes |
|-----------|---------|-------|
| Place order | 100-500ms | REST API |
| Cancel order | 50-200ms | REST API |
| Get balances | 100-300ms | REST API |
| Health check | 10-50ms | Simple ping |
| Fill notification | <100ms | WebSocket |
| Sync open orders | 100-500ms | REST API |

## Monitoring & Observability

### Structured Logs
```python
logger.info("Order placed on Binance", extra={
    "order_id": "order_123",
    "exchange_order_id": "9876543210",
    "symbol": "BTCUSDT",
    "side": "BUY",
    "quantity": "0.1",
    "price": "30000"
})
```

### Metrics
- Order placement latency
- Order-to-fill latency
- Fill rate and volume
- Error rates by type
- Health status per exchange

### Health Checks
```bash
GET /health
{
    "status": "HEALTHY",
    "binance": "HEALTHY",
    "bybit": "HEALTHY",
    "latencies_ms": {
        "binance": 45,
        "bybit": 67
    }
}
```

## Troubleshooting

### Order Not Appearing on Exchange
1. Check order placement response
2. Verify in `exchange_order_mapping` table
3. Check order status on exchange manually
4. Compare with ledger state

### Fills Not Being Received
1. Check WebSocket connection status
2. Verify fill in `processed_fills` table
3. Check for duplicate fill detection
4. Review logs for DeterminismCheckFailedEvent

### Balance Mismatch
1. Sync balances from exchange
2. Compare with ledger balance
3. Check for missing fills or fee discrepancies
4. Verify precision calculations

## Examples

### Complete Order Lifecycle
```python
import asyncio
from decimal import Decimal
from datetime import datetime
import uuid

async def complete_order_lifecycle():
    # Initialize adapter
    adapter = BinanceAdapter(
        api_key="your_key",
        api_secret="your_secret",
        sandbox=True
    )
    
    # Load symbol precision
    precision = await adapter.get_symbol_precision("BTCUSDT")
    print(f"Min qty: {precision.min_qty}")
    
    # Health check
    status = await adapter.health_check()
    assert status.status == "HEALTHY"
    
    # Place order
    event = ExchangeOrderPlacementEvent(
        order_id=str(uuid.uuid4()),
        exchange="BINANCE",
        symbol="BTCUSDT",
        side="BUY",
        order_type="LIMIT",
        quantity=Decimal("0.1"),
        price=Decimal("30000"),
        timestamp=datetime.utcnow(),
        client_order_id=str(uuid.uuid4())
    )
    
    success, exchange_order_id = await adapter.place_order(event)
    assert success, f"Order placement failed: {exchange_order_id}"
    
    # Sync open orders
    orders = await adapter.sync_open_orders("BTCUSDT")
    assert any(o["order_id"] == exchange_order_id for o in orders)
    
    # Cancel order
    success, msg = await adapter.cancel_order(
        event.order_id,
        exchange_order_id,
        "BTCUSDT"
    )
    assert success, f"Cancellation failed: {msg}"
    
    # Check balances
    balances = await adapter.sync_balances()
    for b in balances:
        print(f"{b.asset}: {b.total}")
    
    print("✓ Complete order lifecycle successful")

asyncio.run(complete_order_lifecycle())
```

## References

- [Binance API Documentation](https://binance-docs.github.io/apidocs/)
- [Bybit API Documentation](https://bybit-exchange.github.io/docs/intro)
- [Order Idempotency Patterns](https://stripe.com/blog/idempotency)
