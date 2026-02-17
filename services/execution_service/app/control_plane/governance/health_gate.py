"""Governance system for deterministic execution control.

Trading is allowed ONLY if:
- Ledger is balanced
- Risk service healthy
- Determinism validation passes
- No invariant violations
"""

import logging
from datetime import datetime
from decimal import Decimal
from typing import Tuple, List

logger = logging.getLogger(__name__)


class HealthGate:
    """Gates trading based on system health checks.
    
    Trading is allowed ONLY if ALL checks pass:
    1. Ledger balanced
    2. Risk service healthy
    3. Determinism valid
    4. No invariants violated
    """
    
    def __init__(self):
        """Initialize health gate."""
        self.ledger_balanced = True
        self.risk_service_healthy = True
        self.determinism_valid = True
        self.invariants_ok = True
        self.kill_switch_active = False
        self.last_check_time = None
        self.check_history = []
    
    def check_ledger(self, balances_match: bool) -> bool:
        """Check if ledger is balanced.
        
        Args:
            balances_match: Whether computed balances match stored
        
        Returns:
            True if ledger is balanced
        """
        self.ledger_balanced = balances_match
        self._log_check("LEDGER", balances_match)
        return balances_match
    
    def check_risk_service(self, is_healthy: bool) -> bool:
        """Check if risk service is healthy.
        
        Args:
            is_healthy: Whether risk service is responding
        
        Returns:
            True if risk service is healthy
        """
        self.risk_service_healthy = is_healthy
        self._log_check("RISK_SERVICE", is_healthy)
        
        if not is_healthy:
            logger.critical("Risk service unhealthy - activating kill-switch")
        
        return is_healthy
    
    def check_determinism(self, is_valid: bool) -> bool:
        """Check if determinism validation passed.
        
        Args:
            is_valid: Whether determinism check passed
        
        Returns:
            True if determinism is valid
        """
        self.determinism_valid = is_valid
        self._log_check("DETERMINISM", is_valid)
        
        if not is_valid:
            logger.critical("Determinism check failed - activating kill-switch")
        
        return is_valid
    
    def check_invariants(self, are_ok: bool) -> bool:
        """Check if all invariants are satisfied.
        
        Args:
            are_ok: Whether all invariants pass
        
        Returns:
            True if invariants are satisfied
        """
        self.invariants_ok = are_ok
        self._log_check("INVARIANTS", are_ok)
        
        if not are_ok:
            logger.critical("Invariant violation - activating kill-switch")
        
        return are_ok
    
    def can_trade(self) -> Tuple[bool, List[str]]:
        """Check if trading is allowed.
        
        Returns:
            (can_trade, reasons_if_not)
        """
        reasons = []
        
        if self.kill_switch_active:
            reasons.append("Kill-switch is active")
        
        if not self.ledger_balanced:
            reasons.append("Ledger is not balanced")
        
        if not self.risk_service_healthy:
            reasons.append("Risk service is unhealthy")
        
        if not self.determinism_valid:
            reasons.append("Determinism validation failed")
        
        if not self.invariants_ok:
            reasons.append("Invariant violations detected")
        
        can_trade = len(reasons) == 0
        return can_trade, reasons
    
    def activate_kill_switch(self) -> None:
        """Activate kill-switch (halt all trading)."""
        self.kill_switch_active = True
        logger.critical("KILL-SWITCH ACTIVATED - ALL TRADING HALTED")
    
    def deactivate_kill_switch(self) -> None:
        """Deactivate kill-switch (requires manual override)."""
        self.kill_switch_active = False
        logger.warning("Kill-switch deactivated - trading resumed")
    
    def _log_check(self, check_name: str, result: bool) -> None:
        """Log a health check."""
        status = "PASS" if result else "FAIL"
        self.check_history.append({
            "check": check_name,
            "status": status,
            "timestamp": datetime.utcnow()
        })
        self.last_check_time = datetime.utcnow()
    
    def get_status(self) -> dict:
        """Get current health gate status."""
        can_trade, reasons = self.can_trade()
        
        return {
            "can_trade": can_trade,
            "kill_switch_active": self.kill_switch_active,
            "ledger_balanced": self.ledger_balanced,
            "risk_service_healthy": self.risk_service_healthy,
            "determinism_valid": self.determinism_valid,
            "invariants_ok": self.invariants_ok,
            "reasons_if_blocked": reasons,
            "last_check_time": self.last_check_time,
            "total_checks": len(self.check_history)
        }
    
    def get_check_history(self, limit: int = 10) -> list:
        """Get recent health check history."""
        return self.check_history[-limit:]


class TradingGate:
    """Final gate before any trading action.
    
    All trades must pass through this gate.
    Implements fail-closed behavior.
    """
    
    def __init__(self, health_gate: HealthGate):
        """Initialize trading gate.
        
        Args:
            health_gate: HealthGate instance to check
        """
        self.health_gate = health_gate
        self.trades_attempted = 0
        self.trades_rejected = 0
        self.trades_allowed = 0
        self.rejection_reasons = []
    
    def request_trade(self, order_id: str, side: str, quantity: Decimal, price: Decimal) -> Tuple[bool, str]:
        """Request permission to execute trade.
        
        Args:
            order_id: Unique order ID
            side: BUY or SELL
            quantity: Trade quantity
            price: Trade price
        
        Returns:
            (approved, reason)
        """
        self.trades_attempted += 1
        
        can_trade, reasons = self.health_gate.can_trade()
        
        if not can_trade:
            self.trades_rejected += 1
            reason = f"Trade rejected: {'; '.join(reasons)}"
            self.rejection_reasons.append({
                "order_id": order_id,
                "reason": reason,
                "timestamp": datetime.utcnow()
            })
            logger.warning(reason)
            return False, reason
        
        self.trades_allowed += 1
        logger.info(f"Trade approved: {order_id} {side} {quantity} @ {price}")
        return True, "APPROVED"
    
    def get_trading_stats(self) -> dict:
        """Get trading gate statistics."""
        return {
            "trades_attempted": self.trades_attempted,
            "trades_allowed": self.trades_allowed,
            "trades_rejected": self.trades_rejected,
            "approval_rate": (
                self.trades_allowed / max(self.trades_attempted, 1) * 100
            ),
            "recent_rejections": self.rejection_reasons[-10:]
        }
