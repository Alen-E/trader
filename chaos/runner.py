"""Chaos test runner - main orchestrator."""

import time
from typing import Optional

from chaos.config import ChaosConfig, get_chaos_config
from chaos.invariants.capital import CapitalConservationValidator
from chaos.invariants.determinism import DeterminismValidator
from chaos.invariants.idempotency import IdempotencyValidator
from chaos.invariants.risk import RiskEnforcementValidator
from chaos.reports.reporter import ChaosReporter
from chaos.scenarios.base import ChaosScenario
from chaos.scenarios.execution import (
    DuplicateFillScenario,
    OrderRejectionScenario,
    PartialFillScenario,
)
from chaos.scenarios.infrastructure import (
    KafkaDelayScenario,
    RedisDownScenario,
    ServiceRestartScenario,
)
from chaos.scenarios.market_data import (
    CandleGapScenario,
    DuplicateTimestampScenario,
    FlashCrashScenario,
)
from chaos.scenarios.risk import RiskServiceDownScenario, RiskZeroLimitScenario
from chaos.scenarios.strategy import (
    StrategySignalMismatchScenario,
    StrategyTimeoutScenario,
)
from chaos.utils.logger import ChaosLogger


logger = ChaosLogger(__name__)


class ChaosRunner:
    """Main chaos test orchestrator.

    Loads scenarios, runs them sequentially, validates invariants,
    and produces comprehensive reports.
    """

    def __init__(self, config: Optional[ChaosConfig] = None):
        """Initialize runner.

        Args:
            config: Chaos configuration (uses environment if not provided)

        Raises:
            RuntimeError: If chaos mode not enabled
        """
        self.config = config or get_chaos_config()
        self.scenarios: list[ChaosScenario] = []
        self.reporter = ChaosReporter(format=self.config.report_format)

        # Invariant validators
        self.capital_validator = CapitalConservationValidator()
        self.risk_validator = RiskEnforcementValidator()
        self.idempotency_validator = IdempotencyValidator()
        self.determinism_validator = DeterminismValidator(seed=self.config.seed)

    def register_scenario(self, scenario: ChaosScenario) -> None:
        """Register a chaos scenario.

        Args:
            scenario: Scenario to register
        """
        self.scenarios.append(scenario)
        logger.info(f"Registered scenario: {scenario.name}")

    def load_default_scenarios(self) -> None:
        """Load all default chaos scenarios."""
        logger.info("Loading default chaos scenarios")

        # Market data scenarios
        self.register_scenario(CandleGapScenario())
        self.register_scenario(FlashCrashScenario())
        self.register_scenario(DuplicateTimestampScenario())

        # Strategy scenarios
        self.register_scenario(StrategySignalMismatchScenario())
        self.register_scenario(StrategyTimeoutScenario())

        # Risk scenarios
        self.register_scenario(RiskServiceDownScenario())
        self.register_scenario(RiskZeroLimitScenario())

        # Execution scenarios
        self.register_scenario(PartialFillScenario())
        self.register_scenario(DuplicateFillScenario())
        self.register_scenario(OrderRejectionScenario())

        # Infrastructure scenarios
        self.register_scenario(RedisDownScenario())
        self.register_scenario(KafkaDelayScenario())
        self.register_scenario(ServiceRestartScenario())

        logger.info(f"Loaded {len(self.scenarios)} scenarios")

    def run(self) -> bool:
        """Run all registered scenarios.

        Returns:
            True if all scenarios passed, False if any failed
        """
        if self.config.dry_run:
            logger.warning("DRY RUN MODE - scenarios will not be executed")

        start_time = time.time()
        failed_count = 0

        logger.info(f"Starting chaos test run ({len(self.scenarios)} scenarios)")

        for i, scenario in enumerate(self.scenarios, 1):
            logger.info(f"Scenario {i}/{len(self.scenarios)}: {scenario.name}")

            if self.config.dry_run:
                logger.info("SKIPPED (dry run mode)")
                continue

            try:
                # Execute scenario
                result = scenario.execute()
                self.reporter.add_result(result)

                # Check for violations
                if result.violations:
                    failed_count += 1
                    logger.error(
                        f"Scenario FAILED: {result.scenario_name}",
                        violations=result.violations,
                    )

                    if self.config.fail_fast:
                        logger.critical("Stopping on first failure (fail_fast=true)")
                        break

                else:
                    logger.info(f"Scenario PASSED: {result.scenario_name}")

                # Cooldown between scenarios
                if i < len(self.scenarios):
                    logger.debug(
                        f"Cooldown {self.config.cooldown_ms}ms before next scenario"
                    )
                    time.sleep(self.config.cooldown_ms / 1000.0)

            except Exception as e:
                failed_count += 1
                logger.critical(
                    f"Scenario EXCEPTION: {scenario.name}",
                    error=str(e),
                )

                if self.config.fail_fast:
                    break

        # Generate report
        duration_ms = (time.time() - start_time) * 1000
        report = self.reporter.generate_report(duration_ms)
        self.reporter.print_report(report)

        # Export JSON report
        report_path = "chaos_test_report.json"
        self.reporter.export_json(report, report_path)

        return failed_count == 0

    def run_scenario(self, scenario_name: str) -> bool:
        """Run a specific scenario by name.

        Args:
            scenario_name: Name of scenario to run

        Returns:
            True if passed, False if failed
        """
        scenario = None
        for s in self.scenarios:
            if s.name == scenario_name:
                scenario = s
                break

        if not scenario:
            logger.error(f"Scenario not found: {scenario_name}")
            return False

        logger.info(f"Running scenario: {scenario_name}")
        result = scenario.execute()
        self.reporter.add_result(result)

        self.reporter.print_report(
            self.reporter.generate_report(duration_ms=0.0)
        )

        return result.status == "PASSED"


def main() -> None:
    """CLI entry point for chaos testing."""
    import argparse

    parser = argparse.ArgumentParser(description="Chaos test runner for trading platform")
    parser.add_argument(
        "--scenario",
        type=str,
        help="Run specific scenario by name",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="Run all scenarios",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Don't actually execute scenarios",
    )
    parser.add_argument(
        "--fail-fast",
        action="store_true",
        default=True,
        help="Stop on first failure",
    )
    parser.add_argument(
        "--report",
        type=str,
        default="console",
        choices=["json", "console"],
        help="Report format",
    )

    args = parser.parse_args()

    # Create runner with custom config
    config = ChaosConfig(
        dry_run=args.dry_run,
        fail_fast=args.fail_fast,
        report_format=args.report,
    )

    runner = ChaosRunner(config)
    runner.load_default_scenarios()

    if args.scenario:
        success = runner.run_scenario(args.scenario)
    elif args.all or not args.scenario:
        success = runner.run()
    else:
        parser.print_help()
        success = False

    exit(0 if success else 1)


if __name__ == "__main__":
    main()
