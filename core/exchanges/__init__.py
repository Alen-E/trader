"""
Phase 5: Live Exchange Adapter & Execution Layer

Exchange adapters, canonical models, execution routing, and reconciliation.
"""

from .adapter_interface import ExchangeAdapter, ExecutionMode, ConnectionStatus
from .canonical_models import (
    CanonicalOrder,
    CanonicalFill,
    OrderType,
    OrderSide,
    OrderStatus,
)
from .execution_router import ExecutionRouter, ExecutionConfig, ExecutionTarget
from .reconciliation import ReconciliationEngine, ReconciliationEvent, ReconciliationStatus
from .binance_adapter import BinanceSpotAdapter
from .mock_exchange import MockExchange
from .risk_guards import RiskGuards, RiskConfig

__all__ = [
    "ExchangeAdapter",
    "ExecutionMode",
    "ConnectionStatus",
    "CanonicalOrder",
    "CanonicalFill",
    "OrderType",
    "OrderSide",
    "OrderStatus",
    "ExecutionRouter",
    "ExecutionConfig",
    "ExecutionTarget",
    "ReconciliationEngine",
    "ReconciliationEvent",
    "ReconciliationStatus",
    "BinanceSpotAdapter",
    "MockExchange",
    "RiskGuards",
    "RiskConfig",
]
