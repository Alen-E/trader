"""Redis-based fast-path guard for fill idempotency.

Implements:
- SETNX for atomic check-and-set
- TTL-based expiration (24 hours)
- Fallback to database for durability
"""

import redis
from typing import Tuple
import logging

logger = logging.getLogger(__name__)


class RedisIdempotencyGuard:
    """Fast-path guard using Redis SETNX.
    
    Flow:
    1. Try SETNX(key, value, EX 86400)  # 24 hour TTL
    2. If SUCCESS: New fill, proceed
    3. If FAILED: Duplicate, check database and ACK safely
    """
    
    def __init__(self, redis_client: redis.Redis, ttl_seconds: int = 86400):
        self.redis = redis_client
        self.ttl_seconds = ttl_seconds
    
    def _make_key(self, exchange: str, order_id: str, fill_id: str) -> str:
        """Generate Redis key for fill."""
        return f"fill:idempotency:{exchange}:{order_id}:{fill_id}"
    
    def check_and_record(self, exchange: str, order_id: str, fill_id: str) -> Tuple[bool, bool]:
        """Check if fill is duplicate and record it.
        
        Args:
            exchange: Exchange name
            order_id: Order ID
            fill_id: Fill ID
        
        Returns:
            (is_new, was_set_in_redis)
            - is_new=True: First time seeing this fill
            - is_new=False: Duplicate
            - was_set_in_redis: Whether Redis SETNX succeeded
        """
        key = self._make_key(exchange, order_id, fill_id)
        value = f"1"  # Minimal value, timestamp would be added by system
        
        try:
            # Atomic SETNX with TTL
            was_set = self.redis.set(
                key,
                value,
                ex=self.ttl_seconds,
                nx=True  # Only set if key doesn't exist
            )
            
            if was_set:
                logger.info(f"New fill recorded in Redis: {exchange}:{order_id}:{fill_id}")
                return True, True
            else:
                logger.warning(f"Duplicate fill detected in Redis: {exchange}:{order_id}:{fill_id}")
                return False, False
                
        except redis.ConnectionError as e:
            logger.error(f"Redis connection error: {e}. Falling back to database check.")
            # If Redis is down, return False to trigger database check
            # The database layer will enforce uniqueness
            return None, False  # Caller must check database
    
    def get_fill_age(self, exchange: str, order_id: str, fill_id: str) -> int:
        """Get time remaining for fill in cache (seconds)."""
        key = self._make_key(exchange, order_id, fill_id)
        ttl = self.redis.ttl(key)
        return ttl if ttl >= 0 else 0
    
    def clear_fill(self, exchange: str, order_id: str, fill_id: str) -> bool:
        """Remove fill from Redis cache (for testing/cleanup)."""
        key = self._make_key(exchange, order_id, fill_id)
        result = self.redis.delete(key)
        return result > 0
    
    def clear_all(self) -> int:
        """Clear all fill idempotency records (DANGEROUS - testing only)."""
        pattern = "fill:idempotency:*"
        keys = self.redis.keys(pattern)
        if keys:
            return self.redis.delete(*keys)
        return 0
    
    def get_stats(self) -> dict:
        """Get guard statistics."""
        pattern = "fill:idempotency:*"
        count = len(self.redis.keys(pattern))
        return {
            "total_fills_in_cache": count,
            "ttl_seconds": self.ttl_seconds
        }


class SafeAckHandler:
    """Safely acknowledge duplicate fills without processing.
    
    When a duplicate fill is detected:
    1. Log the duplicate (metrics)
    2. Return ACK to sender (they think it was processed)
    3. Don't apply balance changes
    4. Don't emit to ledger
    """
    
    def __init__(self):
        self.duplicate_count = 0
        self.safe_ack_count = 0
    
    def handle_duplicate_fill(self, exchange: str, order_id: str, fill_id: str) -> dict:
        """Generate safe ACK response for duplicate fill.
        
        Returns:
            {
                "status": "OK",
                "message": "Fill already processed",
                "fill_id": fill_id,
                "exchange": exchange,
                "duplicate": True
            }
        """
        self.duplicate_count += 1
        self.safe_ack_count += 1
        
        logger.warning(
            f"Duplicate fill safe ACK: {exchange}:{order_id}:{fill_id} "
            f"(duplicate #{self.duplicate_count})"
        )
        
        return {
            "status": "OK",
            "message": "Fill already processed",
            "fill_id": fill_id,
            "exchange": exchange,
            "order_id": order_id,
            "duplicate": True,
            "duplicate_count": self.duplicate_count
        }
    
    def get_stats(self) -> dict:
        """Get handler statistics."""
        return {
            "total_duplicate_fills": self.duplicate_count,
            "safe_acks_issued": self.safe_ack_count,
            "safety_ratio": (
                self.safe_ack_count / (self.duplicate_count + 1) if self.duplicate_count > 0 else 0
            )
        }
