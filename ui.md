
You are now acting as a Senior Staff Engineer and System Architect.

MISSION:
Audit the entire AI Trading Platform codebase, clean it, build a brand-new professional frontend, integrate all services, and make the entire system run correctly using the infra directory.

==================================================
PHASE 1 — FULL CODEBASE AUDIT
==================================================

1. Scan the entire repository.
2. Identify:
   - Broken imports
   - Dead services
   - Duplicate Docker configs
   - Incorrect environment variables
   - Port conflicts
   - Unused modules
   - Inconsistent naming
   - Broken healthchecks
   - Improper inter-service URLs
   - Missing .env files

3. Remove:
   - The old /docker directory completely.
   - Any duplicate docker-compose files outside /infra.

4. Ensure only this exists for orchestration:
   /infra/docker-compose.yml

5. Verify that:
   - All services are referenced correctly
   - Build contexts are correct
   - Networks are unified
   - No conflicting host ports

Generate a SYSTEM AUDIT REPORT:
- List issues found
- List fixes applied
- List remaining warnings

==================================================
PHASE 2 — INFRASTRUCTURE STANDARDIZATION
==================================================

Ensure docker-compose in /infra:

- Uses one shared network
- Internal services use "expose" not "ports"
- Only frontend and API gateway expose host ports
- Proper healthchecks for all services
- Depends_on with health conditions
- Environment variables loaded properly

Ensure services:
- user_service
- strategy_core
- order_engine
- wallet_service
- ai_model_service
- backend_api
- frontend

System must start using:

docker compose -f infra/docker-compose.yml up --build

==================================================
PHASE 3 — DESIGN & BUILD NEW PROFESSIONAL FRONTEND
==================================================

Create a completely fresh, modern, beautiful frontend.

Tech stack:
- Next.js (latest stable)
- TypeScript
- TailwindCSS
- Clean modular architecture
- Production-ready folder structure

UI Requirements:

1. Dashboard Page:
   - Account balance
   - Open positions
   - PnL chart
   - AI confidence meter
   - Active strategy

2. Trading Page:
   - Live price
   - Order form
   - Strategy selector
   - Risk configuration

3. Strategy Control Panel:
   - Start/Stop bot
   - Switch strategies
   - Adjust leverage
   - Toggle AI learning mode

4. Backtest Page:
   - Upload dataset
   - Run offline test
   - Display performance metrics
   - Equity curve chart

5. System Status Page:
   - Health status of each microservice
   - WebSocket status
   - Model version
   - Latency stats

UI must:
- Be responsive
- Look institutional-grade
- Use dark trading theme
- Clean animations
- Reusable components
- Proper loading states
- Error boundaries

==================================================
PHASE 4 — FRONTEND INTEGRATION
==================================================

1. Connect frontend to backend API endpoints.
2. Use environment variables for API base URL.
3. Implement:
   - Axios client wrapper
   - WebSocket hook for live updates
   - Global state management
   - Authentication handling (if present)

4. Ensure:
   - No hardcoded URLs
   - Proper error handling
   - Retry logic for API calls
   - Graceful fallback if service unavailable

==================================================
PHASE 5 — SYSTEM VALIDATION
==================================================

After integration:

1. Start full system using infra docker-compose.
2. Confirm:
   - All containers healthy
   - No port conflicts
   - Frontend loads successfully
   - Backend endpoints respond
   - AI service reachable
   - Database migrations applied

3. Run smoke tests:
   - Login flow (if exists)
   - Fetch dashboard data
   - Place simulated order
   - Start/Stop strategy
   - Run backtest

4. Output FINAL SYSTEM REPORT:
   - Services running
   - API status
   - Frontend status
   - Known issues
   - Performance warnings

==================================================
ENGINEERING STANDARDS
==================================================

- No shortcuts
- No temporary hacks
- No commented-out legacy code
- Production-ready structure
- Clear separation of concerns
- Modular components
- Reusable utilities
- Clean folder structure
- Proper error logging
- Deterministic builds

==================================================
FINAL GOAL
==================================================

Deliver a fully integrated AI Trading Platform that:

- Runs entirely from /infra
- Has a professional institutional-grade frontend
- Has stable backend microservices
- Can train offline
- Can run live
- Can be scaled
- Has no structural inconsistencies

Do not stop until the entire system builds and runs cleanly.