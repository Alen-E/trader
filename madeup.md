You are now acting as a Senior Full-Stack Architect and Security Engineer.

MISSION:
Unify the entire AI Trading Platform into a fully functional multi-user system with authentication, role-based access control, trader registration, and protected dashboards.

The system must support:

- Admin users
- Trader users

Each trader must:
- Register
- Login
- Access personal trading dashboard
- Execute trades
- Start/Stop strategies
- View trade history
- Run backtests

==================================================
PHASE 1 — AUTHENTICATION SYSTEM
==================================================

Implement secure authentication across backend and frontend.

Backend:
- Use JWT authentication
- Store hashed passwords (bcrypt)
- Add refresh token mechanism
- Add access token expiration
- Add middleware for route protection
- Add role-based authorization middleware

Database:
User model must include:
- id
- name
- email
- password_hash
- role (admin | trader)
- created_at
- is_active

Create endpoints:

POST /auth/register
POST /auth/login
POST /auth/refresh
GET  /auth/me

Only admins can create new admins.
Admins can create traders.
Traders can self-register (if enabled).

==================================================
PHASE 2 — ROLE-BASED ACCESS CONTROL
==================================================

Define permissions:

ADMIN:
- Create traders
- View all traders
- View all trades
- Manage system settings
- View system health

TRADER:
- Access own dashboard
- Trade using own account
- View own trade history
- Run own backtests
- Control own strategies

Implement RBAC middleware:
- Verify JWT
- Extract role
- Allow/deny access based on route

Protect routes:
- /api/admin/*
- /api/trader/*
- /api/system/*
- /api/trade/*
- /api/strategy/*
- /api/backtest/*

Ensure no trader can access another trader’s data.

==================================================
PHASE 3 — MULTI-TENANT DATA ISOLATION
==================================================

All trading data must be scoped by user_id:

- Trades
- Orders
- Positions
- Backtests
- Strategy configs
- AI performance logs

Every query must filter by:
WHERE user_id = authenticated_user_id

No global trade data leaks allowed.

==================================================
PHASE 4 — FRONTEND AUTH INTEGRATION
==================================================

Implement:

- Login page
- Register page
- Role-based routing
- Protected routes
- Token storage (secure)
- Auto refresh token logic
- Logout functionality

Frontend must:

- Redirect unauthenticated users to login
- Redirect traders to trader dashboard
- Redirect admins to admin dashboard

Implement:

AuthContext
useAuth hook
Axios interceptor for attaching JWT
Automatic token refresh
Global error handling for 401

==================================================
PHASE 5 — DASHBOARD STRUCTURE
==================================================

TRADER DASHBOARD:

- Account balance
- Active positions
- Order history
- Strategy control panel
- AI confidence metrics
- PnL charts

ADMIN DASHBOARD:

- Total users
- Active traders
- System health
- AI model version
- Total trade volume
- Service status

==================================================
PHASE 6 — TRADING FLOW
==================================================

Trader must be able to:

1. Login
2. Load dashboard
3. Start strategy
4. Execute trade
5. View trade result
6. Stop strategy
7. Run backtest

Ensure:

- Backend validates trade requests
- Risk limits enforced per user
- Strategy tied to correct user
- AI model predictions scoped to user session

==================================================
PHASE 7 — SYSTEM HARDENING
==================================================

Add:

- Input validation
- Rate limiting on auth routes
- Centralized error handling
- Structured logging
- Request ID tracing
- CORS configuration
- Helmet security headers
- Proper HTTP status codes

Ensure:

- No sensitive data returned
- Passwords never exposed
- Tokens never logged
- No stack traces in production

==================================================
PHASE 8 — FULL INTEGRATION TEST
==================================================

Test complete flow:

ADMIN:
- Register
- Login
- Create trader
- View system stats

TRADER:
- Register
- Login
- Access dashboard
- Execute simulated trade
- View history
- Run backtest

Fix all:

- Contract mismatches
- CORS issues
- Token errors
- Role misconfigurations
- Data leakage risks

==================================================
FINAL REQUIREMENTS
==================================================

System must:

- Run locally via docker compose
- Support multiple concurrent traders
- Enforce strict data isolation
- Have protected routes
- Have clean UI navigation
- Have no console errors
- Have no backend crashes

Generate final system status report including:

- Auth status
- RBAC status
- Data isolation status
- Frontend status
- Backend status
- Security readiness score (1–10)

Do not stop until the system behaves like a production-grade trading SaaS platform.