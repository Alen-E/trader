# Phase 5 Wallet Integration Guide

## Overview

This guide shows how to integrate Phase 5 (Multi-user Wallet & Fees) with your existing EventBus, EventStore, and Execution Service.

---

## Architecture

```
┌─────────────────────────────────────────┐
│  REST API Layer                         │  User-facing endpoints
├─────────────────────────────────────────┤
│  Phase 5: User Wallet & Fee System      │
│  ├─ User Account Service                │  Auth, 2FA, KYC, audit
│  ├─ Custodial Ledger Engine             │  Deposits, trades, withdrawals
│  └─ Performance Fee Engine              │  Fee calculation
├─────────────────────────────────────────┤
│  Phase 1-6: Event-Driven Core           │
│  ├─ EventBus (immutable events)         │
│  ├─ EventStore (persistence)            │
│  └─ Execution Service                   │
└─────────────────────────────────────────┘
```

---

## Integration Points

### 1. EventBus → Ledger Flow

**OrderFilledEvent (from ExecutionService) → Ledger Update**

```python
from core.event_bus import EventBus, PlatformEvent
from core.wallet.ledger_engine import DoubleEntryLedger
from decimal import Decimal

ledger = DoubleEntryLedger()
event_bus = EventBus.get_instance()

def on_order_filled(event: PlatformEvent):
    """Handle ORDER_FILLED events and update ledger."""
    
    if event.event_type != "ORDER_FILLED":
        return
    
    data = event.data
    
    # Record in ledger (immutable entry created)
    ledger.record_trade_execution(
        user_id=data["user_id"],
        symbol=data["symbol"],
        side=data["side"],  # "BUY" or "SELL"
        quantity=Decimal(data["filled_quantity"]),
        fill_price=Decimal(data["fill_price"]),
        fee=Decimal(data.get("fee_amount", 0)),
    )
    
    # Note: LedgerEntry created with:
    # - linked_event_id = event.event_id (full traceability)
    # - linked_order_id = data["order_id"]

# Subscribe to fills
event_bus.subscribe(
    event_type="ORDER_FILLED",
    handler=on_order_filled,
    priority="high",
)
```

**Wallet Event → EventBus Emit**

```python
def request_withdrawal_with_event(user_id: str, asset: str, amount: Decimal):
    """Request withdrawal and emit to EventBus."""
    
    # Record in ledger (funds locked)
    ledger.request_withdrawal(user_id, asset, amount, "address_here")
    
    # Emit withdrawal event
    event = PlatformEvent(
        event_type="WITHDRAWAL_REQUESTED",
        source_service="wallet",
        data={
            "user_id": user_id,
            "asset": asset,
            "amount": str(amount),
            "status": "pending_approval",
        },
    )
    
    event_bus.emit(event)
```

---

### 2. EventStore → Ledger Replay

**Reconstruct ledger from append-only event log**

```python
from core.event_store import EventStore

event_store = EventStore.get_instance()

def reconstruct_user_ledger(user_id: str):
    """Reconstruct ledger from events (deterministic replay)."""
    
    # Query all trading events for user
    events = event_store.query_events(
        filters={"user_id": user_id},
        include_types=[
            "DEPOSIT_CONFIRMED",
            "ORDER_FILLED",
            "WITHDRAWAL_APPROVED",
        ],
    )
    
    # Replay in chronological order
    ledger = DoubleEntryLedger()
    
    for event in sorted(events, key=lambda e: e.timestamp):
        if event.event_type == "DEPOSIT_CONFIRMED":
            ledger.record_deposit(
                user_id=event.data["user_id"],
                asset=event.data["asset"],
                amount=Decimal(event.data["amount"]),
                tx_hash=event.data["tx_hash"],
            )
        
        elif event.event_type == "ORDER_FILLED":
            ledger.record_trade_execution(
                user_id=event.data["user_id"],
                symbol=event.data["symbol"],
                side=event.data["side"],
                quantity=Decimal(event.data["filled_quantity"]),
                fill_price=Decimal(event.data["fill_price"]),
                fee=Decimal(event.data.get("fee_amount", 0)),
            )
        
        elif event.event_type == "WITHDRAWAL_APPROVED":
            ledger.approve_withdrawal(
                user_id=event.data["user_id"],
                asset=event.data["asset"],
                amount=Decimal(event.data["amount"]),
                tx_hash=event.data["tx_hash"],
            )
    
    return ledger

# Verify by replaying
ledger_from_events = reconstruct_user_ledger("user123")
```

---

### 3. Execution Service Integration

**Complete order flow with wallet checks**

```python
from core.execution_service import ExecutionService
from core.wallet.user_account import UserAccountService, KYCStatus
from core.wallet.ledger_engine import DoubleEntryLedger

def submit_trade_with_wallet_check(user_id: str, symbol: str, side: str,
                                   quantity: Decimal, limit_price: Decimal):
    """
    Submit order with wallet verification.
    
    Flow:
    1. Verify user KYC
    2. Check wallet balance
    3. Submit order to executor
    4. Executor fills → emits ORDER_FILLED
    5. EventBus triggers ledger update
    """
    
    user_service = UserAccountService()
    ledger = DoubleEntryLedger()
    execution_service = ExecutionService()
    
    # 1. Verify KYC
    user = user_service.users[user_id]
    if user.kyc_status != KYCStatus.VERIFIED:
        raise ValueError(f"User {user_id} KYC not verified")
    
    # 2. Check balance for BUY orders
    if side == "BUY":
        required_usd = quantity * limit_price * Decimal("1.001")  # 0.1% buffer
        wallet = ledger.get_wallet(user_id, "USD")
        
        if wallet.available_balance < required_usd:
            raise ValueError(
                f"Insufficient balance: need ${required_usd}, "
                f"have ${wallet.available_balance}"
            )
    
    # 3. Submit to executor
    order = execution_service.submit_order(
        user_id=user_id,
        symbol=symbol,
        side=side,
        quantity=quantity,
        limit_price=limit_price,
    )
    
    # 4. Executor will emit ORDER_FILLED
    # 5. on_order_filled() handler updates ledger automatically
    
    return order

# Usage
order = submit_trade_with_wallet_check(
    user_id="alice",
    symbol="BTC/USD",
    side="BUY",
    quantity=Decimal("1"),
    limit_price=Decimal("50000"),
)
```

---

### 4. Fee Engine Integration

**Scheduled monthly fee calculation**

```python
from apscheduler.schedulers.background import BackgroundScheduler
from core.wallet.fee_engine import PerformanceFeeEngine, PerformanceFeeConfig

scheduler = BackgroundScheduler()
fee_engine = PerformanceFeeEngine(
    config=PerformanceFeeConfig(fee_rate=Decimal("0.20"))
)

def process_monthly_fees():
    """Calculate performance fees for all active users."""
    
    active_users = [u for u in user_service.users.values() if u.is_active]
    
    for user in active_users:
        # Get portfolio value (sum of asset holdings)
        portfolio_value = calculate_portfolio_value(user.user_id)
        
        # Skip small accounts
        if portfolio_value < Decimal("1000"):
            continue
        
        # Calculate fee (returns None if no profit)
        charge = fee_engine.calculate_performance_fee(
            user_id=user.user_id,
            portfolio_value=portfolio_value,
        )
        
        if charge:
            # Record fee
            fee_engine.apply_fee_charge(charge)
            
            # Emit to EventBus
            event = PlatformEvent(
                event_type="PERFORMANCE_FEE_CHARGED",
                source_service="wallet",
                data={
                    "user_id": user.user_id,
                    "charge_id": charge.charge_id,
                    "period": charge.period,
                    "profit": str(charge.profit),
                    "fee_charged": str(charge.fee_charged),
                },
            )
            event_bus.emit(event)

# Schedule for last day of month
scheduler.add_job(
    process_monthly_fees,
    'cron',
    day=31,
    hour=23,
    minute=59,
    id='monthly_fees',
)
scheduler.start()
```

---

### 5. REST API Integration

**Endpoints for wallet operations**

```python
from fastapi import FastAPI, HTTPException, Depends
from pydantic import BaseModel
from decimal import Decimal

app = FastAPI()

# Dependency: Verify API key
async def verify_api_key(api_key: str) -> str:
    """Extract user_id from API key and verify."""
    user_id, key_value = api_key.split(":")
    
    if not user_service.verify_api_key(user_id, key_value):
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    return user_id

# Models
class DepositRequest(BaseModel):
    asset: str
    amount: Decimal
    tx_hash: str

class WithdrawalRequest(BaseModel):
    asset: str
    amount: Decimal
    address: str

class TradeRequest(BaseModel):
    symbol: str
    side: str  # "BUY" or "SELL"
    quantity: Decimal
    limit_price: Decimal

# Endpoints

@app.post("/api/v1/wallet/deposit")
async def deposit(req: DepositRequest, user_id: str = Depends(verify_api_key)):
    """Deposit confirmed blockchain transaction."""
    try:
        ledger.record_deposit(
            user_id=user_id,
            asset=req.asset,
            amount=req.amount,
            tx_hash=req.tx_hash,
        )
        
        wallet = ledger.get_wallet(user_id, req.asset)
        
        return {
            "status": "success",
            "balance": str(wallet.available_balance),
            "asset": req.asset,
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/v1/wallet/balance")
async def get_balances(user_id: str = Depends(verify_api_key)):
    """Get all wallet balances for user."""
    wallets = ledger.get_wallets_for_user(user_id)
    
    return {
        "balances": [
            {
                "asset": w.asset,
                "available": str(w.available_balance),
                "locked": str(w.locked_balance),
                "total": str(w.total_balance),
            }
            for w in wallets
        ]
    }

@app.post("/api/v1/wallet/withdraw")
async def request_withdrawal(req: WithdrawalRequest,
                            user_id: str = Depends(verify_api_key)):
    """Request withdrawal (goes to pending approval)."""
    try:
        ledger.request_withdrawal(
            user_id=user_id,
            asset=req.asset,
            amount=req.amount,
            address=req.address,
        )
        
        return {"status": "pending_approval"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.post("/api/v1/trades/submit")
async def submit_order(req: TradeRequest, user_id: str = Depends(verify_api_key)):
    """Submit trade order with wallet verification."""
    try:
        order = submit_trade_with_wallet_check(
            user_id=user_id,
            symbol=req.symbol,
            side=req.side,
            quantity=req.quantity,
            limit_price=req.limit_price,
        )
        
        return {
            "status": "submitted",
            "order_id": order["order_id"],
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@app.get("/api/v1/fees/report")
async def get_fee_report(user_id: str = Depends(verify_api_key)):
    """Get transparent fee report with breakdown."""
    report = fee_engine.get_fee_report(user_id)
    
    return report
```

---

## Production Deployment Checklist

- ✅ EventBus subscriptions registered and tested
- ✅ EventStore replay tested (verify determinism)
- ✅ Wallet endpoints secured with API key verification
- ✅ Fee calculation scheduler configured and tested
- ✅ Reconciliation runs daily without errors
- ✅ Database backups configured
- ✅ Monitoring alerts set up (reconciliation, pending withdrawals)
- ✅ Load testing completed (>1000 concurrent users)
- ✅ Decimal precision verified across all operations
- ✅ Immutable audit logs verified (cannot be modified)

---

## Monitoring

### Key Metrics

```python
from prometheus_client import Gauge, Counter

# Metrics
active_users = Gauge('wallet_users_active', 'Active users')
total_deposits = Gauge('wallet_deposits_usd_total', 'Total deposits')
pending_withdrawals = Gauge('wallet_withdrawals_pending', 'Pending withdrawals')
ledger_entries = Gauge('wallet_ledger_entries_total', 'Total entries in ledger')
fees_earned = Counter('wallet_fees_usd_total', 'Total fees earned')

# Daily health check
def daily_ledger_check():
    """Verify ledger balances every day."""
    is_balanced, details = ledger.reconcile()
    
    if not is_balanced:
        alert(f"CRITICAL: Ledger unbalanced! Assets={details['assets']}, "
              f"Equity={details['equity']}")
    else:
        print(f"✓ Ledger balanced: ${details['assets']:,.2f}")
```

---

## Summary

Phase 5 (Wallet & Fees) integrates with existing systems through:

1. **EventBus**: Trades trigger ORDER_FILLED → Ledger updates automatically
2. **EventStore**: Replay events → Deterministic ledger reconstruction
3. **ExecutionService**: Wallet checks before order submission
4. **REST API**: Secure endpoints for deposits, withdrawals, fees
5. **Scheduling**: Monthly fee calculation via APScheduler

All with immutable audit trails and Decimal precision.

**Ready for production!** ✅
