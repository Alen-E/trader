"""
Reconciliation Engine

Periodically reconciles exchange state with internal ledger.
Detects drift and emits audit events.
"""

import logging
from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Tuple
from enum import Enum

from .canonical_models import CanonicalBalance, CanonicalOrder, OrderStatus

logger = logging.getLogger(__name__)


class ReconciliationStatus(str, Enum):
    """Reconciliation result status."""
    MATCHED = "matched"
    DRIFT_DETECTED = "drift_detected"
    MISSING_DATA = "missing_data"
    ERROR = "error"


@dataclass(frozen=True)
class ReconciliationEvent:
    """Audit event for reconciliation result."""
    
    timestamp: datetime
    status: ReconciliationStatus
    asset: Optional[str] = None
    exchange_value: Optional[Decimal] = None
    ledger_value: Optional[Decimal] = None
    drift_amount: Optional[Decimal] = None
    drift_percent: Optional[Decimal] = None
    details: str = ""
    
    def is_critical(self) -> bool:
        """True if this drift is critical (>5% or >$1000)."""
        if not self.drift_amount:
            return False
        
        abs_drift = abs(self.drift_amount)
        return abs_drift > Decimal("1000") or (
            self.drift_percent and abs(self.drift_percent) > Decimal("5")
        )


class ReconciliationEngine:
    """Reconciles exchange state with internal ledger."""
    
    def __init__(self):
        self.events: List[ReconciliationEvent] = []
        self.last_reconciliation: Optional[datetime] = None
        self.reconciliation_interval: timedelta = timedelta(minutes=5)
        self.balance_history: Dict[str, List[Decimal]] = {}
    
    async def reconcile_balances(
        self,
        exchange_balances: Dict[str, Decimal],
        ledger_balances: Dict[str, Decimal],
    ) -> List[ReconciliationEvent]:
        """
        Reconcile balances between exchange and ledger.
        
        Returns:
            List of ReconciliationEvent for any mismatches
        """
        events = []
        all_assets = set(exchange_balances.keys()) | set(ledger_balances.keys())
        
        for asset in all_assets:
            exchange_value = exchange_balances.get(asset, Decimal("0"))
            ledger_value = ledger_balances.get(asset, Decimal("0"))
            
            if exchange_value == ledger_value:
                # Perfect match
                event = ReconciliationEvent(
                    timestamp=datetime.utcnow(),
                    status=ReconciliationStatus.MATCHED,
                    asset=asset,
                    exchange_value=exchange_value,
                    ledger_value=ledger_value,
                    details=f"{asset}: {exchange_value}",
                )
            else:
                # Drift detected
                drift_amount = exchange_value - ledger_value
                drift_percent = (
                    (drift_amount / ledger_value * Decimal("100"))
                    if ledger_value != 0 else Decimal("0")
                )
                
                event = ReconciliationEvent(
                    timestamp=datetime.utcnow(),
                    status=ReconciliationStatus.DRIFT_DETECTED,
                    asset=asset,
                    exchange_value=exchange_value,
                    ledger_value=ledger_value,
                    drift_amount=drift_amount,
                    drift_percent=drift_percent,
                    details=(
                        f"{asset}: Exchange={exchange_value}, "
                        f"Ledger={ledger_value}, "
                        f"Drift={drift_amount} ({drift_percent:.2f}%)"
                    ),
                )
                
                if event.is_critical():
                    logger.critical(f"CRITICAL RECONCILIATION DRIFT: {event.details}")
                else:
                    logger.warning(f"Reconciliation drift: {event.details}")
            
            events.append(event)
            self.events.append(event)
            
            # Track history
            if asset not in self.balance_history:
                self.balance_history[asset] = []
            self.balance_history[asset].append(exchange_value)
        
        self.last_reconciliation = datetime.utcnow()
        return events
    
    async def reconcile_orders(
        self,
        exchange_orders: List[Dict],
        ledger_orders: List[Dict],
    ) -> Tuple[bool, str]:
        """
        Reconcile open orders.
        
        Returns:
            Tuple of (matched: bool, summary: str)
        """
        try:
            exchange_ids = {o.get("order_id") for o in exchange_orders}
            ledger_ids = {o.get("order_id") for o in ledger_orders}
            
            missing_in_ledger = exchange_ids - ledger_ids
            missing_in_exchange = ledger_ids - exchange_ids
            
            if missing_in_ledger:
                logger.warning(
                    f"Orders in exchange but not in ledger: {missing_in_ledger}"
                )
            
            if missing_in_exchange:
                logger.warning(
                    f"Orders in ledger but not in exchange: {missing_in_exchange}"
                )
            
            matched = not (missing_in_ledger or missing_in_exchange)
            summary = (
                f"Exchange orders: {len(exchange_ids)}, "
                f"Ledger orders: {len(ledger_ids)}, "
                f"Missing in ledger: {len(missing_in_ledger)}, "
                f"Missing in exchange: {len(missing_in_exchange)}"
            )
            
            return matched, summary
        
        except Exception as e:
            logger.error(f"Order reconciliation failed: {e}")
            return False, str(e)
    
    async def detect_lost_fills(
        self,
        exchange_fills: List[Dict],
        ledger_fills: List[Dict],
    ) -> List[Dict]:
        """
        Detect fills that appear on exchange but not in ledger.
        These indicate missing trade events.
        
        Returns:
            List of lost fills
        """
        exchange_fill_ids = {f.get("fill_id") for f in exchange_fills}
        ledger_fill_ids = {f.get("fill_id") for f in ledger_fills}
        
        lost_fill_ids = exchange_fill_ids - ledger_fill_ids
        lost_fills = [f for f in exchange_fills if f.get("fill_id") in lost_fill_ids]
        
        if lost_fills:
            logger.critical(f"LOST FILLS DETECTED: {len(lost_fills)} fills")
            for fill in lost_fills:
                logger.critical(f"  Lost fill: {fill}")
        
        return lost_fills
    
    def get_reconciliation_status(self) -> Dict:
        """Get current reconciliation status."""
        recent_events = self.events[-100:]  # Last 100 events
        critical_count = sum(1 for e in recent_events if e.is_critical())
        matched_count = sum(
            1 for e in recent_events
            if e.status == ReconciliationStatus.MATCHED
        )
        drift_count = sum(
            1 for e in recent_events
            if e.status == ReconciliationStatus.DRIFT_DETECTED
        )
        
        return {
            "last_reconciliation": (
                self.last_reconciliation.isoformat()
                if self.last_reconciliation else None
            ),
            "total_events": len(self.events),
            "recent_matched": matched_count,
            "recent_drifts": drift_count,
            "critical_drifts": critical_count,
            "next_reconciliation": (
                (self.last_reconciliation + self.reconciliation_interval).isoformat()
                if self.last_reconciliation else None
            ),
        }
    
    def get_balance_trend(self, asset: str) -> Optional[Dict]:
        """Get balance trend for an asset."""
        if asset not in self.balance_history:
            return None
        
        history = self.balance_history[asset]
        if len(history) < 2:
            return None
        
        avg = sum(history) / len(history)
        min_val = min(history)
        max_val = max(history)
        latest = history[-1]
        
        return {
            "asset": asset,
            "latest": str(latest),
            "average": str(avg),
            "min": str(min_val),
            "max": str(max_val),
            "trend_samples": len(history),
        }
    
    def should_reconcile_now(self) -> bool:
        """Check if reconciliation is due."""
        if not self.last_reconciliation:
            return True
        
        return (
            datetime.utcnow() - self.last_reconciliation
            >= self.reconciliation_interval
        )
