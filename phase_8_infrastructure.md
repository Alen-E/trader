You are working on a production-grade AI Trading Platform.
PHASE 8 — INFRASTRUCTURE CONSOLIDATION & SYSTEM ORCHESTRATION

FIRST:
Scan the entire repository structure.
Identify:
- All backend services
- Strategy engine modules
- Wallet/ledger services
- Fee engine
- Event bus
- API layer
- Frontend (Next.js)
- Existing Dockerfiles
- Existing docker-compose.yml
- docker/ directory
- infra/ directory
OBJECTIVE:
Standardize infrastructure.
REQUIREMENTS:
1. REMOVE the legacy `docker/` directory completely.
   - It must not be used.
   - Do not leave duplicate Dockerfiles.
   - Remove obsolete configs safely.
2. Use ONLY the `infra/` directory for:
   - Dockerfiles
   - docker-compose.yml
   - Environment configs
   - Networking configs
3. Ensure the entire platform runs from:
docker compose -f infra/docker-compose.yml up --build
4. The system must start:
   - Backend API
   - Strategy engine
   - Wallet & ledger service
   - Fee engine
   - Event processor
   - Frontend
   - Database
   - Redis (if used)
   - Message broker (if used)
5. Enforce container best practices:
   - Multi-stage builds
   - Slim base images
   - No root user in runtime
   - Health checks for all services
   - Restart policies
   - Explicit networks
   - Named volumes
6. Centralize environment variables:
   - Use .env file in infra/
   - No secrets hardcoded
   - Ensure service-to-service communication works
7. Verify:
   - Services depend_on correctly
   - Database migrations run on startup
   - No circular dependencies
   - Frontend connects to backend via internal network
8. Add healthcheck endpoints:
   - /health
   - /ready
9. Make sure:
   - Logs stream correctly
   - No container crashes on startup
   - Deterministic engine still functions
   - Marketplace loads correctly
10. Update README:
   - Clear instructions to run system
   - How to rebuild
   - How to stop
   - How to reset volumes
DO NOT:
- Break service logic
- Rewrite business code
- Remove event determinism
- Modify domain logic
GOAL:
A fully bootable, production-grade containerized AI trading platform
that runs entirely from infra/docker-compose.yml.
