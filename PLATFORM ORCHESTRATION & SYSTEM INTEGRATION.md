

> **ROLE:**
> You are a senior platform engineer working on a **production-grade, deterministic, event-driven crypto trading platform**.
>
> ---
>
> **CRITICAL FIRST STEP (MANDATORY):**
>
> 1. Inspect the entire existing codebase.
> 2. Identify:
>
>    * All services already implemented
>    * Their entry points
>    * Event types and schemas
>    * Command flow (who emits, who consumes)
>    * Existing Docker setup
> 3. Do NOT modify existing business logic.
> 4. Do NOT introduce nondeterminism.
>
> ---
>
> ## OBJECTIVE
>
> Implement **Phase 4 — Platform Orchestration & Integration**.
>
> The goal is to **connect, govern, and harden** the system so it operates as a single deterministic trading platform.
>
> ---
>
> ## REQUIRED IMPLEMENTATIONS
>
> ### 1. API Gateway
>
> * Central entry point
> * Auth & authorization hooks
> * Rate limiting
> * Request validation
> * Routes to internal services
>
> ### 2. Event Bus Integration
>
> * Wire all services to the deterministic event bus
> * Enforce global event ordering
> * Reject out-of-order events
> * Support replay mode
>
> ### 3. Command Routing
>
> * Introduce a command router
> * Commands must:
>
>   * Be validated
>   * Be idempotent
>   * Produce deterministic events
>
> ### 4. Service Contracts
>
> * Define explicit request/response schemas
> * Version APIs
> * Validate all inter-service messages
>
> ### 5. Observability
>
> * Structured logging (JSON)
> * Determinism checksums
> * Metrics per service
> * Health check endpoints
>
> ### 6. Configuration & Lifecycle
>
> * Centralized config loading
> * Startup dependency ordering
> * Graceful shutdown
> * Restart from snapshot + event log
>
> ---
>
> ## CONSTRAINTS (STRICT)
>
> * Do not refactor existing logic
> * Do not change trading behavior
> * Do not add new strategies
> * All state changes must flow through events
> * Everything must be replayable
>
> ---
>
> ## OUTPUT EXPECTATIONS
>
> * Clean, production-grade code
> * Clear module boundaries
> * Inline documentation
> * Deterministic behavior preserved
> * Tests for orchestration logic
>
> ---
>
> **Begin by documenting the discovered system architecture before implementing changes.**
>
> Then implement Phase 4 incrementally and safely.

---

# PHASE 4 — PLATFORM ORCHESTRATION & SYSTEM INTEGRATION

## Phase 4 Objective

**Unify all existing services into a single, coherent, deterministic trading platform** with:

* Clear service boundaries
* Event-driven orchestration
* Deterministic execution guarantees
* Observability
* Failure isolation
* Production-grade configuration and lifecycle management

This phase **does not add new trading logic**.
It **connects, governs, and hardens** what already exists.

---

## High-Level Architecture (Phase 4)

```
                ┌──────────────────────┐
                │   API GATEWAY         │
                │ (Auth, Rate limit)    │
                └─────────┬────────────┘
                          │
        ┌─────────────────┼─────────────────┐
        │                 │                 │
┌───────▼───────┐ ┌───────▼────────┐ ┌──────▼────────┐
│ User Service   │ │ Strategy Svc    │ │ Admin / Ops   │
│ (Auth, Wallet) │ │ (Rules + AI)    │ │ (Control)     │
└───────┬───────┘ └───────┬────────┘ └──────┬────────┘
        │                 │                 │
        └────────┬────────┴────────┬────────┘
                 │                 │
          ┌──────▼────────┐ ┌──────▼────────┐
          │ Event Bus     │ │ Command Engine │
          │ (Deterministic│ │ (Phase 9)      │
          │  ordering)    │ └──────┬────────┘
          └──────┬────────┘        │
                 │                 │
        ┌────────▼────────┐ ┌──────▼────────┐
        │ Risk Service    │ │ Execution Svc  │
        │ (Per-user +     │ │ (Sim / Live)   │
        │ global)         │ └──────┬────────┘
        └────────┬────────┘        │
                 │                 │
          ┌──────▼────────┐ ┌──────▼────────┐
          │ Ledger / PnL  │ │ Exchange       │
          │ (Deterministic│ │ Adapter        │
          │ accounting)   │ │ (Binance, etc) │
          └──────┬────────┘ └────────────────┘
                 │
          ┌──────▼────────┐
          │ Data Store    │
          │ (Events,      │
          │ snapshots,    │
          │ datasets)     │
          └───────────────┘
```

---

## Core Architectural Guarantees Introduced in Phase 4

### 1. Deterministic Orchestration

* All state changes originate from **events**
* All commands are validated before execution
* Replay produces identical outcomes

### 2. Service Contracts

* Explicit input/output schemas
* Versioned APIs
* Backward-compatible evolution

### 3. Failure Isolation

* One service crash ≠ platform crash
* Restartable from event log + snapshot

### 4. Observability

* Structured logs
* Metrics per service
* Determinism checks

---

## What Phase 4 Implements (Explicit Scope)

✅ API Gateway
✅ Inter-service communication contracts
✅ Event bus wiring
✅ Command routing rules
✅ Service health & lifecycle management
✅ Config management
✅ Logging, metrics, tracing
✅ Startup & shutdown ordering

❌ No new strategies
❌ No ML models
❌ No UI
❌ No exchange expansion






