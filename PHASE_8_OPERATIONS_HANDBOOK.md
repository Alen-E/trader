# PHASE 8: Quick Reference Guide

## System Status & Access

### Access Points
| Service | URL | Port |
|---------|-----|------|
| Frontend | http://localhost:3000 | 3000 |
| API Gateway | http://localhost:9000 | 9000 |
| Auth Service | http://localhost:8000 | 8000 |
| User Service | http://localhost:8001 | 8001 |
| Wallet Service | http://localhost:8008 | 8008 |
| Execution Service | http://localhost:8004 | 8004 |
| Risk Service | http://localhost:8006 | 8006 |
| Strategy Service | http://localhost:8003 | 8003 |
| Audit Service | http://localhost:8010 | 8010 |
| Notification Service | http://localhost:8007 | 8007 |
| Admin Service | http://localhost:8011 | 8011 |

### Database Access
```
PostgreSQL:  localhost:5432
  User: postgres
  Password: root
  Database: trading

Redis: localhost:6379
```

## Quick Commands

### System Startup
```powershell
cd infra

# Validation before startup
./validate-phase8.ps1

# Start entire system
./start-phase8.ps1

# Check health
./start-phase8.ps1 -Health

# View logs
./start-phase8.ps1 -Logs

# Stop system
./start-phase8.ps1 -Down
```

### Testing
```powershell
# Run E2E tests
python infra/test-phase8-e2e.py

# Check single service
curl http://localhost:9000/health
```

### Docker Operations
```powershell
# View all containers
docker ps

# View logs for specific service
docker compose -f infra/docker-compose-phase8.yml logs api_gateway

# Execute command in container
docker exec postgres psql -U postgres -d trading -c "SELECT COUNT(*) FROM audit_logs"

# Rebuild without cache
docker compose -f infra/docker-compose-phase8.yml build --no-cache

# Remove everything and start fresh
docker compose -f infra/docker-compose-phase8.yml down -v
./start-phase8.ps1
```

## Key Features

### Multi-Tenant Isolation
- Every user's data is scoped by user_id
- Database queries automatically filtered
- Admin can suspend users
- Full audit trail of all actions

### Admin Monitoring
```
GET  /admin/monitor/users/active              # Active users list
GET  /admin/monitor/system/metrics            # System metrics
GET  /admin/monitor/services/health           # Service health
GET  /admin/monitor/executions/failed         # Failed trades
GET  /admin/monitor/audit/summary             # Audit summary
POST /admin/users/{user_id}/suspend           # Suspend user
POST /admin/users/{user_id}/activate          # Reactivate user
```

### Security Features
- Rate limiting: 1000 req/min per IP, 5000 req/hour per user
- Security headers: CSP, X-Frame-Options, HSTS
- Input validation: SQL injection, path traversal prevention
- CORS enforcement
- Risk enforcement: position limits, daily loss limits

### Audit Logging
All sensitive actions logged:
```
✓ Authentication (login, logout, 2FA)
✓ Trading (execution, cancellation)
✓ Strategy changes
✓ Risk parameter updates
✓ Admin actions
✓ User account changes
```

## Troubleshooting

### Service not starting
```bash
# Check if port is in use
netstat -tuln | grep 8000

# Check service logs
docker compose -f infra/docker-compose-phase8.yml logs [service-name]

# Restart single service
docker compose -f infra/docker-compose-phase8.yml restart api_gateway
```

### Database issues
```bash
# Check PostgreSQL is running
docker exec postgres pg_isready

# Connect to database
docker exec postgres psql -U postgres -d trading

# Check tables created
docker exec postgres psql -U postgres -d trading -c "\dt"

# View audit logs
docker exec postgres psql -U postgres -d trading -c "SELECT COUNT(*) FROM audit_logs"
```

### Rate limiting not working
1. Check Redis is running: `docker ps | grep redis`
2. Check rate limiter middleware is enabled
3. Monitor request headers for rate limit info

### CORS errors
1. Check CORS_ORIGINS in .env file
2. Verify frontend and API Gateway are on same network
3. Check browser console for specific CORS error

## Environment Configuration

### Critical Settings
```env
# Security
JWT_SECRET_KEY=your-secret-key-here-change-in-production
CORS_ORIGINS=http://localhost:3000,http://localhost:3001

# Database
DATABASE_URL=postgresql://postgres:root@postgres:5432/trading
REDIS_URL=redis://redis:6379

# Rate Limiting
RATE_LIMIT_REQUESTS=1000
RATE_LIMIT_WINDOW_SECONDS=60

# Admin
REQUIRE_2FA=true
```

### Optional Settings
```env
# Email notifications
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USER=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# Risk parameters
MAX_POSITION_SIZE=100000
MAX_DAILY_LOSS_PERCENT=5
MAX_LEVERAGE=10

# Audit retention
AUDIT_RETENTION_DAYS=2555
```

## Performance Monitoring

### Database Queries
```sql
-- Check active connections
SELECT count(*) FROM pg_stat_activity;

-- Check table sizes
SELECT schemaname, tablename, pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename)) 
FROM pg_tables 
ORDER BY pg_total_relation_size(schemaname||'.'||tablename) DESC;

-- Check index sizes
SELECT indexname, pg_size_pretty(pg_relation_size(indexrelid)) 
FROM pg_indexes 
ORDER BY pg_relation_size(indexrelid) DESC;

-- Check slow queries
SELECT query, mean_exec_time, calls FROM pg_stat_statements 
ORDER BY mean_exec_time DESC LIMIT 10;
```

### Redis Monitoring
```bash
# Check Redis memory
docker exec redis redis-cli INFO memory

# Check Redis keys
docker exec redis redis-cli DBSIZE

# Monitor Redis commands
docker exec redis redis-cli MONITOR

# Clear Redis cache (careful!)
docker exec redis redis-cli FLUSHALL
```

## Testing Checklist

Before production:

### Functional Testing
- [ ] User registration works
- [ ] Login/logout works
- [ ] Wallet balance displays correctly
- [ ] Trade execution works
- [ ] Trade history shows trades
- [ ] Admin can view system metrics
- [ ] Admin can suspend users
- [ ] Audit logs record actions

### Security Testing
- [ ] CORS headers present
- [ ] Security headers present
- [ ] Rate limiting blocks excessive requests
- [ ] SQL injection attempts blocked
- [ ] Unauthorized users cannot access admin endpoints
- [ ] Users cannot access other users' data

### Performance Testing
- [ ] New user registration < 500ms
- [ ] Login < 300ms
- [ ] Trade execution < 1s
- [ ] Audit log write < 100ms
- [ ] Status API < 50ms

### Load Testing
- [ ] System handles 100 concurrent users
- [ ] Database connections stable under load
- [ ] Memory usage stable over time
- [ ] No service crashes after 1 hour

## Production Checklist

Before going live, ensure:

- [ ] All tests passing
- [ ] Monitoring and alerting configured
- [ ] Database backups automated
- [ ] HTTPS/TLS enabled
- [ ] DDoS protection configured
- [ ] Log aggregation enabled
- [ ] Team trained on operations
- [ ] Runbook documented
- [ ] On-call rotation established
- [ ] Customer support process defined
