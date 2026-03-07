# Dashboard Service API Documentation

## Overview

The Dashboard Service provides a comprehensive real-time dashboard for traders to view their positions, strategy performance, trade history, and risk metrics. All endpoints require authentication via JWT bearer token.

## Service Architecture

```
Dashboard Service
├── Overview: Balance, PnL, high water mark
├── Positions: Open positions with real-time metrics
├── Strategies: Performance tracking and control
├── Trades: Historical trade analysis
└── Risk: Comprehensive risk monitoring
```

## Authentication

All endpoints require a Bearer token in the `Authorization` header:

```
Authorization: Bearer <JWT_TOKEN>
```

The JWT token should contain:
- `sub`: User ID
- `email`: User email
- `roles`: List of roles (USER, PREMIUM, ADMIN)
- `kyc_verified`: KYC verification status

## API Endpoints

### Dashboard Endpoints

#### GET /api/v1/dashboard/overview

Get dashboard overview with balance and PnL summary.

**Response:**
```json
{
  "total_balance": 100000.00,
  "available_balance": 54500.00,
  "unrealized_pnl": 2500.00,
  "realized_pnl": 1000.00,
  "fees_paid": 300.00,
  "high_water_mark": 50000.00,
  "last_updated": "2024-01-15T14:32:00Z"
}
```

#### GET /api/v1/dashboard/overview/detailed

Get detailed dashboard with all metrics.

**Response:**
```json
{
  "balance": {
    "total": 100000.00,
    "available": 54500.00,
    "locked": 45500.00
  },
  "performance": {
    "unrealized_pnl": 2500.00,
    "realized_pnl": 1000.00,
    "total_pnl": 3500.00,
    "fees_paid": 300.00,
    "high_water_mark": 50000.00,
    "return_percentage": 3.5
  },
  "positions": {
    "total_count": 2,
    "total_unrealized_pnl": 500.00
  },
  "strategies": {
    "active_count": 2,
    "total_pnl": 12500.00
  },
  "risk": {
    "daily_loss_used": 1500.00,
    "daily_loss_limit": 5000.00,
    "risk_level": "MEDIUM"
  }
}
```

### Positions Endpoints

#### GET /api/v1/positions

Get user's open trading positions.

**Query Parameters:**
- `strategy_id` (optional): Filter by strategy

**Response:**
```json
{
  "positions": [
    {
      "symbol": "BTC/USD",
      "side": "LONG",
      "size": 0.5,
      "entry_price": 45000.00,
      "current_price": 46000.00,
      "unrealized_pnl": 500.00,
      "unrealized_pnl_pct": 2.22,
      "strategy_id": "strategy_001",
      "risk_level": "MEDIUM",
      "open_time": "2024-01-15T09:00:00Z"
    }
  ],
  "total_unrealized_pnl": 500.00,
  "total_positions": 1
}
```

#### GET /api/v1/positions/{position_id}

Get specific position details.

#### GET /api/v1/positions/summary/metrics

Get positions summary metrics (counts, PnL, win/loss).

### Strategies Endpoints

#### GET /api/v1/strategies/performance

Get strategy performance metrics.

**Query Parameters:**
- `enabled_only` (optional): Return only enabled strategies (default: false)

**Response:**
```json
{
  "strategies": [
    {
      "strategy_id": "strategy_001",
      "name": "Mean Reversion Bot",
      "enabled": true,
      "allocation_percent": 30.0,
      "total_trades": 156,
      "total_pnl": 12500.00,
      "win_rate": 62.5,
      "sharpe_ratio": 1.85,
      "max_drawdown": -8.5,
      "ai_enabled": true,
      "last_trade": "2024-01-15T14:32:00Z"
    }
  ],
  "total_strategies": 3,
  "enabled_strategies": 2,
  "total_pnl": 21500.00,
  "avg_win_rate": 60.2
}
```

#### GET /api/v1/strategies/{strategy_id}/performance

Get specific strategy performance.

#### POST /api/v1/strategies/{strategy_id}/toggle

Enable or disable a strategy.

**Request:**
```json
{
  "enabled": false
}
```

**Response:**
```json
{
  "strategy_id": "strategy_001",
  "action": "toggle",
  "previous_state": {"enabled": true},
  "new_state": {"enabled": false},
  "timestamp": "2024-01-15T14:32:00Z",
  "event_id": "event_strategy_001_1705334520.5"
}
```

#### POST /api/v1/strategies/{strategy_id}/allocation

Update capital allocation for a strategy.

**Request:**
```json
{
  "allocation_percent": 35.0
}
```

**Response:**
```json
{
  "strategy_id": "strategy_001",
  "action": "allocation",
  "previous_state": {"allocation_percent": 30.0},
  "new_state": {"allocation_percent": 35.0},
  "timestamp": "2024-01-15T14:32:00Z",
  "event_id": "event_strategy_001_1705334520.5"
}
```

#### POST /api/v1/strategies/{strategy_id}/risk-profile

Update risk profile for a strategy.

**Request:**
```json
{
  "risk_level": "HIGH"
}
```

Valid values: `LOW`, `MEDIUM`, `HIGH`

#### POST /api/v1/strategies/{strategy_id}/ai-toggle

Enable or disable AI-powered trading for a strategy.

**Request:**
```json
{
  "ai_enabled": false
}
```

### Trades Endpoints

#### GET /api/v1/trades

Get trade history with pagination and filtering.

**Query Parameters:**
- `skip` (default: 0): Number of records to skip
- `limit` (default: 50, max: 100): Number of records to return
- `strategy_id` (optional): Filter by strategy
- `symbol` (optional): Filter by trading pair (e.g., BTC/USD)
- `status` (optional): Filter by status (OPEN, CLOSED, CANCELLED)
- `start_date` (optional): Filter by start date (ISO format)
- `end_date` (optional): Filter by end date (ISO format)

**Response:**
```json
{
  "trades": [
    {
      "trade_id": "trade_001",
      "symbol": "BTC/USD",
      "side": "LONG",
      "entry_price": 45000.00,
      "exit_price": 46000.00,
      "size": 0.5,
      "pnl": 500.00,
      "strategy_id": "strategy_001",
      "timestamp": "2024-01-15T14:32:00Z",
      "status": "CLOSED"
    }
  ],
  "total": 156,
  "skip": 0,
  "limit": 50,
  "total_pnl": 12500.00,
  "win_rate": 62.82,
  "closed_count": 148,
  "open_count": 8
}
```

#### GET /api/v1/trades/{trade_id}

Get specific trade details.

#### GET /api/v1/trades/summary/daily

Get trade summary by day for last N days.

**Query Parameters:**
- `days` (default: 30, max: 365): Number of days to include

#### GET /api/v1/trades/statistics/monthly

Get monthly trading statistics.

### Risk Endpoints

#### GET /api/v1/risk/metrics

Get comprehensive risk metrics and alerts.

**Response:**
```json
{
  "daily_loss_used": 1500.00,
  "daily_loss_limit": 5000.00,
  "daily_loss_percentage": 30.0,
  "margin_usage_percent": 45.5,
  "leverage": 2.5,
  "leverage_max": 5.0,
  "liquidation_buffer": 15000.00,
  "liquidation_price": 25000.00,
  "risk_level": "MEDIUM",
  "alerts": [
    {
      "severity": "INFO",
      "message": "Daily loss at 30% of limit"
    }
  ]
}
```

#### GET /api/v1/risk/daily-loss

Get daily loss tracking information.

#### GET /api/v1/risk/margin

Get margin and leverage metrics.

#### GET /api/v1/risk/liquidation

Get liquidation risk information.

#### GET /api/v1/risk/exposure

Get market exposure and concentration metrics.

#### GET /api/v1/risk/alerts

Get active risk alerts.

**Query Parameters:**
- `severity` (default: ALL): Filter by severity (INFO, WARNING, CRITICAL, ALL)

## Error Handling

All errors follow standard HTTP status codes:

- `200 OK`: Request successful
- `400 Bad Request`: Invalid request parameters
- `401 Unauthorized`: Missing or invalid authentication
- `403 Forbidden`: Insufficient permissions
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error

Error responses include a `detail` field:

```json
{
  "detail": "Insufficient permissions for view_dashboard"
}
```

## Rate Limiting

Dashboard API is rate-limited per user:
- 1,000 requests per minute for standard users
- 5,000 requests per minute for premium users

Rate limit headers:
- `X-RateLimit-Limit`: Total limit
- `X-RateLimit-Remaining`: Requests remaining
- `X-RateLimit-Reset`: Reset timestamp

## Pagination

List endpoints support pagination with `skip` and `limit` parameters:

```
GET /api/v1/trades?skip=0&limit=50
```

- `skip`: Number of items to skip (default: 0)
- `limit`: Number of items to return (default: 50, max: 100)

## WebSocket (Future)

Real-time updates via WebSocket at `/ws/dashboard/{user_id}`:
- Position updates
- Trade notifications
- Risk alerts
- Strategy state changes

## Service Integration

The Dashboard Service integrates with:

1. **Wallet Service** (`/api/v1/wallet`): Account balance queries
2. **Accounting Service** (`/api/v1/accounting`): PnL calculations
3. **Fee Service** (`/api/v1/fees`): Performance fee data
4. **Strategy Service** (`/api/v1/strategies`): Strategy performance
5. **Execution Service** (`/api/v1/execution`): Position and trade data
6. **Risk Service** (`/api/v1/risk`): Risk metrics

All service calls are cached for 30 seconds to reduce latency.

## Examples

### Get Dashboard Overview

```bash
curl -X GET http://localhost:8007/api/v1/dashboard/overview \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

### Toggle Strategy

```bash
curl -X POST http://localhost:8007/api/v1/strategies/strategy_001/toggle \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." \
  -H "Content-Type: application/json" \
  -d '{"enabled": false}'
```

### Get Trade History

```bash
curl -X GET "http://localhost:8007/api/v1/trades?skip=0&limit=50&status=CLOSED" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

### Get Risk Metrics

```bash
curl -X GET http://localhost:8007/api/v1/risk/metrics \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

## Testing

Start the dashboard service:

```bash
python run.py
```

Access API documentation at: `http://localhost:8007/docs`

## Deployment

### Docker

```bash
docker build -t dashboard-service .
docker run -p 8007:8007 \
  -e DATABASE_URL=postgresql://user:pass@db:5432/trader \
  -e JWT_SECRET=your-secret \
  dashboard-service
```

### Kubernetes

See `k8s-deployment.yaml` for Kubernetes configuration.

## Notes

- All timestamps are in UTC (ISO 8601 format)
- All monetary values in USD
- Position sizes in base asset (BTC, ETH, etc.)
- All PnL calculations include fees
