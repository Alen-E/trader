You are implementing a production-grade Live Exchange Adapter
for a deterministic, event-driven crypto trading platform.

EXCHANGES:
- Binance (spot first, futures-ready)
- Bybit (spot first, futures-ready)

CORE RULES:
- Exchange is NOT the source of truth
- Ledger is authoritative
- All actions produce events
- Idempotency is mandatory
- Fail-closed on error

Implement:

1. ExchangeAdapter abstract base class:
   - place_order(event: OrderPlacedEvent)
   - cancel_order(event: OrderCancelRequestedEvent)
   - sync_open_orders()
   - sync_positions()
   - sync_balances()
   - health_check()

2. BinanceAdapter & BybitAdapter:
   - REST order placement
   - REST cancel
   - Fee parsing (maker/taker)
   - Precision handling
   - Symbol mapping

3. Order lifecycle:
   - OrderPlacedEvent → exchange REST
   - Exchange ACK → ExchangeOrderAcceptedEvent
   - Exchange reject → ExchangeOrderRejectedEvent
   - Exchange fill → FillReceivedEvent

4. WebSocket listener:
   - Subscribe to execution streams
   - Deduplicate by exchange_trade_id
   - Maintain processed_fills table
   - Emit DeterminismCheckFailedEvent on duplicate

5. Idempotency:
   - processed_trade_ids persistence
   - replay-safe behavior

6. Error handling:
   - Network failure → HOLD
   - Exchange timeout → retry with backoff
   - Risk service unavailable → block order

7. Security:
   - Encrypted API keys
   - No withdrawal endpoints
   - Read/write permission separation

8. Observability:
   - Structured logs
   - Order-to-fill latency metrics
   - Health check endpoint

9. Persistence:
   - exchange_order_mapping table
   - processed_fills table

All code must:
- Be fully typed
- Use deterministic ordering
- Emit events only (no state mutation)
- Be safe for replay
