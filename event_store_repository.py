"""
PostgreSQL EventStore Repository Implementation.
Production-grade event persistence with async I/O and connection pooling.
"""

import asyncio
import json
from datetime import datetime
from typing import List, Optional
from uuid import UUID
import asyncpg
from contextlib import asynccontextmanager

from event_store import (
    DomainEvent,
    EventStore,
    EventType,
    EventQuery,
    EventStoreException,
    EventStoreConnectionError,
    EventStorePersistenceError,
    EventStoreQueryError,
)
from event_store_schema import SQL_SCHEMA_V1, MIGRATION_STEPS


class PostgresEventStore(EventStore):
    """
    PostgreSQL-based event store implementation.
    
    Features:
    - Append-only storage with immutability guarantees
    - Deterministic replay with ordering by (timestamp, id)
    - Connection pooling for high throughput
    - Async/await for non-blocking I/O
    - Transactional safety
    """
    
    def __init__(
        self,
        host: str = "localhost",
        port: int = 5432,
        user: str = "postgres",
        password: str = "postgres",
        database: str = "event_store",
        min_pool_size: int = 5,
        max_pool_size: int = 20,
    ):
        """
        Initialize PostgreSQL event store.
        
        Args:
            host: Database host
            port: Database port
            user: Database user
            password: Database password
            database: Database name
            min_pool_size: Minimum connection pool size
            max_pool_size: Maximum connection pool size
        """
        self.host = host
        self.port = port
        self.user = user
        self.password = password
        self.database = database
        self.min_pool_size = min_pool_size
        self.max_pool_size = max_pool_size
        self.pool: Optional[asyncpg.Pool] = None
    
    async def connect(self) -> None:
        """Establish connection pool to PostgreSQL."""
        try:
            self.pool = await asyncpg.create_pool(
                host=self.host,
                port=self.port,
                user=self.user,
                password=self.password,
                database=self.database,
                min_size=self.min_pool_size,
                max_size=self.max_pool_size,
                command_timeout=60,
            )
            await self._initialize_schema()
        except asyncpg.PostgresError as e:
            raise EventStoreConnectionError(f"Failed to connect to PostgreSQL: {e}")
    
    async def _initialize_schema(self) -> None:
        """Initialize database schema if not exists."""
        if not self.pool:
            raise EventStoreConnectionError("Connection pool not initialized")
        
        async with self.pool.acquire() as conn:
            # Check schema version
            schema_version = await self._get_schema_version(conn)
            
            if schema_version == 0:
                # First time setup
                await conn.execute(SQL_SCHEMA_V1)
            else:
                # Apply any migrations
                await self._apply_migrations(conn, schema_version)
    
    async def _get_schema_version(self, conn: asyncpg.Connection) -> int:
        """Get current schema version from database."""
        try:
            # Check if migration table exists
            result = await conn.fetchval(
                """
                SELECT to_regclass('schema_migrations');
                """
            )
            if result is None:
                return 0  # Schema not initialized
            
            # Get latest version
            version = await conn.fetchval(
                """
                SELECT MAX(version) FROM schema_migrations;
                """
            )
            return version or 0
        except asyncpg.PostgresError:
            return 0
    
    async def _apply_migrations(self, conn: asyncpg.Connection, current_version: int) -> None:
        """Apply pending migrations."""
        for migration in MIGRATION_STEPS:
            if migration["version"] > current_version:
                try:
                    await conn.execute(migration["sql"])
                except asyncpg.PostgresError as e:
                    raise EventStorePersistenceError(f"Migration {migration['version']} failed: {e}")
    
    @asynccontextmanager
    async def _get_connection(self):
        """Context manager to get connection from pool."""
        if not self.pool:
            raise EventStoreConnectionError("Connection pool not initialized")
        
        conn = await self.pool.acquire()
        try:
            yield conn
        finally:
            await self.pool.release(conn)
    
    async def append_event(self, event: DomainEvent) -> None:
        """Append a single event to the store."""
        try:
            async with self._get_connection() as conn:
                await conn.execute(
                    """
                    INSERT INTO events (event_id, event_type, aggregate_id, timestamp, 
                                       schema_version, data, metadata)
                    VALUES ($1, $2, $3, $4, $5, $6, $7)
                    """,
                    str(event.event_id),
                    event.event_type.value,
                    event.aggregate_id,
                    event.timestamp,
                    event.schema_version,
                    json.dumps(event.data),
                    json.dumps(event.metadata),
                )
        except asyncpg.UniqueViolationError as e:
            raise EventStorePersistenceError(f"Event already exists: {e}")
        except asyncpg.PostgresError as e:
            raise EventStorePersistenceError(f"Failed to append event: {e}")
    
    async def append_events(self, events: List[DomainEvent]) -> None:
        """Batch append multiple events atomically."""
        if not events:
            return
        
        try:
            async with self._get_connection() as conn:
                async with conn.transaction():
                    for event in events:
                        await conn.execute(
                            """
                            INSERT INTO events (event_id, event_type, aggregate_id, timestamp, 
                                               schema_version, data, metadata)
                            VALUES ($1, $2, $3, $4, $5, $6, $7)
                            """,
                            str(event.event_id),
                            event.event_type.value,
                            event.aggregate_id,
                            event.timestamp,
                            event.schema_version,
                            json.dumps(event.data),
                            json.dumps(event.metadata),
                        )
        except asyncpg.PostgresError as e:
            raise EventStorePersistenceError(f"Batch append failed: {e}")
    
    async def get_events(self, query: EventQuery) -> List[DomainEvent]:
        """Query events with filtering and pagination."""
        try:
            async with self._get_connection() as conn:
                sql = "SELECT * FROM events WHERE 1=1"
                params = []
                param_count = 1
                
                if query.aggregate_id:
                    sql += f" AND aggregate_id = ${param_count}"
                    params.append(query.aggregate_id)
                    param_count += 1
                
                if query.event_type:
                    sql += f" AND event_type = ${param_count}"
                    params.append(query.event_type.value)
                    param_count += 1
                
                if query.start_time:
                    sql += f" AND timestamp >= ${param_count}"
                    params.append(query.start_time)
                    param_count += 1
                
                if query.end_time:
                    sql += f" AND timestamp <= ${param_count}"
                    params.append(query.end_time)
                    param_count += 1
                
                sql += " ORDER BY timestamp ASC, id ASC"
                sql += f" LIMIT ${param_count} OFFSET ${param_count + 1}"
                params.extend([query.limit, query.offset])
                
                rows = await conn.fetch(sql, *params)
                return [self._row_to_event(row) for row in rows]
        except asyncpg.PostgresError as e:
            raise EventStoreQueryError(f"Query failed: {e}")
    
    async def get_events_for_aggregate(self, aggregate_id: str) -> List[DomainEvent]:
        """Get all events for a specific aggregate in replay order."""
        try:
            async with self._get_connection() as conn:
                rows = await conn.fetch(
                    """
                    SELECT * FROM events
                    WHERE aggregate_id = $1
                    ORDER BY timestamp ASC, id ASC
                    """,
                    aggregate_id,
                )
                return [self._row_to_event(row) for row in rows]
        except asyncpg.PostgresError as e:
            raise EventStoreQueryError(f"Failed to get aggregate events: {e}")
    
    async def get_events_by_type(self, event_type: EventType, limit: int = 1000) -> List[DomainEvent]:
        """Get events filtered by type."""
        try:
            async with self._get_connection() as conn:
                rows = await conn.fetch(
                    """
                    SELECT * FROM events
                    WHERE event_type = $1
                    ORDER BY timestamp DESC
                    LIMIT $2
                    """,
                    event_type.value,
                    limit,
                )
                return [self._row_to_event(row) for row in rows]
        except asyncpg.PostgresError as e:
            raise EventStoreQueryError(f"Failed to get events by type: {e}")
    
    async def get_events_since(self, timestamp: datetime) -> List[DomainEvent]:
        """Get all events since a given timestamp."""
        try:
            async with self._get_connection() as conn:
                rows = await conn.fetch(
                    """
                    SELECT * FROM events
                    WHERE timestamp >= $1
                    ORDER BY timestamp ASC, id ASC
                    """,
                    timestamp,
                )
                return [self._row_to_event(row) for row in rows]
        except asyncpg.PostgresError as e:
            raise EventStoreQueryError(f"Failed to get events since: {e}")
    
    async def replay_events(self, aggregate_id: str) -> List[DomainEvent]:
        """Replay all events for an aggregate in deterministic order."""
        # This is identical to get_events_for_aggregate, but explicit for clarity
        return await self.get_events_for_aggregate(aggregate_id)
    
    async def get_event_count(self, aggregate_id: Optional[str] = None) -> int:
        """Get event count, optionally filtered by aggregate."""
        try:
            async with self._get_connection() as conn:
                if aggregate_id:
                    count = await conn.fetchval(
                        "SELECT COUNT(*) FROM events WHERE aggregate_id = $1",
                        aggregate_id,
                    )
                else:
                    count = await conn.fetchval("SELECT COUNT(*) FROM events")
                return count or 0
        except asyncpg.PostgresError as e:
            raise EventStoreQueryError(f"Failed to get event count: {e}")
    
    async def health_check(self) -> bool:
        """Health check connectivity to event store."""
        try:
            if not self.pool:
                return False
            
            async with self._get_connection() as conn:
                result = await conn.fetchval("SELECT 1")
                return result == 1
        except Exception:
            return False
    
    async def close(self) -> None:
        """Close connection pool."""
        if self.pool:
            await self.pool.close()
            self.pool = None
    
    @staticmethod
    def _row_to_event(row: asyncpg.Record) -> DomainEvent:
        """Convert database row to DomainEvent."""
        return DomainEvent(
            event_id=UUID(row["event_id"]),
            event_type=EventType(row["event_type"]),
            aggregate_id=row["aggregate_id"],
            timestamp=row["timestamp"],
            schema_version=row["schema_version"],
            data=row["data"] or {},
            metadata=row["metadata"] or {},
        )


class EventStoreFactory:
    """Factory for creating and managing EventStore instances."""
    
    _instance: Optional[PostgresEventStore] = None
    _lock = asyncio.Lock()
    
    @classmethod
    async def get_instance(cls, **kwargs) -> PostgresEventStore:
        """Get or create singleton EventStore instance."""
        if cls._instance is None:
            async with cls._lock:
                if cls._instance is None:
                    cls._instance = PostgresEventStore(**kwargs)
                    await cls._instance.connect()
        return cls._instance
    
    @classmethod
    async def create_instance(**kwargs) -> PostgresEventStore:
        """Create a new EventStore instance (not singleton)."""
        store = PostgresEventStore(**kwargs)
        await store.connect()
        return store
