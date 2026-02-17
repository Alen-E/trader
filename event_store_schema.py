"""
SQL Schema Migration for Event Store (Postgres).
Append-only event persistence with schema versioning and migration support.
"""

# Migration Version: 1
# Description: Initial event store schema for trading system

SQL_SCHEMA_V1 = """
-- Create ENUM types for event names
CREATE TYPE event_type AS ENUM (
    'market_data',
    'indicator_snapshot',
    'strategy_signal',
    'order_created',
    'order_filled',
    'order_cancelled',
    'execution',
    'risk_alert',
    'position_update'
);

-- Create event store table - immutable, append-only
CREATE TABLE IF NOT EXISTS events (
    id BIGSERIAL PRIMARY KEY,
    event_id UUID NOT NULL UNIQUE DEFAULT gen_random_uuid(),
    event_type event_type NOT NULL,
    aggregate_id VARCHAR(255) NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    schema_version INT NOT NULL DEFAULT 1,
    data JSONB NOT NULL,
    metadata JSONB DEFAULT '{}'::JSONB,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW()
);

-- Indexes for efficient querying
CREATE INDEX idx_events_aggregate_id ON events(aggregate_id);
CREATE INDEX idx_events_event_type ON events(event_type);
CREATE INDEX idx_events_timestamp ON events(timestamp DESC);
CREATE INDEX idx_events_aggregate_timestamp ON events(aggregate_id, timestamp DESC);
CREATE INDEX idx_events_event_type_timestamp ON events(event_type, timestamp DESC);

-- Materialized view for time-series snapshots
CREATE MATERIALIZED VIEW events_daily_snapshot AS
SELECT 
    DATE(timestamp) as snapshot_date,
    event_type,
    aggregate_id,
    COUNT(*) as event_count,
    MIN(timestamp) as first_event,
    MAX(timestamp) as last_event
FROM events
GROUP BY DATE(timestamp), event_type, aggregate_id;

CREATE INDEX idx_events_daily_snapshot ON events_daily_snapshot(snapshot_date DESC);

-- Audit table for schema migrations
CREATE TABLE IF NOT EXISTS schema_migrations (
    version INT PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    executed_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    rollback_sql TEXT
);

-- Function to validate append-only constraint
CREATE OR REPLACE FUNCTION validate_event_immutability()
RETURNS TRIGGER AS $$
BEGIN
    IF TG_OP = 'UPDATE' OR TG_OP = 'DELETE' THEN
        RAISE EXCEPTION 'Event store is append-only. Modifications not permitted.';
    END IF;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to enforce immutability
CREATE TRIGGER enforce_event_immutability
BEFORE UPDATE OR DELETE ON events
FOR EACH ROW
EXECUTE FUNCTION validate_event_immutability();

-- Function for deterministic replay
CREATE OR REPLACE FUNCTION get_aggregate_events(p_aggregate_id VARCHAR(255))
RETURNS TABLE (
    event_id UUID,
    event_type event_type,
    aggregate_id VARCHAR(255),
    timestamp TIMESTAMP WITH TIME ZONE,
    schema_version INT,
    data JSONB,
    metadata JSONB
) AS $$
BEGIN
    RETURN QUERY
    SELECT e.event_id, e.event_type, e.aggregate_id, e.timestamp, 
           e.schema_version, e.data, e.metadata
    FROM events e
    WHERE e.aggregate_id = p_aggregate_id
    ORDER BY e.timestamp ASC, e.id ASC;
END;
$$ LANGUAGE plpgsql;

-- Record migration version
INSERT INTO schema_migrations (version, name, executed_at) 
VALUES (1, 'Initial event store schema', NOW())
ON CONFLICT (version) DO NOTHING;
"""

# Migration Version: 2
# Description: Add replication markers for distributed systems

SQL_SCHEMA_V2_MIGRATIONS = """
-- Add replication tracking
ALTER TABLE events ADD COLUMN IF NOT EXISTS replicated_at TIMESTAMP WITH TIME ZONE;
ALTER TABLE events ADD COLUMN IF NOT EXISTS replication_slot VARCHAR(255);

CREATE INDEX IF NOT EXISTS idx_events_replicated ON events(replicated_at)
WHERE replicated_at IS NOT NULL;

-- Create replication log table
CREATE TABLE IF NOT EXISTS event_replication_log (
    id BIGSERIAL PRIMARY KEY,
    source_event_id UUID NOT NULL UNIQUE,
    target_system VARCHAR(255) NOT NULL,
    replicated_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    status VARCHAR(50) NOT NULL DEFAULT 'success',
    error_message TEXT,
    FOREIGN KEY (source_event_id) REFERENCES events(event_id)
);

CREATE INDEX idx_replication_log_source ON event_replication_log(source_event_id);
CREATE INDEX idx_replication_log_target_system ON event_replication_log(target_system, replicated_at DESC);

INSERT INTO schema_migrations (version, name, executed_at) 
VALUES (2, 'Add replication tracking', NOW())
ON CONFLICT (version) DO NOTHING;
"""

# Migration Version: 3
# Description: Add event tagging and search optimization

SQL_SCHEMA_V3_MIGRATIONS = """
-- Add event tags for better querying
CREATE TABLE IF NOT EXISTS event_tags (
    id BIGSERIAL PRIMARY KEY,
    event_id UUID NOT NULL,
    tag_key VARCHAR(100) NOT NULL,
    tag_value VARCHAR(500) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE NOT NULL DEFAULT NOW(),
    FOREIGN KEY (event_id) REFERENCES events(event_id) ON DELETE CASCADE,
    UNIQUE(event_id, tag_key)
);

CREATE INDEX idx_event_tags_key_value ON event_tags(tag_key, tag_value);
CREATE INDEX idx_event_tags_event_id ON event_tags(event_id);

-- Function to search events by tags
CREATE OR REPLACE FUNCTION search_events_by_tag(
    p_tag_key VARCHAR(100),
    p_tag_value VARCHAR(500),
    p_limit INT DEFAULT 1000
)
RETURNS TABLE (
    event_id UUID,
    event_type event_type,
    aggregate_id VARCHAR(255),
    timestamp TIMESTAMP WITH TIME ZONE,
    data JSONB
) AS $$
BEGIN
    RETURN QUERY
    SELECT e.event_id, e.event_type, e.aggregate_id, e.timestamp, e.data
    FROM events e
    JOIN event_tags t ON e.event_id = t.event_id
    WHERE t.tag_key = p_tag_key AND t.tag_value = p_tag_value
    ORDER BY e.timestamp DESC
    LIMIT p_limit;
END;
$$ LANGUAGE plpgsql;

INSERT INTO schema_migrations (version, name, executed_at) 
VALUES (3, 'Add event tagging and search optimization', NOW())
ON CONFLICT (version) DO NOTHING;
"""

# Migration helper
MIGRATION_STEPS = [
    {"version": 1, "name": "Initial event store schema", "sql": SQL_SCHEMA_V1},
    {"version": 2, "name": "Add replication tracking", "sql": SQL_SCHEMA_V2_MIGRATIONS},
    {"version": 3, "name": "Add event tagging", "sql": SQL_SCHEMA_V3_MIGRATIONS},
]


def get_migration_by_version(version: int) -> dict:
    """Get migration SQL by version number."""
    for migration in MIGRATION_STEPS:
        if migration["version"] == version:
            return migration
    raise ValueError(f"Migration version {version} not found")


def get_all_migrations() -> list:
    """Get all available migrations."""
    return MIGRATION_STEPS


def get_latest_version() -> int:
    """Get the latest migration version."""
    return max(m["version"] for m in MIGRATION_STEPS)
