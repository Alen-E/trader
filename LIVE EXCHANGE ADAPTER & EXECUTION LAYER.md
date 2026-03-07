
---

# PHASE 5 — LIVE EXCHANGE ADAPTER & EXECUTION LAYER

## Phase 5 Objective

Add **real exchange connectivity** while preserving:

* Deterministic execution
* Replayability
* Capital safety
* Auditability
* Simulation ↔ live parity

This phase introduces **live trading capability**, but in a controlled, reversible, production-safe way.

---

## Core Principle (Non-Negotiable)

> **The trading core must not know whether it is trading live or simulated.**

Live trading is **just another execution backend**.

---

## Phase 5 High-Level Architecture

```
                 ┌────────────────────────┐
                 │ Strategy Engine        │
                 │ (Rules + AI signals)   │
                 └───────────┬────────────┘
                             │
                    (Trade Intent Event)
                             │
                 ┌───────────▼────────────┐
                 │ Command Engine          │
                 │ (Validated orders)     │
                 └───────────┬────────────┘
                             │
                ┌────────────▼─────────────┐
                │ Execution Router          │
                │ (Sim | Live | Dry-run)   │
                └────────────┬─────────────┘
                             │
         ┌───────────────────┼───────────────────┐
         │                   │                   │
┌────────▼────────┐  ┌────────▼────────┐  ┌──────▼────────┐
│ Simulator Exec  │  │ Binance Adapter │  │ Bybit Adapter │
│ (Phase 6)       │  │ (Spot/Futures)  │  │ (Spot/Futures)│
└────────┬────────┘  └────────┬────────┘  └──────┬────────┘
         │                    │                   │
         └────────────┬───────┴──────────┬────────┘
                      │                  │
              ┌───────▼────────┐ ┌───────▼────────┐
              │ Fill Normalizer │ │ Exchange State │
              │ (canonical)    │ │ Sync & Recon   │
              └───────┬────────┘ └───────┬────────┘
                      │                  │
               ┌──────▼────────┐ ┌───────▼────────┐
               │ Event Bus     │ │ Ledger / PnL   │
               │ (deterministic│ │ (authoritative)│
               └────────────────┘ └────────────────┘
```

---

## What Phase 5 Implements

### 1. Exchange Adapter Interface (Core)

A strict interface that **all exchanges must implement**:

```text
- connect()
- place_order()
- cancel_order()
- get_open_orders()
- get_positions()
- get_balances()
- subscribe_fills()
- health_check()
```

All adapters must:

* Be stateless
* Emit deterministic events
* Normalize exchange quirks

---

### 2. Execution Router

Responsible for:

* Selecting execution backend:

  * SIMULATION
  * LIVE (Binance, Bybit)
  * DRY-RUN
* Enforcing per-user & global kill switches
* Blocking execution during risk events

---

### 3. Canonical Order & Fill Model

Every exchange maps to:

**CanonicalOrder**

```text
order_id
symbol
side
type
price
quantity
user_id
strategy_id
```

**CanonicalFill**

```text
order_id
fill_id
price
quantity
fee
fee_asset
timestamp
exchange
```

No exchange-specific fields leak past this boundary.

---

### 4. Exchange State Synchronization

* Periodic reconciliation:

  * Open orders
  * Positions
  * Balances
* Detect drift between:

  * Internal ledger
  * Exchange reality
* Emit reconciliation events

---

### 5. Safety & Risk Guards (Mandatory)

* Global kill switch
* Per-user kill switch
* Max order size
* Max position exposure
* Slippage tolerance
* Reject stale commands

---

### 6. Secrets & Credential Handling

* API keys NEVER stored in plaintext
* Per-user API keys (future phase)
* Exchange permissions validated
* Read-only vs trade-enabled keys

---

## What Phase 5 Explicitly Does NOT Do

❌ Strategy optimization
❌ AI training
❌ User UI
❌ Wallet custody
❌ Fee calculation

Those come later.

---

# GitHub Copilot — PRODUCTION-GRADE PROMPT (PHASE 5)

Paste **everything below** into Copilot.

---



> **ROLE**
> You are a senior backend engineer implementing **live exchange execution** for a deterministic, event-driven crypto trading platform.
>
> ---
>
> ## MANDATORY FIRST ACTION
>
> 1. Inspect the entire existing codebase.
> 2. Identify:
>
>    * Deterministic event system
>    * Command engine
>    * Strategy → execution flow
>    * Ledger and PnL ownership
>    * Existing simulator or placeholders
> 3. Do NOT change existing business logic.
> 4. Do NOT introduce nondeterminism.
>
> ---
>
> ## OBJECTIVE
>
> Implement **Phase 5 — Live Exchange Adapter & Execution Layer**.
>
> The system must support live trading **without changing the trading core**.
>
> ---
>
> ## REQUIRED COMPONENTS
>
> ### 1. Exchange Adapter Interface
>
> * Define a strict abstract base class
> * Enforce canonical inputs and outputs
> * Stateless by design
>
> ### 2. Binance Adapter (Initial)
>
> * Implement spot trading first
> * Use REST + WebSocket where appropriate
> * Normalize all responses
> * Handle retries and rate limits
>
> ### 3. Execution Router
>
> * Route commands to:
>
>   * Simulator
>   * Binance adapter
>   * Dry-run adapter
> * Enforce kill switches and risk gates
>
> ### 4. Canonical Order & Fill Models
>
> * Exchange-agnostic
> * Used everywhere internally
>
> ### 5. Event Emission
>
> * Emit:
>
>   * OrderPlaced
>   * FillReceived
>   * OrderCancelled
>   * ReconciliationMismatch
> * Maintain deterministic ordering
>
> ### 6. Reconciliation Engine
>
> * Periodically compare:
>
>   * Exchange balances
>   * Internal ledger
> * Emit audit events
>
> ---
>
> ## CONSTRAINTS (STRICT)
>
> * No exchange-specific logic leaks outside adapters
> * No floating-point nondeterminism
> * No direct ledger mutation
> * All state changes via events
> * All failures must be observable
>
> ---
>
> ## DELIVERABLES
>
> * Clean, production-grade code
> * Typed interfaces
> * Clear separation of concerns
> * Unit tests for adapters
> * Mock exchange for testing
>
> ---
>
> **Begin by documenting adapter boundaries and execution flow before writing code.**
>
> Implement incrementally and safely.

---

## Mentor Reality Check

After Phase 5, your system becomes:

✅ Capable of **real trading**
✅ Still replayable
✅ Still auditable
✅ Still safe to extend

Next logical phases:

* **Phase 6** → Execution Simulator & Backtesting (critical before scaling)
* **Phase 7** → Multi-user wallet + fee engine
* **Phase 8** → AI advisory layer (offline-first)

If you want, next I can:

* Design **Phase 6 simulator architecture**
* Or review Phase 5 adapter output line-by-line
* Or jump straight to **user fund custody (Phase 7)**

Your call.
