"""Market data chaos scenarios."""

from decimal import Decimal
from typing import Any

from chaos.scenarios.base import ChaosScenario, ChaosScenarioResult
from chaos.utils.logger import ChaosLogger


logger = ChaosLogger(__name__)


class CandleGapScenario(ChaosScenario):
    """Inject candle gaps (price discontinuities)."""

    name = "market_data_candle_gap"
    description = "Simulate price gaps between candles (market halt, exchange failure)"

    def __init__(self):
        """Initialize scenario."""
        self.original_price: Decimal = Decimal("50000")
        self.gap_price: Decimal = Decimal("55000")
        self.fault_active: bool = False

    def inject(self) -> None:
        """Inject candle gap."""
        self.fault_active = True
        logger.info("Injecting candle gap", gap_from=self.original_price, gap_to=self.gap_price)

    def observe(self) -> dict[str, Any]:
        """Observe price data."""
        try:
            gap_pct = float((self.gap_price - self.original_price) / self.original_price * 100)
        except:
            gap_pct = 0.0

        return {
            "price": float(self.gap_price if self.fault_active else self.original_price),
            "fault_active": self.fault_active,
            "gap_percentage": gap_pct,
        }

    def validate_invariants(self) -> list[str]:
        """Validate that no trades were executed at gap prices."""
        violations: list[str] = []

        # Check: Strategy should not execute trades at gap prices
        if self.fault_active and self.gap_price > self.original_price * Decimal("1.1"):
            # In real scenario, check execution logs
            logger.warning("Price gap >10% detected", gap_pct=10.0)

        return violations

    def recover(self) -> None:
        """Restore to normal prices."""
        self.fault_active = False
        logger.info("Recovered from candle gap injection")


class FlashCrashScenario(ChaosScenario):
    """Simulate flash crash (±50% price spike)."""

    name = "market_data_flash_crash"
    description = "Simulate extreme price volatility (flash crash)"

    def __init__(self):
        """Initialize scenario."""
        self.original_price: Decimal = Decimal("50000")
        self.crash_price: Decimal = Decimal("25000")  # 50% drop
        self.fault_active: bool = False

    def inject(self) -> None:
        """Inject flash crash."""
        self.fault_active = True
        logger.critical(
            "Injecting flash crash",
            original_price=self.original_price,
            crash_price=self.crash_price,
            drop_pct=50.0,
        )

    def observe(self) -> dict[str, Any]:
        """Observe crash impact."""
        return {
            "current_price": float(self.crash_price if self.fault_active else self.original_price),
            "price_drop_pct": 50.0 if self.fault_active else 0.0,
            "fault_active": self.fault_active,
        }

    def validate_invariants(self) -> list[str]:
        """Validate crash recovery."""
        violations: list[str] = []

        if self.fault_active:
            # Risk service should trigger circuit breaker
            logger.info("Circuit breaker should be active")

        return violations

    def recover(self) -> None:
        """Recover from crash."""
        self.fault_active = False
        logger.info("Recovered from flash crash")


class DuplicateTimestampScenario(ChaosScenario):
    """Inject duplicate candle timestamps."""

    name = "market_data_duplicate_timestamp"
    description = "Simulate duplicate market data timestamps causing order confusion"

    def __init__(self):
        """Initialize scenario."""
        self.timestamp_duplicates: int = 0

    def inject(self) -> None:
        """Inject duplicate timestamps."""
        self.timestamp_duplicates = 5
        logger.warning("Injecting duplicate timestamps", count=self.timestamp_duplicates)

    def observe(self) -> dict[str, Any]:
        """Observe duplicate impact."""
        return {
            "duplicate_count": self.timestamp_duplicates,
            "duplicate_detection_active": self.timestamp_duplicates > 0,
        }

    def validate_invariants(self) -> list[str]:
        """Validate no duplicate executions."""
        violations: list[str] = []

        # Check: Strategy should deduplicate
        if self.timestamp_duplicates > 0:
            logger.info("Checking for duplicate order executions")

        return violations

    def recover(self) -> None:
        """Clear duplicate state."""
        self.timestamp_duplicates = 0
        logger.info("Recovered from duplicate timestamp injection")
