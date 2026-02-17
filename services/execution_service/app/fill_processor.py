"""Fill processor with idempotency enforcement.

Handles incoming fill events, ensures exactly-once semantics,
and prevents duplicate fills from mutating state.
"""

import logging
from decimal import Decimal
from typing import Optional, Tuple
from datetime import datetime

from .models import FillEvent, Order, OrderStatus, Side
from .storage import IdempotencyManager, FillStore

logger = logging.getLogger(__name__)


class FillProcessor:
    """Processes fill events with exactly-once semantics.
    
    Guarantees:
    - Each fill mutates state at most once
    - Duplicate fills are safely ignored
    - All fills are durably persisted
    - Deterministic replay is possible
    """
    
    def __init__(self, idempotency_manager: Optional[IdempotencyManager] = None):
        """Initialize fill processor.
        
        Args:
            idempotency_manager: IdempotencyManager for duplicate detection.
                                 Creates default if not provided.
        """
        self.idempotency = idempotency_manager or IdempotencyManager()
        self.processed_fill_count = 0
        self.duplicate_fill_count = 0
        logger.info("FillProcessor initialized")
    
    def process_fill(self, fill_event: FillEvent) -> Tuple[bool, str]:
        """Process a fill event with idempotency checking.
        
        Args:
            fill_event: FillEvent to process.
            
        Returns:
            Tuple of (should_update_state, reason_or_fill_id)
            - If True: state should be updated, second value is fill_id
            - If False: duplicate detected, state unchanged, second value is reason
        """
        # Check idempotency
        result = self.idempotency.process_fill(
            order_id=fill_event.order_id,
            fill_id=fill_event.fill_id,
            exchange_trade_id=fill_event.exchange_trade_id,
            notional_value=fill_event.notional_value
        )
        
        if result["is_duplicate"]:
            self.duplicate_fill_count += 1
            logger.warning(
                f"Duplicate fill ignored: fill_id={fill_event.fill_id}, "
                f"order_id={fill_event.order_id} - balance and position UNCHANGED",
                extra={
                    "fill_id": fill_event.fill_id,
                    "order_id": fill_event.order_id,
                    "action": "IGNORE_DUPLICATE",
                    "duplicate_count": self.duplicate_fill_count
                }
            )
            return False, f"DUPLICATE: {result['reason']}"
        
        self.processed_fill_count += 1
        logger.info(
            f"Fill approved for processing: fill_id={fill_event.fill_id}, "
            f"order_id={fill_event.order_id}, quantity={fill_event.filled_quantity}",
            extra={
                "fill_id": fill_event.fill_id,
                "order_id": fill_event.order_id,
                "action": "PROCESS_FILL"
            }
        )
        return True, fill_event.fill_id
    
    def apply_fill_to_balance(self,
                             balance: Decimal,
                             fill_event: FillEvent,
                             fee: Decimal = Decimal("0")) -> Decimal:
        """Apply fill to balance (only call if process_fill returned True).
        
        Args:
            balance: Current balance (Decimal).
            fill_event: FillEvent being applied.
            fee: Fee to deduct from balance (Decimal).
            
        Returns:
            Updated balance (Decimal).
        """
        # For BUY: balance decreases (outflow)
        # For SELL: balance increases (inflow)
        # This is inferred from whether notional is positive/negative
        
        # Default: assume SELL (inflow) if notional is positive
        notional = fill_event.notional_value
        
        new_balance = balance + notional - fee
        
        logger.debug(
            f"Balance updated: {balance} -> {new_balance} "
            f"(notional={notional}, fee={fee})",
            extra={
                "old_balance": float(balance),
                "new_balance": float(new_balance),
                "notional": float(notional),
                "fee": float(fee)
            }
        )
        
        return new_balance
    
    def validate_fill_idempotency(self) -> dict:
        """Validate idempotency invariants.
        
        Returns:
            Dict with validation results.
        """
        return self.idempotency.validate_idempotency()
    
    def get_stats(self) -> dict:
        """Get fill processing statistics.
        
        Returns:
            Dict with processing stats.
        """
        return {
            "processed_fills": self.processed_fill_count,
            "duplicate_fills": self.duplicate_fill_count,
            "total_events": self.processed_fill_count + self.duplicate_fill_count
        }
    
    def reset(self) -> None:
        """Reset processor (for testing only)."""
        self.processed_fill_count = 0
        self.duplicate_fill_count = 0
        self.idempotency.reset()
        logger.info("FillProcessor reset")
