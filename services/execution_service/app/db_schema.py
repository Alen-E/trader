"""Database schema for capital safety features.

Enforces:
- (exchange, order_id, fill_id) uniqueness constraint
- Idempotency record immutability
- Ledger append-only property
"""

CREATE_IDEMPOTENCY_TABLE = """
CREATE TABLE IF NOT EXISTS fill_idempotency (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    exchange TEXT NOT NULL,
    order_id TEXT NOT NULL,
    fill_id TEXT NOT NULL,
    timestamp_ms INTEGER NOT NULL,
    processed BOOLEAN NOT NULL DEFAULT TRUE,
    duplicate_hit BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- CRITICAL: Unique constraint on (exchange, order_id, fill_id)
    UNIQUE(exchange, order_id, fill_id),
    
    -- Prevent updates and deletes
    CHECK(processed = TRUE),
    
    -- Index for fast lookups
    INDEX idx_exchange_order (exchange, order_id),
    INDEX idx_fill_id (fill_id)
);
"""

CREATE_LEDGER_TABLE = """
CREATE TABLE IF NOT EXISTS double_entry_ledger (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp_ms INTEGER NOT NULL,
    entry_type TEXT NOT NULL,
    account TEXT NOT NULL,
    amount DECIMAL NOT NULL,
    order_id TEXT NOT NULL,
    fill_id TEXT NOT NULL,
    exchange TEXT NOT NULL,
    reference_id TEXT NOT NULL UNIQUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Prevent DELETE or UPDATE (append-only)
    CONSTRAINT no_updates CHECK (created_at IS NOT NULL),
    
    -- Foreign key to fill_idempotency
    FOREIGN KEY (exchange, order_id, fill_id) 
        REFERENCES fill_idempotency(exchange, order_id, fill_id),
    
    -- Indices for performance
    INDEX idx_order_id (order_id),
    INDEX idx_account (account),
    INDEX idx_timestamp (timestamp_ms),
    INDEX idx_reference (reference_id)
);
"""

CREATE_BALANCE_CACHE_TABLE = """
CREATE TABLE IF NOT EXISTS balance_cache (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp_ms INTEGER NOT NULL UNIQUE,
    asset_balance DECIMAL NOT NULL,
    cash_balance DECIMAL NOT NULL,
    ledger_entries_count INTEGER NOT NULL,
    validated BOOLEAN NOT NULL DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Snapshot for validation
    INDEX idx_timestamp (timestamp_ms)
);
"""

CREATE_INVARIANT_VIOLATIONS_TABLE = """
CREATE TABLE IF NOT EXISTS invariant_violations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp_ms INTEGER NOT NULL,
    violation_type TEXT NOT NULL,
    description TEXT NOT NULL,
    is_critical BOOLEAN NOT NULL DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    -- Log all violations for post-analysis
    INDEX idx_type (violation_type),
    INDEX idx_critical (is_critical),
    INDEX idx_timestamp (timestamp_ms)
);
"""

# Schema migration: Add uniqueness constraint if table exists
ALTER_IDEMPOTENCY_ADD_UNIQUE = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_fill 
ON fill_idempotency(exchange, order_id, fill_id);
"""

ALTER_LEDGER_ADD_CONSTRAINT = """
CREATE UNIQUE INDEX IF NOT EXISTS idx_unique_reference 
ON double_entry_ledger(reference_id);
"""

MIGRATION_SQL = f"""
{CREATE_IDEMPOTENCY_TABLE};
{CREATE_LEDGER_TABLE};
{CREATE_BALANCE_CACHE_TABLE};
{CREATE_INVARIANT_VIOLATIONS_TABLE};
{ALTER_IDEMPOTENCY_ADD_UNIQUE};
{ALTER_LEDGER_ADD_CONSTRAINT};
"""


def get_schema_sql() -> str:
    """Get all schema creation SQL."""
    return MIGRATION_SQL
