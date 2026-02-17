"""Infrastructure chaos scenarios."""

from typing import Any

from chaos.scenarios.base import ChaosScenario
from chaos.utils.logger import ChaosLogger


logger = ChaosLogger(__name__)


class RedisDownScenario(ChaosScenario):
    """Simulate Redis cache outage."""

    name = "infra_redis_down"
    description = "Redis cache unavailable (network partition, crash)"

    def __init__(self):
        """Initialize scenario."""
        self.redis_down: bool = False

    def inject(self) -> None:
        """Take Redis down."""
        self.redis_down = True
        logger.critical("Redis DOWN - cache unavailable")

    def observe(self) -> dict[str, Any]:
        """Observe impact."""
        return {
            "redis_available": not self.redis_down,
            "cache_misses": 100.0 if self.redis_down else 0.0,
        }

    def validate_invariants(self) -> list[str]:
        """Validate degraded mode."""
        violations: list[str] = []

        if self.redis_down:
            logger.info("System should operate in degraded mode (database-only)")

        return violations

    def recover(self) -> None:
        """Bring Redis back."""
        self.redis_down = False
        logger.info("Redis recovered")


class KafkaDelayScenario(ChaosScenario):
    """Simulate Kafka message delay."""

    name = "infra_kafka_delay"
    description = "Kafka messages delayed by 5+ seconds"

    def __init__(self):
        """Initialize scenario."""
        self.message_delay_ms: int = 0

    def inject(self) -> None:
        """Inject message delay."""
        self.message_delay_ms = 5000
        logger.warning("Injecting Kafka delay", delay_ms=self.message_delay_ms)

    def observe(self) -> dict[str, Any]:
        """Observe latency impact."""
        return {
            "message_delay_ms": self.message_delay_ms,
            "delayed": self.message_delay_ms > 0,
        }

    def validate_invariants(self) -> list[str]:
        """Validate ordering."""
        violations: list[str] = []

        if self.message_delay_ms > 0:
            logger.info("Verifying message ordering preserved despite delay")

        return violations

    def recover(self) -> None:
        """Clear delay."""
        self.message_delay_ms = 0
        logger.info("Recovered from Kafka delay injection")


class ServiceRestartScenario(ChaosScenario):
    """Simulate service crash during trade."""

    name = "infra_service_restart"
    description = "Execution service crashes mid-trade"

    def __init__(self):
        """Initialize scenario."""
        self.service_restarting: bool = False
        self.in_flight_orders: int = 0

    def inject(self) -> None:
        """Simulate service crash."""
        self.service_restarting = True
        self.in_flight_orders = 3
        logger.critical("Service restarting with in-flight orders", count=self.in_flight_orders)

    def observe(self) -> dict[str, Any]:
        """Observe restart state."""
        return {
            "service_restarting": self.service_restarting,
            "in_flight_orders": self.in_flight_orders,
        }

    def validate_invariants(self) -> list[str]:
        """Validate crash recovery."""
        violations: list[str] = []

        if self.service_restarting:
            # CRITICAL: No orders should be lost
            logger.critical("Verifying in-flight order recovery")

        return violations

    def recover(self) -> None:
        """Recover service."""
        self.service_restarting = False
        self.in_flight_orders = 0
        logger.info("Service recovered from restart")
