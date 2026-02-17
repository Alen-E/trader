# Feature Service - Production Architecture Documentation

## Overview

The **Feature Service** is a production-grade crypto feature engineering microservice that computes 40+ indicators for quant research, backtesting, and live trading.

**Version:** 2.0  
**Status:** Production Ready  
**Python:** 3.11+  
**License:** Proprietary

---

## Architecture

### Core Components

#### 1. **FeatureConfig** (`app/config.py`)
Centralized, immutable configuration with validation.

**Responsibilities:**
- Centralize all indicator parameters
- Validate configuration on instantiation
- Support multi-timeframe (future-proof)
- Enable config-driven feature generation

**Key Parameters:**
```python
- EMA periods: [8, 21, 50, 200]
- RSI period: 14
- ATR period: 14
- Bollinger Bands: period=20, std=2.0
- Volume MA: 20 periods
- Support/Resistance: 20-period rolling
- Feature version: "2.0"
```

**Validation Rules:**
- All periods must be positive
- `min_rows >= 50` for statistical reliability
- Bollinger std > 0
- MACD slow > MACD fast
- EMA periods ordered for consistency

---

#### 2. **DataQualityChecker** (`app/quality.py`)
Production data audit layer for safety-critical systems.

**Checks Performed:**
1. **Timestamp Monotonicity** - Ensures ascending order
2. **Timestamp Gaps** - Alerts on gaps > 3× median interval
3. **Duplicate Timestamps** - Rejects duplicate candles
4. **Price Validation** - No zero or negative OHLC prices
5. **Volume Validation** - No zero or negative volume
6. **Extreme Moves** - Detects moves > 50% (crypto-adjusted)
7. **Missing Values** - Checks for NaN in required columns

**Logging Levels:**
- `INFO` - All checks passed
- `WARNING` - Non-critical issues detected
- `ERROR` - Data unusable, raises exception

**Example Issue Report:**
```python
{
    "timestamp_monotonicity": 0,
    "timestamp_gaps": 2,
    "duplicate_timestamps": 0,
    "non_positive_prices": 0,
    "non_positive_volume": 3,
    "extreme_price_moves": 1,
    "missing_values": 0,
    "total_rows": 1000
}
```

---

#### 3. **FeatureEngineer** (`app/engineer.py`)
Main vectorized computation engine (40+ indicators).

**Indicators Computed:**

##### Trend Indicators (7 features)
- **EMA** (8, 21, 50, 200): Exponential Moving Averages
- **EMA Crosses**: 8>21, 21>50, 50>200 (binary signals)
- **Price vs EMA 200**: Binary trend confirmation
- **EMA Spreads**: Distance between EMA levels

##### Momentum Indicators (8 features)
- **RSI (14)**: Relative Strength Index [0, 100]
- **Stochastic RSI**: Normalized RSI with K and D lines
- **ROC (12)**: Rate of Change %
- **MACD (12/26/9)**: MACD, Signal, Histogram

##### Volatility Indicators (7 features)
- **ATR**: Absolute True Range + % of close
- **Bollinger Bands**: Upper, Lower, Middle, Width, Position (0-100)
- **Historical Volatility**: 30-day annualized %

##### Volume Indicators (5 features)
- **Volume MA**: Moving average ratio
- **OBV**: On-Balance Volume + MA
- **VWAP**: Volume-Weighted Average Price + spread

##### Price Action (9 features)
- **Returns**: Simple and log returns
- **Candle Anatomy**: Body size, Upper/lower wicks, Wick ratio
- **Range**: Absolute and percentage
- **Support/Resistance**: 20-period rolling, distances

**Output:**
```python
DataFrame with columns:
- All input OHLCV
- 40+ computed features
- All rows have NO NaN values
- Ready for ML / backtesting
```

**Computation Flow:**
1. **Validate** input data (columns, dtypes, min rows)
2. **Prepare** data (sort, deduplicate)
3. **Compute** all indicators (vectorized)
4. **Clean** (drop NaN warm-up rows)
5. **Return** (features + metadata)

**Example Usage:**
```python
from app.config import FeatureConfig
from app.engineer import FeatureEngineer
import pandas as pd

config = FeatureConfig()
engineer = FeatureEngineer(config)

# Load OHLCV data
df = pd.read_csv("candles.csv")

# Compute features
features_df, metadata = engineer.add_features(df)

print(f"Input: {metadata['input_rows']} rows")
print(f"Output: {metadata['output_rows']} rows")
print(f"Dropped: {metadata['warm_up_dropped']} rows (warm-up)")
print(f"Features: {metadata['feature_count']} columns")
```

---

#### 4. **IncrementalFeatureUpdater** (`app/incremental.py`)
O(1) live updates for real-time trading.

**Key Features:**
- Maintains rolling EMA state for O(1) updates
- Keeps recent candles for rolling window calculations
- No full recomputation needed
- Thread-safe (single-threaded updates)

**State Maintained:**
```python
{
    "ema_8": float,
    "ema_21": float,
    "ema_50": float,
    "ema_200": float,
    "atr": float,
    "recent_data": pd.DataFrame (last 20 candles)
}
```

**Example Usage - Live Trading:**
```python
from app.incremental import IncrementalFeatureUpdater

# Initialize with warmup data
updater = IncrementalFeatureUpdater(config, features_df)

# New candle arrives
new_candle = {
    "open_time": 1700000000,
    "open": 45000,
    "high": 45500,
    "low": 44500,
    "close": 45250,
    "volume": 1000
}

# O(1) update
features = updater.update(new_candle)

print(f"New EMA 8: {features['ema_8']}")
print(f"New RSI: {features['rsi']}")
print(f"New ATR: {features['atr']}")
```

---

### API Layer

#### Endpoints

**GET /features**
- Fetches candles from Data Service
- Computes all indicators
- Returns complete feature set with metadata
- Status: `200 OK` or `500 ERROR`

**Request:** None (reads from Data Service)

**Response:** `FeaturesResponse`
```json
{
  "metadata": {
    "feature_version": "2.0",
    "input_rows": 1000,
    "output_rows": 950,
    "warm_up_dropped": 50,
    "feature_count": 50,
    "generated_at": "2025-01-10T12:00:00",
    "quality_report": { ... }
  },
  "features": [
    {
      "open_time": 1700000000,
      "open": 45000,
      "close": 45250,
      "ema_8": 45100,
      "rsi": 65.2,
      "atr": 250.5,
      ...
    }
  ]
}
```

**GET /health**
- Service health status
- Checks Data Service connectivity

**Response:** `HealthStatus`
```json
{
  "status": "healthy",
  "version": "2.0",
  "timestamp": "2025-01-10T12:00:00"
}
```

**GET /metrics**
- Aggregated service statistics
- Success rates, execution times

**Response:**
```json
{
  "total_requests": 1000,
  "successful_requests": 998,
  "failed_requests": 2,
  "success_rate_percent": 99.8,
  "average_execution_time_ms": 245.3,
  "last_error": null,
  "last_error_time": null
}
```

**GET /version**
```json
{
  "service": "feature_service",
  "version": "2.0",
  "feature_schema_version": "2.0"
}
```

---

## Look-Ahead Bias Protection

**Critical for Backtesting Safety**

All indicators use **past data only**:

✅ **Correct (past data):**
```python
# EMA uses all prior closes
ema = close.ewm(span=20, adjust=False).mean()

# Support uses prior lows only
support = low.rolling(20).min()

# Bollinger Bands use prior closes
bb = close.rolling(20).mean()
```

❌ **Incorrect (future data):**
```python
# WRONG: Uses future bar
ema = close.ewm(span=20, adjust=True).mean()  # adjust=True looks ahead

# WRONG: Uses future bars
support = low.shift(-1).rolling(20).min()  # shift(-1) goes forward

# WRONG: Looks at tomorrow's high
stop_loss = high.shift(-1) * 0.95
```

**Testing:** See `test_no_lookahead.py` for exhaustive checks.

---

## Configuration Management

### Loading Configuration

**From YAML:**
```python
from app.config import FeatureConfig
import yaml

with open("config.yaml") as f:
    config_dict = yaml.safe_load(f)["feature_extraction"]
    config = FeatureConfig.from_dict(config_dict)
```

**From JSON:**
```python
import json

with open("config.json") as f:
    config_dict = json.load(f)
    config = FeatureConfig.from_dict(config_dict)
```

**Programmatically:**
```python
config = FeatureConfig(
    ema_periods=[8, 21, 50, 200],
    rsi_period=14,
    atr_period=14,
    min_rows=100
)
```

### CLI Usage

**Generate features with config:**
```bash
python -m app.cli generate \
  --config config.yaml \
  --input candles.csv \
  --output features.csv
```

**Validate config:**
```bash
python -m app.cli validate-config --config config.yaml
```

---

## Performance Characteristics

### Computational Complexity

| Operation | Complexity | Time (1K candles) |
|-----------|-----------|-------------------|
| Validation | O(n) | ~1ms |
| Quality Checks | O(n) | ~2ms |
| EMA Computation | O(n) | ~5ms |
| RSI Computation | O(n) | ~3ms |
| All Indicators | O(n) | ~50ms |
| Total | O(n) | ~60ms |

### Memory Usage

- Input: 1K candles × 6 fields = ~50 KB
- Output: 1K rows × 50 features = ~400 KB
- Metadata: ~10 KB
- **Total:** ~500 KB per request

---

## Error Handling

### Exception Hierarchy

```
Exception
├── ValueError              # Invalid data or config
│   ├── Data validation failures
│   ├── Missing columns
│   ├── Insufficient rows
│   └── Config validation errors
├── RuntimeError            # Data service unavailable
└── [Other]                 # Unexpected errors
```

### Recovery Strategy

1. **Validation Errors** (400): Fix data or config, retry
2. **Service Errors** (503): Wait and retry (exponential backoff)
3. **Server Errors** (500): Check logs, contact support

---

## Testing

### Test Coverage

**Unit Tests** (`test_features.py`):
- Configuration validation
- Data quality checks
- Indicator correctness
- Incremental updates
- Warm-up logic
- Error conditions

**Integration Tests:**
- API endpoints
- Data Service connectivity
- End-to-end feature generation

**Run Tests:**
```bash
# All tests
pytest tests/

# With coverage
pytest tests/ --cov=app --cov-report=html

# Specific test class
pytest tests/test_features.py::TestFeatureEngineer -v
```

---

## Deployment

### Docker

```bash
# Build
docker build -t feature-service:2.0 .

# Run
docker run -p 8000:8000 \
  --env DATA_SERVICE_URL=http://data_service:8000 \
  feature-service:2.0
```

### Docker Compose

```yaml
feature_service:
  image: feature-service:2.0
  ports:
    - "8000:8000"
  environment:
    - DATA_SERVICE_URL=http://data_service:8000
  depends_on:
    - data_service
```

---

## Monitoring & Observability

### Structured Logging

**Feature Generation:**
```
Features generated: input_rows=1000 output_rows=950 
  warm_up_dropped=50 quality_issues=2 features=50
```

**Data Quality:**
```
Data quality issue: timestamp_gaps=2
Data quality issue: extreme_price_moves=1
```

**Performance:**
```
Feature generation metrics: input=1000 output=950 
  dropped=50 features=50 time=62.3ms
```

### Health Checks

- `/health` - Service readiness
- `/metrics` - Success rates, avg execution time
- Logs - Detailed operation tracking

---

## Multi-Symbol / Multi-Timeframe (Roadmap)

### Current Support
- ✅ Single symbol at a time
- ✅ Single timeframe (1m)

### Future Enhancements
- Multi-symbol batch processing
- Multi-timeframe aggregation
- Caching layer for efficiency
- Feature store integration

---

## Production Checklist

- [x] Input validation and error handling
- [x] Data quality checks
- [x] No look-ahead bias
- [x] Comprehensive logging
- [x] Performance optimized (vectorized)
- [x] Production config management
- [x] Unit tests (50+ test cases)
- [x] API documentation
- [x] Health checks and metrics
- [x] Pinned dependencies
- [x] Docker support
- [x] Feature versioning

---

## References

### Indicator Definitions

- **EMA**: Exponential Moving Average (smoothing factor α = 2/(N+1))
- **RSI**: Relative Strength Index = 100 - (100 / (1 + RS))
- **ATR**: Average True Range = mean(max(H-L, |H-Cp|, |L-Cp|))
- **MACD**: 12-EMA - 26-EMA, with 9-EMA signal
- **Bollinger Bands**: MA ± 2σ (20-period SMA, 2 std devs)
- **Historical Volatility**: √(variance of log-returns) × √365
- **OBV**: Cumulative volume, +vol on up days, -vol on down days
- **VWAP**: Σ(Volume × TP) / Σ(Volume) where TP = (H+L+C)/3

### Further Reading

- Investopedia Indicators
- "Technical Analysis from A to Z" - Jack Schwager
- "Algorithmic Trading" - Narang

---

## Support & Maintenance

**Issues:** Report via GitHub Issues  
**Documentation:** See README.md and API docs (/docs)  
**Maintenance Window:** Weekly updates on Mondays 2-4 AM UTC

---

**Last Updated:** 2025-01-10  
**Maintained By:** Quantitative Trading Platform Team
