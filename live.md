You are acting as a Principal Quantitative Systems Architect.

Your mission:
Design and implement a production-grade Live Strategy Execution Engine,
Order Simulation Layer, and Phase 9 AI Model Lifecycle for a real-world AI trading platform.

This is NOT a demo.
This must resemble institutional-grade trading architecture.

========================================
PART 1 — LIVE STRATEGY EXECUTION ENGINE
========================================

GOAL:
Strategies must execute in real-time, safely, and per-user isolated.

----------------------------------------
1. Execution Engine Core
----------------------------------------

Create a dedicated execution-engine service.

Responsibilities:
- Subscribe to market data feed (mock or real)
- Load active strategies per user
- Evaluate strategy signals
- Send orders to execution service
- Respect risk engine before sending order

Architecture:

Strategy Loop:
- Fetch active strategies
- Pull latest market data
- Compute signal
- If signal = BUY/SELL:
    -> Validate with risk service
    -> Create order request
    -> Send to execution service
    -> Log result in audit table

Execution must:
- Be async
- Be non-blocking
- Support multiple users concurrently
- Be horizontally scalable

----------------------------------------
2. Strategy Interface Standard
----------------------------------------

Define standard strategy contract:

Each strategy must expose:

- init(config)
- onMarketTick(data)
- generateSignal()
- riskParameters()

Strategies must be sandboxed:
- No direct DB access
- No cross-user access
- No filesystem access

----------------------------------------
3. Concurrency Control
----------------------------------------

Add:
- Job queue (BullMQ or similar)
- Worker pool
- Rate limiting per user

Prevent:
- Duplicate order execution
- Race conditions
- Double-spending wallet balance

----------------------------------------
4. Fail-Safe Mechanisms
----------------------------------------

Add:
- Circuit breaker for failing strategy
- Retry mechanism for failed order
- Dead-letter queue for failed executions
- Timeout protection

========================================
PART 2 — ORDER SIMULATION LAYER
========================================

GOAL:
Allow realistic order simulation before real capital execution.

----------------------------------------
1. Order Simulator
----------------------------------------

Create simulation mode:

Modes:
- PAPER (simulated execution)
- LIVE (real execution)

Simulation engine must:
- Simulate slippage
- Simulate latency
- Simulate partial fills
- Simulate spread
- Track virtual PnL

----------------------------------------
2. Fill Logic
----------------------------------------

Simulated fill should:
- Use last known market price
- Apply slippage percentage
- Deduct trading fees
- Update virtual wallet

----------------------------------------
3. Performance Tracking
----------------------------------------

Track:
- Win rate
- Average return
- Sharpe ratio
- Max drawdown
- Profit factor

Store metrics per strategy per user.

----------------------------------------
4. Switchable Mode
----------------------------------------

User can toggle:
Strategy Mode:
- Paper
- Live

Risk engine must enforce:
Live trading only if:
- KYC complete (if implemented)
- Balance sufficient
- Risk thresholds respected

========================================
PART 3 — PHASE 9: AI MODEL LIFECYCLE
========================================

GOAL:
Institutional AI workflow.

----------------------------------------
1. Offline Training Pipeline
----------------------------------------

Create separate ML service.

Pipeline:
- Load historical data
- Feature engineering
- Train model
- Cross-validation
- Backtest
- Save model artifact
- Register model version

Store:
- Model version
- Hyperparameters
- Training metrics
- Backtest metrics
- Timestamp

----------------------------------------
2. Backtesting Engine
----------------------------------------

Build event-driven backtesting engine:

Features:
- Candle replay
- Order execution simulation
- Transaction cost modeling
- Slippage modeling
- Strategy comparison

Metrics:
- CAGR
- Max drawdown
- Sharpe ratio
- Sortino ratio
- Win rate
- Expectancy

----------------------------------------
3. Model Registry
----------------------------------------

Create model_registry table:

- id
- version
- strategy_name
- training_metrics (JSON)
- backtest_metrics (JSON)
- deployed (boolean)
- created_at

Allow:
- Deploy model
- Rollback model
- Compare versions

----------------------------------------
4. Live Model Switching
----------------------------------------

Execution engine must:
- Load only deployed model
- Support hot model swap
- Restart strategy safely

----------------------------------------
5. Performance Drift Detection
----------------------------------------

Implement drift detection:

Compare:
- Live performance vs Backtest performance
- Trigger alert if deviation > threshold

Metrics:
- Rolling Sharpe
- Rolling drawdown
- Rolling win rate

If drift detected:
- Flag strategy
- Notify admin
- Optionally auto-disable

----------------------------------------
6. Auto-Retraining Scheduler
----------------------------------------

Add:
- Scheduled retraining job
- Trigger retraining weekly/monthly
- Compare new model vs current model
- Deploy only if improvement > threshold

----------------------------------------
7. Explainability Layer
----------------------------------------

For AI strategies:

Store:
- Feature importance
- Model confidence
- Signal reasoning

Expose in dashboard:
"Why this trade happened"

========================================
PART 4 — SYSTEM TEST
========================================

After implementing:

1. Start entire system (Docker Compose)
2. Enable a strategy in PAPER mode
3. Simulate market feed
4. Verify:
   - Orders generated
   - Orders filled
   - PnL updating
5. Switch to LIVE mode
6. Verify:
   - Risk validation enforced
   - Balance deducted
   - Audit logs created

Confirm:
- No duplicate trades
- No cross-user contamination
- No unbounded memory growth
- No blocking execution loops

========================================
FINAL REQUIREMENTS
========================================

System must:

- Be horizontally scalable
- Be async and non-blocking
- Be user-isolated
- Support multiple concurrent strategies
- Support simulation and live trading
- Support AI model lifecycle
- Support model drift detection
- Log every critical action

Do not stop until:
- Full pipeline operational
- Backtest working
- Live execution working
- Drift detection working
- Model registry operational