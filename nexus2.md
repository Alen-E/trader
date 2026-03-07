You are acting as a Senior Distributed Systems Architect.

MISSION:
Implement strict isolation between Authentication and Trading Engine.

========================================
PHASE 0 — CODEBASE AUDIT
========================================

Scan entire project:

- auth-service
- user-service
- api-gateway
- execution-engine
- strategy-service
- broker-service

Identify:

- Any direct DB access from trading services to users table
- Any trading service verifying JWT manually
- Any shared auth utility inside trading modules
- Any circular dependency

Remove cross-service coupling.

========================================
PHASE 1 — ZERO TRUST ARCHITECTURE
========================================

Rules:

- Trading services MUST NOT decode JWT.
- Only API Gateway validates JWT.
- Gateway injects trusted headers:

   x-user-id
   x-user-role
   x-session-id

These headers must be signed internally using HMAC.

Trading services must trust only:
- Internal network traffic
- Gateway signature

========================================
PHASE 2 — INTERNAL SERVICE AUTH
========================================

Implement service-to-service authentication:

- Generate SERVICE_SECRET
- Each internal request signed
- Verify signature in receiving service

Reject unsigned requests.

========================================
PHASE 3 — PERMISSION BOUNDARY
========================================

Auth Service Responsibilities:
- Identity
- Tokens
- Roles
- Session management

Trading Services Responsibilities:
- Strategy
- Execution
- PnL
- Orders

Trading engine must never:
- Access password
- Modify user role
- Issue tokens

========================================
PHASE 4 — NETWORK SEGMENTATION
========================================

In Docker:

- Create internal network for services
- Expose only:
   - Gateway
   - Frontend

Block:
- Direct access to execution-engine
- Direct access to broker-service

========================================
PHASE 5 — VALIDATION
========================================

Test:

- Kill auth-service → trading still runs existing sessions
- Kill trading engine → auth unaffected
- Replay request without gateway signature → rejected
- Direct request to trading service → rejected

System must enforce strict boundary.