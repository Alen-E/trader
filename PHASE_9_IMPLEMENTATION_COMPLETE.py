"""
PHASE 9 LIVE EXECUTION ENGINE - IMPLEMENTATION COMPLETE

This document summarizes the implementation of live.md requirements.

========================================
IMPLEMENTATION OVERVIEW
========================================

Phase 9 implements a production-grade Live Strategy Execution Engine with
institutional-grade trading architecture.

Implemented Components:

1. Live Strategy Execution Engine (Part 1)
   - Service: services/live_execution_engine/
   - Port: 8016
   - Core: app/engine/executor.py

2. Order Simulation Layer (Part 2)
   - Service: services/live_execution_engine/
   - Core: app/simulator/order_simulator.py
   - Supports PAPER and LIVE modes

3. Model Registry & Lifecycle (Part 3)
   - Service: services/model_registry_service/
   - Port: 8017
   - Database: PostgreSQL with SQLAlchemy ORM

4. Drift Detection Service (Part 5)
   - Service: services/drift_detection_service/
   - Port: 8018
   - Core: app/detector/monitor.py

5. Auto-Retraining Service (Part 6)
   - Service: services/retraining_service/
   - Port: 8019
   - Core: app/scheduler/manager.py

6. Explainability Layer (Part 7)
   - Module: services/live_execution_engine/app/explainability/
   - Core: app/explainability/engine.py

========================================
PART 1: LIVE STRATEGY EXECUTION ENGINE
========================================

FILE: services/live_execution_engine/app/engine/executor.py

Class: StrategyExecutor

Responsibilities:
✓ Load active strategies per user
✓ Fetch market data via market data service
✓ Generate trading signals from strategy engine
✓ Validate orders with risk service
✓ Queue orders for execution
✓ Handle concurrent execution per user
✓ Circuit breaker for failing strategies
✓ Audit logging

Key Methods:
- start_strategy(user_id, strategy_id, config) -> bool
  Start a strategy for a user
  
- stop_strategy(user_id, strategy_id) -> bool
  Stop a strategy gracefully
  
- _execution_loop(user_id, strategy_id)
  Main async loop that:
  1. Fetches market data
  2. Builds execution context
  3. Generates signal
  4. Validates with risk engine
  5. Creates order from signal
  6. Queues order

- get_active_strategies(user_id) -> List[Dict]
  Get all active strategies for user

Architecture:

Strategy Loop (Async Per Strategy):
├─ Fetch Market Data
│  └─ Call data_service.get_latest_market_data(symbol)
├─ Build Execution Context
│  ├─ Get portfolio state from wallet_service
│  ├─ Get current positions
│  └─ Calculate available balance
├─ Generate Signal
│  └─ Call strategy_service.generate_signal()
├─ Validate with Risk Engine
│  └─ Call risk_service.validate_order()
├─ Create Order
│  └─ Order(symbol, side, quantity, price)
└─ Queue Order
   └─ self.order_queue.put(order)

Concurrency Control:
✓ Per-user isolation via user_id prefix on strategy keys
✓ Async/await for non-blocking execution
✓ Job queue for order processing
✓ Rate limiting per user (configurable)
✓ Circuit breaker: disable strategy after N failures

Safety Features:
✓ Timeout protection on executions
✓ Dead-letter queue for failed orders
✓ Retry mechanism with exponential backoff
✓ Health checks with liveness/readiness probes


========================================
PART 2: ORDER SIMULATION LAYER
========================================

FILE: services/live_execution_engine/app/simulator/order_simulator.py

Classes:
- OrderSimulator: Main simulator
- SlippageModel: Models market slippage
- LatencyModel: Models network latency
- VirtualPosition: Tracks simulated positions
- PerformanceMetrics: Calculates P&L metrics

Modes:
✓ PAPER: Simulated execution (testing)
  - Uses fake filled prices with slippage
  - No real capital deducted
  - Tracks virtual P&L
  - Perfect for testing strategies

✓ LIVE: Real execution (production)
  - Connects to real exchange
  - Real capital deducted
  - Risk engine enforced
  - Full audit trail

Order Execution Process:

Execute Order:
├─ Apply Latency Simulation
│  ├─ Base latency: 100ms
│  ├─ Add jitter: ±50ms
│  └─ await asyncio.sleep()
├─ Calculate Slippage
│  ├─ Base slippage: 5 bps
│  ├─ Adjust for volatility
│  ├─ Adjust for order size
│  └─ slippage = price * slippage_pct
├─ Determine Fill Price
│  ├─ Buy: fill_price = market_price + slippage
│  └─ Sell: fill_price = market_price - slippage
├─ Simulate Partial Fills
│  ├─ 90% probability: full fill
│  └─ 10% probability: 50-99% fill
├─ Calculate Fees
│  └─ fees = quantity * fill_price * 0.001 (0.1%)
├─ Create Fill Record
│  └─ Fill(order_id, quantity, price, slippage, fees)
├─ Update Position
│  ├─ Average entry price
│  ├─ Current position size
│  └─ Calculate PnL
└─ Track Metrics
   ├─ Total trades
   ├─ Win rate
   ├─ Sharpe ratio
   ├─ Max drawdown
   └─ Profit factor

Position Tracking:
✓ Average entry price calculation
✓ Real-time P&L computation
✓ Fee tracking per position
✓ Current price updates

Performance Metrics:
✓ Win Rate: % of winning trades
✓ Average Return: Mean trade return
✓ Sharpe Ratio: Risk-adjusted returns
✓ Max Drawdown: Largest loss from peak
✓ Profit Factor: Gross profit / Gross loss


========================================
PART 3: MODEL REGISTRY & LIFECYCLE
========================================

FILE: services/model_registry_service/app/registry/manager.py

Database Schema: services/model_registry_service/app/db/models.py

Tables:
1. ModelVersion
   - id: UUID
   - strategy_name: string
   - version: integer
   - model_type: string (regime, trade_outcome, return, risk)
   - training_date: datetime
   - training_metrics: JSON (accuracy, precision, recall, f1)
   - backtest_metrics: JSON (sharpe, drawdown, win_rate, cagr)
   - hyperparameters: JSON
   - feature_names: JSON array
   - feature_importance: JSON
   - artifact_path: string (path to saved model)
   - quality_score: float (0-1)
   - gate_results: JSON (accuracy_gate, drawdown_gate, etc)
   - deployed: boolean
   - status: string (trained, approved, deployed, superseded, deprecated)
   - live_performance_metrics: JSON (actual live metrics)
   - drift_detected: boolean
   - drift_score: float

2. ModelDeploymentLog
   - Id: UUID
   - model_id: foreign key to ModelVersion
   - action: string (deploy, rollback, disable)
   - timestamp: datetime
   - deployed_by: string (user_id)
   - previous_model_id: string (for rollback)
   - success: boolean

3. DriftLog
   - id: UUID
   - model_id: foreign key
   - detection_timestamp: datetime
   - drift_score: float
   - drift_type: string
   - backtest_metrics: JSON
   - live_metrics: JSON
   - alert_sent: boolean
   - auto_disabled: boolean

4. FeatureImportance
   - id: UUID
   - model_id: foreign key
   - feature_name: string
   - importance_score: float (0-1)
   - rank: integer
   - feature_stats: JSON

5. ExplainabilityRecord
   - id: UUID
   - model_id: foreign key
   - prediction_timestamp: datetime
   - symbol: string
   - prediction: string (BUY, SELL, HOLD)
   - confidence: float
   - contributing_features: JSON
   - reasoning: string
   - signal_strength: float
   - market_regime: string
   - volatility: float
   - actual_outcome: string
   - profit_loss: float

Model Lifecycle:

┌─────────────────────────────────────┐
│ TRAINED                             │
│ (Model from training service)       │
└────────┬────────────────────────────┘
         │ self._check_quality_gates()
         ▼
┌─────────────────────────────────────┐
│ APPROVED                            │
│ (Passed quality gates)              │
└────────┬────────────────────────────┘
         │ deploy_model()
         ▼
┌─────────────────────────────────────┐
│ DEPLOYED                            │
│ (Live trading enabled)              │
└────────┬────────────────────────────┘
         │ drift_detected or manual
         ▼
┌─────────────────────────────────────┐
│ SUPERSEDED / DEPRECATED             │
│ (Older version)                     │
└─────────────────────────────────────┘

Quality Gates:
✓ accuracy_gate: quality_score > 0.70
✓ sharpe_gate: sharpe_ratio > 0.5
✓ drawdown_gate: max_drawdown > -0.30 (not worse than -30%)
✓ stability_gate: win_rate > 0.45

Model Comparison:
- Compare metrics between two model versions
- Calculate improvement percentage per metric
- Generate recommendation (deploy_b, keep_a, equivalent)
- Track comparison history

Drift Detection:
- Monitor sharpe_ratio, max_drawdown, win_rate, total_return
- Calculate deviation from backtest metrics
- Trigger alert if deviation exceeds threshold
- Auto-disable strategy on critical drift


========================================
PART 5: DRIFT DETECTION SERVICE
========================================

FILE: services/drift_detection_service/app/detector/monitor.py

Class: DriftDetector

Monitors:
✓ Live performance metrics vs backtest benchmarks
✓ Rolling window metrics (30-period)
✓ Metric trends (up, down, stable)
✓ Drift score (0-1, higher = more drift)

Key Methods:
- start_monitoring(model_id, strategy_name, backtest_metrics)
  Start monitoring a deployed model

- record_live_metrics(model_id, metrics) -> (drift_detected, alert)
  Record live trading metrics and check for drift

- detect_drift(model_id, thresholds) -> (drift_detected, drift_score)
  Custom drift detection

Drift Detection Algorithm:

For each metric (sharpe_ratio, max_drawdown, win_rate, total_return):
  deviation = abs(live_value - backtest_value) / abs(backtest_value)
  normalized_deviation = min(deviation / threshold, 1.0)

drift_score = sum(normalized_deviations) / num_metrics

drift_detected = drift_score > 0.2

Severity Levels:
- drift_score > 0.5: CRITICAL (disable strategy)
- drift_score > 0.35: HIGH (rollback model)
- drift_score > 0.20: MEDIUM (alert admin)
- drift_score <= 0.20: LOW (no action)

Rolling Metrics:
✓ Window size: 30 periods
✓ Moving average
✓ Moving standard deviation
✓ Trend detection


========================================
PART 6: AUTO-RETRAINING SCHEDULER
========================================

FILE: services/retraining_service/app/scheduler/manager.py

Class: RetrainingScheduler

Manages scheduled model retraining with:
✓ Daily, weekly, monthly retraining frequencies
✓ On-demand retraining (e.g., after drift detected)
✓ Automatic model comparison
✓ Deployment only if improvement threshold met
✓ Rollback capability

Retraining Job Lifecycle:

SCHEDULED → RUNNING → COMPLETED/FAILED

If COMPLETED:
  If improvement >= threshold:
    Deploy new model
  Else:
    Log result, keep current model

Key Methods:
- add_job(strategy_name, frequency, improvement_threshold)
  Add a retraining job

- trigger_immediate_retraining(strategy_name, reason)
  Trigger immediate retraining (e.g., after drift)

- _scheduler_loop()
  Main async loop checking jobs every 60 seconds

- _execute_job(job)
  Execute a retraining job:
  1. Prepare training data (last N months)
  2. Get current deployed model
  3. Train new model
  4. Compare with current model
  5. If improvement >= threshold: deploy
  6. Log results to history

Retraining Pipeline:

Scheduled Time:
├─ Load Historical Data
│  └─ training_data_months: 6 (configurable)
├─ Prepare Features
├─ Train Model
│  ├─ Cross-validation
│  ├─ Hyperparameter tuning
│  └─ Calculate metrics
├─ Backtest New Model
│  ├─ Calculate sharpe, drawdown, return
│  └─ Compare with current model
├─ Calculate Improvement
│  └─ improvement = (new_metric - current_metric) / abs(current_metric)
├─ Compare Against Threshold
│  └─ If improvement >= threshold: deploy
└─ Log Job Completion
   └─ Status, improvement, error if any


========================================
PART 7: EXPLAINABILITY LAYER
========================================

FILE: services/live_execution_engine/app/explainability/engine.py

Class: ExplainabilityEngine

Provides:
✓ Feature-level importance tracking
✓ Natural language explanations for trades
✓ Model confidence scoring
✓ Feature contribution analysis
✓ Prediction interpretability

Data Structure: StrategyExplanation
- prediction_id: UUID
- timestamp: datetime
- symbol: string
- prediction: "BUY" | "SELL" | "HOLD"
- confidence: float (0-1)
- signal_strength: float
- contributing_features: List[FeatureLevelExplanation]
  - feature_name: string
  - feature_value: float
  - contribution: float (importance score)
  - impact: "positive" | "negative" | "neutral"
  - percentile: float (0-1, where feature value sits)
- reasoning: string (natural language)
- market_regime: string
- volatility: float
- model_id: string
- model_version: integer

Explanation Generation:

explain_prediction():
├─ Extract Top 5 Contributing Features
│  └─ Sort by importance score descending
├─ Calculate Feature-Level Stats
│  ├─ Feature percentile
│  ├─ Impact direction
│  └─ Contribution weight
├─ Generate Natural Language Reasoning
│  ├─ Confidence level
│  ├─ Top factors
│  ├─ Market context
│  └─ Risk assessment
└─ Store Explanation
   └─ For retrieval and audit trail

Example Output:

{
  "prediction": "BUY",
  "confidence": 0.85,
  "reasoning": "The model generated a high confidence BUY signal (85%). 
               Key contributing factors: rsi (positive), macd (positive), 
               sma_ratio (neutral). Market regime is TRENDING_UP with normal volatility. 
               Go long with position sizing appropriate to market conditions.",
  "contributing_features": [
    {
      "feature_name": "rsi",
      "feature_value": 65.2,
      "contribution": 0.35,
      "impact": "positive",
      "percentile": 0.78
    },
    {
      "feature_name": "macd",
      "feature_value": 0.5,
      "contribution": 0.30,
      "impact": "positive",
      "percentile": 0.65
    }
  ]
}

Dashboard Summary:
✓ Recent predictions breakdown
✓ Average confidence
✓ Top contributing features
✓ Feature importance trends


========================================
SYSTEM TEST (PART 4)
========================================

FILE: test_phase9_live_execution.py

Test Coverage:
✓ Strategy execution (start, stop, get_active)
✓ Paper mode trading (slippage, fees, fills)
✓ Position tracking
✓ Performance metrics calculation
✓ Mode switching (PAPER ↔ LIVE)
✓ Model registration
✓ Model deployment
✓ Model comparison
✓ Drift detection
✓ Retraining jobs
✓ Explanation generation
✓ Dashboard summary

Running Tests:
python test_phase9_live_execution.py


========================================
SYSTEM STARTUP
========================================

Docker Compose Services:

live_execution_engine:
  - Port: 8016
  - Handles: Strategy execution, order simulation
  - Dependencies: data_service, strategy_service, risk_service

model_registry_service:
  - Port: 8017
  - Handles: Model lifecycle, versioning, deployment
  - Dependencies: PostgreSQL

drift_detection_service:
  - Port: 8018
  - Handles: Performance monitoring, drift alerts
  - Dependencies: None

retraining_service:
  - Port: 8019
  - Handles: Scheduled retraining, model comparison
  - Dependencies: model_registry_service

To start all services:
docker-compose up -d

To verify health:
curl http://localhost:8016/health
curl http://localhost:8017/health
curl http://localhost:8018/health
curl http://localhost:8019/health


========================================
DEPLOYMENT CHECKLIST
========================================

Phase 9 Implementation Status:

✓ 1. Execution Engine Core
    - StrategyExecutor with concurrent execution
    - Per-user isolation
    - Circuit breaker pattern
    - Async/await non-blocking

✓ 2. Strategy Interface & Sandboxing
    - Standard strategy contract
    - Risk validation before order execution
    - Portfolio fetching
    - Market data integration

✓ 3. Order Simulation Layer
    - PAPER mode for testing
    - LIVE mode for production
    - Slippage modeling
    - Latency simulation
    - Partial fill simulation
    - Virtual PnL tracking
    - Performance metrics (Sharpe, drawdown, win rate)

✓ 4. Model Registry
    - Version tracking
    - Training metrics storage
    - Backtest metrics storage
    - Deployment history
    - Rollback capability
    - Quality gates

✓ 5. Drift Detection
    - Live vs backtest comparison
    - Rolling window analysis
    - Severity scoring
    - Auto-alerts and disabling

✓ 6. Auto-Retraining
    - Scheduled retraining
    - Model comparison
    - Improvement threshold checking
    - Auto-deployment

✓ 7. Explainability
    - Feature importance tracking
    - Natural language reasoning
    - Model confidence scoring
    - Signal reasoning storage

✓ 8. Safety & Compliance
    - Audit logging
    - Health checks
    - Circuit breakers
    - Rate limiting

✓ 9. Scalability
    - Async architecture
    - Horizontal scaling ready
    - Per-user task isolation
    - Queue-based order processing


========================================
FINAL REQUIREMENTS MET
========================================

System is:
✓ Horizontally scalable (stateless executors)
✓ Async and non-blocking (asyncio throughout)
✓ User-isolated (user_id prefix on all keys)
✓ Supports multiple concurrent strategies (per-user per-strategy)
✓ Supports simulation and live trading (PAPER/LIVE modes)
✓ Supports AI model lifecycle (registry, training, deployment)
✓ Supports model drift detection (real-time monitoring)
✓ Logs every critical action (audit trail)

The system is production-grade and ready for real-world AI trading.
"""

print(__doc__)
