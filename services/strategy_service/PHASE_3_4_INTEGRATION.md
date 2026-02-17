# Phase 3-4 Integration Guide: Strategy ↔ Risk Management

## Overview

This document describes the interface contract between Phase 3 (Strategy Service) and Phase 4 (Risk Management Service) for production cryptocurrency trading signal generation and risk management.

---

## 🔄 Data Flow

```
Phase 2 (Features)     Phase 3 (Strategy)      Phase 4 (Risk)          Phase 5 (Execution)
    |                      |                      |                          |
    ├─ FeatureData ───────>│                      |                          |
    |                      │                      |                          |
    |                  Regime                  CapitalMgmt                   |
    |                  Classification         Risk Limits                   |
    |                      │                      |                          |
    |              Signal Generation            │                          |
    |              Confidence Score        Position Sizing                 |
    |                      │                      |                          |
    |                  TradeIntent ─────────────>│                          |
    |                      │              Risk Assessment                   |
    |                      │              Decision Logic                    |
    |                      │                      │                          |
    |                      │          RiskAssessment/                       |
    |                      │         OrderRequest ──────────────────────>  │
    |                      │                      │            Order       │
    |                      │                      │         Execution      │
    |                      │                      │            │          │
    |                      │                      │      ExecutionReport  │
    |                      │              (Feedback to Phase 4)             │
    |                      │                      │                         │
    |   (Optional Signal Callback - for async flows)                       │
    |                      │<─ Signal Decision  ─ │                        │
```

---

## 📤 Phase 3 → Phase 4: TradeIntent Contract

### REST Endpoint

**Method:** `POST /api/v1/risk/evaluate`

**Headers:**
```
Content-Type: application/json
Authorization: Bearer <api-key>  # If applicable
X-Request-ID: <uuid>             # For request tracking
X-Timestamp: <iso-8601>          # Request timestamp
```

### Request Schema: TradeIntent

**Example:**
```json
{
  "intent_id": "550e8400-e29b-41d4-a716-446655440001",
  "timestamp": "2026-01-10T14:30:00.000Z",
  "strategy_version": "phase3-v1.0.0",
  "symbol": "BTC/USD",
  "exchange": "coinbase",
  "signal_type": "LONG",
  "signal_strength": 0.75,
  "confidence": 0.78,
  "regime": "TRENDING_UP",
  "regime_confidence": 0.85,
  "entry_reasons": [
    "MACD bullish crossover",
    "Price > SMA50 > SMA200",
    "RSI 55.0 in range [40, 70]",
    "Volume 1.25x average",
    "Price within Bollinger Bands"
  ],
  "rejection_reasons": null,
  "suggested_entry_price": 50000.00,
  "suggested_stop_loss": 49000.00,
  "suggested_take_profit": 51500.00,
  "max_hold_duration_seconds": 14400,
  "features_used": [
    "sma_50", "sma_200", "ema_20", "rsi_14", "macd",
    "macd_signal", "macd_histogram", "atr_14",
    "bollinger_upper", "bollinger_lower", "volume_24h",
    "volume_sma_20"
  ],
  "cooldown_until": null,
  "next_evaluation_time": "2026-01-10T14:35:00.000Z",
  "processing_time_ms": 45,
  "filters_applied": [
    "overtrading_check",
    "volatility_check",
    "regime_check",
    "confidence_check"
  ],
  "filters_passed": true
}
```

### Field Descriptions

| Field | Type | Description |
|-------|------|-------------|
| `intent_id` | UUID | Unique signal identifier for tracking |
| `timestamp` | ISO 8601 | Exact time of signal generation |
| `strategy_version` | string | e.g., "phase3-v1.0.0" |
| `symbol` | string | e.g., "BTC/USD" |
| `exchange` | string | e.g., "coinbase" |
| `signal_type` | enum | LONG, SHORT, HOLD, NO_TRADE |
| `signal_strength` | float[0-1] | Base signal strength (0.0-1.0) |
| `confidence` | float[0-1] | Overall confidence (0.0-1.0) |
| `regime` | enum | Market regime classification |
| `regime_confidence` | float[0-1] | Confidence in regime |
| `entry_reasons` | list[str] | Specific conditions met for entry |
| `rejection_reasons` | list[str] ∣ null | If signal is HOLD/NO_TRADE |
| `suggested_entry_price` | float | Suggested entry price (if applicable) |
| `suggested_stop_loss` | float | Suggested stop-loss (if applicable) |
| `suggested_take_profit` | float | Suggested take-profit (if applicable) |
| `max_hold_duration_seconds` | int ∣ null | Max position hold time |
| `features_used` | list[str] | Indicator names used in decision |
| `cooldown_until` | ISO 8601 ∣ null | Cooldown expiry if applicable |
| `next_evaluation_time` | ISO 8601 | Next re-evaluation time |
| `processing_time_ms` | int | Signal generation latency |
| `filters_applied` | list[str] | Names of filters applied |
| `filters_passed` | bool | Whether all filters passed |

---

## 📥 Phase 4 → Phase 3: RiskAssessment Response

### Approval Response (200 OK)

```json
{
  "status": "APPROVED",
  "risk_assessment_id": "660e8400-e29b-41d4-a716-446655440002",
  "intent_id": "550e8400-e29b-41d4-a716-446655440001",
  "timestamp": "2026-01-10T14:30:00.250Z",
  
  "position_sizing": {
    "quantity": 0.05,
    "notional_value": 2500.00,
    "currency": "USD",
    "percentage_of_capital": 1.5,
    "leverage": 1.0
  },
  
  "risk_parameters": {
    "entry_price": 50000.00,
    "stop_loss": 49000.00,
    "take_profit": 51500.00,
    "risk_amount_usd": 50.00,
    "reward_amount_usd": 75.00,
    "risk_reward_ratio": 1.5
  },
  
  "capital_status": {
    "available_capital": 100000.00,
    "allocated_capital": 2500.00,
    "remaining_capital": 97500.00,
    "open_positions_count": 0,
    "total_exposure_usd": 2500.00
  },
  
  "checks_performed": [
    "capital_availability",
    "position_limit",
    "exposure_limit",
    "correlation_check",
    "drawdown_check"
  ],
  
  "next_step": "FORWARD_TO_EXECUTION",
  "processing_time_ms": 12
}
```

### Rejection Response (200 OK with status REJECTED)

```json
{
  "status": "REJECTED",
  "risk_assessment_id": "660e8400-e29b-41d4-a716-446655440003",
  "intent_id": "550e8400-e29b-41d4-a716-446655440001",
  "timestamp": "2026-01-10T14:30:00.250Z",
  
  "rejection_reasons": [
    "Insufficient capital: Available $500, Required $2500",
    "Maximum position limit reached (3/3 positions)"
  ],
  
  "risk_state": {
    "available_capital": 500.00,
    "open_positions_count": 3,
    "daily_loss": -1500.00,
    "daily_loss_limit": -2000.00,
    "drawdown_percentage": 5.2,
    "current_drawdown_level": "WARNING"
  },
  
  "recommended_action": "WAIT_FOR_CAPITAL",
  "retry_after": "2026-01-10T15:00:00Z",
  "processing_time_ms": 8
}
```

### Error Response (400/500)

```json
{
  "error": "INVALID_TRADE_INTENT",
  "message": "TradeIntent missing required field: suggested_entry_price",
  "request_id": "550e8400-e29b-41d4-a716-446655440001",
  "timestamp": "2026-01-10T14:30:00.250Z"
}
```

---

## 🔗 Phase 4 → Phase 5: OrderRequest Schema

**Note:** This is for Phase 4's consumption and Phase 5's interface. Referenced here for context.

```json
{
  "order_id": "770e8400-e29b-41d4-a716-446655440003",
  "risk_assessment_id": "660e8400-e29b-41d4-a716-446655440002",
  "intent_id": "550e8400-e29b-41d4-a716-446655440001",
  "timestamp": "2026-01-10T14:30:00.500Z",
  
  "symbol": "BTC/USD",
  "exchange": "coinbase",
  "side": "BUY",
  "order_type": "LIMIT",
  
  "quantity": 0.05,
  "price": 50000.00,
  
  "stop_loss": {
    "price": 49000.00,
    "order_type": "STOP_MARKET"
  },
  
  "take_profit": {
    "price": 51500.00,
    "order_type": "LIMIT"
  },
  
  "time_in_force": "GTC",
  "max_hold_duration_seconds": 14400,
  
  "risk_parameters": {
    "max_slippage_bps": 10,
    "urgency": "NORMAL"
  }
}
```

---

## ⏱️ Communication Patterns

### Synchronous (Primary for Phase 3-4)

**Timeline:**
1. Phase 3: Generate TradeIntent (45ms)
2. Phase 3: POST to Phase 4 (∼10-15ms)
3. Phase 4: Process risk (∼8-12ms)
4. Phase 4: Return RiskAssessment (∼5ms)
5. **Total latency: ∼70-80ms**

**Code Pattern:**
```python
async def generate_trade_intent(feature_data: FeatureData) -> TradeIntent:
    # Generate intent (Phase 3)
    intent = await signal_service.generate_signal(feature_data)
    
    # Submit to Phase 4 for risk assessment
    try:
        response = await http_client.post(
            "http://risk-service:8001/api/v1/risk/evaluate",
            json=intent.model_dump(),
            timeout=5.0
        )
        risk_assessment = RiskAssessment(**response.json())
        
        if risk_assessment.status == "APPROVED":
            # Forward to Phase 5
            await forward_to_execution(risk_assessment)
        else:
            # Log rejection
            logger.warning("risk_rejected", reasons=risk_assessment.rejection_reasons)
    
    except asyncio.TimeoutError:
        logger.error("risk_service_timeout", intent_id=intent.intent_id)
        # Don't execute (safe default)
```

### Asynchronous with Webhooks (Optional for Future)

**Timeline:**
1. Phase 3: Generate TradeIntent
2. Phase 3: POST to Phase 4 (fire-and-forget)
3. Phase 3: Continue with other signals
4. Phase 4: Process asynchronously
5. Phase 4: POST callback to Phase 3
6. Phase 3: Handle decision

**Webhook Registration:**
```json
POST /api/v1/strategy/webhooks/register
{
  "event_type": "RISK_DECISION_COMPLETE",
  "webhook_url": "https://strategy-service:8000/api/v1/callbacks/risk-decision",
  "headers": {
    "Authorization": "Bearer <webhook-key>"
  }
}
```

**Webhook Callback:**
```json
POST https://strategy-service:8000/api/v1/callbacks/risk-decision
{
  "event": "RISK_DECISION_COMPLETE",
  "risk_assessment_id": "...",
  "intent_id": "...",
  "status": "APPROVED" | "REJECTED",
  "timestamp": "2026-01-10T14:30:01.000Z"
}
```

---

## 🚨 Error Handling & Resilience

### Timeout Handling

**Phase 3 Waits Max 5 Seconds**

```python
try:
    response = await asyncio.wait_for(
        client.post(...),
        timeout=5.0
    )
except asyncio.TimeoutError:
    logger.error("risk_service_timeout")
    # Safe default: do not execute
    return TradeIntent(
        signal_type=SignalType.NO_TRADE,
        rejection_reasons=["Risk service unavailable"]
    )
```

### Service Down Handling

**Phase 3 Continues Operating**

```python
if risk_service_down:
    # Continue generating TradeIntent
    intent = generate_signal(...)
    
    # Mark as pending risk assessment
    intent.rejection_reasons = ["RISK_SERVICE_UNAVAILABLE"]
    
    # Log for review
    logger.warning("risk_service_down", intent_id=intent.intent_id)
    
    # No trades executed
```

### Retry Logic

**Phase 3 Does NOT Retry**
- Reason: Duplicate risk assessments could cause duplicate orders
- Approach: Fire once, move on
- Monitoring: Alert on repeated failures

---

## 🔍 Monitoring & Observability

### Key Metrics Phase 3 Should Track

```
# Phase 4 availability
phase4_availability_percentage
phase4_latency_p50, p95, p99
phase4_response_status_code{code}
phase4_rejections_by_reason{reason}

# Signal flow
signals_submitted_to_phase4_total
signals_approved_by_phase4_total
signals_rejected_by_phase4_total
```

### Logs Phase 3 Should Emit

```json
{
  "event": "risk_assessment_requested",
  "intent_id": "...",
  "symbol": "BTC/USD",
  "signal_type": "LONG",
  "timestamp": "..."
}

{
  "event": "risk_assessment_approved",
  "intent_id": "...",
  "risk_assessment_id": "...",
  "position_size": 0.05,
  "timestamp": "..."
}

{
  "event": "risk_assessment_rejected",
  "intent_id": "...",
  "reason": "Insufficient capital",
  "timestamp": "..."
}

{
  "event": "risk_service_timeout",
  "intent_id": "...",
  "timeout_ms": 5000,
  "timestamp": "..."
}
```

---

## 🛡️ Security Considerations

### Authentication
- Use mutual TLS or API keys
- Validate signatures on callbacks
- Timeout requests after 30 seconds
- Rate limit by client

### Data Privacy
- Don't log sensitive capital amounts in debug logs
- Encrypt credentials in transit
- Audit all decisions (immutable log)
- Mask PII in error messages

### Attack Prevention
- Input validation on all fields
- Size limits on text fields
- Rate limiting per symbol/exchange
- Circuit breaker on repeated failures

---

## 📋 Service Level Agreement (SLA)

### Phase 3 Responsibilities

| Metric | Target | Actual |
|--------|--------|--------|
| Availability | 99.9% | Monitor |
| Latency p50 | <50ms | ~45ms |
| Latency p99 | <100ms | ~95ms |
| Determinism | 100% | Verified |
| Error rate | <0.1% | Monitor |

### Phase 4 Responsibilities (Expected)

| Metric | Target | Actual |
|--------|--------|--------|
| Availability | 99.9% | Monitor |
| Latency p50 | <50ms | Expected |
| Latency p99 | <100ms | Expected |
| Decision accuracy | 100% | Monitor |
| Rejections | <5% | Monitor |

---

## 🔄 Feedback Loop

### Phase 5 → Phase 4 → Phase 3 (Optional)

**Execution feedback can improve future strategies:**

```
Phase 5: ExecutionReport
{
  "order_id": "...",
  "intent_id": "...",
  "status": "EXECUTED",
  "actual_fill_price": 50005.00,
  "fill_quantity": 0.05,
  "timestamp": "2026-01-10T14:31:00Z"
}

Phase 4: Store execution result
- Match with risk assessment
- Calculate actual PnL
- Update capital balance

Phase 3: (Optional) Query historical results
- GET /api/v1/feedback/signal/{intent_id}
- Receive execution outcome
- Use for strategy backtest/improvement
```

---

## 📞 Integration Checklist

### Before Phase 3 → Phase 4 Integration

- [ ] Phase 4 API endpoint implemented
- [ ] RiskAssessment schema validated
- [ ] Error handling documented
- [ ] Timeout strategy defined (5 seconds)
- [ ] Retry strategy confirmed (no retries)
- [ ] Monitoring/alerting set up
- [ ] Security (TLS/auth) configured
- [ ] Load testing completed (100+ req/s)
- [ ] Integration tests written
- [ ] Deployment procedure documented

### Integration Testing

```bash
# 1. Test successful approval flow
curl -X POST http://localhost:8001/api/v1/risk/evaluate \
  -H "Content-Type: application/json" \
  -d '{...trade_intent...}'
# Expected: 200 OK with APPROVED status

# 2. Test rejection flow
# (Send intent that violates capital limits)
# Expected: 200 OK with REJECTED status

# 3. Test timeout handling
# (Simulate Phase 4 delay > 5s)
# Expected: Phase 3 returns NO_TRADE

# 4. Test continuous signal flow
# (Send 100 signals sequentially)
# Expected: All processed, monitoring metrics show flow
```

---

## 🚀 Deployment Sequence

### Initial Deployment (Phase 3 Only)

1. Deploy Phase 3 standalone
2. Verify signal generation works
3. Confirm all tests pass
4. Monitor metrics for 24 hours
5. Ready for Phase 4 integration

### Phase 3-4 Integration Deployment

1. Phase 4 deployed and operational
2. Phase 3 updated with Phase 4 client
3. Canary deployment (1% of signals to Phase 4)
4. Monitor Phase 4 rejection rates
5. Gradual rollout (10% → 50% → 100%)
6. Full production deployment

### Post-Deployment Monitoring

- Monitor signal rejection rates
- Track Phase 4 latency
- Confirm execution reports flowing back
- Verify cooldown mechanisms
- Monitor capital utilization

---

## ✅ Production Readiness

**Phase 3 ↔ Phase 4 Integration Ready?**

Checklist:
- [ ] Both services deployed
- [ ] Network connectivity verified
- [ ] TLS/authentication working
- [ ] Error handling tested
- [ ] Timeout scenarios tested
- [ ] Performance meets targets
- [ ] Monitoring/alerting active
- [ ] Runbooks documented
- [ ] Rollback procedure ready
- [ ] Team trained

---

**This integration enables deterministic, safe signal generation with risk-aware capital deployment for production cryptocurrency trading.**
