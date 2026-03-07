# Dashboard Service

Real-time trading dashboard with position tracking, strategy performance, trade history, and comprehensive risk metrics.

## Overview

The Dashboard Service provides traders with a complete view of their trading activity, strategy performance, and risk exposure. It aggregates data from multiple backend services and presents it through a unified API.

**Key Features:**
- Real-time balance and PnL tracking
- Open positions with unrealized PnL
- Strategy performance metrics (Sharpe ratio, win rate, drawdown)
- Complete trade history with filtering and pagination
- Comprehensive risk monitoring (daily loss, margin, liquidation)
- Strategy control (enable/disable, allocation, risk profile, AI toggle)
- Role-based access control (USER, PREMIUM, ADMIN)
- Immutable audit logging
- Production-grade performance and reliability

## Architecture

```
┌─────────────────────────────────────────────┐
│          Frontend (Next.js)                 │
└────────────────┬────────────────────────────┘
                 │
              JWT Bearer
                 │
┌────────────────▼────────────────────────────┐
│      Dashboard Service (FastAPI)            │
├─────────────────────────────────────────────┤
│ • Authentication & Authorization (JWT)      │
│ • RBAC Enforcement (USER/PREMIUM/ADMIN)     │
│ • Service aggregation & caching             │
│ • Event emission for mutations              │
└────────────────┬────────────────────────────┘
                 │
    ┌────────────┼────────────┬──────────┐
    │            │            │          │
    ▼            ▼            ▼          ▼
Wallet Svc   Accounting Svc  Fee Svc   Risk Svc
 [Balance]   [PnL Calc]   [Fees/HWM]  [Limits]
    │            │            │          │
    └────────────┼────────────┴──────────┘
                 │
          PostgreSQL Database
          [Event Store]
```

## Installation

### Prerequisites

- Python 3.13+
- PostgreSQL 14+
- pip or poetry

### Setup

1. **Clone repository and navigate to dashboard service:**

```bash
cd services/dashboard_service
```

2. **Create virtual environment:**

```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**

```bash
pip install -r requirements.txt
```

4. **Configure environment:**

```bash
cp .env.example .env
# Edit .env with your configuration
```

5. **Run service:**

```bash
python run.py
```

Service will start at `http://localhost:8007`

## Configuration

Edit `.env` file:

```env
# Server
SERVER_HOST=0.0.0.0
SERVER_PORT=8007

# Database
DATABASE_URL=postgresql://user:password@localhost:5432/ai_trader

# Authentication
JWT_SECRET=your-super-secret-key

# Service Discovery
WALLET_SERVICE_URL=http://localhost:8001
ACCOUNTING_SERVICE_URL=http://localhost:8002
FEE_SERVICE_URL=http://localhost:8003
STRATEGY_SERVICE_URL=http://localhost:8004
EXECUTION_SERVICE_URL=http://localhost:8005
RISK_SERVICE_URL=http://localhost:8006

# Frontend
FRONTEND_URL=http://localhost:3000
```

## API Endpoints

### Dashboard

- `GET /api/v1/dashboard/overview` - Balance and PnL summary
- `GET /api/v1/dashboard/overview/detailed` - Comprehensive metrics

### Positions

- `GET /api/v1/positions` - List open positions
- `GET /api/v1/positions/{position_id}` - Position details
- `GET /api/v1/positions/summary/metrics` - Position summary

### Strategies

- `GET /api/v1/strategies/performance` - Strategy performance
- `GET /api/v1/strategies/{strategy_id}/performance` - Single strategy
- `POST /api/v1/strategies/{strategy_id}/toggle` - Enable/disable
- `POST /api/v1/strategies/{strategy_id}/allocation` - Update allocation
- `POST /api/v1/strategies/{strategy_id}/risk-profile` - Update risk
- `POST /api/v1/strategies/{strategy_id}/ai-toggle` - AI enable/disable

### Trades

- `GET /api/v1/trades` - Trade history (paginated)
- `GET /api/v1/trades/{trade_id}` - Trade details
- `GET /api/v1/trades/summary/daily` - Daily summary
- `GET /api/v1/trades/statistics/monthly` - Monthly statistics

### Risk

- `GET /api/v1/risk/metrics` - Comprehensive risk metrics
- `GET /api/v1/risk/daily-loss` - Daily loss tracking
- `GET /api/v1/risk/margin` - Margin and leverage
- `GET /api/v1/risk/liquidation` - Liquidation info
- `GET /api/v1/risk/exposure` - Market exposure
- `GET /api/v1/risk/alerts` - Active alerts

## Authentication

All endpoints require JWT Bearer token:

```
Authorization: Bearer <JWT_TOKEN>
```

## Usage Examples

### Get Dashboard Overview

```bash
curl -X GET http://localhost:8007/api/v1/dashboard/overview \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Get Open Positions

```bash
curl -X GET http://localhost:8007/api/v1/positions \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Get Strategy Performance

```bash
curl -X GET http://localhost:8007/api/v1/strategies/performance \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Toggle Strategy (Disable)

```bash
curl -X POST http://localhost:8007/api/v1/strategies/strategy_001/toggle \
  -H "Authorization: Bearer YOUR_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"enabled": false}'
```

### Get Trade History

```bash
curl -X GET "http://localhost:8007/api/v1/trades?skip=0&limit=50&status=CLOSED" \
  -H "Authorization: Bearer YOUR_TOKEN"
```

### Get Risk Metrics

```bash
curl -X GET http://localhost:8007/api/v1/risk/metrics \
  -H "Authorization: Bearer YOUR_TOKEN"
```

## Interactive API Documentation

Start service and visit:
- **Swagger UI**: http://localhost:8007/docs
- **ReDoc**: http://localhost:8007/redoc

## Health Checks

- `GET /health` - Service health status
- `GET /ready` - Service readiness (all dependencies)

## Service Integration

Dashboard service aggregates data from:

| Service | URL | Purpose |
|---------|-----|---------|
| Wallet Service | http://localhost:8001 | Balance queries |
| Accounting Service | http://localhost:8002 | PnL calculations |
| Fee Service | http://localhost:8003 | Performance fees |
| Strategy Service | http://localhost:8004 | Strategy metrics |
| Execution Service | http://localhost:8005 | Positions & trades |
| Risk Service | http://localhost:8006 | Risk limits & metrics |

## Role-Based Access Control

| Role | Permissions |
|------|------------|
| USER | view_dashboard, view_positions, view_strategies, view_trades, view_risk, control_strategies |
| PREMIUM | All USER permissions + advanced_analytics, export_data |
| ADMIN | All permissions + manage_users, manage_risk_limits |

## Testing

### Unit Tests

```bash
pytest tests/unit -v
```

### Integration Tests

```bash
pytest tests/integration -v
```

### Load Testing

```bash
locust -f tests/load_test.py
```

## Performance

- Response time: <100ms for dashboard overview
- Position queries: <200ms
- Trade history pagination: <500ms (50 items)
- Caching: 30-second TTL for service calls
- Database indexes on: user_id, strategy_id, timestamps

## Error Handling

All errors return standard HTTP status codes with detail messages:

```json
{
  "detail": "Insufficient permissions for view_dashboard"
}
```

Error codes:
- `200 OK` - Success
- `400 Bad Request` - Invalid parameters
- `401 Unauthorized` - Missing/invalid auth
- `403 Forbidden` - Insufficient permissions
- `404 Not Found` - Resource not found
- `500 Internal Server Error` - Server error

## Deployment

### Docker

```bash
# Build image
docker build -t dashboard-service .

# Run container
docker run -p 8007:8007 \
  -e DATABASE_URL=postgresql://user:pass@db/ai_trader \
  -e JWT_SECRET=your-secret \
  dashboard-service:latest
```

### Docker Compose

```bash
docker-compose up dashboard-service
```

### Kubernetes

```bash
kubectl apply -f k8s/deployment.yaml
```

## Monitoring

### Metrics

- Request rate (requests/sec)
- Response time (p50, p95, p99)
- Error rate (errors/sec)
- Service call latencies
- Database query time

### Logging

Logs to stdout in JSON format for easy parsing:

```
{"timestamp": "2024-01-15T14:32:00Z", "level": "INFO", "service": "dashboard", "message": "..."}
```

## Security

- JWT bearer token authentication
- RBAC enforcement on every endpoint
- CORS configuration for frontend
- Input validation (size limits, type checking)
- SQL injection prevention via ORM
- Rate limiting (1000 req/min for users)
- Immutable audit logging

## Debugging

### Enable debug logging

```env
LOG_LEVEL=DEBUG
```

### Check service connectivity

```bash
curl http://localhost:8007/ready
```

### View API documentation

```
http://localhost:8007/docs
```

## Contributing

1. Create feature branch
2. Add tests for new functionality
3. Ensure all tests pass
4. Submit pull request

## License

Proprietary - All Rights Reserved

## Support

For issues or questions:
1. Check API documentation: http://localhost:8007/docs
2. Review service logs: `docker logs dashboard-service`
3. Check health endpoint: `curl http://localhost:8007/health`
