# Phase 5 Integration Guide

## Overview

This guide shows how to integrate Phase 5 (Exchange Adapter & Execution Layer) into the existing execution_service.

---

## Architecture

```
┌─────────────────────────────────────┐
│ Strategy Service                    │
│ (emits ExecuteTradeCommand events)  │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│ Orchestration Layer (Phase 4)       │
│ - Command Router                    │
│ - Event Bus                         │
└─────────────────┬───────────────────┘
                  │
                  ▼
┌─────────────────────────────────────┐
│ Execution Service (Phase 5)         │ ◄─── You are here
│ ┌─────────────────────────────────┐ │
│ │ RiskGuards (guards)             │ │
│ │  - Price validation             │ │
│ │  - Size limits                  │ │
│ │  - Account loss tracking        │ │
│ │  - Kill switches                │ │
│ └────────┬────────────────────────┘ │
│          ▼                          │
│ ┌─────────────────────────────────┐ │
│ │ ExecutionRouter (router)        │ │
│ │  - Route to SIMULATOR/BINANCE   │ │
│ │  - Rate limiting                │ │
│ │  - Health checks                │ │
│ └────────┬────────────────────────┘ │
│          ▼                          │
│ ┌──────────┬──────────┬──────────┐  │
│ │Simulator │ Binance  │  Mock    │  │
│ │Adapter   │ Adapter  │ Exchange │  │
│ └──────────┴──────────┴──────────┘  │
└─────────────────┬───────────────────┘
                  ▼
         ┌──────────────────┐
         │ Canonical Fill   │
         │ (normalized)     │
         └────────┬─────────┘
                  ▼
         ┌──────────────────┐
         │ Event Bus        │
         │ (FillEvent)      │
         └──────────────────┘
```

---

## Step 1: Initialize Phase 5 Components

In `execution_service/app/main.py`, add initialization:

```python
# At top of file
from core.exchanges import (
    ExecutionRouter,
    ExecutionConfig,
    ExecutionTarget,
    ExecutionMode,
    MockExchange,
    RiskGuards,
    RiskConfig,
    BinanceSpotAdapter,
    ExchangeAuth,
    ReconciliationEngine,
)
from decimal import Decimal

# Global instances
execution_router: ExecutionRouter = None
risk_guards: RiskGuards = None
reconciliation_engine: ReconciliationEngine = None

@app.on_event("startup")
async def phase5_startup():
    """Initialize Phase 5 exchange adapter layer"""
    global execution_router, risk_guards, reconciliation_engine
    
    logger.info("🚀 Phase 5: Initializing Exchange Adapter Layer...")
    
    # 1. Initialize router
    config = ExecutionConfig(
        mode=ExecutionMode.SIMULATOR,  # Start in simulator mode
        target=ExecutionTarget.MOCK,
    )
    execution_router = ExecutionRouter(config)
    logger.info("✅ Execution router initialized")
    
    # 2. Register adapters
    # Mock Exchange (always available for testing)
    mock_exchange = MockExchange()
    await mock_exchange.connect()
    execution_router.register_adapter(ExecutionTarget.MOCK, mock_exchange)
    logger.info("✅ Mock exchange registered")
    
    # 3. Optional: Register Binance if API keys configured
    binance_api_key = os.getenv("BINANCE_API_KEY")
    binance_api_secret = os.getenv("BINANCE_API_SECRET")
    
    if binance_api_key and binance_api_secret:
        binance_auth = ExchangeAuth(
            api_key=binance_api_key,
            api_secret=binance_api_secret,
            testnet=os.getenv("BINANCE_TESTNET", "true").lower() == "true",
        )
        binance_adapter = BinanceSpotAdapter(binance_auth)
        try:
            await binance_adapter.connect()
            execution_router.register_adapter(ExecutionTarget.BINANCE_SPOT, binance_adapter)
            logger.info("✅ Binance adapter registered (testnet)")
        except Exception as e:
            logger.warning(f"⚠️  Binance adapter failed: {e}")
    
    # 4. Initialize risk guards
    risk_config = RiskConfig(
        max_account_loss_percent=Decimal(os.getenv("MAX_ACCOUNT_LOSS_PCT", "5")),
        max_daily_loss=Decimal(os.getenv("MAX_DAILY_LOSS", "10000")),
        max_single_order=Decimal(os.getenv("MAX_SINGLE_ORDER", "100000")),
        max_position_exposure=Decimal(os.getenv("MAX_POSITION_EXPOSURE", "1000000")),
        max_risk_per_trade=Decimal(os.getenv("MAX_RISK_PER_TRADE", "2")),
        max_leverage=Decimal(os.getenv("MAX_LEVERAGE", "1")),
        trading_enabled=os.getenv("TRADING_ENABLED", "true").lower() == "true",
    )
    risk_guards = RiskGuards(risk_config)
    logger.info("✅ Risk guards initialized")
    
    # 5. Initialize reconciliation engine
    reconciliation_engine = ReconciliationEngine()
    logger.info("✅ Reconciliation engine initialized")
    
    # 6. Start background tasks
    asyncio.create_task(phase5_reconciliation_loop())
    
    logger.info("🎉 Phase 5 fully initialized!")

@app.on_event("shutdown")
async def phase5_shutdown():
    """Cleanup Phase 5 resources"""
    global execution_router
    
    logger.info("🛑 Phase 5: Shutting down Exchange Adapter Layer...")
    
    if execution_router:
        await execution_router.disconnect_all()
    
    logger.info("✅ Phase 5 shutdown complete")
```

---

## Step 2: Handle Execute Trade Commands

Add command handler in execution_service:

```python
# execution_service/app/handlers.py

@router.post("/execute-trade", status_code=202)
async def handle_execute_trade(command: ExecuteTradeCommand):
    """
    Entry point for trade execution
    1. Validate guards
    2. Route to exchange
    3. Track execution
    """
    
    logger.info(f"Executing trade: {command.symbol} {command.side} {command.quantity}")
    
    try:
        # Step 1: Check risk guards
        guard_passed, guard_reason = risk_guards.execute_guard_all(
            symbol=command.symbol,
            quantity=command.quantity,
            price=command.price,
            stop_loss=command.stop_loss if hasattr(command, 'stop_loss') else None,
        )
        
        if not guard_passed:
            logger.warning(f"Trade blocked by guard: {guard_reason}")
            return {
                "status": "REJECTED",
                "reason": guard_reason,
                "code": "GUARD_REJECTION",
            }
        
        logger.info("✅ Risk guards passed")
        
        # Step 2: Route order
        success, response = await execution_router.route_order(
            symbol=command.symbol,
            side=command.side,
            quantity=command.quantity,
            price=command.price,
            user_id=command.user_id,
            strategy_id=command.strategy_id,
        )
        
        if not success:
            logger.error(f"Order routing failed: {response}")
            return {
                "status": "ROUTING_ERROR",
                "reason": response.get("error"),
                "code": "ROUTING_FAILED",
            }
        
        logger.info(f"✅ Order routed: {response}")
        
        # Step 3: Emit order event
        order_id = response['order_id']
        order_event = OrderPlacedEvent(
            order_id=order_id,
            symbol=command.symbol,
            side=command.side,
            quantity=command.quantity,
            price=command.price,
            exchange_order_id=response.get('exchange_order_id'),
            user_id=command.user_id,
            strategy_id=command.strategy_id,
        )
        
        await event_bus.publish(order_event)
        
        return {
            "status": "SUCCESS",
            "order_id": order_id,
            "exchange_order_id": response.get('exchange_order_id'),
        }
    
    except Exception as e:
        logger.error(f"Execution error: {e}", exc_info=True)
        return {
            "status": "ERROR",
            "reason": str(e),
            "code": "EXECUTION_ERROR",
        }
```

---

## Step 3: Handle Fill Events

Add fill handler in execution_service:

```python
# execution_service/app/event_handlers.py

@event_store.subscribe("FillEvent")
async def on_fill_event(event: FillEvent):
    """
    When exchange sends a fill, normalize and store
    """
    
    logger.info(f"Fill received: {event.order_id} - {event.filled_quantity} @ {event.fill_price}")
    
    try:
        # Normalize fill to canonical model
        from core.exchanges import CanonicalFill
        from datetime import datetime
        from decimal import Decimal
        
        canonical_fill = CanonicalFill(
            exchange_fill_id=event.exchange_fill_id,
            exchange_name=event.exchange_name,
            order_id=event.order_id,
            exchange_order_id=event.exchange_order_id,
            symbol=event.symbol,
            side=event.side,
            filled_quantity=Decimal(str(event.filled_quantity)),
            fill_price=Decimal(str(event.fill_price)),
            fee_amount=Decimal(str(event.fee or 0)),
            fee_asset=event.fee_asset or "USD",
            timestamp=datetime.fromisoformat(event.timestamp),
            is_duplicate=event.duplicate or False,
        )
        
        # Store in ledger
        await ledger_service.record_fill(canonical_fill)
        
        logger.info("✅ Fill recorded in ledger")
        
        # Check reconciliation
        await reconciliation_engine.check_for_drifts()
    
    except Exception as e:
        logger.error(f"Fill processing error: {e}", exc_info=True)
        # Still track error for audit
        await ledger_service.record_error("FILL_PROCESSING_ERROR", str(e))
```

---

## Step 4: Background Reconciliation Task

Add reconciliation loop:

```python
# execution_service/app/background_tasks.py

async def phase5_reconciliation_loop():
    """
    Continuously verify exchange balances match ledger
    """
    
    logger.info("🔄 Starting Phase 5 reconciliation loop...")
    
    while True:
        try:
            # Run every 5 minutes
            await asyncio.sleep(300)
            
            logger.debug("Running reconciliation check...")
            
            # Get current balances
            exchange_success, exchange_balances = await execution_router.get_balances()
            
            if not exchange_success:
                logger.warning("Could not fetch exchange balances")
                continue
            
            # Get ledger balances
            ledger_balances = await ledger_service.get_current_balances()
            
            # Reconcile
            status, event = await reconciliation_engine.reconcile_balances(
                exchange_balances,
                ledger_balances,
            )
            
            # Log results
            if event.status == "MATCHED":
                logger.debug(f"✅ Balances reconciled: {status}")
            elif event.status == "DRIFT_DETECTED":
                logger.warning(f"⚠️ Drift detected: {event.drift_percent}%")
                logger.warning(f"   Exchange: {event.exchange_value}")
                logger.warning(f"   Ledger: {event.ledger_value}")
                
                # Emit drift event
                await event_bus.publish(BalanceDriftEvent(
                    asset=event.asset,
                    exchange_value=event.exchange_value,
                    ledger_value=event.ledger_value,
                    drift_percent=event.drift_percent,
                    is_critical=event.is_critical(),
                ))
            
            # Store event for audit
            await event_store.append(event)
        
        except Exception as e:
            logger.error(f"Reconciliation error: {e}", exc_info=True)
            # Continue running despite errors
            pass
```

---

## Step 5: Kill Switch API Endpoints

Add kill switch management endpoints:

```python
# execution_service/app/routes.py

@router.post("/kill-switch/activate", status_code=200)
async def activate_kill_switch(user_id: Optional[str] = None):
    """
    Activate kill switch (emergency stop)
    - user_id: Optional, specific user
    - If no user_id: global kill switch
    """
    
    if user_id:
        execution_router.activate_kill_switch(user_id)
        logger.warning(f"🛑 Kill switch activated for user: {user_id}")
    else:
        execution_router.activate_global_kill_switch()
        logger.error("🛑 GLOBAL KILL SWITCH ACTIVATED")
    
    return {"status": "activated", "user_id": user_id or "GLOBAL"}

@router.post("/kill-switch/deactivate", status_code=200)
async def deactivate_kill_switch(user_id: Optional[str] = None):
    """
    Deactivate kill switch
    """
    
    if user_id:
        execution_router.deactivate_kill_switch(user_id)
        logger.info(f"🟢 Kill switch deactivated for user: {user_id}")
    else:
        execution_router.deactivate_global_kill_switch()
        logger.info("🟢 Global kill switch deactivated")
    
    return {"status": "deactivated", "user_id": user_id or "GLOBAL"}

@router.get("/kill-switch/status", status_code=200)
async def get_kill_switch_status():
    """
    Get current kill switch status
    """
    
    status = execution_router.get_status()
    
    return {
        "global_kill_switch": status.get("global_kill_switch", False),
        "execution_mode": status.get("mode"),
        "connected_to": status.get("target"),
    }
```

---

## Step 6: Configuration

Add environment variables to `.env`:

```bash
# Phase 5: Exchange Adapter Configuration

# Mode: SIMULATOR, LIVE, DRY_RUN, BACKTEST
EXECUTION_MODE=SIMULATOR

# Target execution backend: MOCK, BINANCE_SPOT, SIMULATOR, DRY_RUN
EXECUTION_TARGET=MOCK

# Risk limits
MAX_ACCOUNT_LOSS_PCT=5
MAX_DAILY_LOSS=10000
MAX_SINGLE_ORDER=100000
MAX_POSITION_EXPOSURE=1000000
MAX_RISK_PER_TRADE=2
MAX_LEVERAGE=1
TRADING_ENABLED=true

# Binance configuration (if using real exchange)
BINANCE_API_KEY=your_api_key
BINANCE_API_SECRET=your_api_secret
BINANCE_TESTNET=true

# Reconciliation
RECONCILIATION_INTERVAL_SECONDS=300
RECONCILIATION_DRIFT_PERCENT_THRESHOLD=5
RECONCILIATION_DRIFT_AMOUNT_THRESHOLD=1000
```

---

## Step 7: Update Docker Compose

```yaml
# docker-compose.yml

services:
  execution_service:
    build: ./services/execution_service
    ports:
      - "8500:8500"
    environment:
      - EXECUTION_MODE=SIMULATOR
      - EXECUTION_TARGET=MOCK
      - MAX_ACCOUNT_LOSS_PCT=5
      - MAX_DAILY_LOSS=10000
      - BINANCE_API_KEY=${BINANCE_API_KEY}
      - BINANCE_API_SECRET=${BINANCE_API_SECRET}
      - BINANCE_TESTNET=true
      - KAFKA_BROKER=kafka:9092
    depends_on:
      - kafka
      - redis
    volumes:
      - ./core:/app/core  # Mount Phase 5 modules
    networks:
      - trader_network
```

---

## Step 8: Testing Integration

```python
# integration_test.py

import asyncio
from execution_service.app.handlers import handle_execute_trade
from models import ExecuteTradeCommand

async def test_integration():
    """Test Phase 5 integration"""
    
    # Create trade command
    command = ExecuteTradeCommand(
        symbol="BTC/USD",
        side="BUY",
        quantity=1.0,
        price=50000.0,
        user_id="test_user",
        strategy_id="test_strategy",
    )
    
    # Execute
    result = await handle_execute_trade(command)
    
    print(f"Result: {result}")
    assert result["status"] == "SUCCESS", f"Trade failed: {result}"
    
    print("✅ Phase 5 integration test PASSED")

if __name__ == "__main__":
    asyncio.run(test_integration())
```

---

## Verification Checklist

After integration:

- [ ] All Phase 5 modules imported successfully
- [ ] ExecutionRouter initialized in startup
- [ ] Risk guards configured with environment variables
- [ ] MockExchange registered and accessible
- [ ] Binance adapter registers (if keys provided)
- [ ] Trade commands route through guards → router → adapter
- [ ] Fill events processed and recorded
- [ ] Reconciliation loop running every 5 minutes
- [ ] Kill switches working (manual test)
- [ ] All 13 services communicate via event bus
- [ ] Ledger receives fill events correctly
- [ ] No errors in logs

---

## Troubleshooting

| Issue | Solution |
|-------|----------|
| "ExecutionRouter not initialized" | Ensure `phase5_startup()` event handler runs |
| Orders rejected by guards | Check `RiskConfig` limits match strategy needs |
| Binance adapter won't connect | Verify API keys and testnet flag in env |
| Reconciliation shows drift | Check if ledger is recording fills correctly |
| Kill switch not working | Verify user_id matches in all services |

---

## Next Steps

1. **Deploy**: Add Phase 5 to production execution_service
2. **Monitor**: Watch for drift events in first 24 hours
3. **Scale**: Add more exchange adapters (Bybit, Kraken, etc.)
4. **Optimize**: Fine-tune risk guard thresholds based on actual trading
5. **Audit**: Review all fill events in ledger weekly

---

**Phase 5 Integration Guide Complete**
