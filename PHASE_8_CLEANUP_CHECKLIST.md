# PHASE 8 CLEANUP CHECKLIST

## Overview

Phase 8 infrastructure consolidation is **COMPLETE**. The following steps ensure the legacy system is properly removed.

**⚠️ IMPORTANT**: Backup before deleting!

---

## Files to DELETE

### 1. Legacy docker-compose.yml (Root Level)

**Location**: `c:\Users\HP\Desktop\x\ai_trader2\docker-compose.yml`

**Reason**: Replaced by `infra/docker-compose.yml` (updated version)

**Backup Command**:
```bash
cd c:\Users\HP\Desktop\x\ai_trader2
copy docker-compose.yml docker-compose.yml.backup
```

**Delete Command**:
```bash
cd c:\Users\HP\Desktop\x\ai_trader2
del docker-compose.yml
```

**Verification**:
```bash
# Should NOT exist
dir docker-compose.yml
# Expected: File not found
```

---

### 2. Legacy docker/ Directory

**Location**: `c:\Users\HP\Desktop\x\ai_trader2\docker\`

**Contains**:
- `docker/base/Dockerfile` - Old base image (per-service Dockerfiles now standard)
- `docker/services/` - Old service configs (consolidated into services/)

**Reason**: All functionality moved to individual service Dockerfiles

**Backup Command**:
```bash
cd c:\Users\HP\Desktop\x\ai_trader2
xcopy docker docker.backup /E /I
```

**Delete Command (PowerShell)**:
```powershell
cd c:\Users\HP\Desktop\x\ai_trader2
Remove-Item -Path docker -Recurse -Force
```

**Delete Command (CMD)**:
```cmd
cd c:\Users\HP\Desktop\x\ai_trader2
rmdir /S /Q docker
```

**Verification**:
```bash
# Should NOT exist
dir docker
# Expected: The system cannot find the file specified
```

---

## Files to KEEP

### ✅ New Phase 8 Files

**Location**: `infra/`

```
✅ infra/docker-compose.yml        # KEEP - Authoritative config
✅ infra/.env                       # KEEP - Runtime config
✅ infra/.env.example               # KEEP - Template
✅ infra/README.md                  # KEEP - Infrastructure guide
```

**Never delete these!**

### ✅ Service Dockerfiles

**Location**: `services/*/Dockerfile`

```
✅ services/user_service/Dockerfile
✅ services/wallet_service/Dockerfile
✅ services/data_service/Dockerfile
✅ services/feature_service/Dockerfile
✅ services/strategy_service/Dockerfile
✅ services/execution_service/Dockerfile
✅ services/risk_service/Dockerfile
✅ services/dashboard_service/Dockerfile
✅ services/accounting_service/Dockerfile
✅ services/fee_service/Dockerfile
✅ services/audit_service/Dockerfile
✅ services/health_service/Dockerfile
✅ services/backtest_service/Dockerfile
✅ services/notification_service/Dockerfile
```

**Never delete these!**

### ✅ Frontend Dockerfile

**Location**: `frontend/Dockerfile`

**Never delete this!**

### ✅ Documentation

```
✅ PHASE_8_INFRASTRUCTURE_COMPLETE.md    # KEEP - Comprehensive guide
✅ PHASE_8_QUICK_REFERENCE.md            # KEEP - Quick start
✅ PHASE_8_COMPLETION_SUMMARY.md         # KEEP - This summary
✅ PHASE_8_CLEANUP_CHECKLIST.md          # KEEP - This checklist
```

---

## Step-by-Step Cleanup

### Step 1: Backup Everything

```bash
cd c:\Users\HP\Desktop\x\ai_trader2

# Backup root docker-compose.yml
copy docker-compose.yml docker-compose.yml.backup

# Backup legacy docker/ directory
xcopy docker docker.backup /E /I
```

**Verify backups exist**:
```bash
dir docker-compose.yml.backup
dir docker.backup
```

### Step 2: Verify New System Ready

```bash
# Verify infra/docker-compose.yml exists
dir infra\docker-compose.yml
# Expected: File exists

# Verify infra/.env exists
dir infra\.env
# Expected: File exists

# Count services in new docker-compose.yml
# Should show 16 services (15 backend + 1 frontend)
```

### Step 3: Test New System (CRITICAL!)

```bash
# Start with new configuration
docker compose -f infra/docker-compose.yml up --build

# Wait 2-3 minutes for all services...

# In separate terminal, verify all healthy:
docker compose -f infra/docker-compose.yml ps

# Check frontend
curl http://localhost:3000/

# Check some services
curl http://localhost:8000/health    # User Service
curl http://localhost:8007/health    # Dashboard Service
curl http://localhost:8004/health    # Strategy Service

# All should return HTTP 200 with healthy status
```

**If any issues**, STOP and investigate before cleanup!

### Step 4: Stop Current System

```bash
# Stop without deleting data
docker compose -f infra/docker-compose.yml down
```

### Step 5: Delete Legacy Files

```bash
cd c:\Users\HP\Desktop\x\ai_trader2

# Delete root level docker-compose.yml
del docker-compose.yml

# Delete legacy docker/ directory
rmdir /S /Q docker

# Verify deleted
dir docker-compose.yml   # Should show: File not found
dir docker               # Should show: Directory not found
```

### Step 6: Verify Clean State

```bash
# Verify new files are in place
dir infra\docker-compose.yml
dir infra\.env
dir frontend\Dockerfile

# Verify old files are gone
dir docker-compose.yml  # Should fail
dir docker              # Should fail

# List directory to confirm
dir | findstr docker
# Should return: (nothing, unless docker.backup exists)
```

### Step 7: Restart with New System

```bash
# Full test with fresh start
docker compose -f infra/docker-compose.yml down -v
docker compose -f infra/docker-compose.yml up --build

# Monitor startup
docker compose -f infra/docker-compose.yml logs -f
```

### Step 8: Final Verification

```bash
# All services healthy?
docker compose -f infra/docker-compose.yml ps

# Frontend works?
curl http://localhost:3000/

# Backend services respond?
foreach ($port in 8000, 8001, 8002, 8003, 8004, 8005, 8006, 8007, 8008, 8009, 8010, 8011, 8012, 8015) {
  $response = curl "http://localhost:$port/health" -s
  Write-Host "Port $port: OK"
}

# Test marketplace (Phase 7)
curl http://localhost:8004/marketplace/browse

# All should pass
```

---

## Cleanup Commands Summary

### One-Line Approach (After Testing)

```bash
# From project root
cd c:\Users\HP\Desktop\x\ai_trader2 && \
copy docker-compose.yml docker-compose.yml.backup && \
xcopy docker docker.backup /E /I /Q && \
del docker-compose.yml && \
rmdir /S /Q docker && \
echo "✓ Cleanup complete"
```

### Safe Approach (Step-by-Step)

```bash
# 1. Backup
copy docker-compose.yml docker-compose.yml.backup
xcopy docker docker.backup /E /I /Q
echo "✓ Backups created"

# 2. Test new system works
docker compose -f infra/docker-compose.yml up --build
# ... verify UI and services ...
docker compose -f infra/docker-compose.yml down
echo "✓ New system tested"

# 3. Delete legacy
del docker-compose.yml
rmdir /S /Q docker
echo "✓ Legacy files deleted"

# 4. Verify
dir docker-compose.yml || echo "✓ docker-compose.yml removed"
dir docker || echo "✓ docker/ removed"
dir infra\docker-compose.yml && echo "✓ infra/docker-compose.yml exists"
```

---

## Rollback Plan (If Issues)

**If something goes wrong:**

```bash
# Restore from backups
copy docker-compose.yml.backup docker-compose.yml
xcopy docker.backup docker /E /I /Q /Y

# Delete backups
del docker-compose.yml.backup
rmdir /S /Q docker.backup

echo "✓ Restored from backup"
```

---

## Safety Checklist

Before deleting, verify:

- [ ] `infra/docker-compose.yml` exists and is valid
- [ ] `infra/.env` exists and has all needed config
- [ ] `frontend/Dockerfile` exists
- [ ] All service Dockerfiles exist in `services/*/Dockerfile`
- [ ] Backups created (`docker-compose.yml.backup`, `docker.backup/`)
- [ ] New system tested successfully with `docker compose -f infra/docker-compose.yml up`
- [ ] All services started healthy (waited 2-3 minutes)
- [ ] Frontend accessible at http://localhost:3000
- [ ] Backend services responding to health checks
- [ ] No active containers using legacy docker/ or root docker-compose.yml

**All checklist items must be ✓ before proceeding!**

---

## Troubleshooting Cleanup

### "file not found" when trying to delete?

```bash
# File doesn't exist - already deleted
echo "✓ File already deleted"
```

### Services won't stop?

```bash
# Force stop
docker compose -f infra/docker-compose.yml down -v --remove-orphans

# Or stop everything
docker stop $(docker ps -q)
docker rm $(docker ps -aq)
```

### Can't delete docker/ directory?

```bash
# Check if files are open/locked
dir /A docker

# Kill any processes using it
tasklist | findstr docker
# Kill processes if needed
taskkill /PID <pid> /F

# Try delete again
rmdir /S /Q docker
```

### Backup too large?

```bash
# Delete old backups after verification
del docker-compose.yml.backup
rmdir /S /Q docker.backup
```

---

## Post-Cleanup Verification

After cleanup, verify the new system is complete:

```bash
# Directory structure should be:
dir infra/
# Should show:
#   docker-compose.yml
#   .env
#   .env.example
#   README.md
#   (data/ directory - created at runtime)

# Individual services should have Dockerfiles:
dir services/*/Dockerfile
# Should show 14 results (one per service)

# Frontend should have Dockerfile:
dir frontend/Dockerfile
# Should show 1 result

# Root should NOT have:
dir docker-compose.yml    # Should fail: "File not found"
dir docker                # Should fail: "Directory not found"
```

---

## Final Checklist

After cleanup is complete:

- [ ] `docker-compose.yml` (root) deleted
- [ ] `docker/` directory deleted
- [ ] `docker-compose.yml.backup` deleted (optional - keep for safety)
- [ ] `docker.backup/` deleted (optional - keep for safety)
- [ ] `infra/docker-compose.yml` exists and is authoritative
- [ ] `infra/.env` exists with configuration
- [ ] `infra/README.md` exists with documentation
- [ ] `frontend/Dockerfile` exists and ready
- [ ] All `services/*/Dockerfile` exist and ready
- [ ] New system successfully tested: `docker compose -f infra/docker-compose.yml up`
- [ ] All 16 services starting healthy
- [ ] Frontend accessible at http://localhost:3000
- [ ] Documentation updated references removed old docker/

**✅ PHASE 8 CLEANUP COMPLETE**

---

## Command Reference

### View Directory Before Cleanup

```bash
cd c:\Users\HP\Desktop\x\ai_trader2
dir
# Should show: docker/, docker-compose.yml, infra/, services/, frontend/, ...
```

### View Directory After Cleanup

```bash
cd c:\Users\HP\Desktop\x\ai_trader2
dir
# Should show: infra/, services/, frontend/, ... (NO docker/ or docker-compose.yml)
```

### Verify Backups

```bash
cd c:\Users\HP\Desktop\x\ai_trader2.backup
dir docker-compose.yml.backup
dir docker.backup\
```

### Start Fresh After Cleanup

```bash
cd c:\Users\HP\Desktop\x\ai_trader2
docker compose -f infra/docker-compose.yml up --build
```

---

**IMPORTANT**: Do NOT delete files until you have thoroughly tested the new system!

**Questions?** See PHASE_8_INFRASTRUCTURE_COMPLETE.md for detailed documentation.

---

**Phase 8 Cleanup Checklist**  
Version: 1.0  
Last Updated: 2024
