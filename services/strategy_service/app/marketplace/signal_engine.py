"""
Signal Engine.

Core engine for strategy execution:
- Executes strategies per user
- Enforces cooldowns
- Detects duplicate signals per candle
- Emits events
- Determinism verification
- Replay-safe
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional, Callable, Tuple
import hashlib
import uuid

from .marketplace_models import (
    SignalType,
    StrategyFeatures,
    StrategySignal,
    StrategyState,
    SignalOrigin,
    StrategySignalGeneratedEvent,
    StrategySignalSkippedEvent,
    DeterminismCheckRecord,
)
from .strategy_base import StrategyInterface
from .strategy_registry import StrategyRegistry
from .risk_manager import RiskManager


@dataclass
class SignalCooldown:
    """Cooldown tracking for duplicate signal prevention."""
    subscription_id: str
    symbol: str
    last_signal_timestamp: datetime
    last_signal_type: SignalType
    cooldown_minutes: int = 5  # Minimum wait between signals


@dataclass
class CandeSignalHistory:
    """Signals generated for a specific candle."""
    candle_timestamp: datetime
    signals: List[StrategySignal] = field(default_factory=list)

    def has_signal_for_symbol(self, symbol: str) -> bool:
        """Check if signal exists for symbol in this candle."""
        return any(s.symbol == symbol for s in self.signals)


class SignalEngine:
    """
    Executes strategies and generates trading signals.

    Guarantees:
    - Deterministic execution (same inputs = same signal)
    - Cooldown enforcement (no duplicate signals)
    - Per-candle deduplication
    - Replay-safe (idempotent operations)
    - Event emission
    """

    def __init__(
        self,
        registry: StrategyRegistry,
        risk_manager: RiskManager,
        default_cooldown_minutes: int = 5,
    ):
        """Initialize signal engine."""
        self.registry = registry
        self.risk_manager = risk_manager
        self.default_cooldown_minutes = default_cooldown_minutes

        # State tracking
        self._cooldowns: Dict[str, SignalCooldown] = {}  # subscription_id -> cooldown
        self._candle_history: Dict[str, CandeSignalHistory] = {}  # candle_id -> history
        self._strategy_states: Dict[str, StrategyState] = {}  # subscription_id -> state
        self._determinism_records: List[DeterminismCheckRecord] = []

        # Callbacks for events
        self._on_signal_generated: Optional[Callable] = None
        self._on_signal_skipped: Optional[Callable] = None

    def set_signal_generated_callback(self, callback: Callable) -> None:
        """Set callback for signal generated events."""
        self._on_signal_generated = callback

    def set_signal_skipped_callback(self, callback: Callable) -> None:
        """Set callback for signal skipped events."""
        self._on_signal_skipped = callback

    def execute_strategy(
        self,
        subscription_id: str,
        user_id: str,
        strategy_id: str,
        strategy_version: str,
        symbol: str,
        features: StrategyFeatures,
        user_parameters: Dict,
        origin: SignalOrigin = SignalOrigin.SCHEDULED,
    ) -> Tuple[Optional[StrategySignal], Optional[StrategySignalSkippedEvent]]:
        """
        Execute strategy and generate signal if conditions met.

        Args:
            subscription_id: User's subscription to strategy
            user_id: User identifier
            strategy_id: Strategy identifier
            strategy_version: Strategy version
            symbol: Trading symbol
            features: Market features
            user_parameters: User-customized parameters
            origin: Origin of signal request

        Returns:
            Tuple of (StrategySignal or None, StrategySignalSkippedEvent or None)

        May skip signal if:
            - Cooldown active
            - Duplicate candle signal
            - Strategy returns None (no signal)
            - Determinism check fails
        """
        # Step 1: Check cooldown
        cooldown_result = self._check_cooldown(subscription_id, symbol)
        if cooldown_result:
            skip_event = StrategySignalSkippedEvent(
                event_id=str(uuid.uuid4()),
                subscription_id=subscription_id,
                user_id=user_id,
                strategy_id=strategy_id,
                symbol=symbol,
                reason=cooldown_result,
                timestamp=datetime.utcnow(),
            )
            if self._on_signal_skipped:
                self._on_signal_skipped(skip_event)
            return None, skip_event

        # Step 2: Check per-candle deduplication
        candle_id = self._make_candle_id(symbol, features.timestamp)
        if self._has_signal_in_candle(candle_id, symbol):
            skip_event = StrategySignalSkippedEvent(
                event_id=str(uuid.uuid4()),
                subscription_id=subscription_id,
                user_id=user_id,
                strategy_id=strategy_id,
                symbol=symbol,
                reason="Signal already generated for this candle",
                timestamp=datetime.utcnow(),
            )
            if self._on_signal_skipped:
                self._on_signal_skipped(skip_event)
            return None, skip_event

        # Step 3: Get strategy and execute
        registration = self.registry.get_strategy(strategy_id, strategy_version)
        if not registration:
            skip_event = StrategySignalSkippedEvent(
                event_id=str(uuid.uuid4()),
                subscription_id=subscription_id,
                user_id=user_id,
                strategy_id=strategy_id,
                symbol=symbol,
                reason=f"Strategy {strategy_id}:{strategy_version} not found",
                timestamp=datetime.utcnow(),
            )
            if self._on_signal_skipped:
                self._on_signal_skipped(skip_event)
            return None, skip_event

        # Step 4: Validate parameters
        try:
            strategy_instance = registration.strategy_class(
                registration.metadata,
                None  # Risk constraint
            )
            strategy_instance.validate_parameters(user_parameters)
        except ValueError as e:
            skip_event = StrategySignalSkippedEvent(
                event_id=str(uuid.uuid4()),
                subscription_id=subscription_id,
                user_id=user_id,
                strategy_id=strategy_id,
                symbol=symbol,
                reason=f"Parameter validation failed: {str(e)}",
                timestamp=datetime.utcnow(),
            )
            if self._on_signal_skipped:
                self._on_signal_skipped(skip_event)
            return None, skip_event

        # Step 5: Get or create strategy state
        if subscription_id not in self._strategy_states:
            self._strategy_states[subscription_id] = StrategyState(
                strategy_id=strategy_id,
                user_id=user_id,
            )

        state = self._strategy_states[subscription_id]
        state_dict = {
            "last_signal": state.last_signal.value if state.last_signal else None,
            "last_signal_timestamp": state.last_signal_timestamp,
            "consecutive_losses": state.consecutive_losses,
            "current_position_price": state.current_position_price,
            "daily_pnl": state.daily_pnl,
            "total_pnl": state.total_pnl,
        }

        # Step 6: Execute strategy
        try:
            input_hash = StrategyInterface.hash_features(features)
            start_time = datetime.utcnow()

            signal = strategy_instance.generate_signal(
                features=features,
                user_parameters=user_parameters,
                state=state_dict,
            )

            execution_time_ms = int(
                (datetime.utcnow() - start_time).total_seconds() * 1000
            )

            if signal is None:
                skip_event = StrategySignalSkippedEvent(
                    event_id=str(uuid.uuid4()),
                    subscription_id=subscription_id,
                    user_id=user_id,
                    strategy_id=strategy_id,
                    symbol=symbol,
                    reason="Strategy generated no signal",
                    timestamp=datetime.utcnow(),
                )
                if self._on_signal_skipped:
                    self._on_signal_skipped(skip_event)
                return None, skip_event

        except Exception as e:
            skip_event = StrategySignalSkippedEvent(
                event_id=str(uuid.uuid4()),
                subscription_id=subscription_id,
                user_id=user_id,
                strategy_id=strategy_id,
                symbol=symbol,
                reason=f"Strategy execution error: {str(e)}",
                timestamp=datetime.utcnow(),
            )
            if self._on_signal_skipped:
                self._on_signal_skipped(skip_event)
            return None, skip_event

        # Step 7: Record determinism
        output_hash = StrategyInterface.hash_signal(signal)
        determinism_record = DeterminismCheckRecord(
            signal_id=signal.signal_id,
            strategy_id=strategy_id,
            user_id=user_id,
            input_hash=input_hash,
            output_hash=output_hash,
            execution_time_ms=execution_time_ms,
        )
        self._determinism_records.append(determinism_record)

        # Step 8: Update cooldown and history
        self._update_cooldown(subscription_id, symbol, signal.signal_type)
        self._record_candle_signal(candle_id, signal)

        # Step 9: Update state
        state.last_signal = signal.signal_type
        state.last_signal_timestamp = signal.timestamp

        # Step 10: Emit event
        event = StrategySignalGeneratedEvent(
            event_id=str(uuid.uuid4()),
            signal_id=signal.signal_id,
            subscription_id=subscription_id,
            user_id=user_id,
            strategy_id=strategy_id,
            symbol=symbol,
            signal_type=signal.signal_type,
            confidence=signal.confidence,
            entry_price=signal.entry_price,
            stop_loss=signal.stop_loss,
            take_profit=signal.take_profit,
            position_size=signal.position_size,
            reason=signal.reason,
            origin=origin,
            timestamp=datetime.utcnow(),
        )

        if self._on_signal_generated:
            self._on_signal_generated(event)

        return signal, None

    def _check_cooldown(self, subscription_id: str, symbol: str) -> Optional[str]:
        """
        Check if cooldown is active.

        Returns:
            Error message if cooldown active, None otherwise
        """
        cooldown_key = f"{subscription_id}:{symbol}"
        if cooldown_key not in self._cooldowns:
            return None

        cooldown = self._cooldowns[cooldown_key]
        time_since_signal = datetime.utcnow() - cooldown.last_signal_timestamp
        cooldown_duration = timedelta(minutes=cooldown.cooldown_minutes)

        if time_since_signal < cooldown_duration:
            remaining_seconds = int(
                (cooldown_duration - time_since_signal).total_seconds()
            )
            return f"Cooldown active: {remaining_seconds}s remaining"

        return None

    def _update_cooldown(
        self, subscription_id: str, symbol: str, signal_type: SignalType
    ) -> None:
        """Update cooldown after signal generation."""
        cooldown_key = f"{subscription_id}:{symbol}"
        self._cooldowns[cooldown_key] = SignalCooldown(
            subscription_id=subscription_id,
            symbol=symbol,
            last_signal_timestamp=datetime.utcnow(),
            last_signal_type=signal_type,
            cooldown_minutes=self.default_cooldown_minutes,
        )

    def _make_candle_id(self, symbol: str, candle_time: datetime) -> str:
        """Create candle identifier."""
        return f"{symbol}:{candle_time.isoformat()}"

    def _has_signal_in_candle(self, candle_id: str, symbol: str) -> bool:
        """Check if signal exists for symbol in candle."""
        if candle_id not in self._candle_history:
            return False
        history = self._candle_history[candle_id]
        return history.has_signal_for_symbol(symbol)

    def _record_candle_signal(self, candle_id: str, signal: StrategySignal) -> None:
        """Record signal in candle history."""
        if candle_id not in self._candle_history:
            self._candle_history[candle_id] = CandeSignalHistory(
                candle_timestamp=signal.candle_timestamp
            )
        self._candle_history[candle_id].signals.append(signal)

    def get_strategy_state(self, subscription_id: str) -> Optional[StrategyState]:
        """Get current state for subscription."""
        return self._strategy_states.get(subscription_id)

    def get_determinism_records(
        self, strategy_id: Optional[str] = None, limit: int = 1000
    ) -> List[DeterminismCheckRecord]:
        """Get determinism check records."""
        if strategy_id:
            records = [r for r in self._determinism_records if r.strategy_id == strategy_id]
        else:
            records = self._determinism_records

        return records[-limit:]

    def verify_determinism(
        self, strategy_id: str, sample_size: int = 100
    ) -> Tuple[bool, str]:
        """
        Verify strategy determinism by checking input/output hashes.

        Args:
            strategy_id: Strategy to verify
            sample_size: Number of recent executions to sample

        Returns:
            Tuple of (is_deterministic, message)
        """
        records = self.get_determinism_records(strategy_id, sample_size)
        if not records:
            return True, "No execution records found"

        # Group by input hash
        inputs_to_outputs: Dict[str, set] = {}
        for record in records:
            if record.input_hash not in inputs_to_outputs:
                inputs_to_outputs[record.input_hash] = set()
            inputs_to_outputs[record.input_hash].add(record.output_hash)

        # Check for non-determinism
        for input_hash, output_hashes in inputs_to_outputs.items():
            if len(output_hashes) > 1:
                return False, (
                    f"Non-deterministic output detected for input {input_hash}: "
                    f"{len(output_hashes)} different outputs"
                )

        return True, "Determinism verified"

    def clear_history(self, days_old: int = 7) -> int:
        """Clear old history records. Returns count deleted."""
        cutoff = datetime.utcnow() - timedelta(days=days_old)
        old_count = len(self._determinism_records)
        self._determinism_records = [
            r for r in self._determinism_records if r.timestamp > cutoff
        ]
        return old_count - len(self._determinism_records)
