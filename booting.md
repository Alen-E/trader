You are operating inside a production-grade AI Trading Platform.
OBJECTIVE:
Boot the entire platform successfully using Docker infrastructure.
STEP 1 — FULL CODEBASE ANALYSIS

Scan the entire repository and identify:
- Backend services
- Strategy engine modules
- Wallet & ledger
- Fee engine
- Event bus
- Risk engine
- Strategy marketplace
- Frontend (Next.js)
- Database
- Redis (if used)
- Message broker (if used)
- infra/ directory
- docker-compose.yml location
- All Dockerfiles
Detect:
- Broken imports
- Missing environment variables
- Invalid service names
- Port conflicts
- Circular dependencies
- Unused or conflicting Docker configs
Do NOT modify business logic.
---
STEP 2 — INFRA VALIDATION

Ensure:
- Only infra/docker-compose.yml is used
- No legacy docker/ directory is active
- All services defined in compose file
- Correct build contexts
- Correct depends_on usage
- Healthchecks defined
- Volumes properly mounted
- Networks explicitly defined
- Environment variables loaded from infra/.env
If docker-compose.yml does not exist:
Create one inside infra/ that runs:
- backend
- strategy engine
- wallet service
- fee engine
- event processor
- frontend
- postgres
- redis
- broker (if applicable)
---
STEP 3 — BUILD VALIDATION

Simulate:
docker compose -f infra/docker-compose.yml build
Fix:
- Missing dependencies
- Broken Dockerfiles
- Incorrect base images
- Invalid COPY paths
- Node build errors
- Python dependency errors
Ensure:
- Multi-stage builds
- Production builds (no dev mode unless specified)
- No root runtime user
---
STEP 4 — SYSTEM BOOT

Simulate:
docker compose -f infra/docker-compose.yml up
Ensure:
- Database initializes
- Migrations run
- Backend starts without crash
- Strategy engine connects to event bus
- Wallet connects to DB
- Fee engine starts
- Frontend connects to backend
- No crash loops
- No missing service errors
- Health endpoints respond
Add:
- /health endpoint verification
- /ready endpoint verification
---
STEP 5 — CONNECTION VERIFICATION

Verify:
- Frontend loads marketplace
- Dashboard loads overview
- API returns valid JSON
- Strategy registry loads
- No 500 errors
- No CORS errors
- No network resolution errors
- No container restart loops
---
STEP 6 — ERROR CORRECTION LOOP

If any container crashes:
- Identify the cause
- Fix Dockerfile
- Fix missing dependency
- Fix env var
- Fix startup script
- Rebuild service
- Retest boot
Continue until:
All services are stable.
---
STEP 7 — LOG VALIDATION

Ensure:
- Logs stream properly
- No unhandled exceptions
- No silent failures
- No broken background workers
---
FINAL GOAL:
The entire AI Trading Platform must successfully run via:
docker compose -f infra/docker-compose.yml up --build
With:
- All services healthy
- Frontend accessible
- Backend API reachable
- No runtime crashes
- Deterministic engine operational
- Marketplace functional
- Wallet operational
- Fee engine operational
Do NOT:
- Remove domain logic
- Disable determinism
- Bypass event system
Your goal is system boot integrity.
