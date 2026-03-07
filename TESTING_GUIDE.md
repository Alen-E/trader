# Multi-User SaaS Implementation - Testing Guide

## Quick Start Testing (5 minutes)

### 1. Verify Backend Services Running
```bash
# Check all services are healthy
docker-compose ps

# Expected output: All services with status "Up"
# Services: user-service, data-service, feature-service, 
#           strategy-service, execution-service, backtest-service, redis
```

### 2. Test Frontend is Running
```bash
# If not already started:
cd frontend_ng
npm run dev

# Visit: http://localhost:3000
# Expected: Login page appears
```

### 3. Create Test Accounts

**Open browser and navigate to:** `http://localhost:3000/register`

**Account 1 - Trader:**
- Email: `trader1@example.com`
- Password: `TraderPass123!`
- Click Register → Should redirect to /dashboard

**Account 2 - Trader:**
- Email: `trader2@example.com`  
- Password: `TraderPass123!`
- Click Register → Should redirect to /dashboard

---

## Detailed Testing Scenarios

### Test 1: User Registration & Validation

**Objective:** Verify registration validation works

**Steps:**
1. Visit http://localhost:3000/register
2. Try registering with invalid email: `notanemail`
   - Expected: Error message about email format
3. Try registering with weak password: `weak`
   - Expected: Error message about password strength
4. Try registering with valid credentials
   - Email: `test1_<timestamp>@example.com`
   - Password: `ValidPassword123!`
   - Expected: Success and redirect to /dashboard

---

### Test 2: Login & Logout

**Objective:** Verify login/logout functionality

**Steps:**
1. Create account (from Test 1)
2. Click Logout in top right
   - Expected: Redirected to login page
3. Login with same credentials
   - Expected: Redirected to /dashboard
4. Frontend shows your email in navigation
   - Expected: Shows email of logged-in user

---

### Test 3: Token Auto-Refresh

**Objective:** Verify token expires and auto-refreshes

**Note:** Tokens expire in 15 minutes in development

**Manual Test (Using Browser DevTools):**
1. Login normally
2. Open DevTools → Application → Local Storage
   - Check: `auth_token` exists
   - Check: `refresh_token` exists
3. Make API request from dashboard
   - Check: Request succeeds with Authorization header
4. Wait 15+ minutes (or simulate token expiration)
   - Frontend should automatically refresh token
   - API requests should continue working

---

### Test 4: Multi-Tenant Data Isolation

**Objective:** Verify traders cannot see each other's data

**Steps:**
1. Create 2 trader accounts:
   - Trader A: `traderA@example.com` / `Password123!`
   - Trader B: `traderB@example.com` / `Password123!`

2. Login as Trader A
   - Go to /dashboard/history
   - Check: Shows only Trader A's history (should be empty if new account)

3. Execute a sample trade (if available)
   - Record trade details

4. Logout and login as Trader B
   - Go to /dashboard/history
   - Verify: Trader B's history is empty
   - Verify: Cannot see Trader A's trade

**Expected:** Each trader sees only their own data

---

### Test 5: Role-Based Navigation

**Objective:** Verify Admin and Trader see different dashboard options

**Steps:**
1. Login as regular trader (trader1@example.com)
   - Check Navigation menu

**In Trader Dashboard:**
- ✓ Dashboard
- ✓ Trading
- ✓ Strategies
- ✓ History
- ✓ Settings
- ✗ NO "Users" option
- ✗ NO "Risk Management" option
- ✗ NO "Admin Dashboard" option

**Expected:** Trader sees only trading-related options

---

### Test 6: Protected Routes

**Objective:** Verify unauthenticated users cannot access protected pages

**Steps:**
1. Clear localStorage: `localStorage.clear()`
2. Try to access: `http://localhost:3000/dashboard`
   - Expected: Redirected to /login

3. Try to access: `http://localhost:3000/dashboard/admin`
   - Expected: Redirected to /login or access denied

**Expected:** All protected routes redirect to login if not authenticated

---

### Test 7: Rate Limiting

**Objective:** Verify login endpoint is rate limited

**Using curl from terminal:**

```bash
# Attempt 15 rapid login requests
for i in {1..15}; do
  curl -X POST http://localhost:9000/api/auth/login \
    -H "Content-Type: application/json" \
    -d '{"email":"wrong@example.com","password":"wrong"}' \
    -w "\nStatus: %{http_code}\n"
done
```

**Expected Behavior:**
- First 10 requests: 401 (Invalid credentials)
- Request 11+: 429 (Too Many Requests)
- After 60 seconds: Can login again

---

### Test 8: API Error Messages

**Objective:** Verify sensitive data is not exposed in error messages

**Steps:**
1. Try invalid login:
   ```bash
   curl -X POST http://localhost:9000/api/auth/login \
     -H "Content-Type: application/json" \
     -d '{"email":"a@b.c","password":"MyPassword123!"}'
   ```
   - Check response does NOT contain: "MyPassword123!"
   - Check response message is generic: "Invalid credentials"

2. Try accessing authorization header without token:
   ```bash
   curl http://localhost:9000/api/auth/me
   ```
   - Check response: 401 error (not 500 or stack trace)

**Expected:** No passwords or internal errors exposed

---

### Test 9: Security Headers

**Objective:** Verify security headers are sent

**Using curl:**
```bash
curl -i http://localhost:9000/health | grep -E "Strict-Transport|X-Frame|X-XSS"
```

**Expected Headers Present:**
- `Strict-Transport-Security: max-age=31536000`
- `X-Frame-Options: DENY`
- `X-XSS-Protection: 1; mode=block`
- `X-Content-Type-Options: nosniff`
- `Content-Security-Policy: ...`

---

### Test 10: Refresh Token Flow

**Objective:** Verify refresh token works correctly

**Using curl:**
```bash
# Step 1: Login to get tokens
LOGIN_RESPONSE=$(curl -s -X POST http://localhost:9000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"trader1@example.com","password":"TraderPass123!"}')

# Extract tokens (requires jq)
ACCESS_TOKEN=$(echo $LOGIN_RESPONSE | jq -r '.access_token')
REFRESH_TOKEN=$(echo $LOGIN_RESPONSE | jq -r '.refresh_token')

echo "Access Token: $ACCESS_TOKEN"
echo "Refresh Token: $REFRESH_TOKEN"

# Step 2: Use refresh token to get new tokens
curl -X POST http://localhost:9000/api/auth/refresh \
  -H "Content-Type: application/json" \
  -d "{\"refresh_token\":\"$REFRESH_TOKEN\"}"

# Expected: New access_token and refresh_token returned
```

---

## API Testing with Postman/Insomnia

### Import Collection

1. **Create new request in Postman/Insomnia**

2. **POST /api/auth/register**
   - URL: `http://localhost:9000/api/auth/register`
   - Method: POST
   - Body (JSON):
   ```json
   {
     "email": "test@example.com",
     "password": "Password123!"
   }
   ```
   - Click Send
   - Expected: 200 OK with access_token and refresh_token

3. **POST /api/auth/login**
   - URL: `http://localhost:9000/api/auth/login`
   - Method: POST
   - Body (JSON):
   ```json
   {
     "email": "test@example.com",
     "password": "Password123!"
   }
   ```
   - Click Send
   - Expected: 200 OK with tokens

4. **GET /api/auth/me**
   - URL: `http://localhost:9000/api/auth/me`
   - Method: GET
   - Headers: `Authorization: Bearer <access_token from login>`
   - Click Send
   - Expected: 200 OK with user profile

5. **POST /api/auth/refresh**
   - URL: `http://localhost:9000/api/auth/refresh`
   - Method: POST
   - Body (JSON):
   ```json
   {
     "refresh_token": "<refresh_token from login>"
   }
   ```
   - Click Send
   - Expected: 200 OK with new tokens

---

## Automated Testing

### Run Integration Test Suite

```bash
cd /path/to/ai_trader2

# Run all integration tests
python tests/integration_auth_tests.py

# Expected output:
# ============================================================
# Running TestAuthFlow
# ============================================================
# ✓ test_trader_registration_and_login
# ✓ test_invalid_login_credentials
# ✓ test_registration_validation
# ...
# ============================================================
# Results: 40 passed, 0 failed
# ============================================================
```

---

## Troubleshooting Common Issues

### Issue: "Cannot register - API returns 500"
**Solution:** 
1. Check user_service is running: `docker-compose ps`
2. Check user_service logs: `docker-compose logs user-service`
3. Ensure database is initialized: `docker-compose restart user-service`

### Issue: "Token endpoint returns 401 always"
**Solution:**
1. Verify JWT_SECRET is set correctly
2. Check environment variables: `docker-compose config | grep JWT`
3. Restart API gateway: `docker-compose restart api-gateway`

### Issue: "Frontend cannot connect to API"
**Solution:**
1. Verify API Gateway is running: `docker-compose ps api-gateway`
2. Check NEXT_PUBLIC_API_URL in frontend .env.local: `cat frontend_ng/.env.local`
3. Ensure frontend can reach localhost:9000: `curl localhost:9000/health`

### Issue: "Rate limiting not working"
**Solution:**
1. Rate limiting uses in-memory store (not persistent)
2. For testing, use enough requests to exceed limit (10 requests to login endpoint)
3. Wait 60 seconds before retesting

---

## Performance Testing

### Test API Response Times

```bash
# Test login API response time
time curl -X POST http://localhost:9000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"Password123!"}'

# Expected: < 200ms response time
```

### Test Frontend Load Time

```bash
# Test frontend page load
curl -w "@curl-format.txt" -o /dev/null -s http://localhost:3000

# Expected: < 2000ms total time
```

---

## Sign-Off Checklist

After running all tests, verify:

- [ ] User registration works
- [ ] User login works
- [ ] Token refresh works
- [ ] Multi-tenant isolation verified
- [ ] Role-based navigation correct
- [ ] Protected routes redirect properly
- [ ] Rate limiting works
- [ ] No sensitive data in errors
- [ ] Security headers present
- [ ] Integration tests pass
- [ ] API response times acceptable

---

## Support

If you encounter issues:

1. Check logs: `docker-compose logs -f`
2. Verify services running: `docker-compose ps`
3. Test manually: `curl http://localhost:9000/health`
4. Check frontend console: DevTools → Console tab
5. Review code: Look at implementation files in relevant services

---

**Ready to test the system!** 🚀
