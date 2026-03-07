


> **ROLE**
> You are a senior systems engineer implementing a **deterministic execution simulator** for a crypto trading platform.
>
> ---
>
> ## MANDATORY FIRST ACTION
>
> 1. Inspect the existing codebase.
> 2. Identify:
>
>    * Event system (deterministic events)
>    * Command engine
>    * Execution router
>    * Ledger and PnL ownership
>    * Existing live exchange adapter interfaces
> 3. Simulator MUST conform to the same execution interface as live adapters.
>
> ---
>
> ## OBJECTIVE
>
> Implement **Phase 6 — Deterministic Execution Simulator & Backtesting Engine**.
>
> The simulator must:
>
> * Produce identical results across runs
> * Match live execution semantics
> * Emit canonical events
>
> ---
>
> ## REQUIRED MODULES
>
> ### 1. Market Replay Engine
>
> * Deterministically replay historical data
> * Drive system time
> * Support pause, resume, rewind
>
> ### 2. Execution Simulator
>
> * Market & limit order handling
> * Partial fills
> * Order priority
> * Cancellation
>
> ### 3. Fee & Slippage Models
>
> * Deterministic
> * Configurable
> * Exchange-accurate
>
> ### 4. Latency Model
>
> * Deterministic delays
> * Applied consistently
>
> ### 5. Canonical Fill Generator
>
> * EXACT same format as live adapters
> * No exchange-specific fields
>
> ### 6. Backtest Orchestrator
>
> * Multi-strategy support
> * Capital allocation
> * Result export
>
> ### 7. Determinism Verification
>
> * Event hash checks
> * Replay equality validation
>
> ---
>
> ## CONSTRAINTS
>
> * ZERO randomness
> * No direct ledger writes
> * All state changes via events
> * No float nondeterminism
> * Simulator interchangeable with live adapter
>
> ---
>
> ## DELIVERABLES
>
> * Clean, modular code
> * Unit tests validating determinism
> * Example backtest run
> * Clear documentation
>
> ---
>
> **Start by designing the simulator to be swappable with live exchange adapters.**
>
> **If simulator output differs from live adapter schema, STOP and fix it.**

---


# PHASE 6 — DETERMINISTIC EXECUTION SIMULATOR & BACKTEST ENGINE

## Phase 6 Objective

Create a **high-fidelity execution simulator** that:

* Executes the **same commands** as live trading
* Produces **fills, fees, slippage, latency**
* Is **100% deterministic**
* Can replay **any historical period**
* Is the **ground truth** for:

  * Strategy validation
  * AI training data
  * Risk modeling
  * Regression testing

> If a strategy cannot survive Phase 6, it must NEVER touch real money.

---

## Core Principle

> **Live trading = Simulator + real exchange adapter**

If simulator ≠ live behavior → system is broken.

---

## Phase 6 High-Level Architecture

```
┌─────────────────────────────┐
│ Historical Market Data     │
│ (Candles + Trades + L2)    │
└──────────────┬─────────────┘
               │
     ┌─────────▼──────────┐
     │ Market Replay Engine│
     │ (time-ordered)     │
     └─────────┬──────────┘
               │
     ┌─────────▼──────────┐
     │ Execution Simulator │
     │ (order matching)   │
     └─────────┬──────────┘
               │
     ┌─────────▼──────────┐
     │ Fill Generator     │
     │ (fees, slippage)  │
     └─────────┬──────────┘
               │
     ┌─────────▼──────────┐
     │ Deterministic Event │
     │ Emission            │
     └─────────┬──────────┘
               │
     ┌─────────▼──────────┐
     │ Ledger / PnL       │
     │ (authoritative)   │
     └────────────────────┘
```

---

## Phase 6 Components (Detailed)

---

### 1. Market Replay Engine

**Purpose**

* Replays historical data **tick-by-tick** or **candle-by-candle**
* Drives the entire system clock

**Responsibilities**

* Deterministic ordering
* Time advancement
* Event scheduling
* Pause / resume / rewind

**Inputs**

* Historical candles
* Trades (optional but recommended)
* Order book snapshots (optional, L2)

---

### 2. Execution Simulator

**Purpose**

* Simulate how an exchange would fill orders

**Must support**

* Market orders
* Limit orders
* Partial fills
* Order queuing
* Time priority
* Cancellation

**NO randomness**

* All slippage must be rule-based
* All latency deterministic

---

### 3. Slippage & Fee Models

**Fee Model**

* Maker / Taker fees
* Per-symbol overrides
* Exchange-accurate rounding

**Slippage Model**

* Based on:

  * Candle range
  * Volume
  * Order size
* Configurable but deterministic

---

### 4. Latency Model (Deterministic)

Simulate:

* Strategy → exchange latency
* Order → fill latency

Rules:

* Fixed or piecewise
* No randomness
* Logged for audit

---

### 5. Canonical Fill Generator

Produces the **same fill format** as live exchange adapters:

```text
fill_id
order_id
price
quantity
fee
fee_asset
timestamp
```

This is **critical** for AI training parity.

---

### 6. Backtest Orchestrator

Controls:

* Start / stop
* Strategy selection
* Time range
* Capital allocation
* Multi-strategy runs

Produces:

* Performance metrics
* Trade logs
* Dataset exports

---

### 7. Determinism Enforcement

* Event hash verification
* Replay checksum comparison
* Run A vs Run B equality checks

If two identical runs diverge → **hard failure**

---

## What Phase 6 Explicitly Enables

✅ Safe strategy testing
✅ AI dataset generation
✅ Regression testing
✅ Performance attribution
✅ Confidence before live trading

---


---





