"""
Phase 4: Platform Orchestration & System Integration

Core modules for deterministic, event-driven platform orchestration.

Key Components:
- API Gateway: Central entry point with auth, rate limiting, validation
- Event Bus: Deterministic event ordering and routing
- Command Router: Validated, idempotent command execution
- Service Contracts: Versioned schemas and validation
- Observability: Structured logging, metrics, determinism checks
- Lifecycle: Config management, startup ordering, graceful shutdown
"""

from .gateway import APIGateway
from .event_bus import EventBus, EventBusConfig
from .command_router import CommandRouter, Command, CommandResult
from .contracts import ServiceContract, ContractRegistry
from .observability import StructuredLogger, MetricsCollector, DeterminismChecker
from .lifecycle import LifecycleManager, ServiceRegistry

__all__ = [
    "APIGateway",
    "EventBus",
    "EventBusConfig",
    "CommandRouter",
    "Command",
    "CommandResult",
    "ServiceContract",
    "ContractRegistry",
    "StructuredLogger",
    "MetricsCollector",
    "DeterminismChecker",
    "LifecycleManager",
    "ServiceRegistry",
]
