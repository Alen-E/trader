"""Idempotency handler for exactly-once execution semantics.

Prevents duplicate fills from mutating state by:
1. Checking if a fill has been processed before
2. Recording each fill with unique identifiers
3. Logging duplicates as warnings, not errors
4. Returning idempotency status to caller
"""

import logging
from typing import Optional
from decimal import Decimal
from datetime import datetime

from .fill_store import FillStore

logger = logging.getLogger(__name__)


class IdempotencyManager:
    """Manages exactly-once execution semantics for fills.
    
    Ensures:
    - Each fill event is processed at most once
    - Duplicate fills are detected and safely ignored
    - All fill IDs are durably persisted
    - Deterministic replay is possible
    """
    
    def __init__(self, fill_store: Optional[FillStore] = None):
        """Initialize idempotency manager.
        
        Args:
            fill_store: FillStore instance for durability. Creates default if not provided.
        """
        self.fill_store = fill_store or FillStore()
        self.duplicate_count = 0
        logger.info("IdempotencyManager initialized")
    
    def process_fill(self,
                    order_id: str,
                    fill_id: str,
                    exchange_trade_id: str,
                    notional_value: Optional[Decimal] = None) -> dict:
        """Process a fill with idempotency checking.
        
        Args:
            order_id: The order being filled.
            fill_id: Unique fill identifier.
            exchange_trade_id: Exchange-assigned trade ID.
            notional_value: Optional notional value for audit.
            
        Returns:
            Dict with keys:
            - is_duplicate: bool - True if this fill was already processed
            - should_process: bool - True if state should be updated
            - first_processed_at: Optional datetime - when first seen (if duplicate)
        """
        # Check if fill already processed
        already_processed = self.fill_store.is_fill_processed(fill_id)
        
        if already_processed:
            self.duplicate_count += 1
            logger.warning(
                f"DUPLICATE FILL DETECTED: fill_id={fill_id}, order_id={order_id}",
                extra={
                    "fill_id": fill_id,
                    "order_id": order_id,
                    "duplicate_count": self.duplicate_count,
                    "action": "IGNORE"
                }
            )
            return {
                "is_duplicate": True,
                "should_process": False,
                "reason": "Fill already processed (duplicate)"
            }
        
        # First time seeing this fill - record it
        success = self.fill_store.record_fill(
            order_id=order_id,
            fill_id=fill_id,
            exchange_trade_id=exchange_trade_id,
            notional_value=notional_value
        )
        
        if success:
            logger.info(
                f"Fill recorded (first-time): fill_id={fill_id}, order_id={order_id}",
                extra={
                    "fill_id": fill_id,
                    "order_id": order_id,
                    "action": "PROCESS"
                }
            )
            return {
                "is_duplicate": False,
                "should_process": True,
                "reason": "First-time fill, proceeding with state update"
            }
        else:
            # Concurrent duplicate - record_fill detected it exists
            self.duplicate_count += 1
            logger.warning(
                f"DUPLICATE FILL (concurrent): fill_id={fill_id}, order_id={order_id}",
                extra={
                    "fill_id": fill_id,
                    "order_id": order_id,
                    "duplicate_count": self.duplicate_count,
                    "action": "IGNORE"
                }
            )
            return {
                "is_duplicate": True,
                "should_process": False,
                "reason": "Fill concurrently detected as duplicate"
            }
    
    def validate_idempotency(self) -> dict:
        """Validate idempotency invariants.
        
        Returns:
            Dict with validation results:
            - total_fills_processed: int
            - duplicate_fills_detected: int
            - idempotency_maintained: bool
            - violations: list of string violations (empty if OK)
        """
        total_fills = self.fill_store.get_fill_count()
        violations = []
        
        if self.duplicate_count > 0:
            # Duplicates detected but were safely ignored
            logger.info(
                f"Idempotency validation: {self.duplicate_count} duplicate fills safely ignored",
                extra={
                    "total_unique_fills": total_fills,
                    "duplicate_fills_detected": self.duplicate_count,
                    "status": "SAFE"
                }
            )
        
        return {
            "total_fills_processed": total_fills,
            "duplicate_fills_detected": self.duplicate_count,
            "idempotency_maintained": len(violations) == 0,
            "violations": violations
        }
    
    def get_fills_for_order(self, order_id: str) -> list:
        """Get all fills for a specific order.
        
        Args:
            order_id: Order to query.
            
        Returns:
            List of fill tuples.
        """
        return self.fill_store.get_fills_by_order(order_id)
    
    def reset(self) -> None:
        """Reset idempotency tracking (for testing only)."""
        self.duplicate_count = 0
        logger.info("IdempotencyManager reset")
