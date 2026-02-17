"""Immutable trading ledger with full audit trail.

Records all balance changes, trades, fees, and PnL realization.
Suitable for regulatory reporting and backtesting analysis.
"""

import logging
from dataclasses import dataclass
from decimal import Decimal
from typing import List, Optional
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class LedgerEventType(str, Enum):
    """Types of ledger events."""
    TRADE_EXECUTED = "TRADE_EXECUTED"
    TRADE_REJECTED = "TRADE_REJECTED"
    FEE_CHARGED = "FEE_CHARGED"
    PNL_REALIZED = "PNL_REALIZED"
    BALANCE_UPDATE = "BALANCE_UPDATE"
    POSITION_OPENED = "POSITION_OPENED"
    POSITION_CLOSED = "POSITION_CLOSED"


@dataclass(frozen=True)
class LedgerEntry:
    """Immutable ledger entry.
    
    Attributes:
        timestamp: UTC timestamp in milliseconds.
        event: Event type from LedgerEventType.
        amount: Amount involved (Decimal).
        balance_after: Portfolio balance after event (Decimal).
        description: Human-readable description.
        order_id: Related order ID if applicable.
    """
    timestamp: int
    event: str
    amount: Decimal
    balance_after: Decimal
    description: str = ""
    order_id: Optional[str] = None


class Ledger:
    """Immutable transaction ledger with analytics.
    
    Records all balance changes for audit trail and analysis.
    All entries are frozen (immutable) after recording.
    """
    
    def __init__(self):
        """Initialize empty ledger."""
        self.entries: List[LedgerEntry] = []
        logger.debug("Ledger initialized")
    
    def record(self, 
              event: str,
              amount: Decimal,
              balance: Decimal,
              description: str = "",
              order_id: Optional[str] = None) -> None:
        """Record a ledger entry (immutable).
        
        Args:
            event: Event type (TRADE_EXECUTED, FEE_CHARGED, etc).
            amount: Amount involved (Decimal).
            balance: Portfolio balance after event (Decimal).
            description: Optional human-readable description.
            order_id: Optional related order ID.
        """
        entry = LedgerEntry(
            timestamp=int(datetime.utcnow().timestamp() * 1000),
            event=event,
            amount=amount,
            balance_after=balance,
            description=description,
            order_id=order_id
        )
        self.entries.append(entry)
        logger.debug(f"Recorded: {event} {amount} (balance: {balance})")
    
    def get_balance_history(self) -> List[tuple]:
        """Get all balance history as (timestamp, balance) tuples.
        
        Returns:
            List of (timestamp_ms, balance) tuples.
        """
        return [(entry.timestamp, entry.balance_after) for entry in self.entries]
    
    def get_total_fees(self) -> Decimal:
        """Calculate total fees paid.
        
        Returns:
            Sum of all FEE_CHARGED entries (Decimal, positive).
        """
        return sum(
            (entry.amount for entry in self.entries 
             if entry.event == LedgerEventType.FEE_CHARGED),
            Decimal("0")
        )
    
    def get_realized_pnl(self) -> Decimal:
        """Calculate total realized PnL.
        
        Returns:
            Sum of all realized PnL entries (Decimal).
        """
        return sum(
            (entry.amount for entry in self.entries 
             if entry.event == LedgerEventType.PNL_REALIZED),
            Decimal("0")
        )
    
    def get_trades(self) -> List[LedgerEntry]:
        """Get all trade execution entries.
        
        Returns:
            List of TRADE_EXECUTED entries.
        """
        return [
            entry for entry in self.entries 
            if entry.event == LedgerEventType.TRADE_EXECUTED
        ]
    
    def get_rejections(self) -> List[LedgerEntry]:
        """Get all rejected trade entries.
        
        Returns:
            List of TRADE_REJECTED entries.
        """
        return [
            entry for entry in self.entries 
            if entry.event == LedgerEventType.TRADE_REJECTED
        ]
    
    def get_entry_count(self) -> int:
        """Get total number of ledger entries.
        
        Returns:
            Number of recorded entries.
        """
        return len(self.entries)
    
    def get_entries_by_type(self, event_type: str) -> List[LedgerEntry]:
        """Get all entries of a specific type.
        
        Args:
            event_type: Event type to filter by.
            
        Returns:
            List of matching entries.
        """
        return [entry for entry in self.entries if entry.event == event_type]
    
    def export_csv(self) -> str:
        """Export ledger as CSV format.
        
        Returns:
            CSV string with all ledger entries.
        """
        lines = [
            "timestamp,event,amount,balance_after,description,order_id"
        ]
        for entry in self.entries:
            lines.append(
                f"{entry.timestamp},{entry.event},{entry.amount},"
                f"{entry.balance_after},\"{entry.description}\","
                f"{entry.order_id or ''}"
            )
        return "\n".join(lines)
