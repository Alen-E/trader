# UI Implementation Plan - Phases 1-7

**Date**: February 23, 2026  
**Status**: Phase 1 - Codebase Audit in Progress

---

## PHASE 1: FULL CODEBASE AUDIT ✅ IN PROGRESS

### Current Issues Identified

#### Docker/Infrastructure Issues
- ❌ `docker compose up -d` failing with exit code 1
- ❌ Services not starting properly
- ❌ Network configuration issues possible
- ❌ Container build failures reported in terminal history

#### Architecture Issues
1. **Frontend**
   - ✅ Exists at `services/frontend/` (app.py, index.html)
   - ⚠️ Basic implementation, not production-grade
   - ⚠️ Not a modern SPA framework
   - 🔴 Missing responsive design for mobile
   - 🔴 Missing state management

2. **API Gateway**
   - ✅ Exists at `services/api_gateway/app.py`
   - ✅ Has service registry
   - ✅ Health check endpoints
   - ⚠️ Missing request validation
   - ⚠️ Missing structured error handling
   - ⚠️ Missing idempotency keys for trades

3. **Backend Services** (13 services)
   - ✅ User Service (8000) - Auth
   - ✅ Wallet Service (8001) - Finance  
   - ✅ Data Service (8002) - Market data
   - ✅ Feature Service (8003) - Indicators
   - ✅ Strategy Service (8004) - Signals + Subscriptions
   - ✅ Execution Service (8005) - Trading
   - ✅ Risk Service (8006) - Risk management
   - ✅ Accounting Service (8008) - P&L
   - ✅ Fee Service (8009) - Fees
   - ✅ Audit Service (8010) - Logging
   - ✅ Health Service (8011) - Health checks
   - ✅ Backtest Service (8012) - Testing
   - ✅ Notification Service (8015) - Alerts
   - ⚠️ Trade limit enforcement (max 3/day) - status unknown
   - ⚠️ Subscription integration with trades - needs verification

4. **Data Layer**
   - ✅ SQLite per service (user_service.db, wallet_service.db, etc.)
   - ✅ Wallet ledger system (double-entry bookkeeping)
   - ⚠️ Need to verify atomic transactions
   - ⚠️ Need to verify no double-spend race conditions

5. **Security**
   - ✅ JWT authentication exists (user_service)
   - ✅ CORS middleware configured
   - ⚠️ No request validation (Zod/Pydantic in gateway)
   - ⚠️ Missing rate limiting
   - ⚠️ Missing Helmet security headers
   - ⚠️ No HTTP-only cookie handling

### Services That Need Fixes
1. **Execution Service** - Trade limit enforcement
2. **Subscription System** - Trade-per-day limits integration
3. **API Gateway** - Request validation, error handling
4. **Frontend** - Complete rebuild with Next.js
5. **Docker** - Fix startup issues

### Missing Integrations
- ❌ JWT HTTP-only cookie flow
- ❌ Token refresh mechanism
- ❌ Subscription tier validation on trade execution
- ❌ Idempotency for trade requests
- ❌ Retry logic for failed trades
- ❌ WebSocket for real-time updates
- ❌ Rate limiting per user/service
- ❌ Centralized error handling

---

## PHASE 2: SYSTEM ALIGNMENT FIXES

### Priority 1: Docker Issues
```bash
1. Debug docker compose up failures
2. Check service dependencies
3. Verify network configuration
4. Fix container build issues
```

### Priority 2: Backend Alignment
```python
1. Add trade_count tracking per user per day
2. Enforce MAX_TRADES_PER_DAY = 3 in execution service
3. Add subscription tier integration
4. Implement idempotency keys
5. Add structured logging
6. Verify ledger atomicity
```

### Priority 3: API Gateway Enhancement
```python
1. Add request validation (Pydantic models)
2. Add structured error responses
3. Add request logging/tracing
4. Add rate limiting middleware
5. Add idempotency check
6. Improve service discovery
```

---

## PHASE 3: PROFESSIONAL FRONTEND REBUILD

### Tech Stack
- **Framework**: Next.js 14 (App Router)
- **Language**: TypeScript
- **Styling**: Tailwind CSS + shadcn/ui
- **State**: Zustand
- **HTTP Client**: Axios with interceptors
- **Real-time**: Socket.io
- **Charts**: Recharts
- **Testing**: Vitest + Playwright

### File Structure
```
frontend/
├── app/
│   ├── layout.tsx           # Root layout
│   ├── page.tsx             # Landing page
│   ├── login/
│   │   └── page.tsx         # Login form
│   ├── register/
│   │   └── page.tsx         # Register form
│   ├── dashboard/
│   │   ├── layout.tsx       # Dashboard layout
│   │   ├── page.tsx         # Main dashboard
│   │   ├── wallet/
│   │   │   └── page.tsx     # Wallet page
│   │   ├── trade/
│   │   │   └── page.tsx     # Trade execution
│   │   ├── history/
│   │   │   └── page.tsx     # Trade history
│   │   ├── subscription/
│   │   │   └── page.tsx     # Subscription page
│   │   ├── admin/
│   │   │   └── page.tsx     # Admin panel
│   │   └── settings/
│   │       └── page.tsx     # Settings
│   └── middleware.ts        # Auth middleware
├── components/
│   ├── layout/
│   │   ├── Header.tsx
│   │   ├── Sidebar.tsx
│   │   └── Footer.tsx
│   ├── dashboard/
│   │   ├── BalanceCard.tsx
│   │   ├── TradeCard.tsx
│   │   ├── RiskCard.tsx
│   │   └── ServiceStatus.tsx
│   ├── forms/
│   │   ├── LoginForm.tsx
│   │   ├── TradeForm.tsx
│   │   └── DepositForm.tsx
│   └── ui/              # shadcn/ui components
├── lib/
│   ├── api.ts           # API client
│   ├── auth.ts          # Auth utilities
│   └── store.ts         # Zustand store
├── styles/
│   └── globals.css      # Global styles
├── types/
│   └── index.ts         # TypeScript types
└── package.json
```

---

## PHASE 4: FULL BACKEND INTEGRATION

### JWT Implementation
```typescript
// Frontend
- Store token in HTTP-only cookie via Set-Cookie header
- Auto-refresh token before expiry
- Redirect to /login on 401
- Include token in all requests
```

### API Integration
```typescript
// Each endpoint calls API Gateway at :9000/api/{service}/{path}
example:
- POST /api/user/login           → user-service:8000
- GET /api/wallet/balance        → wallet-service:8001
- POST /api/execution/trade      → execution-service:8005
```

### Error Handling
```typescript
// Global interceptor catches all errors
- 400: Validation error (display form error)
- 401: Auth error (refresh token or redirect)
- 403: Permission denied (show message)
- 429: Rate limit (show retry message)
- 500: Server error (show generic message)
```

---

## PHASE 5: ML & DATA INTEGRATION (Optional)

### If ML service exists
- Display prediction confidence
- Show signal strength
- Flag ML service if offline
- Don't block trade on ML failure

---

## PHASE 6: TESTING

### Test Scenarios
1. User registration & login
2. Deposit funds
3. Execute 1st, 2nd, 3rd trade (all pass)
4. Attempt 4th trade (blocked + error message)
5. Daily reset at midnight
6. Subscription tier upgrade
7. Risk limits enforcement
8. Ledger integrity verification
9. Double-click trade prevention
10. Service failure handling

### Load Test
- Simulate 300 concurrent users
- Simulate 2000 trades/hour
- Verify no race conditions
- Verify ledger consistency

---

## PHASE 7: PRODUCTION READINESS

### Security Checklist
- ✅ HTTPS/TLS enabled
- ✅ CORS properly restricted
- ✅ Rate limiting enabled
- ✅ Helmet headers configured
- ✅ JWT secrets secured
- ✅ Database credentials in .env
- ✅ No console logs in production
- ✅ Structured logging configured

### Ops Checklist
- ✅ Health check endpoints working
- ✅ Graceful shutdown handling
- ✅ Docker images optimized
- ✅ Docker compose working
- ✅ Environment variables documented
- ✅ Backup procedures documented
- ✅ Monitoring configured
- ✅ CI/CD pipeline ready

---

## Implementation Order

1. **FIX DOCKER** (Critical blocker)
2. **Audit Phase 1** (Document all issues)
3. **Fix Backend** (Phase 2 - alignment)
4. **Build Frontend** (Phase 3 - Next.js)
5. **Integration** (Phase 4 - connect everything)
6. **Testing** (Phase 6 - verify all works)
7. **Production** (Phase 7 - hardening)

---

## Status Tracking

- [ ] Phase 1: Audit complete
- [ ] Phase 2: Backend fixes complete
- [ ] Phase 3: Frontend rebuilt
- [ ] Phase 4: Integration complete
- [ ] Phase 5: ML integration (optional)
- [ ] Phase 6: All tests passing
- [ ] Phase 7: Production ready

**Next Action**: Fix Docker startup issues, then continue with phases
