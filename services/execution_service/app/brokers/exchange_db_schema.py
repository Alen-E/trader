"""Database schema for exchange adapter operations.

Manages:
- Exchange order ID mapping (internal -> exchange)
- Processed fills tracking for idempotency
- Exchange symbol precision cache
- WebSocket connection state
"""

# Exchange order mapping table
CREATE_EXCHANGE_ORDER_MAPPING_TABLE = """
CREATE TABLE IF NOT EXISTS exchange_order_mapping (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    internal_order_id TEXT NOT NULL UNIQUE,
    exchange TEXT NOT NULL,
    exchange_order_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    side TEXT NOT NULL,
    quantity DECIMAL NOT NULL,
    price DECIMAL NOT NULL,
    order_type TEXT NOT NULL,
    client_order_id TEXT NOT NULL UNIQUE,
    status TEXT NOT NULL DEFAULT 'PENDING',
    placement_timestamp_ms INTEGER NOT NULL,
    acceptance_timestamp_ms INTEGER,
    rejection_reason TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indices for performance
    INDEX idx_internal_order_id (internal_order_id),
    INDEX idx_exchange_order_id (exchange, exchange_order_id),
    INDEX idx_status (status),
    INDEX idx_symbol (symbol),
    INDEX idx_timestamp (placement_timestamp_ms),
    
    -- Constraint: exchange_order_id must be unique per exchange
    UNIQUE(exchange, exchange_order_id)
);
"""

# Processed fills tracking table
CREATE_PROCESSED_FILLS_TABLE = """
CREATE TABLE IF NOT EXISTS processed_fills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exchange TEXT NOT NULL,
    exchange_trade_id TEXT NOT NULL,
    internal_order_id TEXT NOT NULL,
    exchange_order_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    filled_qty DECIMAL NOT NULL,
    filled_price DECIMAL NOT NULL,
    commission DECIMAL NOT NULL,
    is_maker BOOLEAN NOT NULL,
    fill_timestamp_ms INTEGER NOT NULL,
    received_timestamp_ms INTEGER NOT NULL,
    processed BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- CRITICAL: Unique constraint on (exchange, exchange_trade_id)
    -- This enforces exactly-once semantics for fills
    UNIQUE(exchange, exchange_trade_id),
    
    -- Prevent updates and deletes on processed fills
    CHECK(processed = TRUE),
    
    -- Indices for fast lookups and deduplication
    INDEX idx_exchange_trade (exchange, exchange_trade_id),
    INDEX idx_exchange_order (exchange, exchange_order_id),
    INDEX idx_internal_order (internal_order_id),
    INDEX idx_symbol (symbol),
    INDEX idx_fill_timestamp (fill_timestamp_ms),
    
    -- Foreign key to exchange_order_mapping
    FOREIGN KEY (internal_order_id) 
        REFERENCES exchange_order_mapping(internal_order_id)
        ON DELETE CASCADE
);
"""

# Symbol precision cache
CREATE_SYMBOL_PRECISION_TABLE = """
CREATE TABLE IF NOT EXISTS symbol_precision (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exchange TEXT NOT NULL,
    symbol TEXT NOT NULL,
    base_asset TEXT NOT NULL,
    quote_asset TEXT NOT NULL,
    base_precision INTEGER NOT NULL,
    quote_precision INTEGER NOT NULL,
    min_notional DECIMAL NOT NULL,
    max_qty DECIMAL NOT NULL,
    min_qty DECIMAL NOT NULL,
    maker_fee DECIMAL NOT NULL,
    taker_fee DECIMAL NOT NULL,
    cached_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Unique constraint on (exchange, symbol)
    UNIQUE(exchange, symbol),
    
    -- Index for fast lookups
    INDEX idx_exchange_symbol (exchange, symbol)
);
"""

# Exchange health status log
CREATE_EXCHANGE_HEALTH_LOG_TABLE = """
CREATE TABLE IF NOT EXISTS exchange_health_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exchange TEXT NOT NULL,
    status TEXT NOT NULL,  -- HEALTHY, DEGRADED, DOWN
    websocket_connected BOOLEAN NOT NULL,
    rest_available BOOLEAN NOT NULL,
    last_ping_ms INTEGER,
    error_details TEXT,
    checked_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Index for time-based queries
    INDEX idx_exchange_status (exchange, status),
    INDEX idx_checked_at (checked_at)
);
"""

# Determinism violations log
CREATE_DETERMINISM_VIOLATIONS_TABLE = """
CREATE TABLE IF NOT EXISTS determinism_violations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exchange TEXT NOT NULL,
    violation_type TEXT NOT NULL,  -- DUPLICATE_FILL, ORDER_MISMATCH, etc.
    exchange_trade_id TEXT,
    internal_order_id TEXT,
    exchange_order_id TEXT,
    description TEXT NOT NULL,
    severity TEXT NOT NULL,  -- INFO, WARNING, ERROR, CRITICAL
    detected_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Indices for analysis
    INDEX idx_exchange_violation (exchange, violation_type),
    INDEX idx_severity (severity),
    INDEX idx_detected_at (detected_at)
);
"""

# WebSocket subscription state
CREATE_WEBSOCKET_STATE_TABLE = """
CREATE TABLE IF NOT EXISTS websocket_state (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exchange TEXT NOT NULL UNIQUE,
    is_connected BOOLEAN NOT NULL DEFAULT FALSE,
    connection_id TEXT,
    connected_at TIMESTAMP,
    disconnected_at TIMESTAMP,
    last_heartbeat TIMESTAMP,
    reconnect_attempts INTEGER DEFAULT 0,
    last_error TEXT,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Index for status queries
    INDEX idx_exchange_connected (exchange, is_connected)
);
"""

# Order cancellation request tracking
CREATE_ORDER_CANCELLATION_TABLE = """
CREATE TABLE IF NOT EXISTS order_cancellations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    internal_order_id TEXT NOT NULL,
    exchange TEXT NOT NULL,
    exchange_order_id TEXT NOT NULL,
    symbol TEXT NOT NULL,
    cancellation_requested_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    cancellation_confirmed_at TIMESTAMP,
    status TEXT NOT NULL DEFAULT 'REQUESTED',  -- REQUESTED, CONFIRMED, FAILED
    error_message TEXT,
    
    -- Indices
    INDEX idx_internal_order (internal_order_id),
    INDEX idx_exchange_order (exchange, exchange_order_id),
    INDEX idx_status (status),
    INDEX idx_requested_at (cancellation_requested_at)
);
"""

# Aggregated schema for all exchange operations
EXCHANGE_SCHEMA_SQL = f"""
{CREATE_EXCHANGE_ORDER_MAPPING_TABLE};
{CREATE_PROCESSED_FILLS_TABLE};
{CREATE_SYMBOL_PRECISION_TABLE};
{CREATE_EXCHANGE_HEALTH_LOG_TABLE};
{CREATE_DETERMINISM_VIOLATIONS_TABLE};
{CREATE_WEBSOCKET_STATE_TABLE};
{CREATE_ORDER_CANCELLATION_TABLE};
"""


def get_exchange_schema_sql() -> str:
    """Get all exchange-related schema creation SQL.
    
    Returns:
        SQL string with all table creation statements
    """
    return EXCHANGE_SCHEMA_SQL


# Migration helpers
ALTER_EXCHANGE_ORDER_MAPPING_ADD_INDICES = """
CREATE INDEX IF NOT EXISTS idx_exchange_order_mapping_status 
ON exchange_order_mapping(status, placement_timestamp_ms);

CREATE INDEX IF NOT EXISTS idx_exchange_order_mapping_exchange 
ON exchange_order_mapping(exchange, status);
"""

ALTER_PROCESSED_FILLS_ADD_INDICES = """
CREATE INDEX IF NOT EXISTS idx_processed_fills_recent
ON processed_fills(fill_timestamp_ms DESC)
WHERE processed = TRUE;

CREATE INDEX IF NOT EXISTS idx_processed_fills_dedup
ON processed_fills(exchange, exchange_trade_id, internal_order_id);
"""

MIGRATION_SQL = f"""
{EXCHANGE_SCHEMA_SQL}
{ALTER_EXCHANGE_ORDER_MAPPING_ADD_INDICES}
{ALTER_PROCESSED_FILLS_ADD_INDICES}
"""


def get_migration_sql() -> str:
    """Get all migration SQL including indices.
    
    Returns:
        SQL string with all table creation and index statements
    """
    return MIGRATION_SQL
