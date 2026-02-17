"""Configuration management for Strategy Service."""
from pydantic_settings import BaseSettings
from pydantic import ConfigDict
from typing import Optional


class StrategyConfig(BaseSettings):
    """Strategy-specific configuration."""
    
    # Signal generation
    min_confidence_threshold: float = 0.5
    min_signal_strength: float = 0.4
    
    # Entry thresholds
    rsi_oversold: float = 30.0
    rsi_overbought: float = 70.0
    rsi_long_min: float = 40.0
    rsi_long_max: float = 70.0
    rsi_short_min: float = 30.0
    rsi_short_max: float = 60.0
    
    # Trend thresholds
    adx_trending_threshold: float = 25.0
    adx_ranging_threshold: float = 20.0
    price_above_sma_margin: float = 0.0001  # 0.01%
    
    # Volume thresholds
    volume_multiplier: float = 1.2
    macd_lookback_bars: int = 3
    
    # Risk parameters
    stop_loss_atr_multiplier: float = 2.0
    take_profit_atr_multiplier: float = 3.0
    partial_exit_atr_multiplier: float = 2.0
    max_hold_duration_hours: int = 4
    
    model_config = ConfigDict(env_prefix="STRATEGY_", env_file=".env")


class FilterConfig(BaseSettings):
    """Safety filter configuration."""
    
    # Rate limits
    max_signals_per_day: int = 20
    max_signals_per_hour: int = 4
    min_minutes_between_signals: int = 15
    max_consecutive_reversals: int = 3
    
    # Volatility & Data Quality
    volatility_spike_threshold: float = 2.0
    min_data_quality_score: float = 0.7
    max_data_age_minutes: int = 5
    
    # Cooldown periods
    cooldown_after_loss_minutes: int = 30
    cooldown_after_whipsaw_hours: int = 2
    cooldown_after_consecutive_losses_hours: int = 1
    consecutive_loss_threshold: int = 3
    
    model_config = ConfigDict(env_prefix="FILTER_", env_file=".env")


class ServiceConfig(BaseSettings):
    """Main service configuration."""
    
    # Service identity
    strategy_version: str = "phase3-v1.0.0"
    service_name: str = "strategy-service"
    log_level: str = "INFO"
    
    # API
    host: str = "0.0.0.0"
    port: int = 8000
    api_version: str = "v1"
    
    # Feature storage for incremental regime tracking
    max_signal_history_size: int = 1000
    max_atr_history_size: int = 100
    max_volume_history_size: int = 100
    
    model_config = ConfigDict(env_prefix="SERVICE_", env_file=".env")


def get_strategy_config() -> StrategyConfig:
    """Get strategy configuration."""
    return StrategyConfig()


def get_filter_config() -> FilterConfig:
    """Get filter configuration."""
    return FilterConfig()


def get_service_config() -> ServiceConfig:
    """Get service configuration."""
    return ServiceConfig()
