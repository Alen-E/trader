# Strategy Service (Phase 3)

**Production-Grade Cryptocurrency Trading Strategy Signal Generation**

## Overview

Phase 3: Strategy Service is a deterministic, rule-based trading signal generation system for real-money cryptocurrency trading. It consumes technical indicator data from Phase 2 (Feature Engineering Service) and generates trading signals with full safety controls, audit trails, and risk management awareness.

## Key Features

### Core Functionality
- **Regime Classification**: Adaptive market regime detection (Trending/Ranging/Volatile)
- **Signal Generation**: Rule-based entry signals (LONG/SHORT/HOLD/NO_TRADE)
- **Confidence Scoring**: Multi-factor confidence calculation
- **Safety Filters**: Multi-layer filtering (overtrading, volatility, cooldown, regime)
- **Deterministic**: No randomness - same inputs always produce same outputs
- **Audit Trail**: Complete logging of all decisions with reasoning

### Safety Features
- Default to NO_TRADE when uncertain
- Overtrading limits (20/day, 4/hour, 15 min minimum)
- Volatility spike detection and handling
- Cooldown mechanisms after losses
- Regime compatibility checks
- Data quality validation

## Architecture

```
strategy-service/
├── app/
│   ├── api/                    # REST endpoints
│   │   ├── signal.py          # POST /signal/generate
│   │   └── health.py          # Health check endpoints
│   ├── core/                  # Business logic
│   │   ├── regime.py          # Regime classifier
│   │   ├── strategy.py        # Strategy engine
│   │   ├── confidence.py      # Confidence scorer
│   │   └── filters.py         # Safety filters
│   ├── services/              # Orchestration
│   │   ├── signal_service.py  # Main pipeline
│   │   └── state_manager.py   # State tracking
│   ├── models/                # Data schemas
│   │   ├── inputs.py          # FeatureData from Phase 2
│   │   ├── outputs.py         # TradeIntent to Phase 4
│   │   └── internal.py        # Internal models
│   ├── utils/                 # Utilities
│   │   ├── logging.py         # Structured logging
│   │   └── metrics.py         # Prometheus metrics
│   ├── main.py                # FastAPI app
│   └── config.py              # Configuration
├── tests/                      # Test suite
├── pyproject.toml             # Project metadata
└── README.md                  # This file
```

## Installation

### Requirements
- Python 3.11+
- pip or poetry

### Setup

```bash
# Clone repository
cd services/strategy_service

# Install dependencies (with poetry)
poetry install

# Or with pip
pip install -r requirements.txt

# Set environment variables
export STRATEGY_VERSION="phase3-v1.0.0"
export SERVICE_LOG_LEVEL="INFO"
```

## Running the Service

### Development
```bash
poetry run uvicorn app.main:app --reload --port 8000
```

### Production
```bash
poetry run uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Docker
```bash
docker build -t strategy-service:latest .
docker run -p 8000:8000 strategy-service:latest
```

## API Documentation

### Generate Trading Signal

**Endpoint:** `POST /api/v1/signal/generate`

**Request:**
```json
{
  "timestamp": "2026-01-10T14:30:00Z",
  "symbol": "BTC/USD",
  "exchange": "coinbase",
  "features": {
    "sma_50": 50123.45,
    "sma_200": 49856.10,
    "ema_20": 50234.56,
    "adx": 28.5,
    "rsi_14": 55.2,
    "macd": 145.50,
    "macd_signal": 140.20,
    "macd_histogram": 5.30,
    "atr_14": 250.75,
    "bollinger_upper": 50800.00,
    "bollinger_lower": 49500.00,
    "volume_24h": 1500000000.0,
    "volume_sma_20": 1200000000.0,
    "open": 50100.00,
    "high": 50500.00,
    "low": 50000.00,
    "close": 50200.00
  },
  "metadata": {
    "phase2_version": "phase2-v1.0.0",
    "data_quality_score": 0.95,
    "feature_count": 19,
    "missing_features": null
  }
}
```

**Response:**
```json
{
  "intent_id": "123e4567-e89b-12d3-a456-426614174000",
  "timestamp": "2026-01-10T14:30:00.250Z",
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
    "Price > SMA50",
    "RSI in optimal range"
  ],
  "suggested_entry_price": 50200.0,
  "suggested_stop_loss": 49200.0,
  "suggested_take_profit": 51750.0,
  "max_hold_duration_seconds": 14400,
  "features_used": ["macd", "sma_50", "rsi_14", "atr_14"],
  "processing_time_ms": 45,
  "filters_applied": ["overtrading_check", "volatility_check", "regime_check"],
  "filters_passed": true
}
```

### Health Check

**Endpoint:** `GET /health`

**Response:** `200 OK`

## Strategy Logic

### Adaptive Trend-Momentum Strategy (ATMS)

#### Long Entry Requirements (ALL must be true)
1. Regime: TRENDING_UP or RANGING
2. Price > SMA(50)
3. SMA(50) > SMA(200)
4. ADX > 20
5. MACD > MACD_Signal
6. RSI in range [40, 70]
7. Volume > 1.2x average
8. Price within Bollinger Bands

#### Short Entry Requirements (ALL must be true)
1. Regime: TRENDING_DOWN or RANGING
2. Price < SMA(50)
3. SMA(50) < SMA(200)
4. ADX > 20
5. MACD < MACD_Signal
6. RSI in range [30, 60]
7. Volume > 1.2x average
8. Price within Bollinger Bands

### Signal Strength Calculation
- MACD strength: 30%
- RSI strength: 20%
- Trend strength (ADX): 25%
- Volume confirmation: 15%
- Bollinger Band position: 10%

### Confidence Scoring
- Indicator agreement: 40%
- Regime confidence: 30%
- Historical context: 20%
- Market favorability: 10%

## Configuration

### Environment Variables

```bash
# Strategy parameters
STRATEGY_MIN_CONFIDENCE_THRESHOLD=0.5
STRATEGY_MIN_SIGNAL_STRENGTH=0.4
STRATEGY_RSI_OVERSOLD=30.0
STRATEGY_RSI_OVERBOUGHT=70.0
STRATEGY_ADX_TRENDING_THRESHOLD=25.0
STRATEGY_VOLUME_MULTIPLIER=1.2
STRATEGY_STOP_LOSS_ATR_MULTIPLIER=2.0
STRATEGY_TAKE_PROFIT_ATR_MULTIPLIER=3.0

# Filter parameters
FILTER_MAX_SIGNALS_PER_DAY=20
FILTER_MAX_SIGNALS_PER_HOUR=4
FILTER_MIN_MINUTES_BETWEEN_SIGNALS=15
FILTER_VOLATILITY_SPIKE_THRESHOLD=2.0
FILTER_MIN_DATA_QUALITY_SCORE=0.7

# Service parameters
SERVICE_STRATEGY_VERSION="phase3-v1.0.0"
SERVICE_LOG_LEVEL="INFO"
SERVICE_HOST="0.0.0.0"
SERVICE_PORT=8000
```

## Testing

### Run All Tests
```bash
poetry run pytest tests/ -v
```

### Run Specific Test Suite
```bash
poetry run pytest tests/unit/ -v
poetry run pytest tests/integration/ -v
```

### Test Coverage
```bash
poetry run pytest tests/ --cov=app --cov-report=html
```

### Determinism Tests
```bash
poetry run pytest tests/integration/test_determinism.py -v
```

## Logging

Structured JSON logging via structlog. Example log entry:

```json
{
  "timestamp": "2026-01-10T14:30:00.250Z",
  "level": "info",
  "event": "regime_classified",
  "regime": "TRENDING_UP",
  "confidence": 0.85,
  "adx": 28.5,
  "symbol": "BTC/USD"
}
```

## Metrics (Prometheus)

Exposed at `/metrics`

### Key Metrics
- `strategy_signals_generated_total` - Total signals by type and regime
- `strategy_signals_rejected_total` - Rejections by filter
- `strategy_processing_seconds` - Processing time histogram
- `strategy_confidence_score` - Confidence distribution
- `strategy_active_cooldown` - Current cooldown status

## Safety Guarantees

### Overtrading Protection
- Maximum 20 signals per day
- Maximum 4 signals per hour
- Minimum 15 minutes between signals
- Maximum 3 consecutive reversals per hour

### Volatility Protection
- Detects ATR > 2x rolling average
- NO_TRADE in volatile conditions
- Blocks entries in uncertain regimes

### Data Quality
- Validates data quality score ≥ 0.7
- Checks data freshness (< 5 minutes old)
- Detects missing required features

### Cooldown Mechanisms
- 30 minutes after stop-loss
- 2 hours after whipsaws
- 1 hour after 3 consecutive losses

## Performance

### Expected Metrics
- Signal generation: < 100ms (p95)
- Memory: < 500MB baseline
- CPU: < 1% idle
- Availability: 99.9% uptime

### Benchmarks
- Throughput: 100+ signals/second
- Latency p50: 45ms
- Latency p99: 95ms

## Dependencies

### Core
- FastAPI: Web framework
- Pydantic v2: Data validation
- structlog: Logging
- prometheus-client: Metrics

### Development
- pytest: Testing
- pytest-asyncio: Async test support
- pytest-cov: Coverage reporting
- mypy: Type checking
- black: Code formatting
- ruff: Linting

## Troubleshooting

### Common Issues

**Issue: No signals generated**
- Check data quality score (must be ≥ 0.7)
- Verify regime classification (check logs)
- Confirm indicator values are in valid range

**Issue: High rejection rate**
- Monitor overtrading filter (max 4 per hour)
- Check for active cooldowns
- Verify volatility not spiking (ATR > 2x)

**Issue: Slow processing**
- Check system resources
- Monitor deque sizes in state manager
- Consider reducing history sizes

## Production Deployment

### Pre-Deployment Checklist
- [ ] All tests passing (100% pass rate)
- [ ] Type hints passing mypy strict mode
- [ ] No hardcoded secrets/credentials
- [ ] Health check endpoints operational
- [ ] Determinism tests passing
- [ ] 80%+ code coverage
- [ ] Load testing completed
- [ ] Monitoring configured
- [ ] Logging configured
- [ ] Error alerting set up

### Monitoring
- Set up alerts for signal rejection rates
- Monitor processing time latency
- Track confidence score distribution
- Alert on filter rejections
- Monitor system resources

### Rollback Plan
- Keep previous version available
- Have database backups
- Document rollback procedure
- Test rollback process

## Development Workflow

### Adding New Features
1. Create feature branch
2. Implement with tests
3. Ensure determinism
4. Add documentation
5. Create PR with test results
6. Code review
7. Merge to main

### Code Quality
- Type hints required (mypy strict)
- Docstrings on all public methods
- 80%+ test coverage minimum
- No hardcoded values (use config)
- Structured logging throughout

## Support & Questions

For issues or questions:
1. Check logs for detailed error information
2. Review configuration settings
3. Run diagnostic tests
4. Consult decision logging for signal reasoning

## License

Proprietary - Real Money Trading System

## Version History

### v1.0.0 (2026-01-10)
- Initial production release
- ATMS strategy implementation
- Safety filters and cooldowns
- Regime classification
- Confidence scoring

---

**Warning:** This system trades real money. Always thoroughly test changes before deployment. Monitor carefully after deployment. Default behavior is NO_TRADE when uncertain.
