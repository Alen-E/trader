# Production-Grade Custodial AI Crypto Trading Platform

## 1. Service Interaction Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           FRONTEND (Next.js 3000)                        │
│                      [User Dashboard & Trading UI]                       │
└────────────────────────────────────────────────────────────────────────┐
                                    │
                    ┌────────────────┴─────────────────┐
                    │                                  │
            ┌───────▼────────┐         ┌──────────────▼─────┐
            │ USER SERVICE   │         │ WALLET SERVICE     │
            │ (Port 8000)    │         │ (Port 8001)        │
            │ JWT + RBAC     │         │ Double-Entry Ledge │
            │ Authentication │         │ Withdrawal Rights  │
            └────────────────┘         └────────┬───────────┘
                      │                         │
                      │        ┌────────────────┴(interservice)
                      │        │                │
                ┌─────▼────────▼────┐    ┌──────▼──────────┐
                │  DATA SERVICE     │    │ ACCOUNTING SVC  │
                │  (Port 8002)      │    │ (Port 8008)     │
                │ Historical Data   │    │ Double-Entry    │
                │ OHLCV Feeds       │    │ Ledger Mgmt     │
                └─────┬────────┬────┘    └────────┬────────┘
                      │        │                  │
        ┌─────────────┴────┐   │      ┌───────────┴──────┐
        │                  │   │      │                  │
    ┌───▼───────┐  ┌──────▼───▼───┐  ┌▼──────────┐ ┌───▼──────┐
    │ FEATURE   │  │ STRATEGY SRVC │  │ RISK SRVC │ │ FEE SRVC │
    │ SERVICE   │  │ (Port 8004)   │  │(Port 8006)│ │(Port8009)│
    │(Port 8003)│  │ AI Signals    │  │ Pre-Flight│ │ Fees &   │
    │ Features  │  │ No Direct Exec│  │ Checks    │ │ Billing  │
    └───────────┘  └──────┬────────┘  └───┬──────┘ └────┬─────┘
                          │                │            │
                          └────────┬───────┴────────┬───┘
                                   │                │
                            ┌──────▼────────────────▼────┐
                            │   EXECUTION SERVICE        │
                            │   (Port 8005)              │
                            │ Consumes: Risk Approval    │
                            │ Rate-Limited: 3/user/day   │
                            │ (Not direct AI execution)  │
                            └──────┬────────────────────┘
                                   │
                         ┌─────────▼─────────┐
                         │  BINANCE TESTNET  │
                         │  Live Execution   │
                         │  Real Assets      │
                         └───────────────────┘

┌─────────────────────────────────────────────────────────────────────────┐
│                       SUPPORT & OBSERVABILITY SERVICES                   │
├─────────────────────────────────────────────────────────────────────────┤
│                                                                           │
│  ┌──────────────┐  ┌────────────────┐  ┌──────────────┐  ┌────────┐    │
│  │ HEALTH SRVC  │  │ AUDIT SERVICE  │  │ NOTIFICATION │  │BACKTEST│    │
│  │ (Port 8011)  │  │ (Port 8010)    │  │ (Port 8015)  │  │(Port)  │    │
│  │ Platform     │  │ Compliance &   │  │ Email/Slack  │  │ Strats │    │
│  │ Health Check │  │ Ledger Audit   │  │ Webhooks     │  │ Verify │    │
│  └──────────────┘  └────────────────┘  └──────────────┘  └────────┘    │
│                                                                           │
└─────────────────────────────────────────────────────────────────────────┘
```

## 2. Data Flow: Trade Execution Workflow

```
┌─────────────┐
│   User      │
│ Submits     │
│ Trade Info  │
└──────┬──────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────┐
│ VALIDATION: User Service (Port 8000)                         │
│ - Verify JWT token                                           │
│ - Check RBAC permissions                                     │
│ - Validate user exists and is active                         │
└──────┬───────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────┐
│ WALLET BALANCE CHECK: Wallet Service (Port 8001)             │
│ - Lock funds (double-entry debit)                            │
│ - Verify sufficient balance                                  │
│ - Update pending balance (credit to escrow)                  │
└──────┬───────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────┐
│ AI SIGNAL ANALYSIS (NO EXECUTION): Strategy Service (8004)   │
│ - Load historical data from Data Service (8002)              │
│ - Extract features from Feature Service (8003)               │
│ - Generate trading signal (BUY/SELL/HOLD)                    │
│ - AI cannot execute directly - only emits signal             │
└──────┬───────────────────────────────────────────────────────┘
       │
       ▼
┌──────────────────────────────────────────────────────────────┐
│ RISK ENGINE (FINAL AUTHORITY): Risk Service (Port 8006)      │
│ - Check daily trade limit: max 3 trades/user/day             │
│ - Verify position sizing (max % of portfolio)                │
│ - Check aggregate exposure (no concentration risk)           │
│ - Validate withdrawal flow passes risk                       │
│ - Decision: APPROVE or REJECT                                │
└──────┬──────────────────────────────────────┬────────────────┘
       │                                      │
    APPROVED                              REJECTED
       │                                      │
       ▼                                      ▼
┌────────────────────┐            ┌──────────────────────┐
│ EXECUTION allowed  │            │ Return to wallet:    │
│ Service (8005)     │            │ Unlock debited funds │
│ Proceeds           │            │ Notify user of       │
│                    │            │ rejection            │
└────┬───────────────┘            └──────────────────────┘
     │
     ▼
┌──────────────────────────────────────────────────────────────┐
│ EXECUTE: Execution Service (Port 8005)                       │
│ - Connect to Binance Testnet                                 │
│ - Place order (market/limit)                                 │
│ - Get order confirmation                                     │
│ - Update execution status                                    │
└──────┬───────────────────────────────────────────────────────┘
     │
     ▼
┌──────────────────────────────────────────────────────────────┐
│ ACCOUNTING: Accounting Service (Port 8008)                   │
│ - Record completed trade (double-entry: settled)             │
│ - Transfer from escrow to executed                           │
│ - Calculate fees                                             │
└──────┬───────────────────────────────────────────────────────┘
     │
     ▼
┌──────────────────────────────────────────────────────────────┐
│ FEES: Fee Service (Port 8009)                                │
│ - Deduct platform fee (0.1-0.5% subscription-based)          │
│ - Deduct exchange fee (0.075% Binance)                       │
│ - Update billing records                                     │
└──────┬───────────────────────────────────────────────────────┘
     │
     ▼
┌──────────────────────────────────────────────────────────────┐
│ NOTIFY: Notification Service (Port 8015)                     │
│ - Send email confirmation                                    │
│ - Send Slack alert if configured                             │
│ - Webhook to user's system                                   │
└──────┬───────────────────────────────────────────────────────┘
     │
     ▼
┌──────────────────────────────────────────────────────────────┐
│ AUDIT: Audit Service (Port 8010)                             │
│ - Log trade for compliance                                   │
│ - Verify double-entry ledger invariants                      │
│ - Store immutable audit trail                                │
└──────────────────────────────────────────────────────────────┘
```

## 3. Service Dependencies & Integration Order

### Phase 1: Foundation Services (Start First)
1. **Health Service** (Port 8011) - No dependencies, platform observability
2. **User Service** (Port 8000) - No dependencies, authentication foundation
3. **Data Service** (Port 8002) - Depends on Data Service startup first

### Phase 2: Financial Core (After Phase 1)
4. **Wallet Service** (Port 8001) - Depends on: User Service
5. **Accounting Service** (Port 8008) - Depends on: Wallet Service  
6. **Fee Service** (Port 8009) - Depends on: Accounting Service

### Phase 3: Trading Logic (After Phase 1 & 2)
7. **Feature Service** (Port 8003) - Depends on: Data Service
8. **Strategy Service** (Port 8004) - Depends on: Data Service, Feature Service
9. **Risk Service** (Port 8006) - Depends on: Wallet Service
10. **Execution Service** (Port 8005) - Depends on: Strategy, Risk, Accounting Services

### Phase 4: Support Services (After Phase 3)
11. **Audit Service** (Port 8010) - Depends on all others (audits everything)
12. **Backtest Service** (Port 8012) - Depends on: Data Service, Strategy Service
13. **Notification Service** (Port 8015) - Depends on: nothing (standalone)

### Cold Start Sequence (docker-compose handles this)
```
Start Order: A → B → C → D → E
            Health
              ↓
         (Parallel) ┌─ User
         ↓          ├─ Data
         ┌──────────┤
         ↓          └─ Wallet ─ Accounting ─ Fee
         ├─ Feature ─ Strategy ─ Risk ─ Execution
         ├─ Audit (audits all)
         └─ Backtest, Notification
```

## 4. Critical Constraints

### Double-Entry Ledger Invariants
- **INVARIANT 1**: Total Debits = Total Credits (always)
- **INVARIANT 2**: Account balances never negative (except credit accounts)
- **INVARIANT 3**: All trades create exactly 4 ledger entries (debit/credit × 2)
- **INVARIANT 4**: Audit trail is immutable

### Trading Constraints
- **Max Trades**: 3 per user per day (enforced by Risk Engine)
- **AI Cannot Execute**: Risk Engine has final authority, not AI
- **Withdrawal Flow**: Must pass risk checks before execution
- **Rate Limiting**: Via Risk Service pre-flight checks

### Security Requirements
- **JWT Auth**: All requests require valid JWT token (User Service)
- **RBAC**: Role-based access control on all services
- **Data Isolation**: Users cannot access other users' data
- **Audit Trail**: All sensitive operations logged immutably

