You are acting as a Senior Quant Infrastructure Engineer.

MISSION:
Implement Phase 10 — Real Broker Integration using Binance.

CRITICAL SECURITY RULE:
Do NOT hardcode API keys.
Load all secrets from environment variables only.

========================================
PART 1 — SECURE CONFIGURATION
========================================

1. Create environment variables:

BINANCE_API_KEY=
BINANCE_SECRET_KEY=
BINANCE_BASE_URL=https://api.binance.com

2. Ensure:
- Keys never logged
- Keys never returned in API responses
- Keys never stored in frontend
- .env excluded from git

3. Add config validation at startup:
If keys missing → service fails to start.

========================================
PART 2 — BINANCE CLIENT SERVICE
========================================

Create broker-service module.

Use official Binance REST endpoints.

Responsibilities:

- Create order
- Cancel order
- Get order status
- Get account balance
- Get open positions
- Get exchange info

Implement:

- HMAC SHA256 signing
- Timestamp handling
- RecvWindow
- Automatic retry on 429
- Exponential backoff

========================================
PART 3 — TESTNET FIRST
========================================

Support TESTNET mode:

If ENV:
BINANCE_TESTNET=true

Use:
https://testnet.binance.vision

Do NOT use real capital until validated.

========================================
PART 4 — ORDER EXECUTION PIPELINE
========================================

Execution flow:

Strategy → Risk Engine → Execution Service → Broker Service → Binance

Implement:

1. Market order
2. Limit order
3. Stop-loss
4. Take-profit

Validate:
- Sufficient balance
- Lot size
- Step size
- Min notional
- Precision rules

Fetch exchange info and cache symbol filters.

========================================
PART 5 — WEBSOCKET MARKET DATA
========================================

Implement WebSocket client:

Subscribe to:
- kline streams
- ticker streams
- depth stream (optional)

Features:
- Auto-reconnect
- Heartbeat
- Re-subscribe on reconnect
- Throttle update frequency

Push data into:
- Redis pub/sub
- Strategy engine feed

========================================
PART 6 — LATENCY & STABILITY
========================================

Add:

- Request timeout
- Circuit breaker
- Retry on network error
- Dead-letter queue for failed orders

Prevent:
- Duplicate order execution
- Order replay attacks

Store:
clientOrderId for idempotency

========================================
PART 7 — REAL PNL TRACKING
========================================

Track:

- Entry price
- Exit price
- Realized PnL
- Unrealized PnL
- Fees paid

Sync periodically with Binance account data.

========================================
PART 8 — POSITION MANAGEMENT
========================================

Implement:

- Fetch open positions
- Close position logic
- Reduce-only orders
- Position size validation

Ensure:
No position mismatch between internal DB and Binance.

========================================
PART 9 — SECURITY HARDENING
========================================

Enforce:

- Withdrawal disabled on API
- IP whitelist
- Rate limiting
- Audit logging for:
   - Order placement
   - Cancel order
   - Mode switching
   - API errors

Never expose broker errors directly to frontend.

========================================
PART 10 — FULL SYSTEM VALIDATION
========================================

Test Flow:

1. Start Docker
2. Enable PAPER mode
3. Verify strategy works
4. Switch to TESTNET live mode
5. Place small test order
6. Verify:
   - Order executed
   - Trade recorded
   - Balance updated
   - PnL tracked
   - Audit log written

Confirm:
- No duplicate trades
- No blocking execution
- No memory leak
- No key exposure
- No CORS issues

System must survive restart without desync.

Do not mark complete until:
- Real order confirmed on Binance Testnet
- System stable for 30 minutes runtime