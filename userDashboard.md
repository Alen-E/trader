You are a frontend engineer.
Build a web dashboard for a crypto trading platform.
You are extending an existing production-grade, deterministic,
event-driven crypto trading platform.
FIRST:
- Inspect the entire backend and frontend codebase.
- Identify existing services: users, wallet, ledger, strategies, fees, risk.
- Identify existing event types and RBAC middleware.
DO NOT:
- Rewrite existing logic
- Bypass deterministic events
- Introduce non-audited state changes
TASK:
Implement Phase 6 — User Dashboard + API.

Backend:
- Add read-only dashboard APIs for balances, PnL, trades, positions, risk.
- Add strategy control APIs (toggle, allocation, risk profile, AI toggle).
- Enforce RBAC and user scoping on every endpoint.
- Emit deterministic events for all mutations.
- Add Pydantic schemas and OpenAPI docs.
Frontend:
- Build a mobile-first React + Next.js dashboard.
- Pages: Overview, Open Positions, Strategy Performance, Trade History, Risk.
- Strategy controls UI with confirmations and optimistic updates.
- Use TanStack Query for data fetching.
- Charts for equity curve and PnL.
- Handle loading, errors, and permission states.
QUALITY:
- Type-safe
- Secure
- Deterministic
- Responsive
- Production-ready



Phase 0: USER DASHBOARD + API
Mobile-First Web Application (Production-Grade)

🎯 OBJECTIVE
Build a secure, multi-user trading dashboard that allows users to:
    • Monitor balances, PnL, and risk
    • Inspect strategy performance
    • Control strategies (enable/disable, capital allocation)
    • Toggle AI participation
    • View immutable trade & audit history
The UI must consume APIs only (no business logic in frontend).

🧠 SYSTEM CONSTRAINTS (MANDATORY)
    • Backend is event-driven & deterministic
    • Ledger is the source of truth (NOT exchange balances)
    • All actions must be user-scoped
    • RBAC must be enforced at API layer
    • Frontend must be read-only unless explicitly allowed
    • Mobile-first (responsive)
    • No direct DB access from frontend

🧩 FRONTEND STACK (REQUIRED)
    • React + TypeScript
    • Next.js (App Router)
    • Tailwind CSS
    • TanStack Query (React Query)
    • Charting: lightweight-charts or Recharts
    • Auth via API session tokens (NO JWT in localStorage)
    • Environment-based API routing

🧩 BACKEND API STACK (EXTENSION ONLY)
    • FastAPI (extend existing services)
    • Pydantic schemas
    • RBAC middleware already exists — reuse it
    • Deterministic events already exist — do not bypass them

🟦 6.1 TRADING DASHBOARD — API + UI
Pages & API Contracts

🔹 Overview Page
Purpose: Global snapshot
API
GET /api/v1/dashboard/overview
Response
{
  total_balance,
  available_balance,
  unrealized_pnl,
  realized_pnl,
  fees_paid,
  high_water_mark,
  last_updated
}
UI
    • Balance cards
    • PnL delta (24h / 7d)
    • Fee summary
    • Risk indicator badge

🔹 Open Positions
API
GET /api/v1/positions
Response
[
  {
    symbol,
    side,
    size,
    entry_price,
    current_price,
    unrealized_pnl,
    strategy_id,
    risk_level
  }
]
UI
    • Table view
    • Color-coded PnL
    • Tap → details modal

🔹 Strategy Performance
API
GET /api/v1/strategies/performance
Response
[
  {
    strategy_id,
    name,
    total_pnl,
    win_rate,
    sharpe,
    max_drawdown,
    fees_paid,
    ai_enabled
  }
]
UI
    • Performance cards
    • Equity curve chart
    • Toggle actions (read-only here)

🔹 Trade History
API
GET /api/v1/trades?limit=100
Response
[
  {
    trade_id,
    timestamp,
    symbol,
    side,
    price,
    size,
    pnl,
    strategy_id
  }
]
UI
    • Infinite scroll
    • Filter by strategy / symbol
    • Export CSV

🔹 Risk Metrics
API
GET /api/v1/risk/metrics
Response
{
  daily_loss_used,
  daily_loss_limit,
  margin_usage,
  leverage,
  liquidation_buffer
}
UI
    • Progress bars
    • Warning banners
    • Kill-switch status

🟦 6.2 STRATEGY CONTROLS (CRITICAL)
Strategy Control API

🔹 Enable / Disable Strategy
POST /api/v1/strategies/{id}/toggle
Body:
{ enabled: true | false }
Rules:
    • Emits StrategyEnabled / StrategyDisabled event
    • Requires USER role
    • Cannot enable if risk limits violated

🔹 Capital Allocation
POST /api/v1/strategies/{id}/allocation
Body:
{ allocation_percent: number }
Rules:
    • Sum of allocations ≤ 100%
    • Ledger-validated
    • Deterministic update event

🔹 Risk Profile Selector
POST /api/v1/strategies/{id}/risk-profile
Body:
{ profile: LOW | MEDIUM | HIGH }
Maps to:
    • Position size
    • Stop loss distance
    • Max drawdown tolerance

🔹 AI Toggle (Advisor-Only)
POST /api/v1/strategies/{id}/ai-toggle
Body:
{ enabled: true | false }
Rules:
    • AI provides signals ONLY
    • Strategy engine decides execution
    • Full audit log required

🟨 SECURITY REQUIREMENTS
    • CSRF protection
    • Rate limiting
    • Session expiration
    • Per-user data isolation
    • No strategy logic in frontend
    • No secrets in frontend
    • All mutations require confirmation modal
