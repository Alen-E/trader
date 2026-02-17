"""
Abstract Strategy Base Class.

All strategies inherit from this class to ensure:
- Deterministic output (same inputs = same signal)
- No direct execution or wallet access
- Type safety
- Proper event emission
"""

from abc import ABC, abstractmethod
from decimal import Decimal
from typing import Any, Dict, Optional
import hashlib
import json

from .marketplace_models import (
    SignalType,
    StrategyBase,
    StrategyFeatures,
    StrategySignal,
    RiskConstraint,
)


class StrategyInterface(ABC):
    """Base class for all strategies."""

    def __init__(self, strategy_config: StrategyBase, risk_constraint: RiskConstraint):
        """Initialize strategy with metadata and risk constraints."""
        self.config = strategy_config
        self.risk = risk_constraint

    @property
    def strategy_id(self) -> str:
        """Strategy unique identifier."""
        return self.config.strategy_id

    @property
    def name(self) -> str:
        """Strategy name."""
        return self.config.name

    @property
    def version(self) -> str:
        """Strategy version."""
        return self.config.version

    @property
    def supported_symbols(self) -> tuple:
        """Supported trading symbols."""
        return self.config.supported_symbols

    @property
    def timeframe(self) -> str:
        """Strategy timeframe."""
        return self.config.timeframe

    @property
    def parameters_schema(self) -> tuple:
        """Parameter definitions."""
        return self.config.parameters_schema

    @abstractmethod
    def generate_signal(
        self,
        features: StrategyFeatures,
        user_parameters: Dict[str, Any],
        state: Optional[Dict[str, Any]] = None,
    ) -> Optional[StrategySignal]:
        """
        Generate trading signal based on market features.

        Args:
            features: Current market features (OHLCV + indicators)
            user_parameters: User-customized parameters
            state: Optional mutable state (previous signals, position info)

        Returns:
            StrategySignal or None if no signal generated

        Must be:
            - Deterministic: same inputs always produce same signal
            - Pure: no side effects (no database access, no external calls)
            - Fast: complete in < 100ms
            - Safe: never access wallet or execution APIs
        """
        pass

    def validate_parameters(self, params: Dict[str, Any]) -> bool:
        """
        Validate user parameters against schema.

        Args:
            params: User-provided parameters

        Returns:
            True if valid, raises ValueError otherwise
        """
        for param_def in self.config.parameters_schema:
            if param_def.name not in params:
                if param_def.default_value is None:
                    raise ValueError(f"Required parameter missing: {param_def.name}")
                continue

            value = params[param_def.name]

            # Type validation
            if param_def.parameter_type == "float":
                if not isinstance(value, (int, float, Decimal)):
                    raise ValueError(
                        f"Parameter {param_def.name} must be numeric, got {type(value)}"
                    )
                value = float(value)
            elif param_def.parameter_type == "int":
                if not isinstance(value, int):
                    raise ValueError(
                        f"Parameter {param_def.name} must be int, got {type(value)}"
                    )
            elif param_def.parameter_type == "bool":
                if not isinstance(value, bool):
                    raise ValueError(
                        f"Parameter {param_def.name} must be bool, got {type(value)}"
                    )
            elif param_def.parameter_type == "str":
                if not isinstance(value, str):
                    raise ValueError(
                        f"Parameter {param_def.name} must be str, got {type(value)}"
                    )

            # Range validation
            if param_def.min_value is not None and value < param_def.min_value:
                raise ValueError(
                    f"Parameter {param_def.name} below minimum: {param_def.min_value}"
                )
            if param_def.max_value is not None and value > param_def.max_value:
                raise ValueError(
                    f"Parameter {param_def.name} exceeds maximum: {param_def.max_value}"
                )

        return True

    @staticmethod
    def hash_features(features: StrategyFeatures) -> str:
        """
        Create deterministic hash of input features.

        Used to detect duplicate signal attempts and verify replay safety.
        """
        feature_dict = {
            "symbol": features.symbol,
            "close": str(features.close),
            "high": str(features.high),
            "low": str(features.low),
            "open": str(features.open_price),
            "volume": str(features.volume),
            "timestamp": features.timestamp.isoformat(),
            "ma_20": str(features.ma_20) if features.ma_20 else None,
            "ma_50": str(features.ma_50) if features.ma_50 else None,
            "rsi": str(features.rsi) if features.rsi else None,
            "macd": str(features.macd) if features.macd else None,
            "bb_upper": str(features.bollinger_upper) if features.bollinger_upper else None,
            "bb_lower": str(features.bollinger_lower) if features.bollinger_lower else None,
        }
        feature_json = json.dumps(feature_dict, sort_keys=True)
        return hashlib.sha256(feature_json.encode()).hexdigest()

    @staticmethod
    def hash_signal(signal: StrategySignal) -> str:
        """Create deterministic hash of output signal."""
        signal_dict = {
            "signal_type": signal.signal_type.value,
            "confidence": str(signal.confidence),
            "entry_price": str(signal.entry_price),
            "stop_loss": str(signal.stop_loss) if signal.stop_loss else None,
            "take_profit": str(signal.take_profit) if signal.take_profit else None,
            "position_size": str(signal.position_size),
            "reason": signal.reason,
        }
        signal_json = json.dumps(signal_dict, sort_keys=True)
        return hashlib.sha256(signal_json.encode()).hexdigest()
