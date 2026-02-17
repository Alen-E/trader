## Phase 5 — Backtesting Engine (Production Grade)

> **Role**: You are a senior quantitative software engineer building an institutional crypto trading platform.
> You must produce production-grade, deterministic, testable code.
> This system will later control real money.
> No shortcuts, no toy implementations.

---

## 📌 CONTEXT (READ CAREFULLY)

We already have the following services working:

* **Phase 0**: Health & Config service
* **Phase 1**: Offline Data Service (OHLCV CSV-based)
* **Phase 2**: Feature Engineering Service (EMA, RSI, volatility, volume, etc.)
* **Phase 3**: Strategy Service (rule-based decisions: BUY / SELL / HOLD)
* **Phase 4**: Execution Simulator (fees, slippage, ledger, risk checks)

Now we are implementing **Phase 5: Backtesting Engine**.

This backtesting engine must:

* Simulate **real trading over historical data**
* Call **Strategy → Execution** in a strict time loop
* Enforce **NO look-ahead bias**
* Produce **professional performance metrics**
* Be deterministic and reproducible

---

## 🎯 OBJECTIVE

Implement a **Backtest Service** that:

1. Iterates candle-by-candle (walk-forward)
2. Calls:

   * Feature Service (past data only)
   * Strategy Service (decision)
   * Execution Simulator (fills + ledger)
3. Records trades, equity curve, and risk stats
4. Outputs professional metrics used by quants

---

## 🏗️ SERVICE ARCHITECTURE

### Service Name

```
backtest_service
```

### Port

```
8004
```

### Folder Structure (MUST MATCH)

```
backtest_service/
├── app/
│   ├── main.py              # FastAPI entrypoint
│   ├── engine.py            # Backtest loop (core logic)
│   ├── portfolio.py         # Portfolio state, PnL, drawdown
│   ├── metrics.py           # Performance metrics
│   ├── models.py            # Domain models
│   ├── schemas.py           # API schemas
│   ├── config.py            # Backtest config (fees, slippage, capital)
│   ├── exceptions.py        # Custom exceptions
│   ├── health.py            # /health endpoint
│   └── __init__.py
├── tests/
│   ├── test_backtest.py
│   ├── test_metrics.py
│   └── test_portfolio.py
├── Dockerfile
├── requirements.txt
└── README.md
```

---

## 🔁 BACKTEST ENGINE REQUIREMENTS (VERY IMPORTANT)

### Walk-Forward Logic

* Loop **one candle at a time**
* At time `t`, strategy may only see data `< t`
* NEVER use future candles
* If future data is detected → raise exception

### Flow per Candle

```
for candle in candles:
    features = get_features(candles[:t])
    signal = strategy(features)
    execution = execute(signal)
    portfolio.update(execution)
```

---

## 📊 METRICS (MUST IMPLEMENT ALL)

### Required Metrics

* Total return (%)
* Win rate
* Average win
* Average loss
* Profit factor
* Max drawdown
* Sharpe ratio (annualized, crypto-correct)
* Total trades
* Equity curve (list)

### Drawdown

* Track peak equity
* Calculate max peak-to-trough loss

---

## 🧠 PORTFOLIO RULES

* Single position at a time (long only for now)
* Cash + asset balance tracked
* Mark-to-market every candle
* No negative balances allowed
* Deterministic position sizing

---

## 🛡️ SAFETY & QUALITY RULES

* NO randomness
* NO global state
* NO pandas look-ahead
* NO silent failures
* Every error must raise a meaningful exception
* Type hints everywhere
* Logging at INFO and WARNING levels
* Pydantic schemas for API input/output

---

## 🌐 FASTAPI ENDPOINTS

### Health

```
GET /health
```

### Run Backtest

```
POST /backtest
```

#### Input

```json
{
  "symbol": "BTCUSDT",
  "initial_capital": 10000,
  "start_index": 100,
  "end_index": 500
}
```

#### Output

```json
{
  "total_return": 0.23,
  "win_rate": 0.56,
  "profit_factor": 1.8,
  "max_drawdown": -0.12,
  "sharpe": 1.9,
  "total_trades": 42,
  "equity_curve": [...]
}
```

---

## 🧪 TESTING REQUIREMENTS

* Unit tests for:

  * Backtest loop correctness
  * No look-ahead bias
  * Metric correctness
  * Portfolio accounting
* Tests must be deterministic
* No external APIs allowed

---

## 📦 DEPENDENCIES (PIN VERSIONS)

Use only:

* fastapi
* uvicorn
* pydantic
* numpy
* pandas
* pytest
* httpx
* loguru (optional logging)

---

## 🚨 FINAL RULE

> This code must be safe enough that, if accidentally connected to real money, it would NOT blow up the account.

---

### 🧠 OUTPUT EXPECTATION FOR COPILOT

Copilot should:

* Generate **all missing files**
* Follow the folder structure exactly
* Write clean, readable, production-ready Python
* Include docstrings and comments
* Not skip edge cases

---

## 🏁 END OF PROMPT

---

### When Copilot finishes:

1. Build the service
2. Run `/health`
3. Run `/backtest`
4. Validate metrics manually


