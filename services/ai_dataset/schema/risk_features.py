"""
Risk Features Schema - Risk metrics and exposure tracking.
Defines structures for VaR, Greeks, drawdown, and risk monitoring.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, Any
import math


@dataclass
class ValueAtRisk:
    """Value at Risk metrics at different confidence levels."""
    
    var_95: float  # 95% confidence level
    var_99: float  # 99% confidence level
    cvar_95: float  # Conditional VaR (expected shortfall) at 95%
    cvar_99: float  # Conditional VaR at 99%
    
    daily_var: float = field(init=False)  # Daily VaR
    
    def __post_init__(self):
        """Calculate derived risk metrics."""
        # Annualized VaR (approximate)
        self.daily_var = self.var_95 / math.sqrt(252)
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            "var_95": self.var_95,
            "var_99": self.var_99,
            "cvar_95": self.cvar_95,
            "cvar_99": self.cvar_99,
            "daily_var": self.daily_var,
        }


@dataclass
class GreekMetrics:
    """Option Greeks for portfolio Greeks exposure."""
    
    delta: float  # Price sensitivity
    gamma: float  # Delta sensitivity
    theta: float  # Time decay
    vega: float  # Volatility sensitivity
    rho: float  # Interest rate sensitivity
    
    # Aggregated Greeks
    net_delta: float = field(init=False)
    net_gamma: float = field(init=False)
    net_theta: float = field(init=False)
    net_vega: float = field(init=False)
    
    def __post_init__(self):
        """Set initial aggregated values."""
        self.net_delta = self.delta
        self.net_gamma = self.gamma
        self.net_theta = self.theta
        self.net_vega = self.vega
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            "delta": self.delta,
            "gamma": self.gamma,
            "theta": self.theta,
            "vega": self.vega,
            "rho": self.rho,
            "net_delta": self.net_delta,
            "net_gamma": self.net_gamma,
            "net_theta": self.net_theta,
            "net_vega": self.net_vega,
        }


@dataclass
class DrawdownMetrics:
    """Drawdown and underwater drawdown metrics."""
    
    # Drawdown tracking
    current_drawdown: float  # Current peak-to-trough drawdown
    max_drawdown: float  # Maximum historical drawdown
    max_drawdown_duration: int  # Days to recover from max drawdown
    
    # Drawdown frequency
    drawdown_frequency: int  # Number of times portfolio entered drawdown
    avg_drawdown_duration: float  # Average drawdown recovery time
    
    # Return statistics conditional on drawdown
    recovery_rate: float  # Recovery speed from drawdowns
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "current_drawdown": self.current_drawdown,
            "max_drawdown": self.max_drawdown,
            "max_drawdown_duration": self.max_drawdown_duration,
            "drawdown_frequency": self.drawdown_frequency,
            "avg_drawdown_duration": self.avg_drawdown_duration,
            "recovery_rate": self.recovery_rate,
        }


@dataclass
class ConcentrationRisk:
    """Position concentration and diversification risk."""
    
    # Single position risk
    largest_position_pct: float
    top_5_positions_pct: float
    top_10_positions_pct: float
    herfindahl_index: float  # Concentration measure (0-1)
    
    # Sector/market exposure
    max_sector_exposure: float
    max_market_exposure: float
    correlation_avg: float
    
    # Liquidity risk
    avg_daily_volume_ratio: float  # Position size / avg daily volume
    liquidity_score: float  # Higher = more liquid
    
    def to_dict(self) -> Dict[str, float]:
        """Convert to dictionary."""
        return {
            "largest_position_pct": self.largest_position_pct,
            "top_5_positions_pct": self.top_5_positions_pct,
            "top_10_positions_pct": self.top_10_positions_pct,
            "herfindahl_index": self.herfindahl_index,
            "max_sector_exposure": self.max_sector_exposure,
            "max_market_exposure": self.max_market_exposure,
            "correlation_avg": self.correlation_avg,
            "avg_daily_volume_ratio": self.avg_daily_volume_ratio,
            "liquidity_score": self.liquidity_score,
        }


@dataclass
class RiskSnapshot:
    """Complete risk assessment snapshot."""
    
    var: ValueAtRisk
    greeks: GreekMetrics
    drawdown: DrawdownMetrics
    concentration: ConcentrationRisk
    
    # Overall risk metrics
    volatility: float
    sharpe_ratio: float
    sortino_ratio: float
    information_ratio: float
    max_loss_1day: float
    
    # Risk limits
    var_limit: float
    max_leverage: float
    max_correlation: float
    
    # Risk flags
    var_exceeded: bool = field(init=False)
    leverage_exceeded: bool = field(init=False)
    concentration_high: bool = field(init=False)
    
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def __post_init__(self):
        """Set risk flags."""
        self.var_exceeded = self.var.var_95 > self.var_limit
        self.leverage_exceeded = self.concentration.herfindahl_index > 0.5
        self.concentration_high = self.concentration.largest_position_pct > 0.3
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return {
            "var": self.var.to_dict(),
            "greeks": self.greeks.to_dict(),
            "drawdown": self.drawdown.to_dict(),
            "concentration": self.concentration.to_dict(),
            "volatility": self.volatility,
            "sharpe_ratio": self.sharpe_ratio,
            "sortino_ratio": self.sortino_ratio,
            "information_ratio": self.information_ratio,
            "max_loss_1day": self.max_loss_1day,
            "var_limit": self.var_limit,
            "max_leverage": self.max_leverage,
            "max_correlation": self.max_correlation,
            "var_exceeded": self.var_exceeded,
            "leverage_exceeded": self.leverage_exceeded,
            "concentration_high": self.concentration_high,
            "timestamp": self.timestamp.isoformat(),
        }
