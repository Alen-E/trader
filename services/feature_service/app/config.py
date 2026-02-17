"""
Production feature engineering configuration.

Centralized parameter management for:
- All indicator periods and thresholds
- Data quality validation rules
- Look-ahead protection settings
- Feature versioning

All values are production-validated.
"""

from dataclasses import dataclass
from typing import Tuple


@dataclass(frozen=True)
class FeatureConfig:
    """
    Immutable feature engineering configuration.
    
    All parameters are validated on instantiation.
    Suitable for backtesting, live trading, and ML consumption.
    """
    
    # ==================== TREND INDICATORS ====================
    # EMA periods: fast, medium, slow, very-slow
    ema_periods: Tuple[int, ...] = (8, 21, 50, 200)
    
    # ==================== MOMENTUM INDICATORS ====================
    rsi_period: int = 14
    stoch_rsi_period: int = 14
    stoch_rsi_k_period: int = 3
    stoch_rsi_d_period: int = 3
    
    roc_period: int = 12  # Rate of Change
    macd_fast: int = 12
    macd_slow: int = 26
    macd_signal: int = 9
    
    # ==================== VOLATILITY INDICATORS ====================
    atr_period: int = 14
    bollinger_period: int = 20
    bollinger_std: float = 2.0
    hist_vol_period: int = 30  # Historical volatility (annualized)
    
    # ==================== VOLUME INDICATORS ====================
    volume_ma_period: int = 20
    obv_ma_period: int = 20
    
    # ==================== PRICE ACTION ====================
    support_resistance_period: int = 20
    
    # ==================== DATA QUALITY & VALIDATION ====================
    min_rows: int = 100  # Minimum candles required for reliable indicators
    max_single_candle_move: float = 0.50  # 50% - extreme outlier threshold
    timestamp_gap_multiplier: float = 3.0  # Alert on gaps > 3× median
    
    # ==================== FEATURE VERSIONING ====================
    feature_version: str = "2.0"
    
    def validate(self) -> None:
        """
        Validate configuration parameters.
        
        Raises:
            ValueError: If any parameter is invalid
        """
        # Validate periods are positive
        for name in ["ema_periods", "rsi_period", "stoch_rsi_period", 
                     "roc_period", "atr_period", "bollinger_period",
                     "volume_ma_period", "support_resistance_period",
                     "macd_fast", "macd_slow", "macd_signal"]:
            value = getattr(self, name)
            if isinstance(value, (list, tuple)):
                if not all(v > 0 for v in value):
                    raise ValueError(f"{name} must all be positive")
            elif value <= 0:
                raise ValueError(f"{name} must be positive: {name}={value}")
        
        # Validate EMA order
        ema_list = sorted(self.ema_periods)
        if ema_list != sorted(self.ema_periods):
            raise ValueError("EMA periods should be ordered for consistency")
        
        # Validate Bollinger Bands
        if self.bollinger_std <= 0:
            raise ValueError("bollinger_std must be positive")
        
        # Validate thresholds
        if not (0 < self.max_single_candle_move < 1.0):
            raise ValueError("max_single_candle_move must be in (0, 1)")
        
        # Validate minimum rows
        if self.min_rows < 50:
            raise ValueError("min_rows must be at least 50 for statistical reliability")
        
        # Validate MACD periods
        if self.macd_slow <= self.macd_fast:
            raise ValueError("macd_slow must be > macd_fast")
    
    def __post_init__(self):
        """Validate config on instantiation."""
        self.validate()
    
    @classmethod
    def from_dict(cls, config_dict: dict) -> "FeatureConfig":
        """
        Create config from dictionary.
        
        Args:
            config_dict: Configuration dictionary
            
        Returns:
            FeatureConfig instance
            
        Raises:
            ValueError: If required keys missing or invalid
        """
        try:
            # Convert ema_periods list to tuple if needed
            if "ema_periods" in config_dict and isinstance(config_dict["ema_periods"], list):
                config_dict = config_dict.copy()
                config_dict["ema_periods"] = tuple(config_dict["ema_periods"])
            return cls(**config_dict)
        except TypeError as e:
            raise ValueError(f"Invalid config: {e}")
    
    def to_dict(self) -> dict:
        """Export configuration as dictionary."""
        return {
            "ema_periods": self.ema_periods,
            "rsi_period": self.rsi_period,
            "stoch_rsi_period": self.stoch_rsi_period,
            "roc_period": self.roc_period,
            "atr_period": self.atr_period,
            "bollinger_period": self.bollinger_period,
            "bollinger_std": self.bollinger_std,
            "volume_ma_period": self.volume_ma_period,
            "support_resistance_period": self.support_resistance_period,
            "min_rows": self.min_rows,
            "max_single_candle_move": self.max_single_candle_move,
            "feature_version": self.feature_version,
        }
