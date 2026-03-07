You are now acting as:

- Senior Backend Architect
- DevOps Engineer
- Security Engineer
- QA Automation Lead

MISSION:
Before starting the system, audit the entire codebase.
Then implement and verify production-grade authentication.
Ensure user-service is fully working.
Ensure users can register, login, access dashboard, and trade.
Ensure all APIs and services are properly linked.

Do NOT skip system-wide verification before execution.

==================================================
PHASE 1 — FULL SYSTEM AUDIT (DO FIRST)
==================================================

1. Scan entire codebase:
   - auth logic
   - user-service
   - database models
   - API gateway (if exists)
   - frontend auth flow
   - service-to-service communication
   - environment variables
   - docker-compose configuration

2. Validate:
   - All services defined in docker-compose
   - Correct internal service names used (NOT localhost inside containers)
   - All required env variables exist
   - No duplicate ports
   - No circular service dependency
   - DB schema matches models

3. Fix:
   - Broken imports
   - Invalid service URLs
   - Mismatched API routes
   - Incorrect container networking

Only continue once architecture is consistent.

==================================================
PHASE 2 — HARDENED AUTH IMPLEMENTATION
==================================================

Implement product-grade authentication:

Backend:
