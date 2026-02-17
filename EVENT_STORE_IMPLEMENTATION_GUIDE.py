"""
Event Store Implementation Guide and Examples.
Production-grade event persistence for AI trading system.
"""

# QUICK START GUIDE

"""
1. DATABASE SETUP
   - PostgreSQL 12+
   - Create database: CREATE DATABASE event_store;
   - Connection: postgres://user:password@localhost:5432/event_store

2. INITIALIZE SCHEMA
   from event_store_repository import PostgresEventStore
   
   store = PostgresEventStore()
   await store.connect()  # Automatically initializes schema

3. APPEND EVENTS
   from event_store import DomainEvent, EventType
   from datetime import datetime
   from uuid import uuid4
   
   event = DomainEvent(
       event_id=uuid4(),
       event_type=EventType.MARKET_DATA,
       aggregate_id="AAPL",
       timestamp=datetime.utcnow(),
       data={"price": 150.50, "volume": 1000000}
   )
   await store.append_event(event)

4. QUERY EVENTS
   from event_store import EventQuery
   
   query = EventQuery(
       aggregate_id="AAPL",
       start_time=datetime(2026, 2, 10),
       limit=100
   )
   events = await store.get_events(query)

5. REPLAY STATE
   events = await store.replay_events("AAPL")
   
   # Apply events to reconstruct aggregate state
   state = reconstruct_from_events(events)
"""


# ARCHITECTURE OVERVIEW

"""
┌─────────────────────────────────────────────────────────────┐
│  Application Domain (Trading System)                        │
├─────────────────────────────────────────────────────────────┤
│  - Market Data Feed                                          │
│  - Indicator Calculations                                   │
│  - Strategy Signals                                         │
│  - Order Management                                         │
│  - Risk Management                                          │
└──────────────┬──────────────────────────────────────────────┘
               │ Produces Events
               ▼
┌─────────────────────────────────────────────────────────────┐
│  EventStore Interface (event_store.py)                       │
│  - Abstract base class                                      │
│  - Defines contracts for event persistence                  │
│  - Type definitions (DomainEvent, EventType, etc.)          │
└──────────────┬──────────────────────────────────────────────┘
               │ Implemented by
               ▼
┌─────────────────────────────────────────────────────────────┐
│  PostgresEventStore (event_store_repository.py)              │
│  - Async PostgreSQL implementation                          │
│  - Connection pooling with asyncpg                          │
│  - Schema management and migrations                         │
└──────────────┬──────────────────────────────────────────────┘
               │ Uses
               ▼
┌─────────────────────────────────────────────────────────────┐
│  PostgreSQL Database (event_store_schema.py)                 │
│  - Append-only immutable table                              │
│  - Indexes for performant queries                           │
│  - Materialized views for analytics                         │
│  - Migration tracking system                                │
└─────────────────────────────────────────────────────────────┘
"""


# KEY FEATURES

"""
1. APPEND-ONLY STORAGE
   - All events are immutable once written
   - Database triggers prevent modifications/deletions
   - Guarantees audit trail integrity

2. DETERMINISTIC REPLAY
   - Events ordered by: (timestamp ASC, id ASC)
   - Same sequence always produces same state
   - Perfect for event sourcing pattern

3. EFFICIENT QUERYING
   - Composite indexes on common queries
   - Time-range queries optimized
   - Aggregate-based queries with pagination

4. SCHEMA VERSIONING
   - Support multiple event format versions
   - Migration system for schema evolution
   - Backward compatibility tracking

5. ASYNC/AWAIT
   - Non-blocking I/O operations
   - Connection pooling for high throughput
   - Transactional batch operations

6. ERROR HANDLING
   - Specific exception types
   - Graceful degradation
   - Health check monitoring
"""


# USAGE PATTERNS

"""
PATTERN 1: BASIC EVENT CAPTURE
─────────────────────────────────

async def track_market_data(store, symbol, price, volume):
    event = DomainEvent(
        event_id=uuid4(),
        event_type=EventType.MARKET_DATA,
        aggregate_id=symbol,
        timestamp=datetime.utcnow(),
        data={"price": price, "volume": volume},
        metadata={"source": "market_feed"}
    )
    await store.append_event(event)


PATTERN 2: BATCH EVENT INGESTION
──────────────────────────────────

async def ingest_tick_data(store, ticks):
    events = [
        DomainEvent(
            event_id=uuid4(),
            event_type=EventType.MARKET_DATA,
            aggregate_id=tick["symbol"],
            timestamp=tick["timestamp"],
            data={"price": tick["price"], "volume": tick["volume"]}
        )
        for tick in ticks
    ]
    await store.append_events(events)  # Atomic batch


PATTERN 3: STRATEGY SIGNAL GENERATION
──────────────────────────────────────

async def record_strategy_signal(store, symbol, signal_type, confidence):
    event = DomainEvent(
        event_id=uuid4(),
        event_type=EventType.STRATEGY_SIGNAL,
        aggregate_id=symbol,
        timestamp=datetime.utcnow(),
        data={
            "signal": signal_type,
            "confidence": confidence,
            "strategy": "mean_reversion"
        },
        metadata={"version": "1.0"}
    )
    await store.append_event(event)


PATTERN 4: ORDER LIFECYCLE TRACKING
────────────────────────────────────

async def record_order_events(store, order_id, events_data):
    events = []
    
    # Order creation
    events.append(DomainEvent(
        event_id=uuid4(),
        event_type=EventType.ORDER_CREATED,
        aggregate_id=order_id,
        timestamp=events_data[0]["timestamp"],
        data=events_data[0]
    ))
    
    # Order fills
    for fill_data in events_data[1:-1]:
        events.append(DomainEvent(
            event_id=uuid4(),
            event_type=EventType.ORDER_FILLED,
            aggregate_id=order_id,
            timestamp=fill_data["timestamp"],
            data=fill_data
        ))
    
    # Order completion
    events.append(DomainEvent(
        event_id=uuid4(),
        event_type=EventType.ORDER_FILLED,
        aggregate_id=order_id,
        timestamp=events_data[-1]["timestamp"],
        data=events_data[-1]
    ))
    
    await store.append_events(events)


PATTERN 5: STATE RECONSTRUCTION
────────────────────────────────

async def reconstruct_order_state(store, order_id):
    events = await store.replay_events(order_id)
    
    state = {
        "order_id": order_id,
        "quantity": 0,
        "filled": 0,
        "status": "unknown",
        "fills": []
    }
    
    for event in events:
        if event.event_type == EventType.ORDER_CREATED:
            state.update(event.data)
            state["status"] = "created"
        
        elif event.event_type == EventType.ORDER_FILLED:
            state["filled"] += event.data.get("filled_quantity", 0)
            state["fills"].append(event.data)
            state["status"] = event.data.get("status", "filled")
        
        elif event.event_type == EventType.ORDER_CANCELLED:
            state["status"] = "cancelled"
            break
    
    return state


PATTERN 6: TIME-RANGE QUERIES
──────────────────────────────

async def get_trading_session_data(store, symbol, session_start, session_end):
    query = EventQuery(
        aggregate_id=symbol,
        start_time=session_start,
        end_time=session_end,
        limit=10000
    )
    return await store.get_events(query)


PATTERN 7: ANALYTICAL QUERIES
──────────────────────────────

async def get_recent_signals(store, limit=1000):
    return await store.get_events_by_type(
        EventType.STRATEGY_SIGNAL,
        limit=limit
    )


PATTERN 8: RECOVERY FROM CRASH
──────────────────────────────

async def recover_system_state(store):
    # Get all events since last checkpoint
    checkpoint = datetime.utcnow() - timedelta(hours=1)
    recent_events = await store.get_events_since(checkpoint)
    
    # Group by aggregate
    aggregates = {}
    for event in recent_events:
        if event.aggregate_id not in aggregates:
            aggregates[event.aggregate_id] = []
        aggregates[event.aggregate_id].append(event)
    
    # Reconstruct state for each aggregate
    system_state = {}
    for agg_id, events in aggregates.items():
        system_state[agg_id] = reconstruct_state(events)
    
    return system_state
"""


# PERFORMANCE CONSIDERATIONS

"""
1. CONNECTION POOLING
   - Default: 5-20 connections
   - Tunable for your workload
   - Monitor pool exhaustion

2. BATCH OPERATIONS
   - Append multiple events atomically
   - Better throughput than individual appends
   - Reduces transaction overhead

3. INDEXING STRATEGY
   - aggregate_id + timestamp (most common queries)
   - event_type + timestamp (for analytical queries)
   - Single timestamp for time-range scans

4. RETENTION POLICIES
   - Consider archiving old events
   - Materialized views for time-aggregated data
   - Purge migrated events safely

5. QUERY OPTIMIZATION
   - Always filter by aggregate_id when possible
   - Use time ranges to limit result sets
   - Pagination for large result sets
"""


# MIGRATION AND SCHEMA UPDATES

"""
ADDING NEW EVENT TYPES:

1. Update EventType enum in event_store.py:
   class EventType(str, Enum):
       NEW_EVENT_TYPE = "new_event_type"

2. Create migration in event_store_schema.py:
   SQL_SCHEMA_V4_MIGRATIONS = \"\"\"
   ALTER TYPE event_type ADD VALUE 'new_event_type';
   \"\"\"

3. Add to MIGRATION_STEPS list

4. Deploy:
   store = PostgresEventStore()
   await store.connect()  # Auto-applies migrations


MODIFYING EVENT DATA STRUCTURE:

1. Add new schema_version to event
2. Create migration with data transformation
3. Write versioned handlers in replay logic
4. Maintain backward compatibility
"""


# MONITORING AND ALERTING

"""
1. HEALTH CHECK
   healthy = await store.health_check()

2. EVENT COUNTS
   total = await store.get_event_count()
   symbol_events = await store.get_event_count("AAPL")

3. QUERY LATENCY
   - Monitor P50, P95, P99 query times
   - Alert if exceeds thresholds
   - Consider query optimization

4. STORAGE USAGE
   - Monitor table growth
   - Check index sizes
   - Plan archival strategy
"""


# TESTING

"""
RUN UNIT TESTS:

python -m pytest test_event_store.py -v

Or:

python test_event_store.py


KEY TEST AREAS:

1. Replay Consistency
   - Same events -> same state
   - Multiple replays identical
   - Temporal ordering maintained

2. Event Serialization
   - JSON roundtrips correct
   - Dict conversion preserves data

3. Query Filtering
   - By aggregate_id
   - By event_type
   - By time range
   - Pagination correctness

4. Immutability
   - Duplicate rejection
   - Update prevention
   - Delete prevention

5. Batch Operations
   - Atomic transactions
   - All-or-nothing semantics
"""


# DEPLOYMENT CHECKLIST

"""
PRE-DEPLOYMENT:
✓ Unit tests pass
✓ Connection pooling configured
✓ Database indexes verified
✓ Schema migrations tested
✓ Error handling tested
✓ Performance tested at scale

DEPLOYMENT:
✓ Backup existing database
✓ Run migrations in-order
✓ Verify schema integrity
✓ Health check passes
✓ Monitor initial traffic
✓ Have rollback plan

POST-DEPLOYMENT:
✓ Monitor query latency
✓ Check connection pool usage
✓ Verify event persistence
✓ Monitor error rates
✓ Plan for future scaling
"""


# TROUBLESHOOTING

"""
CONNECTION ERRORS:
- Check PostgreSQL is running
- Verify connection string
- Check firewall/networking
- Verify user permissions

SLOW QUERIES:
- Check indexes are created
- Use EXPLAIN ANALYZE
- Consider query rewrite
- Check table statistics

REPLICATION ISSUES:
- Verify network connectivity
- Check disk space
- Monitor WAL files
- Review replication lag

HIGH MEMORY USAGE:
- Check query limits
- Review pagination
- Monitor connection pool
- Consider archival
"""
