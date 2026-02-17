"""Internal data models used within the service."""
from dataclasses import dataclass
from datetime import datetime
from typing import Optional
from app.models.outputs import MarketRegime


@dataclass
class ValidationResult:
    """Result of input validation."""
    valid: bool
    reason: Optional[str] = None


@dataclass
class FilterResult:
    """Result of a safety filter check."""
    passed: bool
    reason: Optional[str] = None
    cooldown_until: Optional[datetime] = None


@dataclass
class RegimeResult:
    """Result of regime classification."""
    regime: MarketRegime
    confidence: float
