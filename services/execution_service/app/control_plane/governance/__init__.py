"""Governance system for trading control and health gates.

Provides:
- HealthGate for system health validation
- TradingGate for trade approval/rejection
- Kill-switch for trading halt
"""

from .health_gate import HealthGate, TradingGate

__all__ = [
    "HealthGate",
    "TradingGate",
]
