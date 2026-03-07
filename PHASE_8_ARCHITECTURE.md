# ARCHITECTURE: Multi-Device Session Management (PHASE 8)

## System Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                     CLIENT BROWSERS                          │
│  (Device A: Chrome)  (Device B: Firefox)  (Device C: Safari) │
└────────────┬──────────────────┬──────────────────┬───────────┘
             │                  │                  │
             │ POST /auth/login │ POST /auth/login │
             │ UA: Chrome...    │ UA: Firefox...   │
             │                  │                  │
             └──────────────────┼──────────────────┘
                               │
                    ┌──────────▼──────────┐
                    │  FastAPI Router     │
                    │  auth.py endpoints  │
                    └──────────┬──────────┘
                               │
        ┌──────────────────────┼──────────────────────┐
        │                      │                      │
   ┌────▼────┐          ┌─────▼──────┐        ┌──────▼──────┐
   │ Phase 2  │          │  Phase 8   │        │ Phase 8     │
   │ Auth     │          │ Device     │        │ Session     │
   │ (Login   │          │ Fingerprint│        │ Management  │
   │ Verify)  │          │ (Hashing)  │        │ (Create)    │
   └────┬────┘          └─────┬──────┘        └──────┬──────┘
        │                     │                      │
        └─────────────────────┼──────────────────────┘
                              │
                    ┌─────────▼──────────┐
                    │ IP Geolocation     │
                    │ (ip-api.com)       │
                    │ [Async Call]       │
                    └─────────┬──────────┘
                              │
        ┌─────────────────────┼──────────────────────┐
        │                     │                      │
   ┌────▼────┐          ┌─────▼──────┐        ┌──────▼──────┐
   │Suspicious│          │ Session   │        │ Validate    │
   │Login     │          │ Limit     │        │ Device Hash │
   │Detection │          │ Enforce   │        │ Exists?     │
   └────┬────┘          └─────┬──────┘        └──────┬──────┘
        │                     │                      │
        └─────────────────────┼──────────────────────┘
                              │
        ┌─────────────────────┼──────────────────────┐
        │                     │                      │
   ┌────▼──────────────┐  ┌──▼────────────────┐  ┌─▼──────────────┐
   │ SuspiciousLogin   │  │ UserSession       │  │ UserDevice     │
   │ Record Created    │  │ Created           │  │ Updated        │
   │ (High Det Reason) │  │ (7-day expiry)    │  │ (device_hash)  │
   └────┬──────────────┘  └──┬────────────────┘  └─┬──────────────┘
        │                    │                     │
        └────────────────────┼─────────────────────┘
                             │
                   ┌─────────▼──────────┐
                   │  SQLite Database   │
                   │                    │
                   │ Tables:            │
                   │ - user_devices     │
                   │ - user_sessions    │
                   │ - suspicious_login │
                   │ - users (token_v)  │
                   │ - refresh_tokens   │
                   └────────────────────┘
                             │
                   ┌─────────▼──────────┐
                   │ Return Auth Token  │
                   │ Response           │
                   └────────────────────┘
                             │
             ┌───────────────┴───────────────┐
             │                               │
        ┌────▼───────┐              ┌───────▼────┐
        │ Device A   │              │ Device B   │
        │ Token Saved│              │ Token Saved│
        │ GET /auth/ │              │ GET /auth/ │
        │ sessions   │              │ sessions   │
        └────────────┘              └────────────┘
         see 3 sessions             see 3 sessions
         (A,B,C)                    (A,B,C)
```

## Data Flow: Multi-Device Session Limit Enforcement

```
Login Sequence Timeline
═══════════════════════════════════════════════════════════════

T1: User logs in Device A (Chrome, Windows)
    ├─ Parse UA → platform="Windows"
    ├─ Create device_hash = SHA256(ua|platform|uuid)
    ├─ Query: SELECT device_id WHERE device_hash='...'
    ├─ Not found → Create UserDevice
    ├─ Create UserSession (session_1)
    ├─ Count active: SELECT COUNT(*) = 1
    ├─ 1 < 3 → No limit violation
    └─ State: [session_1 active]

T2: User logs in Device B (Firefox, macOS)
    ├─ Parse UA → platform="macOS"
    ├─ Create device_hash (different from Device A)
    ├─ Create UserDevice (new device)
    ├─ Create UserSession (session_2)
    ├─ Count active: SELECT COUNT(*) = 2
    ├─ 2 < 3 → No limit violation
    └─ State: [session_1 active, session_2 active]

T3: User logs in Device C (Safari, iOS)
    ├─ Parse UA → platform="iOS"
    ├─ Create device_hash (different from A,B)
    ├─ Create UserDevice (new device)
    ├─ Create UserSession (session_3)
    ├─ Count active: SELECT COUNT(*) = 3
    ├─ 3 >= 3 → LIMIT REACHED
    └─ State: [session_1 active, session_2 active, session_3 active]

T4: User logs in Device D (Chrome, Android)
    ├─ Parse UA → platform="Android"
    ├─ Create device_hash (different from A,B,C)
    ├─ Create UserDevice (new device)
    ├─ Create UserSession (session_4)
    ├─ Count active: SELECT COUNT(*) = 4
    ├─ 4 >= 3 → LIMIT VIOLATED!
    ├─ SELECT oldest: session_1 (created_at earliest)
    ├─ UPDATE session_1 SET is_active=0
    ├─ NOW: session_1 is_active=False (logged out)
    └─ State: [session_1 INACTIVE, session_2 active, session_3 active, session_4 active]

T5: User tries Device A (old login)
    ├─ Query: SELECT session_1 WHERE is_active=True
    ├─ session_1.is_active = False
    ├─ Refresh token rejected (no active session)
    └─ Status: Device A logged out (401 Unauthorized on refresh)

T6: User can GET /auth/sessions (shows active)
    └─ Returns: [session_2, session_3, session_4] (session_1 omitted)
```

## Component Architecture

```
                        ┌─────────────────────────────┐
                        │   FastAPI Auth Router       │
                        │  (app/routes/auth.py)       │
                        ├─────────────────────────────┤
                        │ - register (Phase 2)        │
                        │ - login [ENHANCED]          │
                        │ - refresh (Phase 2)         │
                        │ - logout                    │
                        │ - me (Phase 2)              │
                        └────────────┬────────────────┘
                                     │
                    ┌────────────────┼────────────────┐
                    │                │                │
          ┌─────────▼──────────┐ ┌──▼────────────┐ ┌──▼───────────┐
          │ DeviceFingerprint  │ │SessionManager │ │SuspiciousLogin
          │  (app/auth/)       │ │               │ │Detector       │
          ├────────────────────┤ ├───────────────┤ ├───────────────┤
          │ generate_device_   │ │get_or_create_ │ │detect_        │
          │ hash()             │ │device()       │ │suspicious_    │
          │                    │ │               │ │login()        │
          │ parse_user_agent() │ │create_session │ │               │
          │                    │ │()             │ │create_        │
          │ get_geolocation()  │ │               │ │suspicious_    │
          │                    │ │enforce_       │ │login_record()│
          │ [ip-api.com]       │ │session_limit()│ │               │
          │                    │ │               │ │[Heuristics:] │
          │                    │ │invalidate_    │ │ new_device   │
          │                    │ │session()      │ │ new_country  │
          │                    │ │               │ │ impossible_  │
          │                    │ │invalidate_all │ │ travel       │
          │                    │ │()             │ │ rapid_device │
          └────────┬───────────┘ └───┬───────────┘ └───┬──────────┘
                   │                 │                 │
                   │         ┌───────┴─────────────────┤
                   │         │                         │
                   └─────────┼─────────────────────────┘
                             │
          ┌──────────────────▼──────────────────┐
          │   SQLAlchemy ORM Models            │
          │   (app/models/user.py)             │
          ├───────────────────────────────────┤
          │  User                             │
          │  ├─ user_id, email, password_hash│
          │  ├─ role, status                 │
          │  ├─ token_version                │
          │  └─ failed_login_attempts        │
          │                                   │
          │  UserDevice [NEW]                │
          │  ├─ device_id (PK)               │
          │  ├─ device_hash (unique)         │
          │  ├─ user_agent, platform        │
          │  ├─ browser_name, os_name       │
          │  ├─ device_name                 │
          │  └─ last_login_at, is_trusted   │
          │                                   │
          │  UserSession [NEW]               │
          │  ├─ session_id (PK)              │
          │  ├─ user_id, device_id          │
          │  ├─ refresh_token_hash          │
          │  ├─ is_active, expires_at       │
          │  └─ country_code, city          │
          │                                   │
          │  SuspiciousLoginAttempt [NEW]   │
          │  ├─ id (PK)                      │
          │  ├─ user_id, device_id          │
          │  ├─ detection_reason, severity  │
          │  └─ is_resolved                 │
          │                                   │
          │  RefreshToken (Phase 2)          │
          │  ├─ id (PK)                      │
          │  ├─ token_hash                  │
          │  └─ is_revoked                  │
          └──────────────────┬───────────────┘
                             │
                   ┌─────────▼──────────┐
                   │  SQLite Database   │
                   │  (app/data.db)     │
                   └────────────────────┘
```

## Module Responsibility Matrix

```
┌──────────────────────────────────────────────────────────────┐
│                    Phase 8 Responsibilities                  │
├──────────────────────────────────────────────────────────────┤
│                                                              │
│ DeviceFingerprint                                            │
│ ├─ Device ID generation (SHA256 hashing)                    │
│ ├─ User agent parsing (browser, OS detection)              │
│ ├─ IP geolocation (async call to ip-api.com)              │
│ └─ Handled async + graceful fallback                       │
│                                                              │
│ SessionManager                                               │
│ ├─ Device creation/discovery                               │
│ ├─ Session creation with expiration                        │
│ ├─ Session limit enforcement (invalidate oldest)           │
│ ├─ Session invalidation (by ID or all)                     │
│ └─ Database transaction handling                           │
│                                                              │
│ SuspiciousLoginDetector                                     │
│ ├─ Multi-factor anomaly detection                          │
│ ├─ Severity calculation (LOW/MEDIUM/HIGH/CRITICAL)        │
│ ├─ Detection reason classification                         │
│ └─ Audit record creation                                   │
│                                                              │
│ Auth Routes (auth.py)                                       │
│ ├─ Orchestration of all Phase 8 modules                   │
│ ├─ Token generation (delegated to Phase 2)                │
│ ├─ Error handling + HTTP responses                        │
│ └─ Logging at critical points                             │
│                                                              │
│ Session Routes (auth_sessions.py)                           │
│ ├─ GET /auth/sessions (list active)                       │
│ ├─ DELETE /auth/sessions/{id} (remote logout)             │
│ ├─ POST /auth/change-password (full logout)               │
│ ├─ POST /auth/trust-device (mark trusted)                 │
│ └─ POST /auth/confirm-suspicious-login (user confirm)     │
│                                                              │
│ Database Models (user.py)                                   │
│ ├─ Schema definition                                       │
│ ├─ Relationships (indexes, constraints)                   │
│ ├─ Default values                                          │
│ └─ Audit trail fields                                      │
│                                                              │
│ Schemas (schemas/user.py)                                  │
│ ├─ Request/response validation (Pydantic)                │
│ ├─ SessionInfoResponse for enumeration                    │
│ ├─ ChangePasswordRequest for password update              │
│ └─ SuspiciousLoginResponse for alerts                     │
│                                                              │
└──────────────────────────────────────────────────────────────┘
```

## Class Hierarchy

```
DeviceFingerprint (Static Methods)
├─ generate_device_hash(ua, platform, uuid) → str
├─ parse_user_agent(ua) → Dict[browser, os, platform]
└─ async get_geolocation(ip) → Dict[country_code, country_name, city]

SessionManager (Static Methods)
├─ get_or_create_device(user_id, ua, platform, ip, db) → (UserDevice, bool)
├─ create_session(user_id, device, token_hash, ip, geo, db) → UserSession
├─ enforce_session_limit(user_id, db) → Optional[UserSession]
├─ get_active_sessions(user_id, db) → List[UserSession]
├─ invalidate_session(session_id, db) → bool
└─ invalidate_all_user_sessions(user_id, db) → int

SuspiciousLoginDetector (Static Methods)
├─ detect_suspicious_login(user_id, device_id, new_cc, old_cc, is_new, db) → Optional[(reason, severity)]
└─ create_suspicious_login_record(user_id, device_id, reason, severity, ..., db) → SuspiciousLoginAttempt

SQLAlchemy Models
├─ User (Phase 2 base + additions)
│  └─ Relationships: refresh_tokens, devices, sessions
├─ UserDevice [NEW]
│  └─ Fields: device info + activity tracking
├─ UserSession [NEW]
│  └─ Fields: session info + location + state
└─ SuspiciousLoginAttempt [NEW]
   └─ Fields: detection + resolution tracking
```

## State Transitions

### Session State Machine

```
                    ┌──────────────────────┐
                    │    [CREATED]         │
                    │   is_active = True   │
                    │  expires_at = now+7d │
                    └──────────┬───────────┘
                               │
                ┌──────────────┼──────────────┐
                │              │              │
         ┌──────▼────────┐ ┌──▼────────┐ ┌──▼────────┐
         │   [ACTIVE]    │ │[EXPIRED]  │ │[LOGGEDOUT]│
         │ User can use  │ │ Expired & │ │ Limit hit │
         │ refresh token │ │ discarded │ │ or manual │
         └──────┬────────┘ └───┬──────┘ └──┬────────┘
                │              │          │
                │       ┌──────┴──────────┘
                │       │
                │   Final state:
                │   is_active = False
                │   (session dead until new login)
```

### Device Trust State

```
┌─────────────────────────────────────────┐
│ UserDevice.is_trusted                   │
├─────────────────────────────────────────┤
│                                         │
│ false (default)                         │
│ ├─ New device or untrusted             │
│ ├─ May require extra verification       │
│ └─ Suspicious logins flagged           │
│                                         │
│ true (user elected)                     │
│ ├─ User confirmed device ownership      │
│ ├─ Can skip extra verification         │
│ └─ Less friction on future logins      │
│                                         │
└─────────────────────────────────────────┘
```

## Concurrency & Thread Safety

### Database Constraints
```sql
ALTER TABLE user_devices ADD CONSTRAINT uk_device_hash UNIQUE(device_hash);
ALTER TABLE user_sessions ADD CONSTRAINT fk_device_id 
  FOREIGN KEY (device_id) REFERENCES user_devices(device_id);
```

### Session Limit Enforcement (Race Condition Safe)
```python
# Uses count + insert atomicity
COUNT(*) WHERE user_id=X AND is_active=True
if count >= 3:
    SELECT oldest... (single row)
    UPDATE... (single row)
    INSERT new session
# Order of operations matter - lock applied appropriately
```

### Token Version Invalidation
```python
# Atomic increment prevents token reuse
UPDATE users SET token_version = token_version + 1 WHERE user_id = X
# All JWT validation checks token_version match
# Mismatch = 401 Unauthorized
```

## Performance Considerations

### Query Patterns

**Fast** (< 1ms):
```sql
SELECT device_id FROM user_devices WHERE device_hash = '...';
SELECT COUNT(*) FROM user_sessions WHERE user_id = X AND is_active = 1;
SELECT * FROM user_sessions WHERE session_id = 'xxx';
```

**Medium** (10-50ms):
```sql
SELECT * FROM user_sessions WHERE user_id = X AND is_active = 1;  -- 3 rows join
SELECT * FROM suspicious_login_attempts 
  WHERE user_id = X ORDER BY created_at DESC LIMIT 10;
```

**Slow** (avoid):
```sql
SELECT * FROM user_devices;  -- full table scan
SELECT * FROM user_sessions;  -- full table scan
```

### Index Strategy
```
user_devices(user_id)
user_devices(device_hash) UNIQUE
user_sessions(user_id, is_active)
user_sessions(device_id)
suspicious_login_attempts(user_id, created_at DESC)
```

---

## Summary

**PHASE 8 Architecture** implements enterprise-grade multi-device session management through:
1. Device fingerprinting (unique identification)
2. Session limiting (concurrent control)
3. Location tracking (anomaly detection)
4. Suspicious detection (multi-factor analysis)
5. Session management API (user control)

All components follow **Single Responsibility Principle** with clear module boundaries and zero coupling between Phase 2 auth core and new Phase 8 session mgmt.
