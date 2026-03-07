# Quick Start Guide - Phase 4-7 Implementation

## For Developers

### First Time Setup

```bash
# 1. Clone repository
git clone https://github.com/Alen-E/trader.git
cd trader

# 2. Install frontend dependencies
cd frontend_ng
npm install

# 3. Install Node version (if needed)
nvm use 18  # or higher

# 4. Set environment variables
cp .env.example .env.development
# Edit .env.development with your backend URL (default: http://localhost:9000)

# 5. Start development server
npm run dev
```

### Running Tests

```bash
# Unit and integration tests
npm run test

# With UI
npm run test:ui

# End-to-end tests (requires running frontend)
npm run test:e2e

# E2E with UI
npm run test:e2e --ui

# Type checking
npm run type-check

# Lint
npm run lint
```

### Verifying Backend Connection

```bash
# 1. Start backend services
cd infra
docker-compose -f docker-compose.yml up -d

# 2. Check gateway health
curl http://localhost:9000/health

# 3. Check frontend
# Navigate to http://localhost:3000

# 4. Try login (test credentials)
# Email: test@example.com
# Password: TestPass123!
```

### Common Issues

**Issue**: "Cannot find module '@/lib/api'"
**Fix**: Ensure TypeScript path alias is configured in tsconfig.json

**Issue**: Toast notifications not showing
**Fix**: Verify ToastProvider is in root layout.tsx

**Issue**: ML Signal Card errors
**Fix**: Ensure API endpoint accepts POST /api/strategy/signal/generate

**Issue**: Tests failing
**Fix**: Run `npm install` to ensure all dependencies are installed

## For DevOps/Infrastructure

### Production Deployment

```bash
# 1. Set environment variables
export NEXT_PUBLIC_API_URL=https://api.aitrader.com
export NODE_ENV=production

# 2. Build Docker image
docker build -t aitrader/frontend:1.0.0 .

# 3. Push to registry
docker push registry.example.com/aitrader/frontend:1.0.0

# 4. Deploy to Kubernetes
kubectl set image deployment/aitrader-frontend \
  frontend=registry.example.com/aitrader/frontend:1.0.0

# 5. Verify rollout
kubectl rollout status deployment/aitrader-frontend

# 6. Check health
curl https://aitrader.com/health
```

### Monitoring Setup

```bash
# 1. Configure Prometheus
# Edit prometheus.yml with service targets

# 2. Start monitoring stack
docker-compose -f docker-compose.monitoring.yml up -d

# 3. Access dashboards
# Grafana: http://localhost:3000
# Prometheus: http://localhost:9090
# Kibana: http://localhost:5601

# 4. Configure alerts
# Edit alertmanager.yml with alert rules
```

### Backup Verification

```bash
# 1. Verify daily backups
ls -la /backups/postgresql/db_*.sql.gz

# 2. Test restore procedure
# (in test environment)
gunzip -c /backups/postgresql/db_latest.sql.gz | psql trading_platform

# 3. Verify data integrity
SELECT COUNT(*) FROM users;
SELECT SUM(amount) FROM ledger;
```

## For QA/Testing

### Test Execution Workflow

```bash
# 1. Integration tests (5 minutes)
npm run test

# Review coverage
npm run test -- --coverage

# 2. E2E tests (10 minutes)
npm run test:e2e

# 3. Manual testing checklist
- [ ] User registration works
- [ ] Login redirects to dashboard
- [ ] Wallet page loads and displays balance
- [ ] Can execute a trade
- [ ] Trade appears in history
- [ ] Risk page shows correct metrics
- [ ] Settings page renders all tabs
- [ ] Admin panel is admin-only
- [ ] Logout clears session

# 4. Performance testing
npm run analyze  # Check bundle size
# Should be < 1MB main bundle

# 5. Accessibility testing
# Use browser DevTools > Lighthouse
# Score should be > 90
```

### Test Coverage Report

```bash
npm run test -- --coverage

# Expected coverage:
# Statements: > 80%
# Branches: > 75%
# Functions: > 80%
# Lines: > 80%
```

## Key Documentation Files

### For Implementing Custom Features
- `BACKEND_INTEGRATION_GUIDE.md` - API endpoint specifications
- `frontend_ng/lib/api.ts` - API client examples
- `frontend_ng/lib/apiHelper.ts` - Toast notification pattern

### For Deployment
- `PRODUCTION_DEPLOYMENT_GUIDE.md` - Complete deployment checklist
- Environment variables in `.env.example`
- Docker configuration in `docker-compose.yml`

### For Operations
- Health check endpoints: `GET /health` (each service)
- Monitoring metrics: Prometheus on port 9090
- Log aggregation: ELK stack for log analysis

### For Security
- `frontend_ng/lib/security.ts` - Security utilities
- `frontend_ng/middleware.ts` - Next.js security middleware
- CSP policy in security headers

## Pre-Launch Checklist

### One Week Before Launch
- [ ] All tests passing (npm run test && npm run test:e2e)
- [ ] Security audit completed (npm run audit)
- [ ] Performance testing passed (< 1 second p95 response time)
- [ ] Backup procedure tested and verified
- [ ] Monitoring alerts configured
- [ ] On-call rotation established

### Day Before Launch
- [ ] Production environment verified
- [ ] SSL/TLS certificates valid
- [ ] Database backups taken
- [ ] Load testing completed (100 concurrent users)
- [ ] Incident response plan reviewed
- [ ] Rollback procedure tested

### Launch Day
- [ ] Monitor error rates (should be < 1%)
- [ ] Monitor response times (p95 < 1 second)
- [ ] Monitor database performance
- [ ] Have rollback procedure ready
- [ ] Team on standby for 24 hours

## Post-Launch Monitoring

### First 24 Hours
```bash
# Check error rate
curl http://prometheus:9090/api/v1/query?query=rate(http_requests_total{status=~"5.."}[5m])

# Check response time
curl http://prometheus:9090/api/v1/query?query=histogram_quantile(0.95, http_request_duration_seconds_bucket)

# Check trade success rate
curl http://prometheus:9090/api/v1/query?query=rate(trades_executed_total[1m])
```

### Weekly Review
- [ ] Zero critical security incidents
- [ ] Error rate < 1%
- [ ] Uptime > 99.9%
- [ ] User sign-ups growing
- [ ] Trades executing successfully
- [ ] No database lock contention

### Monthly Maintenance
- [ ] Security patches applied
- [ ] Dependencies updated
- [ ] Database optimization
- [ ] Backup integrity verified
- [ ] Performance review and optimization
- [ ] Planning for next release

## Support Contacts

**Critical Issues** (production down):
- On-call engineer: [phone/email]
- CTO: [phone/email]

**High Priority Issues** (affecting users):
- Engineering team: team@aitrader.com
- Expected response: 15 minutes

**General Support**:
- Support portal: support.aitrader.com
- Email: support@aitrader.com
- Response time: 1 business day

## Useful Commands

```bash
# View logs
docker-compose logs -f api_gateway
kubectl logs -f deployment/aitrader-frontend

# Check service health
curl -s http://localhost:9000/health | jq .

# Database backup
pg_dump trading_platform | gzip > backup_$(date +%Y%m%d).sql.gz

# Restart service
kubectl rollout restart deployment/aitrader-frontend

# View metrics
curl http://localhost:9090/api/v1/targets

# Check SSL certificate
openssl s_client -connect aitrader.com:443 -showcerts

# Monitor database
psql trading_platform -c "SELECT * FROM pg_stat_statements LIMIT 10;"
```

---

**Last Updated**: January 2025
**Version**: 1.0
**Status**: Ready for Deployment ✅

