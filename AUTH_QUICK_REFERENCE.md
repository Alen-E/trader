# Authentication System - Quick Reference

## Files Modified Summary

### Backend Services

#### 1. User Service Models
**Location**: `services/user_service/app/models/user.py`

**What Changed**:
- Added `token_version` field (increment on logout)
- Added `failed_login_attempts` counter
- Added `last_failed_login_at` timestamp
- Added `LOCKED` status to UserStatus enum
- Created RefreshToken table for token tracking

**Used By**: Auth routes, middleware validation

---

#### 2. User Service JWT
**Location**: `services/user_service/app/auth/jwt.py`

**What Changed**:
- JWT_SECRET_KEY now REQUIRED (fails if missing)
- Added JWT_REFRESH_SECRET (separate for refresh tokens)
- Both must be ≥32 characters
- Added `hash_refresh_token()` function (SHA256)
- Modified `generate_jwt_tokens()` to include role and token_version
- Added token type validation in `verify_jwt_token()`

**Tokens Now Include**:
- `"type": "access"` or `"type": "refresh"`
- `"token_version": 1` (for invalidation)
- `"role": "TRADER"` (for authorization)

---

#### 3. User Service Routes
**Location**: `services/user_service/app/routes/auth.py`

**New Endpoints**:
- `POST /auth/register` - Email normalized, password validated
- `POST /auth/login` - Account lockout after 5 failed attempts
- `POST /auth/refresh` - Token rotation with DB validation
- `POST /auth/logout` - Revokes all refresh tokens
- `GET /auth/me` - Returns current user profile

**Key Features**:
- Email normalized to lowercase
- Generic error messages (never reveal if email exists)
- Account lockout for 30 minutes after 5 failures
- Automatic token rotation on refresh
- Refresh tokens stored as SHA256 hash in DB

---

#### 4. User Service Middleware
**Location**: `services/user_service/app/middleware.py`

**Enhancements**:
- Validates token type = "access" (rejects refresh)
- Checks token_version matches user version
- Validates user status (not suspended/locked)
- Improved role-based access with `require_role()` decorator

**Usage**:
```python
# Protecting endpoints
@router.get("/admin/something")
async def admin_only(user = Depends(require_role(UserRole.ADMIN))):
    return user

@router.get("/trading/something")
async def traders_only(user = Depends(require_role(UserRole.TRADER, UserRole.ADMIN))):
    return user
```

---

### API Gateway

**Location**: `services/api_gateway/rbac_middleware.py`

**What Changed**:
- JWT_SECRET_KEY now REQUIRED
- Validates token type = "access" only (no refresh tokens)
- Enhanced error logging
- Rejects access tokens for non-auth endpoints

**RBAC Matrix**:
- `/auth/*` - PUBLIC (no token needed)
- `/admin/*` - ADMIN only
- `/api/trade/*` - TRADER/ADMIN only
- `/api/data/*` - All authenticated users (read-only for traders)

---

### Frontend

#### 1. Auth Store
**Location**: `frontend/src/lib/auth-store.ts`

**Security Strategy**:
- Access token: MEMORY ONLY (lost on reload, prevents XSS steal)
- Refresh token: HTTP-ONLY COOKIE (JS cannot access, auto-included)
- On page load: Auto-refresh if access token missing but cookie exists

**Key Methods**:
```typescript
setToken(token)       // Store access token in memory
clearAuth()          // Clear state on logout
refreshAccessToken() // Refresh using HTTP-only cookie
setMounted()         // Initialize on component mount
```

#### 2. API Client
**Location**: `frontend/src/lib/api-client.ts`

**Key Changes**:
- Request interceptor adds `Authorization: Bearer <access_token>`
- `withCredentials: true` includes HTTP-only cookies
- 401 response triggers automatic token refresh
- Requests queued during refresh, retried with new token
- 403 response redirects to `/access-denied`

---

## Environment Variables Required

```bash
# Set in .env at root and each service:

# JWT Secrets (MUST be 32+ chars, unique per environment)
JWT_SECRET_KEY="use-a-strong-32-char-minimum-secret-key-here-production"
JWT_REFRESH_SECRET="another-strong-32-char-minimum-refresh-secret-production"

# Optional: CORS configuration
CORS_ORIGINS="https://yourdomain.com,https://www.yourdomain.com"
```

**Validation**:
- Services fail to start if JWT_SECRET_KEY not in environment
- Services fail to start if secrets < 32 characters
- Clear error message guides to solution

---

## Login Flow Diagram

```
User                  Frontend              API Gateway        User Service
  |                      |                      |                    |
  |--[Login Form]------->|                      |                    |
  |                      |--POST /auth/login--->|                    |
  |                      |                      |--Normalize email    |
  |                      |                      |--Check user exists  |
  |                      |                      |--Verify password    |
  |                      |                      |--Reset fail count   |
  |                      |                      |--Generate tokens    |
  |                      |                      |--Store token hash   |
  |                      |<-[Tokens + Cookie]---|                    |
  |                      |                      |                    |
  |<--Redirect /dash----|                      |                    |
  |                      |                      |                    |
  |--[Click button]----->|                      |                    |
  |                      |--GET /api/data----->|                    |
  |                      | [+Auth: Bearer <token>]|                    |
  |                      |                      |--Validate token    |
  |                      |                      |--Check role        |
  |                      |                      |--Forward to service |
  |                      |<-[Response]---------|                    |
  |<-[Data displayed]---|                      |                    |
```

---

## Logout Flow

```
User                  Frontend              API Gateway        User Service
  |                      |                      |                    |
  |--[Click Logout]----->|                      |                    |
  |                      |--POST /auth/logout-->|                    |
  |                      | [+Auth: Bearer <token>]|                    |
  |                      |                      |--Validate token    |
  |                      |                      |--Mark tokens revoked|
  |                      |                      |--Clear cookie      |
  |                      |<-[200 OK]-----------|                    |
  |                      |                      |                    |
  |                      | clearAuth()          |                    |
  |                      | - Remove memory token|                    |
  |                      | - Clear user state   |                    |
  |<--Redirect /login----|                    |                    |
```

---

## Token Expiry & Refresh

```
Timeline:
0 min    - User logs in
         - Access token issued (15 min validity)
         - Refresh token issued (7 day validity)
         - Refresh token stored as cookie

15 min   - Access token EXPIRES
         - API request returns 401

API Client:
         - Intercepts 401 response
         - Queues pending requests
         - Calls POST /auth/refresh
         - Browser auto-includes refresh cookie
         - Server validates cookie, issues new access token
         - Retries queued requests with new token
         - User doesn't notice interruption

7 days   - Refresh token EXPIRES
         - Next API request returns 401
         - Refresh fails (no valid refresh token)
         - User redirected to login
```

---

## Account Lockout System

```
Login Attempt        Status              Result
1                    ACTIVE             Allowed
2                    ACTIVE             Allowed
3                    ACTIVE             Allowed
4                    ACTIVE             Allowed
5 (failed)           LOCKED              Rejected for 30 min
...
8 (locked)           LOCKED              Rejected until cooldown
...
35 min later         ACTIVE              Cooldown expired, reset counter
                                         Next login allowed

Unlock Options:
1. Wait 30 minutes (automatic)
2. Admin runs: user.status = UserStatus.ACTIVE; db.commit()
3. Email-based unlock (not implemented yet)
```

---

## Testing Reference Commands

### Start Services with Secrets

```bash
# In PowerShell:
$env:JWT_SECRET_KEY = "my-secure-32-character-minimum-secret-key-testing"
$env:JWT_REFRESH_SECRET = "another-secure-32-character-minimum-refresh-testing"

# Then start user_service
cd services/user_service
python -m uvicorn app.main:app --reload --port 8001
```

### Register Test User

```bash
curl -X POST http://localhost:8001/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"trader@example.com","password":"SecurePass123"}'

# Response:
# {
#   "user_id": "uuid-here",
#   "email": "trader@example.com",
#   "role": "TRADER",
#   "status": "ACTIVE"
# }
```

### Login User

```bash
curl -X POST http://localhost:8001/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"trader@example.com","password":"SecurePass123"}'

# Response:
# {
#   "access_token": "eyJhbGciOiJIUzI1NiIs...",
#   "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
# }
```

### Use Access Token

```bash
export TOKEN="eyJhbGciOiJIUzI1NiIs..."

curl -H "Authorization: Bearer $TOKEN" \
  http://localhost:8001/auth/me

# Response:
# {
#   "user_id": "uuid",
#   "email": "trader@example.com",
#   "role": "TRADER"
# }
```

### Try Refresh Token (Should Fail at Gateway)

```bash
export REFRESH_TOKEN="..."

curl -H "Authorization: Bearer $REFRESH_TOKEN" \
  http://localhost:8000/auth/me

# Response: 401 Invalid or expired token
# (Gateway rejects refresh tokens)
```

### Refresh Tokens

```bash
curl -X POST http://localhost:8001/auth/refresh \
  -H "Content-Type: application/json" \
  -d '{"refresh_token":"eyJhbGciOiJIUzI1NiIs..."}'

# Response:
# {
#   "access_token": "eyJhbGciOiJIUzI1NiIs...",
#   "refresh_token": "eyJhbGciOiJIUzI1NiIs..."
# }
```

### Logout

```bash
curl -X POST http://localhost:8001/auth/logout \
  -H "Authorization: Bearer $TOKEN"

# Response: {"message": "Logged out successfully"}
```

---

## Common Issues & Solutions

### Issue: "JWT_SECRET_KEY environment variable not set"

**Cause**: Missing JWT_SECRET_KEY in environment

**Solution**:
```bash
# Set before running service
export JWT_SECRET_KEY="your-32-character-minimum-secret"

# Or add to .env file in service directory
echo 'JWT_SECRET_KEY="your-32-character-minimum-secret"' > .env
```

---

### Issue: Token Works at Login but Fails at Gateway

**Cause**: Access token sent to non-auth endpoint without proper header

**Solution**:
```bash
# Include Authorization header
curl -H "Authorization: Bearer $TOKEN" http://localhost:8000/api/data

# Include credentials for HTTP-only cookie
curl -H "Authorization: Bearer $TOKEN" \
     --cookie "refresh_token=$COOKIE" \
     http://localhost:8000/api/data
```

---

### Issue: "Account locked after failed attempts"

**Cause**: User exceeded MAX_FAILED_LOGIN_ATTEMPTS (5)

**Solution**:
1. Wait 30 minutes for automatic unlock
2. Or admin unlocks:
   ```python
   user = db.query(User).filter(User.email == "user@example.com").first()
   user.status = UserStatus.ACTIVE
   user.failed_login_attempts = 0
   db.commit()
   ```

---

### Issue: Refresh Token Doesn't Return Cookie

**Cause**: Response not setting Set-Cookie header

**Solution**: Check response in auth routes:
```python
# At end of /auth/login, add:
response.set_cookie(
    "refresh_token",
    refresh_token,
    httponly=True,
    secure=True,  # Only over HTTPS in prod
    samesite="strict",
    max_age=7*24*60*60  # 7 days
)
```

Note: Currently tokens are returned in JSON body. Cookie setting would be added in future update.

---

## Next Steps

1. **Run Integration Tests** (Phase 8)
   - Test complete login flow
   - Verify token refresh works
   - Check RBAC enforcement

2. **Security Hardening** (Phase 9)
   - Add rate limiting on /auth/login
   - Add HELMET security headers
   - Implement token cleanup cron job

3. **System Validation** (Phase 10)
   - Full platform load test
   - Cache invalidation testing
   - Audit log verification
