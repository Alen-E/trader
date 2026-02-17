"""Emergency control mechanisms."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List

from .kill_switch import KillSwitchManager, KillSwitchReason
from .circuit_breaker import CircuitBreakerManager
from observability.logging import get_logger


logger = get_logger(__name__)


@dataclass
class StrategyKillSwitch:
    """Per-strategy kill switch."""

    strategy_id: str
    is_enabled: bool = True
    max_drawdown_pct: float = 20.0
    consecutive_losses: int = 0
    max_consecutive_losses: int = 5
    auto_disabled_at: datetime = None
    disable_reason: str = None

    def disable(self, reason: str) -> None:
        """Disable strategy.

        Args:
            reason: Reason for disabling.
        """
        self.is_enabled = False
        self.disable_reason = reason
        self.auto_disabled_at = datetime.utcnow()
        logger.warning(
            f"Strategy {self.strategy_id} disabled",
            context={"strategy_id": self.strategy_id, "reason": reason},
        )

    def enable(self) -> None:
        """Enable strategy."""
        self.is_enabled = True
        self.disable_reason = None
        self.auto_disabled_at = None
        self.consecutive_losses = 0

    def record_loss(self) -> None:
        """Record a loss."""
        self.consecutive_losses += 1
        if self.consecutive_losses >= self.max_consecutive_losses:
            self.disable(f"Max consecutive losses ({self.max_consecutive_losses}) exceeded")

    def record_win(self) -> None:
        """Record a win."""
        self.consecutive_losses = 0


class EmergencyControls:
    """Central emergency control system."""

    def __init__(self):
        """Initialize emergency controls."""
        self.kill_switch_manager = KillSwitchManager()
        self.circuit_breaker_manager = CircuitBreakerManager()
        self.strategy_kill_switches: Dict[str, StrategyKillSwitch] = {}
        self.control_history: List[Dict] = []

    def activate_global_kill_switch(
        self,
        reason: KillSwitchReason,
        triggered_by: str,
        force_close: bool = False,
    ) -> None:
        """Activate global kill switch.

        Args:
            reason: Reason for activation.
            triggered_by: User or system that triggered.
            force_close: Force close all positions.
        """
        self.kill_switch_manager.activate(
            reason=reason,
            triggered_by=triggered_by,
            force_close=force_close,
        )
        self.control_history.append({
            "action": "global_kill_switch",
            "timestamp": datetime.utcnow(),
            "reason": reason.value,
            "triggered_by": triggered_by,
        })

    def deactivate_global_kill_switch(self, deactivated_by: str) -> None:
        """Deactivate global kill switch.

        Args:
            deactivated_by: User that deactivated.
        """
        self.kill_switch_manager.deactivate(deactivated_by)
        self.control_history.append({
            "action": "global_kill_switch_deactivate",
            "timestamp": datetime.utcnow(),
            "deactivated_by": deactivated_by,
        })

    def is_global_trading_halted(self) -> bool:
        """Check if global trading is halted.

        Returns:
            True if halted.
        """
        return self.kill_switch_manager.is_active()

    def can_trade(self, symbol: str) -> bool:
        """Check if trading is allowed.

        Args:
            symbol: Trading symbol.

        Returns:
            True if allowed.
        """
        # Check global kill switch
        if self.is_global_trading_halted():
            return False

        # Check circuit breaker
        if not self.circuit_breaker_manager.is_available(symbol):
            return False

        return True

    def register_strategy(
        self,
        strategy_id: str,
        max_drawdown_pct: float = 20.0,
        max_consecutive_losses: int = 5,
    ) -> None:
        """Register strategy for monitoring.

        Args:
            strategy_id: Strategy identifier.
            max_drawdown_pct: Maximum allowed drawdown percentage.
            max_consecutive_losses: Maximum consecutive losses before auto-disable.
        """
        self.strategy_kill_switches[strategy_id] = StrategyKillSwitch(
            strategy_id=strategy_id,
            max_drawdown_pct=max_drawdown_pct,
            max_consecutive_losses=max_consecutive_losses,
        )

    def get_strategy_kill_switch(self, strategy_id: str) -> StrategyKillSwitch:
        """Get strategy kill switch.

        Args:
            strategy_id: Strategy identifier.

        Returns:
            StrategyKillSwitch instance.
        """
        if strategy_id not in self.strategy_kill_switches:
            self.register_strategy(strategy_id)
        return self.strategy_kill_switches[strategy_id]

    def disable_strategy(self, strategy_id: str, reason: str) -> None:
        """Disable strategy.

        Args:
            strategy_id: Strategy identifier.
            reason: Reason for disabling.
        """
        ks = self.get_strategy_kill_switch(strategy_id)
        ks.disable(reason)
        self.control_history.append({
            "action": "strategy_disable",
            "timestamp": datetime.utcnow(),
            "strategy_id": strategy_id,
            "reason": reason,
        })

    def enable_strategy(self, strategy_id: str) -> None:
        """Enable strategy.

        Args:
            strategy_id: Strategy identifier.
        """
        ks = self.get_strategy_kill_switch(strategy_id)
        ks.enable()
        self.control_history.append({
            "action": "strategy_enable",
            "timestamp": datetime.utcnow(),
            "strategy_id": strategy_id,
        })

    def is_strategy_enabled(self, strategy_id: str) -> bool:
        """Check if strategy is enabled.

        Args:
            strategy_id: Strategy identifier.

        Returns:
            True if enabled.
        """
        ks = self.get_strategy_kill_switch(strategy_id)
        return ks.is_enabled

    def report_circuit_breaker_failure(
        self,
        symbol: str,
        reason: str = "",
    ) -> None:
        """Report circuit breaker failure.

        Args:
            symbol: Trading symbol.
            reason: Failure reason.
        """
        self.circuit_breaker_manager.record_failure(symbol, reason)
        self.control_history.append({
            "action": "circuit_breaker_failure",
            "timestamp": datetime.utcnow(),
            "symbol": symbol,
            "reason": reason,
        })

    def get_status(self) -> dict:
        """Get emergency controls status.

        Returns:
            Status dictionary.
        """
        return {
            "global_kill_switch": self.kill_switch_manager.get_status(),
            "circuit_breakers": self.circuit_breaker_manager.get_all_status(),
            "strategies": {
                sid: {
                    "is_enabled": ks.is_enabled,
                    "auto_disabled_at": ks.auto_disabled_at,
                    "disable_reason": ks.disable_reason,
                    "consecutive_losses": ks.consecutive_losses,
                }
                for sid, ks in self.strategy_kill_switches.items()
            },
        }
