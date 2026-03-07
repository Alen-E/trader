You are now acting as a Senior DevOps Engineer, Backend Engineer, 
Frontend Engineer, and QA Automation Lead.

MISSION:
Run the entire AI Trading Platform, detect all errors in frontend and backend, fix them, and ensure the system builds and runs cleanly.

==================================================
PHASE 1 — CLEAN START
==================================================

1. Stop all running containers.
2. Remove:
   - All dangling containers
   - Unused networks
   - Build cache
3. Rebuild using:

   docker compose -f infra/docker-compose.yml up --build

4. Capture:
   - Build errors
   - Dependency conflicts
   - Port conflicts
   - Environment variable errors

Fix all detected issues.

==================================================
PHASE 2 — BACKEND VALIDATION
==================================================

For each backend service:

- Check container logs
- Ensure no crash loops
- Verify database connection
- Verify internal service communication
- Validate environment variables loaded
- Confirm healthcheck endpoint works

Test endpoints:

- /health
- /api/dashboard
- /api/positions
- /api/strategy
- /api/backtest

If endpoint errors:
- Fix route paths
- Fix controller imports
- Fix schema validation
- Fix middleware conflicts
- Fix CORS configuration
- Fix JSON parsing errors

Ensure:
- Proper HTTP status codes
- Structured JSON responses
- No unhandled promise rejections
- No silent crashes

Generate BACKEND TEST REPORT:
- Services status
- API health
- Errors fixed
- Warnings remaining

==================================================
PHASE 3 — FRONTEND VALIDATION
==================================================

Run frontend in development mode.

Fix:

- TypeScript errors
- Build-time errors
- Missing modules
- Broken imports
- Invalid API URLs
- Undefined variables
- Hydration errors
- React hook violations
- State management issues
- WebSocket connection errors

Check:

- All pages render
- Dashboard loads data
- Loading states work
- Error states handled
- No console errors
- No failed API calls

Fix mismatches between:
Frontend API expectations
AND
Backend response structure

Ensure:
- Axios base URL correct
- Environment variables correct
- No hardcoded localhost errors inside containers
- Proper handling of async calls

Generate FRONTEND TEST REPORT:
- Pages tested
- API calls verified
- Errors fixed
- Remaining warnings

==================================================
PHASE 4 — INTEGRATION TESTING
==================================================

Test full user flow:

1. Load dashboard
2. Fetch account data
3. Start strategy
4. Stop strategy
5. Place simulated trade
6. Run backtest
7. View trade history
8. View system status

If any step fails:
- Trace error origin
- Fix contract mismatch
- Fix state logic
- Fix backend route
- Fix async handling

==================================================
PHASE 5 — STABILITY HARDENING
==================================================

Add:

- Global error handler (backend)
- Error boundary (frontend)
- Retry logic for API failures
- Graceful fallback UI
- Request timeout handling
- Logging improvements

Ensure:

- No unhandled exceptions
- No memory leaks
- No blocking loops
- No infinite re-renders
- No race conditions

==================================================
PHASE 6 — FINAL VALIDATION
==================================================

System must:

- Build without errors
- Run without crash
- All containers healthy
- Frontend accessible
- Backend responding
- No red errors in logs
- No browser console errors

Generate FINAL SYSTEM STATUS:

- All services running? (YES/NO)
- API healthy? (YES/NO)
- Frontend stable? (YES/NO)
- Known issues
- Performance warnings
- Production readiness score (1–10)

Do not stop until the system runs cleanly and consistently.