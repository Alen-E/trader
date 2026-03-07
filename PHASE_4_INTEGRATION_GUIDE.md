# Phase 4: Orchestration Layer Integration Guide

**Status**: ✅ Core modules complete  
**Modules**: 6/6 implemented (gateway, event_bus, command_router, contracts, observability, lifecycle)  
**Next Step**: Wire orchestration layer into existing 13 services

---

## Completed Core Modules

### 1. **gateway.py** - API Gateway (14 KB)
Central entry point for all external requests.

**Features**:
- Rate limiting (per-second, per-minute, per-hour with burst)
- Authentication (token generation and validation)
- Request logging and audit trail
- Service routing registration
- Health and status endpoints

**Key Classes**:
- `RateLimiter`: Token bucket algorithm, per-client buckets
- `AuthenticationManager`: JWT-style tokens with expiry
- `APIGateway`: FastAPI middleware integration

**How to Integrate**:
```python
from core.orchestration import APIGateway, RateLimitConfig, AuthConfig

# In your service's main.py
gateway = APIGateway(
    rate_limit_config=RateLimitConfig(
        requests_per_second=100,
        requests_per_minute=5000,
        requests_per_hour=100000,
        burst_size=200,
    ),
    auth_config=AuthConfig(
        token_expiry_hours=24,
        skip_auth_paths=["/health", "/status"],
    ),
)

# Create FastAPI app
app = gateway.create_fastapi_app()

# Register internal services
gateway.register_service("strategy_service", "http://localhost:8001")
gateway.register_service("execution_service", "http://localhost:8002")
```

---

### 2. **event_bus.py** - Deterministic Event Bus (12 KB)
Central hub for all platform events with deterministic ordering.

**Features**:
- Global sequence numbering (determinism guarantee)
- Event subscriptions with filtering (type, source, priority)
- Async event dispatch
- Event replay capability
- Health checks

**Key Classes**:
- `EventPriority`: CRITICAL, HIGH, NORMAL, LOW
- `PlatformEvent`: Event data with sequence_number
- `EventSubscription`: Subscriber with filtering options
- `EventBus`: Main bus implementation

**Determinism Guarantees**:
- Global `sequence_counter` ensures all events ordered
- `replay_events()` returns events in strict temporal order
- Same input sequence = identical event dispatch order

**How to Integrate**:
```python
from core.orchestration import EventBus, EventBusConfig, EventPriority

# Create event bus (singleton)
event_bus = EventBus(
    config=EventBusConfig(
        max_subscribers=1000,
        max_queue_size=10000,
        enable_replay=True,
    ),
)

# Start background processing
await event_bus.start()

# Publish events (deterministically ordered)
await event_bus.publish_event(
    event_type="MarketDataUpdate",
    source_service="data_service",
    data={"symbol": "BTC", "price": 50000},
    priority=EventPriority.NORMAL,
)

# Subscribe to events
async def handle_market_data(event):
    print(f"Market data: {event.data}")

event_bus.subscribe(
    handler=handle_market_data,
    event_types=["MarketDataUpdate"],
    source_services=["data_service"],
)

# Replay events deterministically
events = event_bus.replay_events(
    from_sequence=0,
    to_sequence=100,
)
```

---

### 3. **command_router.py** - Deterministic Command Router (8 KB)
Validates and executes commands with idempotency.

**Features**:
- Command validation and routing
- Idempotent execution (same command = same result)
- Command history tracking
- Event emission on success
- Health checks

**Key Classes**:
- `Command`: Command definition with idempotency_key
- `CommandResult`: Execution result with status
- `CommandRouter`: Main routing engine

**Idempotency Guarantee**:
- Cache stores results by idempotency_key
- Duplicate commands return cached result
- No re-execution of idempotent commands

**How to Integrate**:
```python
from core.orchestration import CommandRouter, Command, CommandStatus

# Create command router
router = CommandRouter(event_bus=event_bus)

# Register handler for command type
async def execute_trade_handler(command: Command) -> Dict[str, Any]:
    # Execute trade
    order = execution_service.execute_order(
        symbol=command.data["symbol"],
        quantity=command.data["quantity"],
        side=command.data["side"],
    )
    return {"order_id": order.id, "status": "executed"}

router.register_handler(
    command_type="ExecuteTrade",
    handler=execute_trade_handler,
    input_validator=validate_trade_command,
    idempotency_enabled=True,
)

# Execute command (deterministically)
result = await router.execute_command(
    Command(
        command_type="ExecuteTrade",
        issued_by="user_123",
        idempotency_key="trade_20250101_001",
        data={
            "symbol": "BTC/USD",
            "quantity": 1.0,
            "side": "BUY",
        },
    ),
)

assert result.status == CommandStatus.SUCCEEDED
```

---

### 4. **contracts.py** - Service Contracts (10 KB)
Versioned schemas and inter-service validation.

**Features**:
- Service contract definitions with versioning
- Request/response schema validation
- Backward compatibility checking
- Contract registry
- Coverage statistics

**Key Classes**:
- `ServiceContract`: Contract for endpoint
- `ContractRegistry`: Registry of all contracts

**How to Integrate**:
```python
from core.orchestration import ServiceContract, ContractRegistry, SchemaVersion
from pydantic import BaseModel

# Define schemas
class ExecuteOrderRequest(BaseModel):
    symbol: str
    quantity: float
    side: str  # BUY or SELL

class ExecuteOrderResponse(BaseModel):
    order_id: str
    status: str

# Create registry
registry = ContractRegistry()

# Register contract
registry.register_contract(
    ServiceContract(
        service_name="execution_service",
        endpoint_name="execute_order",
        method="POST",
        path="/api/orders/execute",
        request_schema=ExecuteOrderRequest,
        response_schema=ExecuteOrderResponse,
        version=SchemaVersion.V1,
    ),
)

# Validate request
valid, error = registry.validate_request(
    service_name="execution_service",
    endpoint_name="execute_order",
    data={"symbol": "BTC/USD", "quantity": 1.0, "side": "BUY"},
)

if not valid:
    raise ValueError(f"Invalid request: {error}")

# Check deprecation
deprecation = registry.check_deprecation(
    service_name="execution_service",
    endpoint_name="execute_order_legacy",
)
```

---

### 5. **observability.py** - Observability (15 KB)
Structured logging, metrics, and determinism verification.

**Features**:
- Structured JSON logging
- Per-service metrics collection
- Determinism checksums
- Timing statistics (min, max, avg, p95, p99)

**Key Classes**:
- `StructuredLogger`: JSON log entries
- `MetricsCollector`: Aggregates metrics
- `DeterminismChecker`: Verifies replay checksums

**How to Integrate**:
```python
from core.orchestration import (
    StructuredLogger,
    MetricsCollector,
    DeterminismChecker,
    LogLevel,
)

# Create logger
logger = StructuredLogger("execution_service")

# Log structured messages
logger.info(
    operation="execute_order",
    message="Order executed successfully",
    correlation_id="req_abc123",
    user_id="user_123",
    duration_ms=125.5,
    metadata={"order_id": "order_456", "symbol": "BTC/USD"},
)

# Create metrics collector
metrics = MetricsCollector()

# Record metrics
metrics.record_metric(
    service="execution_service",
    metric_name="orders_executed",
    value=1.0,
    tags={"symbol": "BTC/USD", "side": "BUY"},
)

metrics.record_operation_timing(
    service="execution_service",
    operation="execute_order",
    duration_ms=125.5,
)

# Get statistics
stats = metrics.get_operation_stats(
    service="execution_service",
    operation="execute_order",
)
# Returns: {count, min_ms, max_ms, avg_ms, p50_ms, p95_ms, p99_ms}

# Determinism checking
determinism = DeterminismChecker()

# Record checksum on first execution
checksum = determinism.record_event_checksum(
    sequence_number=42,
    event_data={"type": "MarketData", "price": 50000},
)

# Verify checksum on replay
is_deterministic = determinism.verify_event_checksum(
    sequence_number=42,
    event_data={"type": "MarketData", "price": 50000},
)
```

---

### 6. **lifecycle.py** - Lifecycle Manager (15 KB)
Startup coordination and graceful shutdown.

**Features**:
- Dependency-based startup ordering
- Health check validation
- Graceful shutdown with timeout
- Event log snapshots for recovery

**Key Classes**:
- `ServiceRegistry`: Registry of all services
- `LifecycleManager`: Manages startup/shutdown
- `EventLogSnapshot`: Snapshot management for recovery

**How to Integrate**:
```python
from core.orchestration import (
    ServiceRegistry,
    LifecycleManager,
    EventLogSnapshot,
)

# Create registry
registry = ServiceRegistry()

# Register all 13 services
registry.register_service(
    name="data_service",
    health_check_url="http://localhost:8000/health",
    startup_order=1,  # Start first
    dependencies=[],
    max_startup_time_seconds=30,
)

registry.register_service(
    name="strategy_service",
    health_check_url="http://localhost:8001/health",
    startup_order=2,  # Start second
    dependencies=["data_service"],
    max_startup_time_seconds=30,
)

registry.register_service(
    name="execution_service",
    health_check_url="http://localhost:8002/health",
    startup_order=3,  # Start third
    dependencies=["strategy_service", "wallet_service"],
    max_startup_time_seconds=30,
)

# Create lifecycle manager
lifecycle = LifecycleManager(registry)

# Register startup callback
async def startup_data_service():
    logger.info("Starting data service...")
    await data_service.initialize()
    await data_service.load_market_data()

lifecycle.register_startup_callback("data_service", startup_data_service)

# Register shutdown callback
async def shutdown_data_service():
    logger.info("Shutting down data service...")
    await data_service.cleanup()

lifecycle.register_shutdown_callback("data_service", shutdown_data_service)

# Start all services in dependency order
success = await lifecycle.startup()
if not success:
    logger.error("Platform startup failed")
    await lifecycle.shutdown()

# Later: graceful shutdown
await lifecycle.shutdown(timeout_seconds=30)

# Snapshots for recovery
snapshot = EventLogSnapshot("platform_snapshot.json")
await snapshot.create_snapshot(
    sequence_number=12345,
    state={"wallet_balance": 10000, "active_orders": 5},
)

# On restart: load snapshot
snapshot_data = await snapshot.load_snapshot()
recovery_seq = snapshot.get_recovery_start_sequence()
```

---

## Integration Checklist

### Phase 4 Core Implementation ✅
- [x] gateway.py - API Gateway with auth/rate limiting
- [x] event_bus.py - Deterministic event bus
- [x] command_router.py - Idempotent command router
- [x] contracts.py - Service contract framework
- [x] observability.py - Logging/metrics/determinism
- [x] lifecycle.py - Startup coordination

### Service Integration (Next Phase)
- [ ] Wire EventBus into all 13 services
- [ ] Replace existing event handling with EventBus
- [ ] Add APIGateway as FastAPI middleware
- [ ] Integrate CommandRouter for command operations
- [ ] Add StructuredLogger to all services
- [ ] Define ServiceContracts for all endpoints
- [ ] Register all services in ServiceRegistry
- [ ] Setup startup dependencies in LifecycleManager
- [ ] Add MetricsCollector to all services
- [ ] Implement DeterminismChecker for verification

### Testing & Validation
- [ ] Test deterministic replay (same events = same state)
- [ ] Verify idempotent commands (duplicate = same result)
- [ ] Load test rate limiting
- [ ] Test service startup ordering
- [ ] Test graceful shutdown
- [ ] Test snapshot + event replay recovery

---

## Determinism Guarantees

### EventBus Determinism
```
Global sequence_counter ensures:
- Event 1 has sequence 1
- Event 2 has sequence 2
- On replay, sequence order is preserved
- Same input sequence = identical outcome
```

### CommandRouter Determinism
```
Idempotency caching ensures:
- Command with key K executed once
- Result cached and returned for duplicate key K
- Duplicate command never re-executed
- Same command = same result
```

### Observability Determinism
```
Checksums verify:
- Event A creates checksum X on first execution
- Event A creates checksum X on replay
- Mismatch indicates non-deterministic behavior
- DeterminismChecker detects violations
```

---

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                      External Clients                        │
└──────────────────────────┬──────────────────────────────────┘
                           │
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                     API Gateway                              │
│  - Rate Limiting (per-client token bucket)                   │
│  - Authentication (token validation)                         │
│  - Service Routing                                           │
│  - Request Audit Logging                                     │
└──────────────────┬──────────────────────────┬────────────────┘
                   │                          │
         ┌─────────▼──────────┐    ┌──────────▼──────┐
         │  Strategy Service  │    │  Execution      │
         │  (8001)            │    │  Service (8002) │
         └──────────┬─────────┘    └────────┬────────┘
                    │                       │
                    └───────────┬───────────┘
                                ▼
                    ┌──────────────────────┐
                    │   Event Bus          │
                    │ - Global Sequence #  │
                    │ - Deterministic      │
                    │ - Subscriptions      │
                    │ - Replay             │
                    └──────────┬───────────┘
                               │
                    ┌──────────┘
                    │
         ┌──────────▼──────────┐
         │  Command Router     │
         │  - Validation       │
         │  - Idempotency      │
         │  - Routing          │
         │  - Event Emission   │
         └─────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│                    Observability Layer                        │
│  - Structured Logging (JSON)                                  │
│  - Metrics Collection (per-service)                           │
│  - Determinism Checksums                                      │
│  - Performance Statistics                                     │
└──────────────────────────────────────────────────────────────┘

┌──────────────────────────────────────────────────────────────┐
│                    Lifecycle Manager                          │
│  - Service Registry (13 services)                             │
│  - Startup Coordination (dependency order)                    │
│  - Health Checks                                              │
│  - Graceful Shutdown                                          │
│  - Snapshot + Replay Recovery                                 │
└──────────────────────────────────────────────────────────────┘
```

---

## Service Startup Order (Dependency Graph)

```
Level 1 (No dependencies):
  - data_service (8000)
  - user_service (8007)

Level 2 (Depends on Level 1):
  - strategy_service (8001) ← data_service
  - wallet_service (8008) ← user_service
  - feature_service (8500) ← data_service

Level 3 (Depends on Levels 1-2):
  - execution_service (8002) ← strategy_service, wallet_service
  - accounting_service (8009) ← wallet_service, user_service
  - fee_service (8010) ← wallet_service

Level 4 (Depends on Level 3):
  - risk_service (8011) ← execution_service, wallet_service

Level 5 (Infrastructure, no core dependencies):
  - notification_service (8300)
  - audit_service (8600)
  - health_service (8400)
  - backtest_service (8700) ← data_service, strategy_service
```

---

## Next Steps

1. **Integration Phase**: Wire EventBus into all 13 services
2. **Contract Definitions**: Define Pydantic schemas for all endpoints
3. **Observability**: Add structured logging to all services
4. **Testing**: Verify determinism via event replay tests
5. **Deployment**: Create new docker-compose with orchestration layer

See `PHASE_4_SERVICE_INTEGRATION.md` for detailed service-by-service integration steps.
