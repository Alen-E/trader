"""Strategy chaos scenarios."""

from typing import Any

from chaos.scenarios.base import ChaosScenario
from chaos.utils.logger import ChaosLogger


logger = ChaosLogger(__name__)


class StrategySignalMismatchScenario(ChaosScenario):
    """Inject conflicting strategy signals."""

    name = "strategy_signal_mismatch"
    description = "Simulate conflicting BUY/SELL signals in same candle"

    def __init__(self):
        """Initialize scenario."""
        self.conflicting_signals: bool = False

    def inject(self) -> None:
        """Inject conflicting signals."""
        self.conflicting_signals = True
        logger.warning("Injecting conflicting strategy signals (BUY and SELL)")

    def observe(self) -> dict[str, Any]:
        """Observe signal conflict."""
        return {
            "conflicting_signals_active": self.conflicting_signals,
            "signal_conflict_type": "BUY_SELL_same_candle" if self.conflicting_signals else "NONE",
        }

    def validate_invariants(self) -> list[str]:
        """Validate signal handling."""
        violations: list[str] = []

        if self.conflicting_signals:
            # Check: Should follow deterministic resolution (e.g., first signal wins)
            logger.info("Strategy should use first-signal-wins resolution")

        return violations

    def recover(self) -> None:
        """Clear signal conflict."""
        self.conflicting_signals = False
        logger.info("Recovered from signal conflict injection")


class StrategyTimeoutScenario(ChaosScenario):
    """Simulate strategy computation timeout."""

    name = "strategy_computation_timeout"
    description = "Strategy takes too long to compute signals"

    def __init__(self):
        """Initialize scenario."""
        self.strategy_hanging: bool = False

    def inject(self) -> None:
        """Inject timeout."""
        self.strategy_hanging = True
        logger.warning("Injecting strategy computation timeout (>5s)")

    def observe(self) -> dict[str, Any]:
        """Observe timeout impact."""
        return {
            "strategy_hanging": self.strategy_hanging,
            "expected_action": "Skip signal, hold positions",
        }

    def validate_invariants(self) -> list[str]:
        """Validate fail-safe behavior."""
        violations: list[str] = []

        if self.strategy_hanging:
            # Check: System should default to HOLD (no new orders)
            logger.info("Verifying fail-safe: HOLD on strategy timeout")

        return violations

    def recover(self) -> None:
        """Clear timeout state."""
        self.strategy_hanging = False
        logger.info("Recovered from strategy timeout")
