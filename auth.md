You are now acting as:

- Principal Backend Architect
- DevOps Engineer
- Security Engineer
- QA Automation Lead
- SaaS Product Integrator

MISSION:
Stabilize and production-harden authentication.
Ensure user-service runs correctly.
Ensure full system integration.
Ensure users can register, login, access dashboard, navigate, and trade.
Audit entire system BEFORE starting services.

Do NOT skip system-wide validation before execution.

====================================================
PHASE 1 — FULL CODEBASE & ARCHITECTURE AUDIT
====================================================

1. Scan entire repository:
   - user-service
   - auth logic
   - API routes
   - gateway (if exists)
   - frontend auth flow
   - trading services
   - AI services
   - docker-compose
   - infra directory
   - environment variables

2. Validate:
   - No broken imports
   - No missing environment variables
   - No incorrect service URLs
   - No "localhost" used inside containers
   - All services use docker network names
   - No port conflicts
   - Database schema matches models
   - JWT secret exists and is strong
   - All services are defined in docker-compose.yml inside infra directory

3. Fix any:
   - Route mismatches
   - Invalid HTTP methods
   - Incorrect base URLs
   - CORS misconfigurations
   - DB connection issues
   - Docker networking issues

Do NOT proceed until architecture is consistent.

====================================================
PHASE 2 — IMPLEMENT PRODUCT-GRADE AUTH
====================================================

Backend Requirements:

1. Use:
   - JWT access token (short expiry)
   - Refresh token (long expiry)
   - bcrypt password hashing
   - Role-based access control (RBAC)
   - Secure HTTP-only refresh cookie (if applicable)

2. User Model:
   - id
   - name
   - email (unique)
   - password_hash
   - role (admin | trader)
   - created_at
   - is_active

3. Create/Verify Endpoints:

POST   /auth/register
POST   /auth/login
POST   /auth/refresh
POST   /auth/logout
GET    /auth/me

4. Middleware:
   - verifyJWT
   - attachUser
   - requireRole(admin|trader)

5. Ensure:
   - No password ever returned
   - Proper status codes (400, 401, 403)
   - Input validation on all auth routes
   - Rate limiting on login/register
   - Centralized error handler

====================================================
PHASE 3 — USER-SERVICE VALIDATION
====================================================

Ensure user-service:

- Connects to database successfully
- Migrates schema if needed
- Is reachable from other services
- Returns correct JSON responses
- Handles duplicate email registration properly
- Properly validates credentials
- Does not crash on invalid input

Add /health endpoint:
GET /health → returns service status

====================================================
PHASE 4 — LINK ALL SERVICES PROPERLY
====================================================

Ensure:

- Frontend base API URL is correct
- Axios interceptor attaches access token
- Automatic refresh token logic works
- Protected routes redirect if unauthorized
- Backend services call user-service correctly
- Trading services receive authenticated user ID
- All trading data is scoped by user_id

No trader should access another trader’s data.

====================================================
PHASE 5 — FRONTEND AUTH INTEGRATION
====================================================

Implement/Verify:

- Login page
- Register page
- Auth context
- Protected routes
- Role-based routing
- Logout
- Auto token refresh
- Global 401 handler
- Proper navigation to dashboard

Flow must work:

Register → Login → Dashboard → Navigate → Trade → Logout

No console errors allowed.

====================================================
PHASE 6 — FULL SYSTEM STARTUP
====================================================

After fixing everything:

1. Stop existing containers
2. Remove old containers
3. Use infra/docker-compose.yml
4. Rebuild all services
5. Start entire system

Ensure all services show healthy state.

====================================================
PHASE 7 — AUTOMATED SYSTEM VERIFICATION
====================================================

Simulate full user journey:

1. Register new trader
2. Login
3. Retrieve profile (/auth/me)
4. Load dashboard data
5. Start strategy
6. Execute simulated trade
7. Retrieve trade history
8. Logout
9. Attempt protected route (must fail)

Fix any failure automatically.

====================================================
PHASE 8 — FINAL SYSTEM REPORT
====================================================

After system is running, generate report:

- Auth status (PASS/FAIL)
- User-service status
- JWT validation status
- RBAC enforcement status
- Frontend integration status
- Trading integration status
- Docker health status
- Security readiness score (1–10)
- Remaining risk list

Do not stop until:
Users can register, login, navigate dashboard, and execute trade without errors.

System must behave like a production-grade SaaS trading platform.