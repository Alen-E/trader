"""
Strategy Marketplace Database Schema.

SQL schema for persistent storage of:
- Strategies and versions
- User subscriptions
- Signals and execution history
- Performance metrics
- Determinism records
"""


def get_marketplace_schema_sql() -> str:
    """Returns SQL DDL for marketplace tables."""
    return """
-- Strategy registry table
CREATE TABLE IF NOT EXISTS strategies (
    strategy_id VARCHAR(256) PRIMARY KEY,
    name VARCHAR(256) NOT NULL,
    version VARCHAR(32) NOT NULL,
    description TEXT,
    supported_symbols TEXT,  -- JSON array
    timeframe VARCHAR(10),
    parameters_schema TEXT,  -- JSON
    risk_profile VARCHAR(32),  -- LOW, MEDIUM, HIGH
    author VARCHAR(256),
    status VARCHAR(32),  -- REGISTERED, DEPRECATED, DISCONTINUED
    created_at TIMESTAMP NOT NULL,
    deprecated_at TIMESTAMP,
    UNIQUE(strategy_id, version)
);

CREATE INDEX idx_strategies_status ON strategies(status);
CREATE INDEX idx_strategies_author ON strategies(author);


-- User subscriptions
CREATE TABLE IF NOT EXISTS user_strategy_subscriptions (
    subscription_id VARCHAR(256) PRIMARY KEY,
    user_id VARCHAR(256) NOT NULL,
    strategy_id VARCHAR(256) NOT NULL,
    strategy_version VARCHAR(32) NOT NULL,
    custom_parameters TEXT,  -- JSON
    allocation_amount DECIMAL(20, 8) NOT NULL,
    status VARCHAR(32) NOT NULL,  -- ACTIVE, PAUSED, STOPPED
    created_at TIMESTAMP NOT NULL,
    updated_at TIMESTAMP NOT NULL,
    paused_at TIMESTAMP,
    stopped_at TIMESTAMP,
    FOREIGN KEY(strategy_id) REFERENCES strategies(strategy_id),
    UNIQUE(user_id, strategy_id)
);

CREATE INDEX idx_subscriptions_user ON user_strategy_subscriptions(user_id);
CREATE INDEX idx_subscriptions_strategy ON user_strategy_subscriptions(strategy_id);
CREATE INDEX idx_subscriptions_status ON user_strategy_subscriptions(status);


-- Strategy signals generated
CREATE TABLE IF NOT EXISTS strategy_signals (
    signal_id VARCHAR(256) PRIMARY KEY,
    subscription_id VARCHAR(256) NOT NULL,
    user_id VARCHAR(256) NOT NULL,
    strategy_id VARCHAR(256) NOT NULL,
    symbol VARCHAR(32) NOT NULL,
    signal_type VARCHAR(10) NOT NULL,  -- BUY, SELL, HOLD
    confidence DECIMAL(5, 4),
    entry_price DECIMAL(20, 8),
    stop_loss DECIMAL(20, 8),
    take_profit DECIMAL(20, 8),
    position_size DECIMAL(20, 8),
    reason TEXT,
    origin VARCHAR(32),  -- SCHEDULED, MANUAL, WEBHOOK
    candle_timestamp TIMESTAMP NOT NULL,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(subscription_id) REFERENCES user_strategy_subscriptions(subscription_id),
    FOREIGN KEY(strategy_id) REFERENCES strategies(strategy_id)
);

CREATE INDEX idx_signals_subscription ON strategy_signals(subscription_id);
CREATE INDEX idx_signals_user ON strategy_signals(user_id);
CREATE INDEX idx_signals_strategy ON strategy_signals(strategy_id);
CREATE INDEX idx_signals_symbol ON strategy_signals(symbol);
CREATE INDEX idx_signals_created ON strategy_signals(created_at);
CREATE INDEX idx_signals_candle ON strategy_signals(candle_timestamp);


-- Skipped signals (cooldown, deduplication, etc)
CREATE TABLE IF NOT EXISTS skipped_signals (
    event_id VARCHAR(256) PRIMARY KEY,
    subscription_id VARCHAR(256) NOT NULL,
    user_id VARCHAR(256) NOT NULL,
    strategy_id VARCHAR(256) NOT NULL,
    symbol VARCHAR(32) NOT NULL,
    skip_reason VARCHAR(256),
    timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(subscription_id) REFERENCES user_strategy_subscriptions(subscription_id)
);

CREATE INDEX idx_skipped_subscription ON skipped_signals(subscription_id);
CREATE INDEX idx_skipped_timestamp ON skipped_signals(timestamp);


-- Signal execution history (which signals were executed as trades)
CREATE TABLE IF NOT EXISTS executed_signals (
    execution_id VARCHAR(256) PRIMARY KEY,
    signal_id VARCHAR(256) NOT NULL,
    subscription_id VARCHAR(256) NOT NULL,
    user_id VARCHAR(256) NOT NULL,
    order_id VARCHAR(256),  -- Reference to execution service order
    symbol VARCHAR(32),
    side VARCHAR(10),  -- BUY, SELL
    quantity DECIMAL(20, 8),
    price DECIMAL(20, 8),
    executed_at TIMESTAMP NOT NULL,
    filled_at TIMESTAMP,
    status VARCHAR(32),  -- PENDING, FILLED, CANCELLED, FAILED
    FOREIGN KEY(signal_id) REFERENCES strategy_signals(signal_id)
);

CREATE INDEX idx_executed_signal ON executed_signals(signal_id);
CREATE INDEX idx_executed_subscription ON executed_signals(subscription_id);
CREATE INDEX idx_executed_order ON executed_signals(order_id);


-- Trade outcomes and P&L
CREATE TABLE IF NOT EXISTS signal_pnl (
    pnl_id VARCHAR(256) PRIMARY KEY,
    signal_id VARCHAR(256) NOT NULL UNIQUE,
    subscription_id VARCHAR(256) NOT NULL,
    user_id VARCHAR(256) NOT NULL,
    strategy_id VARCHAR(256),
    symbol VARCHAR(32),
    entry_price DECIMAL(20, 8),
    exit_price DECIMAL(20, 8),
    position_size DECIMAL(20, 8),
    gross_pnl DECIMAL(20, 8),  -- Before fees
    net_pnl DECIMAL(20, 8),    -- After fees
    pnl_pct DECIMAL(8, 4),     -- Percentage return
    win BOOLEAN,
    hold_time_minutes INT,
    closed_at TIMESTAMP NOT NULL,
    FOREIGN KEY(signal_id) REFERENCES strategy_signals(signal_id),
    FOREIGN KEY(subscription_id) REFERENCES user_strategy_subscriptions(subscription_id)
);

CREATE INDEX idx_pnl_subscription ON signal_pnl(subscription_id);
CREATE INDEX idx_pnl_strategy ON signal_pnl(strategy_id);
CREATE INDEX idx_pnl_user ON signal_pnl(user_id);
CREATE INDEX idx_pnl_closed ON signal_pnl(closed_at);
CREATE INDEX idx_pnl_win ON signal_pnl(win);


-- Subscription performance metrics (materialized)
CREATE TABLE IF NOT EXISTS subscription_metrics (
    metric_id VARCHAR(256) PRIMARY KEY,
    subscription_id VARCHAR(256) NOT NULL UNIQUE,
    user_id VARCHAR(256) NOT NULL,
    strategy_id VARCHAR(256) NOT NULL,
    total_signals INT DEFAULT 0,
    executed_signals INT DEFAULT 0,
    win_count INT DEFAULT 0,
    loss_count INT DEFAULT 0,
    win_rate DECIMAL(5, 2),
    total_return DECIMAL(10, 4),
    monthly_return DECIMAL(10, 4),
    best_trade DECIMAL(10, 4),
    worst_trade DECIMAL(10, 4),
    updated_at TIMESTAMP NOT NULL,
    FOREIGN KEY(subscription_id) REFERENCES user_strategy_subscriptions(subscription_id)
);

CREATE INDEX idx_metrics_subscription ON subscription_metrics(subscription_id);
CREATE INDEX idx_metrics_strategy ON subscription_metrics(strategy_id);
CREATE INDEX idx_metrics_user ON subscription_metrics(user_id);


-- Determinism verification records
CREATE TABLE IF NOT EXISTS determinism_records (
    record_id VARCHAR(256) PRIMARY KEY,
    signal_id VARCHAR(256) NOT NULL,
    strategy_id VARCHAR(256) NOT NULL,
    user_id VARCHAR(256) NOT NULL,
    input_hash VARCHAR(256) NOT NULL,  -- Hash of features
    output_hash VARCHAR(256) NOT NULL,  -- Hash of signal
    execution_time_ms INT,
    timestamp TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY(strategy_id) REFERENCES strategies(strategy_id)
);

CREATE INDEX idx_determinism_strategy ON determinism_records(strategy_id);
CREATE INDEX idx_determinism_input ON determinism_records(input_hash);
CREATE INDEX idx_determinism_timestamp ON determinism_records(timestamp);


-- Strategy performance leaderboard (materialized)
CREATE TABLE IF NOT EXISTS strategy_leaderboard (
    rank INT PRIMARY KEY,
    strategy_id VARCHAR(256) NOT NULL UNIQUE,
    strategy_name VARCHAR(256),
    total_subscribers INT,
    total_allocated DECIMAL(20, 8),
    avg_win_rate DECIMAL(5, 2),
    total_return DECIMAL(10, 4),
    monthly_return DECIMAL(10, 4),
    updated_at TIMESTAMP NOT NULL,
    FOREIGN KEY(strategy_id) REFERENCES strategies(strategy_id)
);

CREATE INDEX idx_leaderboard_updated ON strategy_leaderboard(updated_at);


-- Risk allocation tracking
CREATE TABLE IF NOT EXISTS user_risk_allocation (
    allocation_id VARCHAR(256) PRIMARY KEY,
    user_id VARCHAR(256) NOT NULL,
    strategy_id VARCHAR(256) NOT NULL,
    version VARCHAR(32),
    allocation_amount DECIMAL(20, 8) NOT NULL,
    created_at TIMESTAMP NOT NULL,
    closed_at TIMESTAMP,
    realized_pnl DECIMAL(20, 8),
    FOREIGN KEY(strategy_id) REFERENCES strategies(strategy_id)
);

CREATE INDEX idx_allocation_user ON user_risk_allocation(user_id);
CREATE INDEX idx_allocation_strategy ON user_risk_allocation(strategy_id);
CREATE INDEX idx_allocation_created ON user_risk_allocation(created_at);


-- Daily risk snapshots for compliance
CREATE TABLE IF NOT EXISTS daily_user_risk_snapshot (
    snapshot_id VARCHAR(256) PRIMARY KEY,
    user_id VARCHAR(256) NOT NULL,
    snapshot_date DATE NOT NULL,
    total_allocation DECIMAL(20, 8),
    daily_loss_pct DECIMAL(8, 2),
    daily_loss_amount DECIMAL(20, 8),
    active_positions INT,
    max_position_cap DECIMAL(20, 8),
    captured_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(user_id, snapshot_date)
);

CREATE INDEX idx_daily_user ON daily_user_risk_snapshot(user_id);
CREATE INDEX idx_daily_date ON daily_user_risk_snapshot(snapshot_date);
"""


def get_marketplace_migration_sql() -> str:
    """Returns additional migration SQL for indices and constraints."""
    return """
-- Add check constraints
ALTER TABLE strategies
    ADD CONSTRAINT check_status CHECK (status IN ('REGISTERED', 'DEPRECATED', 'DISCONTINUED'));

ALTER TABLE user_strategy_subscriptions
    ADD CONSTRAINT check_sub_status CHECK (status IN ('ACTIVE', 'PAUSED', 'STOPPED'));

ALTER TABLE strategy_signals
    ADD CONSTRAINT check_signal_type CHECK (signal_type IN ('BUY', 'SELL', 'HOLD'));

ALTER TABLE executed_signals
    ADD CONSTRAINT check_exec_side CHECK (side IN ('BUY', 'SELL'));

ALTER TABLE executed_signals
    ADD CONSTRAINT check_exec_status CHECK (status IN ('PENDING', 'FILLED', 'CANCELLED', 'FAILED'));

-- Useful composite indices
CREATE INDEX idx_user_strategy_active ON user_strategy_subscriptions(user_id, status);
CREATE INDEX idx_signals_recent ON strategy_signals(created_at, subscription_id);
CREATE INDEX idx_pnl_recent ON signal_pnl(closed_at, subscription_id);
"""
