You are acting as a Senior Cloud Infrastructure Engineer.

MISSION:
Implement distributed session architecture.

========================================
PHASE 0 — AUDIT CURRENT TOKEN STORAGE
========================================

Check:

- Where refresh tokens stored
- If tokens stored in memory
- If single-node dependency exists

Remove in-memory token storage.

========================================
PHASE 1 — REDIS SESSION STORE
========================================

Implement Redis-based session layer:

Session object:

{
  sessionId,
  userId,
  deviceId,
  ipAddress,
  userAgent,
  createdAt,
  expiresAt,
  tokenVersion
}

Store refresh tokens hashed.

========================================
PHASE 2 — HORIZONTAL SCALING READY
========================================

Ensure:

- No session stored in local memory
- No reliance on single auth instance
- Stateless access tokens
- Refresh validation via Redis

Test:

Run 3 replicas of auth-service.
Login must work from any replica.

========================================
PHASE 3 — GLOBAL SESSION INVALIDATION
========================================

Add:

- Invalidate all sessions for user
- Invalidate specific session
- TokenVersion increment logic

If user password changes:
→ Invalidate all sessions globally

========================================
PHASE 4 — HIGH AVAILABILITY
========================================

Add:

- Redis reconnection logic
- Fallback protection if Redis down
- Circuit breaker

System must not crash if Redis temporarily unavailable.

========================================
PHASE 5 — VALIDATION
========================================

Test:

- Login on device A
- Login on device B
- Kill auth instance
- Refresh token still works
- Logout from device A
- Device B remains active

System must scale horizontally.