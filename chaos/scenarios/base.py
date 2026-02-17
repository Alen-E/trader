"""Base chaos scenario interface."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any


@dataclass
class ChaosScenarioResult:
    """Result of a chaos scenario execution.

    Attributes:
        scenario_name: Name of the scenario
        status: PASSED, FAILED, SKIPPED
        violations: List of violated invariants
        metrics: Performance metrics
        observations: System state observations
        error: Error message if failed
    """

    scenario_name: str
    status: str
    violations: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)
    observations: dict[str, Any] = field(default_factory=dict)
    error: str = ""


class ChaosScenario(ABC):
    """Abstract base class for chaos scenarios.

    All scenarios must implement the chaos injection lifecycle:
    1. inject() - Introduce failure
    2. observe() - Collect metrics
    3. validate_invariants() - Check safety
    4. recover() - Restore system
    """

    name: str
    description: str

    @abstractmethod
    def inject(self) -> None:
        """Inject failure into the system.

        Raises:
            Exception: If injection fails
        """

    @abstractmethod
    def observe(self) -> dict[str, Any]:
        """Observe system state and metrics.

        Returns:
            Dictionary of observations
        """

    @abstractmethod
    def validate_invariants(self) -> list[str]:
        """Validate capital safety invariants.

        Returns:
            List of violated invariant names (empty if all pass)
        """

    @abstractmethod
    def recover(self) -> None:
        """Recover system to safe state.

        Raises:
            Exception: If recovery fails
        """

    def execute(self) -> ChaosScenarioResult:
        """Execute full chaos scenario lifecycle.

        Returns:
            Result object with status and metrics
        """
        result = ChaosScenarioResult(scenario_name=self.name, status="FAILED")

        try:
            # 1. Inject failure
            self.inject()

            # 2. Observe system state
            result.observations = self.observe()

            # 3. Validate invariants
            violations = self.validate_invariants()
            result.violations = violations

            # 4. Recover system
            self.recover()

            # 5. Determine status
            result.status = "PASSED" if not violations else "FAILED"

        except Exception as e:
            result.error = str(e)
            result.status = "FAILED"

            try:
                self.recover()
            except Exception as recovery_error:
                result.error += f" | Recovery failed: {recovery_error}"

        return result
