"""Determinism invariant validator."""

import hashlib
from typing import Any, Optional

from chaos.utils.logger import ChaosLogger


logger = ChaosLogger(__name__)


class DeterminismValidator:
    """Validate that same inputs produce same outputs.

    Invariant: Deterministic execution for reproducible backtests.
    """

    def __init__(self, seed: int = 42):
        """Initialize validator.

        Args:
            seed: Random seed for determinism
        """
        self.seed = seed
        self.input_hash_map: dict[str, str] = {}
        self.output_hash_map: dict[str, str] = {}
        self.non_deterministic_outputs: int = 0

    def hash_input(self, test_name: str, input_data: Any) -> str:
        """Hash input data.

        Args:
            test_name: Name of test
            input_data: Input data

        Returns:
            Hash of input
        """
        data_str = str(input_data)
        data_hash = hashlib.sha256(data_str.encode()).hexdigest()
        self.input_hash_map[test_name] = data_hash
        return data_hash

    def hash_output(self, test_name: str, output_data: Any) -> str:
        """Hash output data.

        Args:
            test_name: Name of test
            output_data: Output data

        Returns:
            Hash of output
        """
        data_str = str(output_data)
        data_hash = hashlib.sha256(data_str.encode()).hexdigest()
        self.output_hash_map[test_name] = data_hash
        return data_hash

    def check_determinism(self, test_name: str, output_data: Any) -> bool:
        """Check if output is deterministic.

        Args:
            test_name: Name of test
            output_data: Output data

        Returns:
            True if consistent with previous run, False if different
        """
        current_hash = self.hash_output(test_name, output_data)

        if test_name not in self.output_hash_map:
            # First run - record baseline
            self.output_hash_map[test_name] = current_hash
            return True

        # Compare with previous output
        previous_hash = self.output_hash_map[test_name]
        self.output_hash_map[test_name] = current_hash  # Update with latest

        if current_hash != previous_hash:
            self.non_deterministic_outputs += 1
            logger.error(
                "INVARIANT VIOLATION: Non-deterministic output",
                test=test_name,
                previous_hash=previous_hash[:8],
                current_hash=current_hash[:8],
            )
            return False

        return True

    def validate(self) -> bool:
        """Check determinism invariants.

        Returns:
            True if no non-deterministic outputs, False otherwise
        """
        if self.non_deterministic_outputs > 0:
            logger.error(
                "Determinism violations detected",
                count=self.non_deterministic_outputs,
            )
            return False

        logger.debug("Determinism check passed")
        return True

    def reset(self) -> None:
        """Reset state."""
        self.input_hash_map.clear()
        self.output_hash_map.clear()
        self.non_deterministic_outputs = 0
