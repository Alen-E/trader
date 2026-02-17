"""Durable fill ID store for idempotency enforcement.

Ensures exactly-once execution semantics by persisting processed fill IDs.
Uses SQLite for durability and deterministic behavior.
"""

import logging
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Optional, List, Tuple
from decimal import Decimal

logger = logging.getLogger(__name__)


class FillStore:
    """Durable storage for processed fill IDs.
    
    Tracks:
    - order_id: The order that was filled
    - fill_id: Unique fill identifier (may be UUID or sequential)
    - exchange_trade_id: Exchange/broker assigned trade ID
    - processed_at: UTC timestamp of processing
    - notional_value: Amount of the fill for audit
    
    Persists to SQLite for durability across service restarts.
    """
    
    def __init__(self, db_path: Optional[str] = None):
        """Initialize fill store.
        
        Args:
            db_path: Path to SQLite database. Defaults to /tmp/fills.db
        """
        if db_path is None:
            # Use temp directory for test, configurable for production
            db_path = str(Path("/tmp/fills.db"))
        
        self.db_path = db_path
        self._init_schema()
        logger.info(f"FillStore initialized at {self.db_path}")
    
    def _init_schema(self) -> None:
        """Initialize database schema if needed."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Create fills table if not exists
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS fills (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    order_id TEXT NOT NULL,
                    fill_id TEXT NOT NULL UNIQUE,
                    exchange_trade_id TEXT NOT NULL,
                    processed_at INTEGER NOT NULL,
                    notional_value REAL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                )
            """)
            
            # Create index for fast lookups
            cursor.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_fill_id 
                ON fills(fill_id)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_order_id 
                ON fills(order_id)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_exchange_trade_id 
                ON fills(exchange_trade_id)
            """)
            
            conn.commit()
            conn.close()
            logger.debug("FillStore schema initialized")
        except sqlite3.Error as e:
            logger.error(f"Failed to initialize schema: {e}")
            raise
    
    def record_fill(self, 
                   order_id: str, 
                   fill_id: str,
                   exchange_trade_id: str,
                   notional_value: Optional[Decimal] = None) -> bool:
        """Record a processed fill.
        
        Args:
            order_id: The order that was filled.
            fill_id: Unique fill identifier.
            exchange_trade_id: Exchange-assigned trade ID.
            notional_value: Optional notional value for audit.
            
        Returns:
            True if fill was recorded (first time), False if duplicate.
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            timestamp_ms = int(datetime.utcnow().timestamp() * 1000)
            
            # Try to insert - will fail if fill_id already exists (UNIQUE constraint)
            try:
                cursor.execute("""
                    INSERT INTO fills (order_id, fill_id, exchange_trade_id, processed_at, notional_value)
                    VALUES (?, ?, ?, ?, ?)
                """, (order_id, fill_id, exchange_trade_id, timestamp_ms, 
                      float(notional_value) if notional_value else None))
                
                conn.commit()
                logger.info(f"Fill recorded: order_id={order_id}, fill_id={fill_id}, exchange_trade_id={exchange_trade_id}")
                return True
            
            except sqlite3.IntegrityError:
                # Fill already processed - this is a duplicate
                logger.warning(f"Duplicate fill detected: fill_id={fill_id}, order_id={order_id}")
                return False
        
        except sqlite3.Error as e:
            logger.error(f"Failed to record fill: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def is_fill_processed(self, fill_id: str) -> bool:
        """Check if a fill has already been processed.
        
        Args:
            fill_id: Fill identifier to check.
            
        Returns:
            True if fill was already processed, False otherwise.
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT 1 FROM fills WHERE fill_id = ?", (fill_id,))
            result = cursor.fetchone() is not None
            
            return result
        except sqlite3.Error as e:
            logger.error(f"Failed to check fill: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def get_fills_by_order(self, order_id: str) -> List[Tuple[str, str, int]]:
        """Get all fills for an order.
        
        Args:
            order_id: Order ID to query.
            
        Returns:
            List of (fill_id, exchange_trade_id, processed_at_ms) tuples.
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT fill_id, exchange_trade_id, processed_at 
                FROM fills 
                WHERE order_id = ?
                ORDER BY processed_at ASC
            """, (order_id,))
            
            results = cursor.fetchall()
            return results
        except sqlite3.Error as e:
            logger.error(f"Failed to query fills: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def get_all_fills(self) -> List[Tuple[str, str, str, int]]:
        """Get all processed fills.
        
        Returns:
            List of (order_id, fill_id, exchange_trade_id, processed_at_ms) tuples.
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("""
                SELECT order_id, fill_id, exchange_trade_id, processed_at 
                FROM fills 
                ORDER BY processed_at DESC
            """)
            
            results = cursor.fetchall()
            return results
        except sqlite3.Error as e:
            logger.error(f"Failed to query all fills: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def get_fill_count(self) -> int:
        """Get total number of processed fills.
        
        Returns:
            Count of fills in store.
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("SELECT COUNT(*) FROM fills")
            result = cursor.fetchone()[0]
            return result
        except sqlite3.Error as e:
            logger.error(f"Failed to count fills: {e}")
            raise
        finally:
            if conn:
                conn.close()
    
    def clear(self) -> None:
        """Clear all fills (for testing only).
        
        WARNING: This should only be used in testing or manual recovery.
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute("DELETE FROM fills")
            conn.commit()
            logger.warning("All fills cleared from store")
        except sqlite3.Error as e:
            logger.error(f"Failed to clear fills: {e}")
            raise
        finally:
            if conn:
                conn.close()
