You are acting as a Senior Security Architect.

MISSION:
Fix authentication completely and implement a production-grade auth system.

CRITICAL RULE:
Before writing any new code, scan and audit the entire codebase.

========================================
PHASE 0 — FULL SYSTEM AUDIT (MANDATORY)
========================================

1. Locate:
   - auth-service
   - user-service
   - api-gateway
   - frontend / frontend_ng
   - database schema (Postgres)
   - JWT utilities
   - middleware files
   - role-based guards
   - token storage logic

2. Identify:
   - Duplicate auth logic
   - Conflicting JWT implementations
   - Hardcoded secrets
   - Missing env variables
   - Incorrect password hashing
   - Missing DB constraints
   - Incorrect role implementation
   - Missing token validation middleware
   - Broken login flow redirect
   - CORS issues
   - Cookie misconfiguration

3. Remove:
   - Duplicate auth utilities
   - Conflicting middleware
   - Demo login logic
   - Test bypass logic
   - Insecure password storage

Do NOT proceed until audit complete.

========================================
PHASE 1 — DATABASE HARDENING
========================================

Ensure Postgres schema:

Users table:

- id (uuid primary key)
- email (unique, indexed, lowercase)
- password_hash (never store raw password)
- role (ENUM: ADMIN, TRADER)
- is_verified (boolean)
- is_active (boolean)
- created_at
- updated_at
- last_login_at

Add unique constraint on email.
Add index on email.

Ensure migrations run cleanly.

========================================
PHASE 2 — PASSWORD SECURITY
========================================

Use:
- bcrypt (min 12 salt rounds)

Registration flow:

- Normalize email to lowercase
- Validate strong password
- Hash password
- Store only hash
- Return safe user object (never return hash)

Login flow:

- Fetch user by email
- Compare hash
- If invalid → generic error (do not reveal which failed)

========================================
PHASE 3 — JWT ARCHITECTURE
========================================

Implement:

Access Token:
- Short lived (15 minutes)
- Contains:
  - userId
  - role
  - tokenVersion

Refresh Token:
- 7 days
- Stored HTTP-only secure cookie
- Also stored hashed in DB

Add:

- JWT_SECRET
- JWT_REFRESH_SECRET

Load only from ENV.
Fail startup if missing.

========================================
PHASE 4 — TOKEN ROTATION
========================================

On refresh:

- Validate refresh token
- Rotate refresh token
- Invalidate old one
- Issue new access token

Add logout:

- Invalidate refresh token in DB
- Clear cookie

========================================
PHASE 5 — ROLE-BASED ACCESS CONTROL
========================================

Create middleware:

requireAuth
requireRole("ADMIN")
requireRole("TRADER")

Apply:

Admin routes → ADMIN only
Trading routes → TRADER only

Verify role inside JWT.

========================================
PHASE 6 — API GATEWAY VALIDATION
========================================

Ensure:

- Gateway validates JWT before forwarding
- Gateway strips invalid tokens
- Gateway does not trust frontend role
- Proper CORS:
   - Allow credentials
   - Secure cookies enabled

========================================
PHASE 7 — FRONTEND FIX
========================================

Fix login bug:

Problem:
Navbar showing but dashboard not rendering.

Implement:

- On login success:
    Save access token in memory (NOT localStorage)
    Use HTTP-only cookie for refresh
    Redirect to /dashboard

- Protect routes:
    If not authenticated → redirect to /login

- Remove demo account message completely.

- Remove duplicate navigation bars.

========================================
PHASE 8 — FULL FLOW TESTING
========================================

Test:

1. Register new TRADER
2. Login
3. Access dashboard
4. Refresh token works
5. Logout works
6. Admin cannot access trader route
7. Trader cannot access admin route
8. Expired token redirects to login
9. Refresh rotation works
10. Restart server — system still valid

========================================
PHASE 9 — SECURITY HARDENING
========================================

Add:

- Rate limit login endpoint
- Account lockout after 5 failed attempts
- Helmet security headers
- Input validation (Joi or Zod)
- CSRF protection if cookies used
- Secure cookie flags:
   httpOnly
   secure
   sameSite=strict

Never expose internal errors.

========================================
PHASE 10 — SYSTEM VALIDATION
========================================

After implementation:

- Rebuild Docker
- Start all services
- Confirm:
   - Postgres connected
   - No duplicate middleware
   - No console errors
   - All services communicate properly

Do not mark complete until:

- User can register
- User can login
- Dashboard loads
- Role-based restrictions enforced
- No security warnings in logs