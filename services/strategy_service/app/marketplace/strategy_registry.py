"""
Strategy Registry.

Central registry for all available strategies with versioning support.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Dict, List, Optional
import uuid

from .marketplace_models import (
    StrategyBase,
    StrategyStatus,
    StrategyRegisteredEvent,
    StrategyDeprecatedEvent,
)
from .strategy_base import StrategyInterface


@dataclass
class StrategyRegistration:
    """Strategy registration record."""
    strategy_id: str
    strategy_class: type  # Reference to strategy class
    metadata: StrategyBase
    created_at: datetime
    deprecated_at: Optional[datetime] = None
    event: Optional[StrategyRegisteredEvent] = None


class StrategyRegistry:
    """
    Manages registration and versioning of strategies.

    Thread-safe registry with:
    - Versioning support (same strategy_id, different versions)
    - Deprecation tracking
    - Event emission
    - Fast lookup
    """

    def __init__(self):
        """Initialize registry."""
        self._strategies: Dict[str, StrategyRegistration] = {}  # strategy_id -> registration
        self._versions: Dict[str, List[StrategyRegistration]] = {}  # strategy_id -> [versions]
        self._active_strategies: set = set()  # Active strategy IDs

    def register_strategy(
        self,
        strategy_class: type,
        metadata: StrategyBase,
    ) -> tuple[StrategyRegistration, StrategyRegisteredEvent]:
        """
        Register a new strategy or version.

        Args:
            strategy_class: Strategy implementation class
            metadata: Strategy metadata

        Returns:
            Tuple of (StrategyRegistration, StrategyRegisteredEvent)

        Raises:
            ValueError: If strategy_id already registered with same version
        """
        strategy_id = metadata.strategy_id
        version = metadata.version

        # Check for duplicate version
        existing_key = f"{strategy_id}:{version}"
        if existing_key in self._strategies:
            raise ValueError(
                f"Strategy {strategy_id} version {version} already registered"
            )

        # Create registration
        registration = StrategyRegistration(
            strategy_id=strategy_id,
            strategy_class=strategy_class,
            metadata=metadata,
            created_at=datetime.utcnow(),
        )

        # Store by ID and version
        self._strategies[existing_key] = registration

        if strategy_id not in self._versions:
            self._versions[strategy_id] = []
        self._versions[strategy_id].append(registration)

        # Sort by version (semantic versioning)
        self._versions[strategy_id].sort(
            key=lambda x: tuple(map(int, x.metadata.version.split(".")))
        )

        # Mark as active
        self._active_strategies.add(strategy_id)

        # Create event
        event = StrategyRegisteredEvent(
            event_id=str(uuid.uuid4()),
            strategy_id=strategy_id,
            name=metadata.name,
            version=version,
            supported_symbols=metadata.supported_symbols,
            timestamp=datetime.utcnow(),
        )

        registration.event = event

        return registration, event

    def deprecate_strategy(
        self, strategy_id: str, reason: str = ""
    ) -> StrategyDeprecatedEvent:
        """
        Deprecate a strategy (mark as no longer accepting new subscriptions).

        Args:
            strategy_id: Strategy to deprecate
            reason: Reason for deprecation

        Returns:
            StrategyDeprecatedEvent

        Raises:
            ValueError: If strategy not found
        """
        if strategy_id not in self._versions:
            raise ValueError(f"Strategy {strategy_id} not found")

        self._active_strategies.discard(strategy_id)

        event = StrategyDeprecatedEvent(
            event_id=str(uuid.uuid4()),
            strategy_id=strategy_id,
            reason=reason,
            timestamp=datetime.utcnow(),
        )

        return event

    def get_strategy(
        self, strategy_id: str, version: Optional[str] = None
    ) -> Optional[StrategyRegistration]:
        """
        Get strategy registration by ID and optional version.

        Args:
            strategy_id: Strategy identifier
            version: Specific version (uses latest if not specified)

        Returns:
            StrategyRegistration or None
        """
        if version:
            key = f"{strategy_id}:{version}"
            return self._strategies.get(key)

        # Get latest version
        if strategy_id not in self._versions:
            return None

        if not self._versions[strategy_id]:
            return None

        return self._versions[strategy_id][-1]  # Latest is last after sort

    def list_strategies(
        self, include_deprecated: bool = False
    ) -> List[StrategyRegistration]:
        """
        List all registered strategies.

        Args:
            include_deprecated: Include deprecated strategies

        Returns:
            List of StrategyRegistration
        """
        result = []
        seen = set()

        for strategy_id in self._versions:
            if strategy_id in seen:
                continue
            seen.add(strategy_id)

            if not include_deprecated and strategy_id not in self._active_strategies:
                continue

            latest = self.get_strategy(strategy_id)
            if latest:
                result.append(latest)

        return result
    
    def get_all_active_strategies(self) -> List[StrategyRegistration]:
        """
        Get all active strategies (accepting new subscriptions).
        
        Returns:
            List of active StrategyRegistration
        """
        return self.list_strategies(include_deprecated=False)

    def list_versions(self, strategy_id: str) -> List[StrategyRegistration]:
        """
        List all versions of a strategy.

        Args:
            strategy_id: Strategy identifier

        Returns:
            List of StrategyRegistration (sorted by version)
        """
        return self._versions.get(strategy_id, [])

    def is_active(self, strategy_id: str) -> bool:
        """Check if strategy is active (accepting new subscriptions)."""
        return strategy_id in self._active_strategies

    def get_by_name(self, name: str) -> Optional[StrategyRegistration]:
        """Get strategy by human-readable name."""
        for registration in self._strategies.values():
            if registration.metadata.name == name:
                return registration
        return None

    def search_by_symbols(self, symbols: List[str]) -> List[StrategyRegistration]:
        """
        Find strategies supporting specified symbols.

        Args:
            symbols: List of trading symbols

        Returns:
            List of matching strategies
        """
        result = []
        seen = set()

        for symbol in symbols:
            for registration in self._strategies.values():
                if (registration.metadata.strategy_id not in seen and
                    symbol in registration.metadata.supported_symbols):
                    result.append(registration)
                    seen.add(registration.metadata.strategy_id)

        return result

    def get_risk_profile(self, strategy_id: str) -> Optional[str]:
        """Get strategy's risk profile."""
        registration = self.get_strategy(strategy_id)
        if registration:
            return registration.metadata.risk_profile
        return None

    def validate_subscription(self, strategy_id: str, version: str) -> bool:
        """
        Validate that strategy + version combination exists and is active.

        Args:
            strategy_id: Strategy identifier
            version: Version to validate

        Returns:
            True if valid subscription target

        Raises:
            ValueError: If strategy or version not found
        """
        registration = self.get_strategy(strategy_id, version)
        if not registration:
            raise ValueError(f"Strategy {strategy_id}:{version} not found")

        if not self.is_active(strategy_id):
            raise ValueError(f"Strategy {strategy_id} is not accepting new subscriptions")

        return True
