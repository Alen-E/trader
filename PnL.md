
## 1️⃣ Line-by-Line Review Checklist (Spot PnL with Fees)

Use this checklist to audit your current implementation **line by line**.

### A. Trade Ingestion Layer (Execution / Order Service)

Each trade record **MUST contain**:

```ts
trade_id: string
symbol: string
side: 'BUY' | 'SELL'
price: number
quantity: number
fee: number
fee_asset: string
timestamp: number
```

✅ **Check**

* Fees are stored **per fill**, not per order
* Partial fills are stored as **separate rows**
* Fee asset is explicit (USDT, BNB, BTC, etc.)

❌ **Common bug**

* Fee deducted later instead of at trade time

---

### B. Position / Ledger Service (Internal Accounting)

Your ledger must record **cash + asset movements**, not just trades.

For **BUY**:

```text
Asset += quantity
Cash  -= (price * quantity + fee_in_cash)
```

For **SELL**:

```text
Asset -= quantity
Cash  += (price * quantity - fee_in_cash)
```

✅ **Check**

* Fee is **converted to quote currency at trade time**
* Ledger is **append-only** (no updates)
* Asset balance never goes negative silently

❌ **Common bug**

* Fee ignored on BUY
* Fee double-counted on SELL

---

### C. Cost Basis Calculation (Position Engine)

You must **explicitly choose ONE method**:

| Method       | Production Recommendation |
| ------------ | ------------------------- |
| FIFO         | ✅ Best for auditability   |
| Average Cost | ✅ OK for trading          |
| LIFO         | ❌ Avoid                   |

**FIFO example check**:

```text
Buy 1 BTC @ 30,000
Buy 1 BTC @ 32,000
Sell 1 BTC @ 35,000

→ Cost basis = 30,000 (not average)
```

❌ **Common bug**

* Mixing FIFO + average accidentally

---

### D. Realized PnL Calculation

Correct formula:

```text
realized_pnl =
(sell_price - cost_basis_price) * quantity
- sell_fee
- allocated_buy_fee
```

✅ **Check**

* Buy fee is **amortized**
* Sell fee is **deducted immediately**
* PnL stored per closed lot

❌ **Common bug**

* Ignoring buy fees in realized PnL

---

### E. Unrealized PnL Calculation

```text
unrealized_pnl =
(current_mark_price - avg_entry_price) * open_quantity
```

✅ **Check**

* Uses **mark price**, not last trade
* No fees applied here

❌ **Common bug**

* Using last price → liquidation risk miscalc

---

### F. Portfolio Aggregation Layer

Total PnL:

```text
total_pnl =
sum(realized_pnl)
+ sum(unrealized_pnl)
- sum(fees_not_yet_realized)
```

✅ **Check**

* Realized ≠ Unrealized
* Fees never counted twice

---

## 2️⃣ Likely Issues in Your Current System (Based on Phases 0–6)

From your earlier phases, **these are the risks I would immediately inspect**:

### 🔴 High-Risk Areas

1. **Fees applied only at portfolio level**
2. **No fee_asset normalization**
3. **PnL calculated in Strategy Service (WRONG place)**
4. **No internal ledger (PnL inferred from trades)**

### ✅ Where PnL MUST live

| Service           | Responsibility                |
| ----------------- | ----------------------------- |
| Execution Service | Emits trades                  |
| Ledger Service    | Records cash & asset movement |
| Position Service  | Cost basis + positions        |
| Portfolio Service | Aggregation                   |
| Strategy Service  | ❌ Should NOT calculate PnL    |

---

## 3️⃣ GitHub Copilot Prompt — Upgrade to Futures PnL (Production-Grade)

This prompt assumes:

* Spot PnL already exists
* You are adding **USDT-Margined Futures**
* Microservices architecture

---

### 🚀 **GitHub Copilot Prompt (Phase Upgrade: Futures PnL)**

> **Context**
> This system is a production-grade crypto trading platform with existing Spot PnL implementation.
> We are extending PnL to support **Futures trading** (USDT-Margined, isolated & cross margin).
>
> ---
>
> ### Objective
>
> Upgrade the existing PnL system to correctly handle:
>
> * Futures realized & unrealized PnL
> * Funding fees
> * Leverage
> * Initial & maintenance margin
> * Liquidation risk metrics
>
> ---
>
> ### Architectural Rules
>
> * **Execution Service**: emits fills, funding events, liquidation events
> * **Ledger Service**: records ALL balance-affecting events
> * **Position Service**: calculates PnL & margin
> * **Portfolio Service**: aggregates user-level metrics
> * **Strategy Service**: consumes PnL, never calculates it
>
> ---
>
> ### Futures Position Model
>
> Implement a `FuturesPosition` entity:
>
> ```ts
> symbol: string
> side: 'LONG' | 'SHORT'
> entry_price: number
> quantity: number
> leverage: number
> margin_mode: 'ISOLATED' | 'CROSS'
> initial_margin: number
> maintenance_margin: number
> unrealized_pnl: number
> realized_pnl: number
> funding_pnl: number
> liquidation_price: number
> ```
>
> ---
>
> ### PnL Calculations
>
> **Unrealized PnL**
>
> ```text
> (mark_price - entry_price) * quantity * direction
> ```
>
> **Realized PnL**
>
> ```text
> (exit_price - entry_price) * closed_quantity * direction
> - trading_fees
> ```
>
> **Funding PnL**
>
> ```text
> funding_pnl += funding_rate * position_notional
> ```
>
> ---
>
> ### Ledger Events (Append-Only)
>
> Implement immutable ledger entries for:
>
> * TRADE_EXECUTED
> * FUNDING_FEE_APPLIED
> * MARGIN_ADJUSTMENT
> * LIQUIDATION
>
> ---
>
> ### Margin & Liquidation
>
> Calculate:
>
> * Margin Ratio
> * Maintenance Margin Breach
> * Liquidation Price (exchange-accurate formula)
>
> Automatically emit liquidation events when:
>
> ```text
> equity <= maintenance_margin
> ```
>
> ---
>
> ### Testing Requirements
>
> Implement:
>
> * Unit tests for PnL math
> * Integration tests with funding events
> * Simulation test for liquidation
>
> ---
>
> ### Non-Functional Requirements
>
> * Deterministic calculations
> * Decimal precision (no floats)
> * Idempotent event handling
> * Time-series safe (no recalculation drift)
>
> ---
>
> Implement this cleanly without breaking Spot PnL, following existing service boundaries and coding standards.
>
> **Do not place PnL logic in the Strategy Service.**
>
> End.

