
> You are a senior fintech engineer.
>
> You are integrating a **multi-user custodial wallet and performance fee system** on top of an **existing deterministic, event-driven trading core**.
>
> ---
>
> ## FIRST STEP (MANDATORY)
>
> Analyze the existing codebase:
>
> * Deterministic event model
> * Execution & fill events
> * PnL calculation
> * Strategy attribution
>
> You must NOT bypass the event system.
>
> ---
>
> ## OBJECTIVE
>
> Implement:
>
> ### 5.1 User Account System
>
> * Email authentication
> * Mandatory 2FA support
> * Role-based permissions
> * Encrypted API key storage
> * KYC status flags
> * Immutable audit logging
>
> ---
>
> ### 5.2 Custodial Wallet & Ledger
>
> * Virtual user wallets (no on-chain balances)
> * Double-entry internal ledger
> * Deposit tracking via events
> * Withdrawal approval workflow
> * Hot / cold wallet abstraction
> * Daily reconciliation engine
> * Immutable transaction history
>
> ---
>
> ### 5.3 Fee Engine
>
> * Performance fees only
> * High-water mark tracking
> * Per-strategy fee attribution
> * Segregated fee wallet
> * Transparent user fee reports
>
> ---
>
> ## HARD CONSTRAINTS
>
> * Ledger is the single source of truth
> * Wallet balances are derived from ledger
> * No direct balance mutation
> * All money movement emits events
> * Replay-safe and idempotent
>
> ---
>
> ## DELIVERABLES
>
> * Modular production-grade code
> * Unit tests for ledger correctness
> * Example flows:
>
>   * Deposit → Trade → Fee → Withdrawal
> * Clear documentation
>
> ---
>
> Build this system as if it will be audited by:
>
> * Regulators
> * External accountants
> * Institutional investors

---

## Reality Check (Mentor Note)

If this layer is wrong:

* You **cannot onboard users**
* You **cannot charge fees**
* You **cannot pass audits**



---

# HIGH-LEVEL ARCHITECTURE

## USER, WALLET & FEE SYSTEM (PHASE 5 FOUNDATION)

### Architectural Principle (Critical)

> **Trading services DO NOT own money.**
> **Ledger owns truth.**
> **Everything is event-driven and auditable.**

---

## SYSTEM OVERVIEW (TEXT ARCHITECTURE)

```
┌────────────────────────────┐
│  API Gateway / Auth Layer  │
│  (JWT, 2FA, RBAC)          │
└──────────────┬─────────────┘
               │
┌──────────────▼─────────────┐
│ User Account Service       │
│ - Users                    │
│ - Roles                    │
│ - API Keys (encrypted)     │
│ - KYC Status               │
│ - Audit Logs               │
└──────────────┬─────────────┘
               │
┌──────────────▼─────────────┐
│ Wallet Service (Virtual)   │
│ - User balances            │
│ - Asset segregation        │
│ - Locked / Available       │
└──────────────┬─────────────┘
               │
┌──────────────▼─────────────┐
│ Internal Ledger Engine     │  ◀── SINGLE SOURCE OF TRUTH
│ - Double-entry accounting  │
│ - Immutable records        │
│ - Event-linked entries     │
└──────────────┬─────────────┘
               │
┌──────────────▼─────────────┐
│ Fee Engine                 │
│ - Performance fees         │
│ - High-water mark          │
│ - Per-strategy tracking    │
│ - Fee wallet               │
└──────────────┬─────────────┘
               │
┌──────────────▼─────────────┐
│ Deterministic Trading Core │
│ (Phase 6 Execution)        │
└────────────────────────────┘
```

---

# 5.1 USER ACCOUNT SYSTEM — ARCHITECTURE

### Purpose

Secure multi-user foundation with **auditability + compliance readiness**.

### Core Components

#### User Model

```
User
- user_id (UUID)
- email
- password_hash
- role (ADMIN | USER | AUDITOR)
- kyc_status (PENDING | VERIFIED | REJECTED)
- is_active
- created_at
```

#### Security

* Email + password auth
* Mandatory 2FA flag
* JWT session tokens
* Encrypted API keys (per user)

#### Audit Log (MANDATORY)

```
AuditLog
- log_id
- user_id
- action
- resource
- timestamp
- ip_address
- metadata
```

**Every sensitive action must log here.**

---

# 5.2 CUSTODIAL WALLET & LEDGER — ARCHITECTURE

### Non-Negotiable Rule

> Wallet shows balances
> Ledger changes balances

---

### Wallet Model (Virtual Only)

```
Wallet
- wallet_id
- user_id
- asset
- available_balance
- locked_balance
- pending_withdrawal
- last_reconciled_at
```

---

### Ledger Engine (Double-Entry)

```
LedgerEntry
- entry_id
- user_id
- asset
- debit_account
- credit_account
- amount
- reason
- linked_event_id
- created_at
```

**Accounts**

* USER_AVAILABLE
* USER_LOCKED
* EXCHANGE_MARGIN
* EXCHANGE_SPOT
* PLATFORM_FEES
* WITHDRAW_PENDING

---

### Deposit Flow

```
Blockchain Deposit Detected
→ DepositConfirmedEvent
→ Ledger Entry
→ Wallet Balance Updated
```

Idempotent. Replay-safe.

---

### Withdrawal Flow

```
User Withdrawal Request
→ Risk Checks
→ Approval
→ Ledger Locks Funds
→ Blockchain Tx
→ Ledger Final Settlement
```

Includes:

* Address whitelisting
* Velocity limits
* Manual override hooks

---

### Hot / Cold Wallet Separation

* Hot wallet → operational liquidity
* Cold wallet → majority of funds
* Ledger maps ownership (users never see chain wallets)

---

### Reconciliation Engine

Daily job:

```
Σ(user balances) + fees == exchange balances
```

Mismatch → alert + trading halt.

---

# 5.3 FEE ENGINE — ARCHITECTURE

### Fee Philosophy

> **Fees are earned, not extracted.**
> Only on **new profits**.

---

### Performance Fee Logic

* High-water mark per:

  * User
  * Strategy
  * Asset
* Fee charged only above HWM
* Losses carried forward
* Configurable rate (e.g. 20%)

---

### Fee Wallet Segregation

```
FeeWallet
- asset
- balance
```

Ledger credits fees here — **never commingled with users**.

---

### Transparent Reporting

```
FeeReport
- user_id
- strategy_id
- period
- profit
- fee_charged
- high_water_mark
```

User-visible and exportable.

---

# COPILOT-READY MASTER PROMPT

## (USER + WALLET + FEE SYSTEM)

Paste **everything below** into GitHub Copilot.

---


