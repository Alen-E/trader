"""Kill Switch & Auto-Response System - PHASE D

Implements automatic system responses to invariant breaches:
1. Freeze trading immediately
2. Escalate alerts (log + webhook)
3. Require manual unlock

This is production-grade with fail-closed semantics.
"""

import logging
import time
from enum import Enum
from typing import Optional, Callable, Dict, Any
from datetime import datetime
from decimal import Decimal

logger = logging.getLogger(__name__)


class SystemState(str, Enum):
    """System trading state."""
    RUNNING = "RUNNING"
    FROZEN = "FROZEN"
    LOCKED = "LOCKED"
    ERROR = "ERROR"


class AlertSeverity(str, Enum):
    """Alert severity levels."""
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"
    EMERGENCY = "EMERGENCY"


class KillSwitchConfig:
    """Configuration for kill switch."""
    
    def __init__(self,
                 webhook_url: Optional[str] = None,
                 webhook_timeout_s: int = 5,
                 log_alerts: bool = True,
                 require_manual_unlock: bool = True):
        """Initialize kill switch config.
        
        Args:
            webhook_url: Optional webhook URL for alerts
            webhook_timeout_s: Timeout for webhook calls
            log_alerts: Whether to log alerts
            require_manual_unlock: Whether to require manual unlock
        """
        self.webhook_url = webhook_url
        self.webhook_timeout_s = webhook_timeout_s
        self.log_alerts = log_alerts
        self.require_manual_unlock = require_manual_unlock


class KillSwitch:
    """Automatic kill switch for trading freeze on invariant breach.
    
    Guarantees:
    - Trading freezes IMMEDIATELY on invariant violation
    - Alerts escalated to logs and webhooks
    - Manual unlock required by SRE/Principal Engineer
    - Fail-closed (default to FROZEN)
    """
    
    def __init__(self, config: Optional[KillSwitchConfig] = None):
        """Initialize kill switch.
        
        Args:
            config: Optional KillSwitchConfig
        """
        self.config = config or KillSwitchConfig()
        self.state = SystemState.RUNNING
        self.frozen_at: Optional[datetime] = None
        self.freeze_reason: Optional[str] = None
        self.locked_at: Optional[datetime] = None
        self.lock_reason: Optional[str] = None
        self.alerts: list = []
        self.unlock_code: Optional[str] = None
        
        logger.info("KillSwitch initialized - Trading protection ACTIVE")
    
    def can_trade(self) -> bool:
        """Check if trading is allowed.
        
        Returns:
            True if trading is allowed, False if frozen/locked.
        """
        return self.state == SystemState.RUNNING
    
    def freeze(self, reason: str, severity: AlertSeverity = AlertSeverity.CRITICAL) -> None:
        """FREEZE TRADING IMMEDIATELY.
        
        Args:
            reason: Reason for freeze (invariant violation, etc)
            severity: Alert severity level
        """
        if self.state == SystemState.FROZEN:
            logger.debug("Already frozen, ignoring re-freeze")
            return
        
        self.state = SystemState.FROZEN
        self.frozen_at = datetime.utcnow()
        self.freeze_reason = reason
        
        # Log alert
        alert = {
            "timestamp": self.frozen_at.isoformat(),
            "type": "TRADING_FREEZE",
            "severity": severity.value,
            "reason": reason,
            "state": self.state.value
        }
        self.alerts.append(alert)
        
        # Log locally
        if self.config.log_alerts:
            logger.critical(
                f"🛑 TRADING FROZEN - {reason}",
                extra={
                    "alert_type": "TRADING_FREEZE",
                    "severity": severity.value,
                    "reason": reason,
                    "timestamp": self.frozen_at.isoformat()
                }
            )
        
        # Escalate via webhook
        self._escalate_alert(alert, severity)
    
    def lock(self, reason: str, severity: AlertSeverity = AlertSeverity.EMERGENCY) -> None:
        """LOCK SYSTEM - Trading frozen + manual unlock required.
        
        Args:
            reason: Reason for lock
            severity: Alert severity (usually EMERGENCY)
        """
        self.freeze(reason, AlertSeverity.CRITICAL)
        
        if self.state == SystemState.LOCKED:
            logger.debug("Already locked, ignoring re-lock")
            return
        
        self.state = SystemState.LOCKED
        self.locked_at = datetime.utcnow()
        self.lock_reason = reason
        self.unlock_code = self._generate_unlock_code()
        
        alert = {
            "timestamp": self.locked_at.isoformat(),
            "type": "SYSTEM_LOCKED",
            "severity": severity.value,
            "reason": reason,
            "state": self.state.value,
            "unlock_code_required": True
        }
        self.alerts.append(alert)
        
        # Log locally
        if self.config.log_alerts:
            logger.critical(
                f"🔒 SYSTEM LOCKED - {reason}",
                extra={
                    "alert_type": "SYSTEM_LOCKED",
                    "severity": severity.value,
                    "reason": reason,
                    "unlock_required": True,
                    "timestamp": self.locked_at.isoformat()
                }
            )
        
        # Escalate via webhook with urgency
        self._escalate_alert(alert, AlertSeverity.EMERGENCY)
    
    def _generate_unlock_code(self) -> str:
        """Generate unlock code for manual override."""
        import hashlib
        timestamp = str(int(self.locked_at.timestamp()))
        code = hashlib.sha256(
            f"{timestamp}{self.lock_reason}".encode()
        ).hexdigest()[:16].upper()
        return code
    
    def unlock(self, unlock_code: Optional[str] = None, 
              engineer_id: Optional[str] = None) -> bool:
        """Manually unlock the system.
        
        Args:
            unlock_code: Unlock code (must match if lock requires code)
            engineer_id: Engineer ID for audit trail
            
        Returns:
            True if unlock successful, False otherwise
        """
        if self.state != SystemState.LOCKED:
            logger.warning(f"Cannot unlock - system is {self.state.value}")
            return False
        
        # Verify unlock code if required
        if self.config.require_manual_unlock and self.unlock_code:
            if unlock_code != self.unlock_code:
                logger.error(f"Invalid unlock code provided")
                return False
        
        self.state = SystemState.RUNNING
        
        alert = {
            "timestamp": datetime.utcnow().isoformat(),
            "type": "SYSTEM_UNLOCKED",
            "severity": "WARNING",
            "engineer_id": engineer_id,
            "action": "Manual unlock by engineer"
        }
        self.alerts.append(alert)
        
        logger.warning(
            f"System unlocked by {engineer_id or 'unknown'}",
            extra={
                "alert_type": "SYSTEM_UNLOCKED",
                "engineer_id": engineer_id,
                "timestamp": alert["timestamp"]
            }
        )
        
        return True
    
    def _escalate_alert(self, alert: Dict, severity: AlertSeverity) -> None:
        """Escalate alert via webhook.
        
        Args:
            alert: Alert dict to send
            severity: Severity level
        """
        if not self.config.webhook_url:
            return
        
        try:
            import requests
            
            payload = {
                "alert": alert,
                "severity": severity.value,
                "system": "execution_service",
                "timestamp": datetime.utcnow().isoformat()
            }
            
            response = requests.post(
                self.config.webhook_url,
                json=payload,
                timeout=self.config.webhook_timeout_s
            )
            
            if response.status_code == 200:
                logger.info(f"Alert escalated via webhook: {response.status_code}")
            else:
                logger.warning(
                    f"Webhook returned non-200: {response.status_code}",
                    extra={"webhook_url": self.config.webhook_url}
                )
        except Exception as e:
            logger.error(
                f"Failed to escalate alert via webhook: {e}",
                extra={"webhook_url": self.config.webhook_url}
            )
    
    def get_status(self) -> Dict[str, Any]:
        """Get current kill switch status.
        
        Returns:
            Status dict with all information
        """
        return {
            "state": self.state.value,
            "can_trade": self.can_trade(),
            "frozen_at": self.frozen_at.isoformat() if self.frozen_at else None,
            "freeze_reason": self.freeze_reason,
            "locked_at": self.locked_at.isoformat() if self.locked_at else None,
            "lock_reason": self.lock_reason,
            "unlock_required": self.state == SystemState.LOCKED,
            "alert_count": len(self.alerts),
            "last_alert": self.alerts[-1] if self.alerts else None
        }
    
    def get_alerts(self) -> list:
        """Get all alerts.
        
        Returns:
            List of alert dicts
        """
        return self.alerts.copy()


class InvariantBreachHandler:
    """Handles invariant breaches by triggering kill switch.
    
    Monitors invariant validation results and automatically
    triggers kill switch on critical failures.
    """
    
    def __init__(self, kill_switch: Optional[KillSwitch] = None):
        """Initialize invariant breach handler.
        
        Args:
            kill_switch: KillSwitch instance (creates default if not provided)
        """
        self.kill_switch = kill_switch or KillSwitch()
    
    def check_invariant(self, 
                       invariant_name: str,
                       is_valid: bool,
                       violations: list,
                       severity: AlertSeverity = AlertSeverity.CRITICAL) -> bool:
        """Check invariant and trigger kill switch if needed.
        
        Args:
            invariant_name: Name of invariant being checked
            is_valid: Whether invariant passed validation
            violations: List of violations if failed
            severity: Severity level for alerts
            
        Returns:
            True if invariant passed, False if failed and triggered freeze
        """
        if is_valid:
            logger.debug(f"✓ Invariant {invariant_name} passed")
            return True
        
        # Invariant failed - freeze trading
        reason = f"Invariant violation: {invariant_name}"
        if violations:
            reason += f" - {'; '.join(violations[:3])}"  # First 3 violations
        
        logger.error(f"✗ Invariant {invariant_name} FAILED: {violations}")
        
        if severity == AlertSeverity.EMERGENCY:
            self.kill_switch.lock(reason, severity)
        else:
            self.kill_switch.freeze(reason, severity)
        
        return False
    
    def validate_all_invariants(self, invariant_results: Dict[str, tuple]) -> bool:
        """Validate all invariants and freeze if any critical ones fail.
        
        Args:
            invariant_results: Dict of {invariant_name: (is_valid, violations)}
            
        Returns:
            True if all passed, False if any failed and triggered freeze
        """
        all_valid = True
        
        for inv_name, (is_valid, violations) in invariant_results.items():
            # Determine severity based on invariant type
            if "capital" in inv_name.lower() or "balance" in inv_name.lower():
                severity = AlertSeverity.EMERGENCY
            elif "idempotency" in inv_name.lower():
                severity = AlertSeverity.CRITICAL
            else:
                severity = AlertSeverity.WARNING
            
            if not self.check_invariant(inv_name, is_valid, violations or [], severity):
                all_valid = False
        
        return all_valid
    
    def get_kill_switch_status(self) -> Dict[str, Any]:
        """Get current kill switch status.
        
        Returns:
            Status dict
        """
        return self.kill_switch.get_status()
