# Feature Service

A FastAPI-based microservice that computes technical indicators for trading signals.

## Overview

The Feature Service:
1. Fetches OHLCV candles from the Data Service
2. Computes technical indicators (EMA, returns, spreads)
3. Exposes features via REST API for downstream consumption

## Features Computed

- **Returns**: Percent change of close prices
- **EMAs**: Exponential Moving Averages (3, 5, 20 period)
- **EMA Spreads**: Difference between EMA pairs (trend strength indicators)

## API Endpoints

### GET /features

Returns technical indicators for the latest candles.

**Response:**
```json
[
  {
    "open_time": 1234567890,
    "close": 50000.0,
    "return": 0.0025,
    "ema_3": 49950.0,
    "ema_5": 49900.0,
    "ema_20": 49850.0,
    "ema_spread_3_5": 50.0,
    "ema_spread_5_20": 50.0
  }
]
```

## Dependencies

- FastAPI: Web framework
- Uvicorn: ASGI server
- Pandas: Data processing
- NumPy: Numerical computations
- Requests: HTTP client for Data Service

## Running Locally

```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

## Running Tests

```bash
pytest tests/
```

## Environment Variables

- `DATA_SERVICE_URL`: Data Service endpoint (default: http://data_service:8000/candles)

## Docker

```bash
docker build -t feature_service .
docker run -p 8000:8000 feature_service
```
