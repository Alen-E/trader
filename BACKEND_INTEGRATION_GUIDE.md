# Backend Integration Verification Guide

## Overview

This guide ensures all critical backend integrations are working correctly before production deployment.

## 1. API Gateway Verification

### Check Gateway is Running
```bash
# Test gateway health
curl http://localhost:9000/health

# Expected response:
# {
#   "status": "healthy",
#   "services": [
#     {"name": "user_service", "status": "healthy"},
#     {"name": "wallet_service", "status": "healthy"},
#     ...
#   ]
# }
```

### Test Gateway Routing
```bash
# User Service through Gateway
curl http://localhost:9000/api/user/profile \
  -H "Authorization: Bearer <token>"

# Wallet Service through Gateway
curl http://localhost:9000/api/wallet/balance \
  -H "Authorization: Bearer <token>"

# Trading Service through Gateway
curl http://localhost:9000/api/execution/trades \
  -H "Authorization: Bearer <token>"
```

## 2. Authentication Flow Verification

### Check JWT Configuration
```typescript
// In browser console after login:
localStorage.getItem('auth_token') // Should exist and be valid JWT

// Decode JWT to verify claims:
console.log(JSON.parse(atob(token.split('.')[1])))
// Should contain: {user_id, email, subscription_tier, is_admin}
```

### Test Token Refresh
```bash
# Simulate 401 error - should auto-refresh
curl http://localhost:9000/api/user/refresh \
  -X POST \
  -H "Content-Type: application/json" \
  -H "Cookie: refresh_token=<token>"

# Should return new access_token
```

### Test Invalid Token Handling
```bash
# Try with expired/invalid token
curl http://localhost:9000/api/user/profile \
  -H "Authorization: Bearer invalid.token.here"

# Expected: 401 Unauthorized
```

## 3. Wallet Service Integration

### Verify Wallet Creation
```bash
# Create wallet for new user
curl http://localhost:9000/api/wallet/create \
  -X POST \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"currency": "USD"}'

# Should return wallet_id, balance=0, available_balance=0
```

### Test Deposit Flow
```bash
# Initiate deposit
curl http://localhost:9000/api/wallet/deposit \
  -X POST \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"amount": 1000, "currency": "USD"}'

# Response: {transaction_id, amount, status: "PENDING"}

# Check transaction status
curl http://localhost:9000/api/wallet/transactions \
  -H "Authorization: Bearer <token>"

# Should show transaction in PENDING
```

### Test Withdrawal Flow
```bash
# Initiate withdrawal
curl http://localhost:9000/api/wallet/withdraw \
  -X POST \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "amount": 100,
    "currency": "USD",
    "destination": "bank_account_123"
  }'

# Response should include transaction_id and PENDING status
```

### Verify Ledger Integrity
```bash
# Get ledger entries
curl http://localhost:9000/api/wallet/ledger \
  -H "Authorization: Bearer <token>"

# Verify:
# - All entries have unique ledger_id
# - Sum of all entries = current balance
# - Timestamp ordering is correct
# - No duplicate entries
```

## 4. Trading Service Integration

### Test Trade Execution
```bash
# Execute market order
curl http://localhost:9000/api/execution/execute \
  -X POST \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "AAPL",
    "side": "BUY",
    "quantity": 10,
    "price": 150.5,
    "order_type": "MARKET"
  }'

# Response: {trade_id, status: "FILLED" or "PENDING"}
```

### Verify Trade Limit Enforcement
```bash
# Try to execute 4th trade in one day (should fail)
# Execute 3 trades first, then try 4th

curl http://localhost:9000/api/execution/execute \
  -X POST \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{...4th trade...}'

# Expected response for 4th trade:
# HTTP 429 Too Many Requests
# {
#   "code": "DAILY_LIMIT_EXCEEDED",
#   "message": "Daily trade limit (3) exceeded for FREE tier",
#   "retry_after": 86400
# }
```

### Test Idempotency
```bash
# Send same trade twice with Idempotency-Key header
curl http://localhost:9000/api/execution/execute \
  -X POST \
  -H "Authorization: Bearer <token>" \
  -H "Idempotency-Key: abc123def456" \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "MSFT",
    "side": "BUY",
    "quantity": 5,
    "price": 300,
    "order_type": "MARKET"
  }'

# Get trade_id from response: trade_id_1

# Send again with same Idempotency-Key
curl http://localhost:9000/api/execution/execute \
  -X POST \
  -H "Authorization: Bearer <token>" \
  -H "Idempotency-Key: abc123def456" \
  -H "Content-Type: application/json" \
  -d '{...same trade...}'

# Should return same trade_id_1, status unchanged
# No duplicate trade should be created
```

### Test Trade History
```bash
# Get trades with filters
curl http://localhost:9000/api/execution/trades?status=FILLED&limit=10 \
  -H "Authorization: Bearer <token>"

# Should return:
# {
#   "trades": [...],
#   "total": <count>,
#   "page": 1,
#   "limit": 10
# }
```

## 5. Risk Management Integration

### Verify Risk Metrics
```bash
# Get risk metrics
curl http://localhost:9000/api/risk/metrics \
  -H "Authorization: Bearer <token>"

# Should return:
# {
#   "portfolio_value": 50000,
#   "total_pnl": 5000,
#   "total_pnl_percent": 11.11,
#   "max_drawdown": 0.25,
#   "sharpe_ratio": 1.8,
#   "win_rate": 0.65,
#   "open_positions": 3,
#   "largest_loss": 500
# }
```

### Test Risk Limits
```bash
# Get risk limits
curl http://localhost:9000/api/risk/limits \
  -H "Authorization: Bearer <token>"

# Should return:
# {
#   "limits": {
#     "max_position_size": 5000,
#     "daily_loss_limit": 1000,
#     "max_leverage": 2,
#     "concentration_limit": 0.3
#   }
# }
```

## 6. Subscription Service Integration

### Test Subscription Tier Validation
```bash
# Get current subscription
curl http://localhost:9000/api/subscription/current \
  -H "Authorization: Bearer <token>"

# Test with different tiers:
# FREE tier: max 1 trade/day
# PRO tier: max 10 trades/day
# PREMIUM tier: max 100 trades/day

# Verify trade limits are enforced per tier
```

### Test Subscription Upgrade
```bash
# Upgrade to PRO
curl http://localhost:9000/api/subscription/upgrade \
  -X POST \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"tier": "PRO", "payment_method": "credit_card"}'

# Response: {subscription_id, tier: "PRO", status: "ACTIVE"}

# Verify trade limit increased to 10
```

## 7. Data Integrity Verification

### Check Ledger Consistency
```bash
# For each user, verify:
# SUM(ledger entries) = current balance

# Test with multiple transactions:
# 1. Deposit 1000
# 2. Trade loss -300
# 3. Trade gain 200
# 4. Fee -10
# Final: 1000 - 300 + 200 - 10 = 890 (should match balance)
```

### Verify Balance Atomicity
```bash
# Test insufficient funds prevention
curl http://localhost:9000/api/withdrawal \
  -X POST \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"amount": 999999, "currency": "USD"}'

# Should return 400 Bad Request with message:
# "Insufficient funds. Available: 890, Requested: 999999"

# Balance should remain unchanged after failed request
```

### Check for Double-Spend
```bash
# Simulate concurrent withdrawal attempts
concurrent_withdrawals = [
  {"amount": 500, "destination": "bank1"},
  {"amount": 500, "destination": "bank2"}
]

# Fire both requests simultaneously
# Only one should succeed, second should return insufficient funds error
# Balance should be decreased by exactly 500, not 1000
```

## 8. ML/Strategy Service Integration

### Test Signal Generation
```bash
# Generate trading signal
curl http://localhost:9000/api/strategy/signal/generate \
  -X POST \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{
    "symbol": "BTC/USD",
    "features": {
      "sma_50": 50123.45,
      "sma_200": 49856.10,
      "rsi_14": 55.2,
      "macd": 145.50,
      "atr_14": 250.75
    }
  }'

# Response should include:
# {
#   "signal_type": "LONG" | "SHORT" | "HOLD" | "NO_TRADE",
#   "confidence": 0.75,
#   "signal_strength": 0.82,
#   "entry_reasons": [...],
#   "suggested_entry_price": 50200
# }
```

### Verify Signal History
```bash
# Get past signals for a symbol
curl http://localhost:9000/api/strategy/signals?symbol=BTC/USD&limit=50 \
  -H "Authorization: Bearer <token>"

# Should return list of historical signals
```

## 9. Rate Limiting Verification

### Test Rate Limit Headers
```bash
# Make requests and check headers
curl -i http://localhost:9000/api/user/profile \
  -H "Authorization: Bearer <token>"

# Should include:
# X-RateLimit-Limit: 100
# X-RateLimit-Remaining: 99
# X-RateLimit-Reset: <timestamp>
```

### Test Rate Limit Enforcement
```bash
# Make 100+ requests rapidly
for i in {1..105}; do
  curl http://localhost:9000/api/user/profile \
    -H "Authorization: Bearer <token>"
done

# Request 101+ should return:
# HTTP 429 Too Many Requests
# Retry-After: <seconds>
```

## 10. Error Handling Verification

### Test Error Response Format
```bash
# All errors should follow this format:
# {
#   "error": {
#     "code": "ERROR_CODE",
#     "message": "Human readable message",
#     "timestamp": "2025-01-10T14:30:00Z",
#     "request_id": "req_123456"
#   }
# }
```

### Test Specific Error Codes
```bash
# 400 Bad Request - Invalid input
curl http://localhost:9000/api/execution/execute \
  -X POST \
  -H "Authorization: Bearer <token>" \
  -H "Content-Type: application/json" \
  -d '{"symbol": "", "quantity": -5}' # Invalid

# 401 Unauthorized - Missing/invalid token
curl http://localhost:9000/api/user/profile # No token

# 403 Forbidden - Insufficient permissions (admin routes)
curl http://localhost:9000/api/admin/users \
  -H "Authorization: Bearer <user_token>" # User, not admin

# 429 Too Many Requests - Rate limited
# (Execute after hitting rate limit)

# 500 Server Error
# Contact support with request_id from error response
```

## Testing Checklist

### Pre-Production Verification

- [ ] All services health check passes
- [ ] Authentication flow works end-to-end
- [ ] Token refresh happens automatically on 401
- [ ] Wallet deposits and withdrawals work
- [ ] Trade limit enforcement works (3/day for FREE tier)
- [ ] Idempotency prevents duplicate trades
- [ ] Risk metrics calculate correctly
- [ ] Subscription tier adjusts trade limits
- [ ] Ledger balance matches sum of transactions
- [ ] Double-spend prevention works
- [ ] Concurrent requests don't create race conditions
- [ ] ML signal generation returns valid signals
- [ ] Rate limiting returns 429 after threshold
- [ ] All errors return proper error format
- [ ] Network errors handled gracefully
- [ ] Timeouts occur after 30 seconds

### Load Testing (Pre-Production)

```bash
# Load test with 100 concurrent users
ab -n 1000 -c 100 http://localhost:9000/api/user/profile \
  -H "Authorization: Bearer <token>"

# Should handle without errors
# Response time should be <500ms p95
```

## Common Issues & Fixes

### Issue: 401 Unauthorized on refresh
**Cause**: Refresh token expired or invalid
**Fix**: User must login again
**Verify**: Redirect to login page automatically

### Issue: 429 Too Many Requests after 1 request
**Cause**: Service-to-service rate limiting too strict
**Fix**: Increase rate limit threshold in gateway config
**Verify**: Can make 100+ requests before hitting limit

### Issue: Duplicate trades created
**Cause**: Idempotency key not implemented
**Fix**: Add Idempotency-Key header validation in execution_service
**Verify**: Same request with same key returns same trade_id

### Issue: Balance goes negative
**Cause**: Insufficient funds check missing
**Fix**: Add balance validation before trade execution
**Verify**: Attempt withdrawal > balance returns 400 Bad Request

### Issue: ML signal takes 5+ seconds
**Cause**: Feature calculation slow or timeout
**Fix**: Cache features, set async timeout, fail-safe to HOLD
**Verify**: Signal returns within 1 second with timeout

## Production Readiness Sign-Off

When all checklist items are verified and issues resolved:

```
BACKEND INTEGRATION VERIFIED ✅
Date: ____________________
Engineer: _________________
Issues Found: 0
Ready for Production: YES ✅
```

