you are a backend software engineer. a fullstack developer, frontend engineer.
You are extending a production-grade, deterministic, event-driven AI trading platform that already includes:

* Multi-user system
* Custodial wallet + ledger
* Performance fee engine
* Strategy execution engine
* Risk engine
* Mobile dashboard

You must NOT break determinism, custody, or auditability.

---

# 🔒 FIRST ACTION (MANDATORY)

Before writing code:

1. Scan the entire repository.
2. Identify:

   * Existing strategy engine architecture
   * How strategies are instantiated
   * How PnL is tracked per strategy
   * How high-water mark is stored
   * How users allocate capital
   * Existing event system
3. Identify whether strategies are currently:

   * Hardcoded
   * Dynamically registered
   * Loaded from config

Do NOT duplicate logic. Extend safely.

---

# 🎯 OBJECTIVE

Implement **PHASE 7 — STRATEGY MARKETPLACE**

Includes:

* Strategy Registry (backend)
* Marketplace API
* Marketplace UI
* Subscription system
* Allocation controls
* AI scoring layer
* Versioning & deprecation system

---

# ===============================

# 7.1 STRATEGY REGISTRY (BACKEND)

# ===============================

Create a dedicated `strategy_registry` module.

---

## 📦 Strategy Metadata Model

Create a `Strategy` entity:

Required fields:

* strategy_id (UUID)
* name
* description
* category (trend, mean_reversion, breakout, ai_hybrid, etc.)
* version (semantic versioning)
* author (SYSTEM | ADMIN)
* risk_profile (LOW | MEDIUM | HIGH)
* ai_enabled (bool)
* ai_score (0–100 float)
* created_at
* deprecated (bool)
* deprecated_reason
* replacement_strategy_id (nullable)

Rules:

* No strategy deletion allowed.
* Deprecation only.
* Version updates create NEW version entry.
* Execution engine references strategy_id + version.

Emit events:

* StrategyRegistered
* StrategyVersionReleased
* StrategyDeprecated
* StrategyAIscoreUpdated

---

## 📊 Performance History

Create a `StrategyPerformanceSnapshot` model:

Fields:

* strategy_id
* version
* timestamp
* total_pnl
* sharpe_ratio
* win_rate
* max_drawdown
* volatility
* total_trades
* fees_generated

Snapshots must be:

* Immutable
* Generated daily or per epoch
* Replay-safe

---

## 🤖 AI Score Engine

AI score is derived from:

* Risk-adjusted return
* Drawdown stability
* Volatility consistency
* Recent performance decay factor

Rules:

* AI score recalculated daily
* Score stored, not computed in UI
* Deterministic formula only
* No randomness

Emit:

* StrategyAIscoreUpdated

---

# ==================================

# USER STRATEGY SUBSCRIPTION SYSTEM

# ==================================

Create `strategy_subscriptions` module.

Model:

* subscription_id
* user_id
* strategy_id
* version
* allocation_percent
* subscribed_at
* active (bool)

Rules:

* Allocation sum per user ≤ 100%
* Subscribing emits StrategySubscribed event
* Unsubscribing emits StrategyUnsubscribed
* Capital allocation triggers deterministic rebalance event
* Unsubscribe does NOT delete historical data

---

# ===============================

# 7.2 MARKETPLACE API (BACKEND)

# ===============================

Add endpoints:

GET /api/v1/marketplace/strategies
GET /api/v1/marketplace/strategies/{id}
POST /api/v1/marketplace/subscribe
POST /api/v1/marketplace/unsubscribe
POST /api/v1/marketplace/allocation

Filters:

* min_pnl
* max_drawdown
* ai_score_min
* risk_profile
* category

Rules:

* All responses user-scoped
* RBAC enforced
* No strategy internals exposed
* No raw signals exposed

---

# ===============================

# 7.3 MARKETPLACE UI (NEXT.JS)

# ===============================

Extend frontend with:

New route:
`/marketplace`

Pages:

---

## 🔹 Ranked Strategies View

Display:

* Strategy name
* AI score badge
* 30d PnL
* Risk level
* Sharpe ratio
* Allocation %
* Subscribe button

Sorted by:

* AI score (default)
* User selectable sorting

---

## 🔹 Filters

Add:

* PnL range slider
* Risk dropdown
* AI score threshold
* Category filter

Filters must:

* Call backend
* Not compute locally

---

## 🔹 Strategy Detail Page

Route:
`/marketplace/[strategyId]`

Show:

* Equity curve chart
* Historical performance table
* Fee structure
* Version history
* Deprecation notice (if applicable)

---

## 🔹 Subscription Controls

If not subscribed:

* Subscribe button

If subscribed:

* Allocation slider
* Unsubscribe button

Rules:

* Allocation slider updates backend
* Confirmation modal required
* Disabled during mutation
* Optimistic update with rollback on error

---

# 🔐 SAFETY RULES

* Subscribing does NOT immediately execute trades
* Execution engine reads subscriptions on next cycle
* Deprecation blocks new subscriptions
* Users auto-migrated only if approved

---

# 🧪 TESTING REQUIREMENTS

Add:

Unit tests:

* Allocation ≤ 100%
* Version upgrade behavior
* Deprecation logic
* AI score recalculation

Integration tests:

* Subscribe → Allocation → Trade → Fee
* Strategy deprecated → No new subscription allowed

---

# 🔥 COPY-PASTE THIS INTO COPILOT

```
You are extending a deterministic, event-driven crypto trading platform.

FIRST:
Scan the entire repository.
Identify existing strategy engine, user system, wallet, fee engine, and event system.

DO NOT:
- Break determinism
- Allow direct DB mutation
- Expose strategy internals
- Allow strategy deletion

TASK:
Implement PHASE 7 — Strategy Marketplace.

BACKEND:
- Strategy registry with metadata, versioning, deprecation.
- Strategy performance snapshots.
- Deterministic AI score engine.
- User subscription system with allocation control.
- Marketplace APIs with filtering.
- Deterministic events for all mutations.

FRONTEND:
- Mobile-first marketplace page.
- Ranked strategies view.
- Filters calling backend.
- Strategy detail page.
- Subscribe/unsubscribe with allocation slider.
- Safe mutation handling.

QUALITY:
- Type-safe
- Deterministic
- Secure
- Replay-safe
- Production-ready
```

---

