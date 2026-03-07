# PHASE 10+ ROADMAP
## Session Activity Tracking & Advanced Security

---

## 🎯 PHASE 10: Session Activity Tracking

### Objective
Track user activity patterns per session to enable timeout-based session management and risk assessment.

### Components to Implement

#### 1. Activity Tracking Middleware
**File to Create**: `app/middleware/activity_tracker.py`

```python
@app.middleware("http")
async def track_session_activity(request: Request, call_next):
    # Extract user_id and session_id from JWT
    # Update UserSession.last_activity_at = datetime.utcnow()
    # Update UserDevice.last_activity_at = datetime.utcnow()
    # Continue request processing
    return response
```

**Logic:**
- Parse JWT from Authorization header
- Find active session matching JWT token_version
- Update last_activity_at timestamp
- Track API endpoint called (optional)
- Log activity pattern (optional)

#### 2. Session Timeout Implementation
**File to Modify**: `app/routes/auth.py`

**Changes:**
- Check UserSession.last_activity_at on each request
- If idle > 30 minutes (configurable), require re-login
- Return 401 Unauthorized if timeout exceeded
- Force user to log in again

**Configuration:**
```python
SESSION_TIMEOUT_MINUTES = int(os.getenv("SESSION_TIMEOUT_MINUTES", "30"))
IDLE_WARNING_MINUTES = int(os.getenv("IDLE_WARNING_MINUTES", "25"))
```

#### 3. Activity Dashboard Endpoint
**File to Modify**: `app/routes/auth_sessions.py`

**New Endpoint**: `GET /auth/sessions/activity`

**Features:**
- List all user sessions with activity timeline
- Show last_activity_at for each device
- Show idle duration calculation
- Show session start and duration
- Mark active vs inactive sessions

**Response:**
```json
{
    "sessions": [
        {
            "session_id": "...",
            "device_id": "...",
            "device_name": "Chrome on Windows",
            "location": "San Francisco, United States",
            "started_at": "2026-03-01T10:00:00Z",
            "last_activity_at": "2026-03-03T22:15:30Z",
            "idle_duration_minutes": 5,
            "total_duration_minutes": 5110,
            "is_active": true,
            "ip_address": "192.168.1.1"
        }
    ]
}
```

#### 4. Database Schema Updates
**File to Modify**: `app/models/user.py`

**Changes to UserSession:**
```python
class UserSession(Base):
    # ... existing fields ...
    
    # NEW: Activity tracking fields
    last_activity_at = Column(DateTime, default=datetime.utcnow)  # Updated on each API call
    is_idle = Column(Boolean, default=False)  # True if idle > timeout period
    idle_timeout_at = Column(DateTime, nullable=True)  # When session will auto-expire
```

**Changes to UserDevice:**
```python
class UserDevice(Base):
    # ... existing fields ...
    
    # NEW: Activity tracking
    last_activity_at = Column(DateTime, default=datetime.utcnow)  # Updated on API calls
    activity_pattern = Column(JSON, default={})  # Hourly/daily activity stats (optional)
```

#### 5. Risk Assessment Score
**File to Create**: `app/auth/activity_analyzer.py` (optional enhancement)

```python
class ActivityAnalyzer:
    @staticmethod
    def calculate_risk_score(device_id, db):
        """
        Calculate risk score based on activity patterns:
        - Unusual time of day access
        - Geolocation changes
        - Rapid location changes
        - Access patterns deviation
        """
        # Returns risk_score: 0-100
```

### Implementation Checklist

- [ ] Create activity_tracker middleware
- [ ] Add last_activity_at tracking to UserSession and UserDevice
- [ ] Implement session timeout validation
- [ ] Create GET /auth/sessions/activity endpoint
- [ ] Add idle_timeout_at calculation
- [ ] Test activity tracking with multiple requests
- [ ] Test session timeout enforcement
- [ ] Add logout on timeout with notification
- [ ] Create activity analytics (optional)

### Testing Strategy

```python
# Test 1: Activity timestamp updates
- Login successfully
- Wait 1 second
- Make API call
- Verify last_activity_at updated

# Test 2: Session timeout enforcement
- Login and get token
- Wait > 30 minutes
- Make API call
- Verify returns 401 Unauthorized
- Verify redirects to login

# Test 3: Activity endpoint returns correct data
- Create 3 sessions on different devices
- Call GET /auth/sessions/activity
- Verify all sessions returned with correct data
```

---

## 🎯 PHASE 11: Force Reauth for Sensitive Operations

### Objective
Require users to re-authenticate for sensitive operations like changing password, email, or permissions.

### Components to Implement

#### 1. Password Strength Verification
**File to Create**: `app/auth/password_strength.py`

```python
class PasswordStrength:
    @staticmethod
    def check(password: str) -> dict:
        """
        Validate password meets security requirements:
        - Minimum 12 characters
        - Mix of uppercase, lowercase, numbers, special chars
        - Not common passwords
        - Not user info (email, username)
        """
        return {
            "is_strong": bool,
            "score": 0-100,
            "issues": ["list", "of", "problems"],
            "suggestions": ["list", "of", "improvements"]
        }
```

#### 2. Sensitive Operation Wrapper
**File to Create**: `app/auth/sensitive_ops.py`

```python
class SensitiveOperationProtection:
    @staticmethod
    def require_reauth(required_scopes: list[str]):
        """Decorator to force reauth for sensitive operations."""
        def decorator(func):
            async def wrapper(request: Request, ...):
                # Check if user authenticated < 5 minutes ago
                auth_timestamp = request.headers.get("X-Auth-Timestamp")
                if datetime.utcnow() - auth_timestamp > timedelta(minutes=5):
                    # Challenge user to re-authenticate
                    raise HTTPException(status_code=403, detail="Re-authentication required")
                
                # User recently authenticated (< 5 min), allow operation
                return await func(request, ...)
            return wrapper
        return decorator
```

#### 3. Reauth Endpoint
**File to Modify**: `app/routes/auth.py`

**New Endpoint**: `POST /auth/reauth`

**Purpose**: Challenge user to verify password again without starting new session

**Request:**
```json
{
    "password": "current-password",
    "operation": "change_password | change_email | manage_permissions"
}
```

**Response:**
```json
{
    "auth_token": "short-lived-token-valid-5-minutes",
    "expires_at": "2026-03-03T22:34:30Z"
}
```

**Logic:**
1. Verify user identity from JWT
2. Verify password matches current password
3. Generate short-lived reauth token (5 minutes)
4. Send email notification of reauth
5. Return token for next sensitive operation

#### 4. Protected Endpoints

**Protected Endpoint Examples:**

```
PUT /auth/change-password
- Requires: reauth token in header OR password recently entered
- Tracks: Old passwords (last 5) to prevent reuse
- Notifies: Email sent on change

PUT /auth/change-email
- Requires: reauth token + email verification
- Process:
  1. User submits new email + reauth token
  2. Verification link sent to new email
  3. User clicks link to confirm change
  4. Email updated in DB
  5. All sessions invalidated (force re-login)

PUT /auth/2fa/enable
- Requires: reauth token
- Returns: Setup QR code + backup codes

PUT /auth/2fa/disable
- Requires: reauth token + 2FA code
- Process: Disable 2FA, invalidate backup codes

PUT /auth/permissions/change
- Requires: reauth token
- Track: Permission change audit log
```

#### 5. Audit Logging for Sensitive Ops
**File to Create**: `app/models/audit_log.py` (if not exists)

```python
class AuditLog(Base):
    __tablename__ = "audit_logs"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id = Column(String(36), index=True)
    operation_type = Column(String(50))  # "PASSWORD_CHANGE", "EMAIL_CHANGE", etc
    operation_status = Column(String(20))  # "SUCCESS", "FAILED"
    old_value = Column(String(255), nullable=True)  # Hashed if sensitive
    new_value = Column(String(255), nullable=True)  # Hashed if sensitive
    ip_address = Column(String(40))
    user_agent = Column(String(255))
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    reason = Column(String(255), nullable=True)  # Why change was made
```

### Implementation Checklist

- [ ] Create password strength checker
- [ ] Create sensitive operation wrapper
- [ ] Implement POST /auth/reauth endpoint
- [ ] Protect password change endpoint
- [ ] Protect email change endpoint (with verification)
- [ ] Protect 2FA management endpoints
- [ ] Create audit log model and tracking
- [ ] Add email notifications for sensitive ops
- [ ] Test reauth flow (all paths)
- [ ] Test audit logging

### Testing Strategy

```python
# Test 1: Reauth endpoint
- Login with credentials
- Call POST /auth/reauth with correct password
- Verify short-lived token returned
- Verify token expires in 5 minutes

# Test 2: Protected operation without reauth
- Try PUT /auth/change-password without reauth token
- Verify returns 403 Forbidden

# Test 3: Protected operation with reauth
- Get reauth token via POST /auth/reauth
- Use token in PUT /auth/change-password
- Verify password changed successfully

# Test 4: Sensitive op audit logging
- Change password, email, 2FA settings
- Query AuditLog table
- Verify all operations logged with correct user_id
```

---

## 🎯 PHASE 12: Integration Tests & Load Testing

### Objective
Validate complete authentication system under realistic load and complex user scenarios.

### Integration Test Suite
**File to Create**: `tests/integration/test_auth_flow.py`

```python
class TestCompleteAuthFlow:
    """End-to-end auth scenarios."""
    
    async def test_multi_device_login_with_alerts(self):
        """1. User logs in on device 1
           2. User logs in on device 2 (new device alert)
           3. User logs in from different country (suspicious login)
           4. User confirms suspicious login via email
        """
    
    async def test_session_timeout_flow(self):
        """1. User logs in
           2. Wait idle timeout
           3. Next API call rejects with 401
           4. User forced to re-login
        """
    
    async def test_password_change_security(self):
        """1. User logs in on device 1
           2. Change password from device 2 (suspicious)
           3. Receive suspicious change alert
           4. All sessions invalidated
           5. Can't use old device's token
           6. Must re-login with new password
        """
    
    async def test_2fa_protection(self):
        """1. Enable 2FA
           2. Login attempts require 2FA code
           3. Backup codes work when app unavailable
           4. Login from new device shows 2FA prompt
        """
```

### Load Testing Suite
**File to Create**: `tests/load/test_auth_scale.py`

```python
class LoadTestAuthSystem:
    """Stress test authentication system."""
    
    def test_concurrent_logins(self):
        """1000 concurrent login requests."""
    
    def test_email_notification_throughput(self):
        """Send 1000 suspicious login alerts."""
        # Verify: No dropped emails, response time < 200ms
    
    def test_session_management_scale(self):
        """100,000 active sessions."""
        # Verify: Memory usage, query performance
    
    def test_token_validation_performance(self):
        """100,000 JWT validations/second."""
        # Verify: < 1ms per validation with Redis caching
```

### Chaos Testing Suite
**File to Create**: `tests/chaos/test_auth_resilience.py`

```python
class ChaosTestAuthSystem:
    """Test system behavior under failures."""
    
    def test_email_provider_down(self):
        """Email service unavailable - verify graceful degradation."""
    
    def test_database_connection_loss(self):
        """Database unavailable - graceful degradation."""
    
    def test_session_token_expiry_edge_cases(self):
        """Token expiry edge cases and race conditions."""
    
    def test_concurrent_password_changes(self):
        """User changes password on 3 devices simultaneously."""
```

### Integration Checklist

- [ ] Create complete end-to-end test scenarios
- [ ] Test multi-device concurrent login flows
- [ ] Test email confirmation workflow
- [ ] Test session timeout and reconnection
- [ ] Test password change with session invalidation
- [ ] Test 2FA integration (when Phase 13 starts)
- [ ] Load test: 1000 concurrent loginss
- [ ] Load test: 10,000 email alerts/minute
- [ ] Chaos test: email provider failures
- [ ] Chaos test: database connection issues

---

## 📊 Technology Recommendations for Advanced Phases

### For Session Activity Tracking (PHASE 10)
- **Redis**: Cache session activity (optional but recommended)
- **Middleware**: FastAPI middleware for activity tracking
- **Async Task Queue**: Celery for large-scale activity analytics

### For Force Reauth (PHASE 11)
- **Cryptography**: PBKDF2/Argon2 for password hashing
- **haveibeenpwned API**: Check password breach database
- **Email Templates**: jinja2 for dynamic reauth emails

### For Integration Testing (PHASE 12)
- **pytest-asyncio**: Async test execution
- **pytest-benchmark**: Performance regression detection
- **locust**: Load testing with realistic user scenarios
- **testcontainers**: Docker-based test environments

---

## 🚀 Quick Start: Next Phase

### To Start PHASE 10:

1. Create middleware file:
   ```bash
   touch services/user_service/app/middleware/activity_tracker.py
   ```

2. Update models:
   - Add `last_activity_at` to UserSession
   - Add `last_activity_at` to UserDevice

3. Register middleware in main app:
   ```python
   app.add_middleware(ActivityTrackerMiddleware)
   ```

4. Create activity endpoint in auth_sessions.py

5. Run tests:
   ```bash
   pytest test_phase10_activity_tracking.py
   ```

---

## 📝 Environment Variables for Advanced Phases

```bash
# PHASE 10: Session Activity Tracking
SESSION_TIMEOUT_MINUTES=30
IDLE_WARNING_MINUTES=25
ACTIVITY_TRACKING_ENABLED=true
REDIS_HOST=localhost  # Optional
REDIS_PORT=6379       # Optional

# PHASE 11: Force Reauth
REAUTH_TIMEOUT_MINUTES=5
PASSWORD_MIN_LENGTH=12
PASSWORD_HISTORY_COUNT=5
SENSITIVE_OP_LOG_ENABLED=true

# PHASE 12: Testing
TEST_EMAIL_PROVIDER=mock
TEST_CONCURRENT_USERS=1000
TEST_DURATION_MINUTES=30
```

---

## 🎯 Success Criteria

### PHASE 10 Complete When:
- ✅ last_activity_at updates on every API call
- ✅ Sessions timeout after 30 minutes of inactivity
- ✅ GET /auth/sessions/activity returns activity timeline
- ✅ Load test: 100 req/sec sustained

### PHASE 11 Complete When:
- ✅ POST /auth/reauth issues short-lived tokens
- ✅ Sensitive operations require reauth
- ✅ Password change invalidates all sessions
- ✅ Audit logging captures all sensitive ops
- ✅ Email notifications on sensitive changes

### PHASE 12 Complete When:
- ✅ 100% integration test coverage
- ✅ Load test: 1000 concurrent users
- ✅ Chaos test: Email failures handled gracefully
- ✅ Response times: < 200ms p95
- ✅ No lost transactions under load

---

**Ready to implement PHASE 10? Run the test setup script or continue with the next sprint.**
