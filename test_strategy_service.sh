#!/bin/bash
# Strategy Service Testing with curl
# Save as: test_strategy_service.sh
# Usage: bash test_strategy_service.sh

BASE_URL="http://localhost:8000"

echo "======================================================================"
echo "STRATEGY SERVICE - CURL TEST EXAMPLES"
echo "======================================================================"

# Test 1: Health Check
echo -e "\n[1] Basic Health Check"
echo "Command: curl $BASE_URL/health"
curl -s $BASE_URL/health | jq .

# Test 2: Kubernetes Health Check
echo -e "\n\n[2] Kubernetes Health Probe"
echo "Command: curl $BASE_URL/healthz"
curl -s $BASE_URL/healthz | jq .

# Test 3: Signal Service Status
echo -e "\n\n[3] Signal Service Status"
echo "Command: curl $BASE_URL/api/v1/signal/status"
curl -s $BASE_URL/api/v1/signal/status | jq .

# Test 4: Generate LONG Signal (Bullish Market)
echo -e "\n\n[4] Generate LONG Signal (Bullish Market)"
echo "Command: curl -X POST $BASE_URL/api/v1/signal/generate -H 'Content-Type: application/json' -d '...'"

BULLISH_PAYLOAD='{
  "timestamp": "2026-01-12T10:30:00Z",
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
    "low": 49500.00,
    "close": 50300.00,
    "support_level": 49000.00,
    "resistance_level": 51500.00
  },
  "metadata": {
    "phase2_version": "phase2-v1.0.0",
    "data_quality_score": 0.95,
    "feature_count": 19,
    "missing_features": null
  }
}'

curl -s -X POST "$BASE_URL/api/v1/signal/generate" \
  -H "Content-Type: application/json" \
  -d "$BULLISH_PAYLOAD" | jq .

# Test 5: Generate SHORT Signal (Bearish Market)
echo -e "\n\n[5] Generate SHORT Signal (Bearish Market)"
echo "Command: curl -X POST $BASE_URL/api/v1/signal/generate -H 'Content-Type: application/json' -d '...'"

BEARISH_PAYLOAD='{
  "timestamp": "2026-01-12T10:30:00Z",
  "symbol": "ETH/USD",
  "exchange": "coinbase",
  "features": {
    "sma_50": 2000.00,
    "sma_200": 2100.00,
    "ema_20": 1950.00,
    "adx": 32.0,
    "rsi_14": 38.0,
    "macd": -120.0,
    "macd_signal": -110.0,
    "macd_histogram": -10.0,
    "atr_14": 150.0,
    "bollinger_upper": 2120.00,
    "bollinger_lower": 1980.00,
    "volume_24h": 800000000.0,
    "volume_sma_20": 750000000.0,
    "open": 2050.00,
    "high": 2080.00,
    "low": 1950.00,
    "close": 2000.00,
    "support_level": 1950.00,
    "resistance_level": 2100.00
  },
  "metadata": {
    "phase2_version": "phase2-v1.0.0",
    "data_quality_score": 0.92,
    "feature_count": 19,
    "missing_features": null
  }
}'

curl -s -X POST "$BASE_URL/api/v1/signal/generate" \
  -H "Content-Type: application/json" \
  -d "$BEARISH_PAYLOAD" | jq .

# Test 6: HOLD Signal (Ranging Market)
echo -e "\n\n[6] Generate HOLD Signal (Ranging Market)"

RANGING_PAYLOAD='{
  "timestamp": "2026-01-12T10:30:00Z",
  "symbol": "BTC/USD",
  "exchange": "coinbase",
  "features": {
    "sma_50": 50000.0,
    "sma_200": 50000.0,
    "ema_20": 50000.0,
    "adx": 15.0,
    "rsi_14": 50.0,
    "macd": 50.0,
    "macd_signal": 50.0,
    "macd_histogram": 0.0,
    "atr_14": 150.0,
    "bollinger_upper": 50750.00,
    "bollinger_lower": 49250.00,
    "volume_24h": 1000000000.0,
    "volume_sma_20": 1200000000.0,
    "open": 50000.00,
    "high": 50500.00,
    "low": 49500.00,
    "close": 50000.00,
    "support_level": 49500.00,
    "resistance_level": 50500.00
  },
  "metadata": {
    "phase2_version": "phase2-v1.0.0",
    "data_quality_score": 0.85,
    "feature_count": 19,
    "missing_features": null
  }
}'

curl -s -X POST "$BASE_URL/api/v1/signal/generate" \
  -H "Content-Type: application/json" \
  -d "$RANGING_PAYLOAD" | jq .

# Test 7: API Documentation
echo -e "\n\n[7] API Documentation URLs"
echo "Swagger UI: $BASE_URL/docs"
echo "ReDoc: $BASE_URL/redoc"
echo "OpenAPI Schema: $BASE_URL/openapi.json"

# Test 8: Prometheus Metrics
echo -e "\n\n[8] Prometheus Metrics"
echo "Command: curl $BASE_URL/metrics | head -20"
curl -s $BASE_URL/metrics | head -20

echo -e "\n\n======================================================================"
echo "Testing complete!"
echo "======================================================================"
