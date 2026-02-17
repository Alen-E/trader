<!-- PHASE A — User & Identity Service
Service: user_service

Scope

Multi-user accounts

Authentication & authorization

KYC state tracking

Role-based access control

Deterministic audit logging -->



You are implementing a production-grade User & Identity Service
for a custodial crypto trading platform.

ARCHITECTURAL CONSTRAINTS:
- Event-driven (emit DeterministicEvent for every state change)
- No direct writes without ledger/event logging
- Security-first defaults
- Deterministic ordering required

Implement:

1. User domain model:
   - user_id (UUID)
   - email (unique)
   - password_hash (argon2 or bcrypt)
   - role (USER, ADMIN, COMPLIANCE)
   - status (PENDING_KYC, ACTIVE, SUSPENDED)
   - created_at, last_login_at

2. Authentication:
   - JWT access tokens (short-lived)
   - Refresh tokens (rotating)
   - Session invalidation
   - Mandatory 2FA (TOTP)

3. Authorization:
   - Role-based access control
   - Permission checks enforced at API boundary

4. KYC tracking (no document storage):
   - kyc_status (NOT_STARTED, IN_REVIEW, APPROVED, REJECTED)
   - kyc_provider_reference
   - approval timestamps

5. Events:
   - UserCreatedEvent
   - UserAuthenticatedEvent
   - UserKYCApprovedEvent
   - UserSuspendedEvent

6. Persistence:
   - PostgreSQL
   - SQLAlchemy models
   - Migration-ready

7. API:
   - /register
   - /login
   - /verify-2fa
   - /me
   - /admin/users

8. Logging:
   - Structured logs
   - No sensitive data in logs




