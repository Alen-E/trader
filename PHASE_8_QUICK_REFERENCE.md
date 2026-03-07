# PHASE 8 Quick Reference - Multi-Device Session Management

## Files Modified/Created

| File | Lines | Status | Purpose |
|------|-------|--------|---------|
| `app/routes/auth.py` | +90 | ✅ Modified | Enhanced login with device tracking |
| `app/routes/auth_sessions.py` | 290 | ✅ Created | Session management endpoints |
| `app/auth/device_fingerprint.py` | 476 | ✅ Created | Device fingerprinting + session logic |
| `app/models/user.py` | +100 | ✅ Modified | Added UserDevice, UserSession, SuspiciousLoginAttempt |
| `app/models/__init__.py` | +5 | ✅ Modified | Exported new models |
| `app/schemas/user.py` | +40 | ✅ Modified | Added session response schemas |
| `app/routes/__init__.py` | +2 | ✅ Modified | Registered auth_sessions router |

## New Endpoints

### Session Enumeration
```
GET /auth/sessions
Authorization: Bearer {access_token}
```

### Remote Logout
```
DELETE /auth/sessions/{session_id}
Authorization: Bearer {access_token}
```

### Password Change (Invalidates All Sessions)
```
POST /auth/change-password
Authorization: Bearer {access_token}
Content-Type: application/json
{"old_password": "current", "new_password": "NewPass123"}
```

### Trust Device
```
POST /auth/trust-device
Authorization: Bearer {access_token}
```

### Confirm Suspicious Login
```
POST /auth/confirm-suspicious-login/{suspicious_login_id}
Authorization: Bearer {access_token}
```

## Quick Test

```bash
python test_multi_device_auth.py
```

## Environment Setup

```bash
export JWT_SECRET_KEY="your-32-char-minimum-secret-key"
export JWT_REFRESH_SECRET="your-32-char-minimum-refresh-secret"
cd services/user_service
python -m uvicorn app.main:app --reload --port 8001
```

## Test Multi-Device Flow

```bash
# 1. Register
curl -X POST http://localhost:8001/auth/register \
  -d '{"email":"test@example.com","password":"SecurePass123"}'

# 2. Login Device 1
curl -X POST http://localhost:8001/auth/login \
  -H "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64)" \
  -d '{"email":"test@example.com","password":"SecurePass123"}'

# 3. Get Sessions
curl -H "Authorization: Bearer $TOKEN1" \
  http://localhost:8001/auth/sessions

# 4. Change Password (Invalidates all)
curl -X POST http://localhost:8001/auth/change-password \
  -H "Authorization: Bearer $TOKEN1" \
  -d '{"old_password":"SecurePass123","new_password":"NewPass456"}'

# 5. Old token fails
curl -H "Authorization: Bearer $TOKEN1" \
  http://localhost:8001/auth/sessions
# Returns 401
```

## Database Queries

### Check Device Fingerprints
```sql
SELECT device_id, device_name, device_hash, browser_name, 
       os_name, last_login_at
FROM user_devices
WHERE user_id = 'target-user-id'
ORDER BY last_login_at DESC;
```

### Check Active Sessions
```sql
SELECT s.session_id, d.device_name, s.ip_address, 
       s.country_name, s.is_active, s.expires_at
FROM user_sessions s
JOIN user_devices d ON s.device_id = d.device_id
WHERE s.user_id = 'target-user-id' AND s.is_active = 1
ORDER BY s.created_at DESC;
```

### Check Suspicious Logins
```sql
SELECT detection_reason, severity, country_name,
       is_resolved, created_at
FROM suspicious_login_attempts
WHERE user_id = 'target-user-id'
ORDER BY created_at DESC
LIMIT 10;
```

## Key Constants

```python
MAX_ACTIVE_SESSIONS = 3        # Concurrent sessions per user
SESSION_DURATION_DAYS = 7      # Session lifetime
IMPOSSIBLE_TRAVEL_HOURS = 7    # Hours for impossible travel detection
```

## Status

✅ Integration Complete - Ready for Testing
- 3 new database models
- 2 new modules
- 5 new endpoints
- 100% backward compatible

---

Previous content preserved below:

## One-Liner Startup

```bash
docker compose -f infra/docker-compose.yml up --build
```

Wait 2-3 minutes, then open: **http://localhost:3000**

---

## Services at a Glance

| Port | Service | Status | 
|------|---------|--------|
| 8000 | User Service | ✓ Running |
| 8001 | Wallet Service | ✓ Running |
| 8002 | Data Service | ✓ Running |
| 8003 | Feature Service | ✓ Running |
| 8004 | Strategy Service + Marketplace | ✓ Running |
| 8005 | Execution Service | ✓ Running |
| 8006 | Risk Service | ✓ Running |
| 8007 | Dashboard Service | ✓ Running |
| 8008 | Accounting Service | ✓ Running |
| 8009 | Fee Service | ✓ Running |
| 8010 | Audit Service | ✓ Running |
| 8011 | Health Service | ✓ Running |
| 8012 | Backtest Service | ✓ Running |
| 8015 | Notification Service | ✓ Running |
| 3000 | Frontend (Next.js) | ✓ Running |

---

## Essential Commands

```bash
# Start
docker compose -f infra/docker-compose.yml up --build

# Stop (preserve data)
docker compose -f infra/docker-compose.yml down

# Logs
docker compose -f infra/docker-compose.yml logs -f

# Status
docker compose -f infra/docker-compose.yml ps

# Shell into a service
docker compose -f infra/docker-compose.yml exec user_service /bin/sh

# Health check all services
for p in 8000 8001 8002 8003 8004 8005 8006 8007 8008 8009 8010 8011 8012 8015; do
  echo "Port $p: $(curl -s http://localhost:$p/health | jq -r .status)"
done

# Full reset (DELETE DATA)
docker compose -f infra/docker-compose.yml down -v && \
docker compose -f infra/docker-compose.yml up --build
```

---

## Verify Everything Works

### 1️⃣ Frontend Accessible
```bash
curl http://localhost:3000/
# Should return HTML (login page)
```

### 2️⃣ All Services Healthy
```bash
curl http://localhost:8000/health  # User
curl http://localhost:8007/health  # Dashboard
curl http://localhost:8004/health  # Strategy + Marketplace
```

### 3️⃣ Service-to-Service Communication
```bash
docker compose -f infra/docker-compose.yml exec \
  strategy_service \
  curl http://user_service:8000/health
```

---

## Configuration

**Location**: `infra/.env`

**Key Variables**:
```bash
ENV=production
JWT_SECRET_KEY=your-secret-key-change-in-production
NEXT_PUBLIC_API_URL=http://dashboard_service:8007
```

**Override for Development**:
```bash
cat > infra/.env.local << EOF
ENV=development
LOG_LEVEL=DEBUG
DEBUG=true
EOF

docker compose -f infra/docker-compose.yml --env-file infra/.env.local up --build
```

---

## Files Changed in Phase 8

| File | Change | Impact |
|------|--------|--------|
| `infra/docker-compose.yml` | ✅ CREATED (new consolidated version) | All 15 services + frontend |
| `infra/.env` | ✅ UPDATED | Centralized all env vars |
| `frontend/Dockerfile` | ✅ CREATED | Frontend containerization |
| `docker-compose.yml` (root) | ⏳ TO DELETE | Legacy, replaced by infra/ |
| `docker/` | ⏳ TO DELETE | Legacy directory, completely obsolete |

---

## Troubleshooting

### Services Won't Start?
```bash
docker compose -f infra/docker-compose.yml logs
# Look for error messages, check disk space, verify ports free
```

### Port Already in Use?
```bash
# Stop existing services
docker compose -f infra/docker-compose.yml down

# Or kill specific process
lsof -i :8000 | grep -v PID | awk '{print $2}' | xargs kill -9
```

### Corrupt Database?
```bash
# Complete reset (⚠️ DELETES ALL DATA)
docker compose -f infra/docker-compose.yml down -v
docker compose -f infra/docker-compose.yml up --build
```

### Specific Service Failing?
```bash
# Rebuild just that service
docker compose -f infra/docker-compose.yml up -d --build user_service
docker compose -f infra/docker-compose.yml logs -f user_service
```

---

## Network Details

- **Network Name**: `trading_net`
- **Type**: Docker bridge
- **Subnet**: 172.20.0.0/16
- **Internal DNS**: Use container names (e.g., `http://user_service:8000`)
- **External Access**: Use `localhost:<port>` from host machine

---

## What's Phase 8?

✅ **Infrastructure Consolidation**
- Unified docker-compose.yml (all services in one place)
- Centralized environment variables
- Removed legacy docker/ directory references
- Added frontend containerization
- Production-ready setup

**Result**: Single command deploys entire platform

```bash
docker compose -f infra/docker-compose.yml up --build
```

---

## Architecture Overview

```
Frontend (3000)
    ↓
Dashboard Service (8007)
    ↓ ← ← ← ← ←
User (8000), Wallet (8001), Strategy (8004)
    ↓
Execution (8005) + Risk (8006)
    ↓
Accounting (8008), Fee (8009)
    ↓
Audit (8010), Health (8011), Notifications (8015)
    +
Data (8002) → Feature (8003) → Strategy (8004) → Backtest (8012)
```

All services in Docker network: **trading_net (172.20.0.0/16)**

---

## FAQ

**Q: Do I need to install Docker?**
A: Yes. Install Docker Desktop for Windows from docker.com

**Q: How long to start everything?**
A: 2-3 minutes for first build, ~30 seconds for subsequent starts

**Q: Where are my databases stored?**
A: SQLite files in Docker volume `trading_data` (persists across restarts)

**Q: Can I scale services?**
A: Yes, but most are stateful. Ensure no conflicts in port mappings.

**Q: How do I backup data?**
A: `docker run -v trading_data:/data alpine tar czf backup.tar.gz /data`

**Q: What happened to the old docker/ directory?**
A: It's obsolete. All functionality moved to `infra/docker-compose.yml`

**Q: Is this production-ready?**
A: After changing JWT_SECRET_KEY and external logging setup, yes.

---

**For Full Documentation**: See `PHASE_8_INFRASTRUCTURE_COMPLETE.md`
