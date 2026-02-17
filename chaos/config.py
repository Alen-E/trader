"""Chaos testing configuration."""

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class ChaosConfig:
    """Configuration for chaos testing framework.

    Attributes:
        chaos_mode: Enable/disable chaos testing
        fail_fast: Stop on first invariant violation
        dry_run: Don't actually run scenarios
        report_format: Output format (json, console)
        cooldown_ms: Milliseconds between scenarios
        max_execution_time_ms: Maximum time per scenario
        seed: Random seed for determinism
        services_url: Base URL for services
    """

    chaos_mode: bool = field(default_factory=lambda: os.getenv("CHAOS_MODE", "true").lower() == "true")
    fail_fast: bool = field(default=True)
    dry_run: bool = field(default=False)
    report_format: str = field(default="console")
    cooldown_ms: int = field(default=500)
    max_execution_time_ms: int = field(default=30000)
    seed: int = field(default=42)
    services_url: str = field(default="http://localhost:8000")

    def __post_init__(self) -> None:
        """Validate configuration."""
        # Allow chaos mode to be disabled in test environment
        if not self.chaos_mode and not self.dry_run:
            raise RuntimeError(
                "Chaos mode must be explicitly enabled via CHAOS_MODE=true environment variable"
            )

        if self.cooldown_ms < 0:
            raise ValueError("cooldown_ms must be non-negative")

        if self.max_execution_time_ms < 0:
            raise ValueError("max_execution_time_ms must be non-negative")


def get_chaos_config() -> ChaosConfig:
    """Load chaos configuration from environment."""
    return ChaosConfig()
