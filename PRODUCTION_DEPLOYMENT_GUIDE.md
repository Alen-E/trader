# Production Environment Configuration

## Overview

This guide provides comprehensive configuration for deploying the AI Trading Platform to production.

## Environment Variables

### Frontend (.env.production)

```bash
# API Configuration
NEXT_PUBLIC_API_URL=https://api.aitrader.com
NEXT_PUBLIC_API_TIMEOUT=30000

# App Configuration
NEXT_PUBLIC_APP_NAME=AI Trader
NEXT_PUBLIC_APP_VERSION=1.0.0
NEXT_PUBLIC_ENV=production

# Feature Flags
NEXT_PUBLIC_ENABLE_ANALYTICS=true
NEXT_PUBLIC_ENABLE_ERROR_TRACKING=true
NEXT_PUBLIC_ENABLE_DEBUG=false

# Security
NEXT_PUBLIC_ENABLE_CSP=true
NEXT_PUBLIC_SENTRY_DSN=https://your-sentry-key@sentry.io/project-id
```

### Backend Services (.env files)

#### API Gateway Environment

```bash
# Service
SERVICE_NAME=api_gateway
SERVICE_PORT=9000
SERVICE_HOST=0.0.0.0
ENV=production

# Security
JWT_SECRET_KEY=<generate-strong-random-key>
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24
JWT_REFRESH_EXPIRATION_DAYS=30

# CORS
CORS_ALLOWED_ORIGINS=https://aitrader.com,https://www.aitrader.com
CORS_ALLOW_CREDENTIALS=true

# Rate Limiting
RATE_LIMIT_REQUESTS_PER_MINUTE=100
RATE_LIMIT_BURST_SIZE=50

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json
SENTRY_DSN=https://your-sentry-key@sentry.io/project-id

# Database
DATABASE_URL=postgresql://user:password@db.aitrader.com/trading_platform
DATABASE_POOL_SIZE=20
DATABASE_POOL_TIMEOUT=10

# Monitoring
PROMETHEUS_METRICS_ENABLED=true
PROMETHEUS_PORT=9090
DATADOG_ENABLED=true
DATADOG_API_KEY=<your-datadog-key>

# Cache
REDIS_URL=redis://cache.aitrader.com:6379
REDIS_DB=0
CACHE_TTL_SECONDS=3600
```

#### User Service Environment

```bash
SERVICE_NAME=user_service
SERVICE_PORT=8000
USER_PASSWORD_MIN_LENGTH=12
USER_PASSWORD_REQUIRE_SPECIAL_CHARS=true
USER_EMAIL_VERIFICATION_REQUIRED=true
USER_2FA_ENABLED=true
DATABASE_URL=postgresql://user:password@db.aitrader.com/user_service
```

#### Wallet Service Environment

```bash
SERVICE_NAME=wallet_service
SERVICE_PORT=8001
WALLET_MAX_TRANSACTION_AMOUNT=1000000
WALLET_DAILY_WITHDRAWAL_LIMIT=50000
WALLET_LEDGER_VERIFICATION_ENABLED=true
DATABASE_URL=postgresql://user:password@db.aitrader.com/wallet_service
```

#### Execution Service Environment

```bash
SERVICE_NAME=execution_service
SERVICE_PORT=8005
EXECUTION_MAX_TRADES_PER_DAY_FREE=1
EXECUTION_MAX_TRADES_PER_DAY_PRO=10
EXECUTION_MAX_TRADES_PER_DAY_PREMIUM=100
EXECUTION_IDEMPOTENCY_CACHE_TTL=3600
EXECUTION_POSITION_SIZE_LIMIT_PERCENT=10
DATABASE_URL=postgresql://user:password@db.aitrader.com/execution_service
```

## Database Configuration

### PostgreSQL Setup

```bash
# Create database
createdb trading_platform

# Create dedicated users for services
psql trading_platform -c "CREATE USER user_service WITH PASSWORD '<strong-password>';"
psql trading_platform -c "CREATE USER wallet_service WITH PASSWORD '<strong-password>';"
psql trading_platform -c "CREATE USER execution_service WITH PASSWORD '<strong-password>';"

# Grant permissions
psql trading_platform -c "GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO user_service;"
psql trading_platform -c "GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO wallet_service;"
psql trading_platform -c "GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA public TO execution_service;"

# Run migrations
alembic upgrade head
```

## SSL/TLS Configuration

### Generate Self-Signed Certificate (Development)

```bash
openssl req -x509 -newkey rsa:4096 -keyout key.pem -out cert.pem -days 365
```

### Use Production Certificate (AWS ACM, Let's Encrypt, etc.)

```bash
# For Let's Encrypt with Certbot
certbot certonly --standalone -d aitrader.com -d www.aitrader.com
```

### Configure in Nginx/Load Balancer

```nginx
server {
  listen 443 ssl http2;
  server_name aitrader.com www.aitrader.com;

  # SSL Certificates
  ssl_certificate /etc/letsencrypt/live/aitrader.com/fullchain.pem;
  ssl_certificate_key /etc/letsencrypt/live/aitrader.com/privkey.pem;

  # SSL Configuration
  ssl_protocols TLSv1.2 TLSv1.3;
  ssl_ciphers HIGH:!aNULL:!MD5;
  ssl_prefer_server_ciphers on;
  ssl_session_cache shared:SSL:10m;
  ssl_session_timeout 10m;

  # HSTS
  add_header Strict-Transport-Security "max-age=31536000; includeSubDomains; preload" always;

  # Security Headers
  add_header X-Frame-Options "DENY" always;
  add_header X-Content-Type-Options "nosniff" always;
  add_header X-XSS-Protection "1; mode=block" always;
  add_header Referrer-Policy "strict-origin-when-cross-origin" always;

  location / {
    proxy_pass http://frontend:3000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
  }

  location /api/ {
    proxy_pass http://api_gateway:9000;
    proxy_set_header Host $host;
    proxy_set_header X-Real-IP $remote_addr;
    proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    proxy_set_header X-Forwarded-Proto $scheme;
  }
}

# Redirect HTTP to HTTPS
server {
  listen 80;
  server_name aitrader.com www.aitrader.com;
  return 301 https://$server_name$request_uri;
}
```

## Docker Production Configuration

### Docker Compose Override (Production)

```yaml
# docker-compose.prod.yml
version: '3.9'

services:
  frontend:
    image: aitrader/frontend:latest
    environment:
      NEXT_PUBLIC_API_URL: https://api.aitrader.com
      NEXT_PUBLIC_ENV: production
    restart: always
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:3000"]
      interval: 30s
      timeout: 10s
      retries: 3

  api_gateway:
    image: aitrader/api-gateway:latest
    environment:
      ENV: production
      JWT_SECRET_KEY: ${JWT_SECRET_KEY}
      DATABASE_URL: ${DATABASE_URL}
    restart: always
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:9000/health"]
      interval: 30s
      timeout: 10s
      retries: 3

  # ... other services with production settings

networks:
  trading_net:
    driver: bridge

volumes:
  postgres_data:
    driver: local
```

### Build and Push Docker Images

```bash
# Build images
docker build -t aitrader/frontend:1.0.0 ./frontend_ng
docker build -t aitrader/api-gateway:1.0.0 ./services/api_gateway
docker build -t aitrader/user-service:1.0.0 ./services/user_service
# ... build all services

# Tag for registry
docker tag aitrader/frontend:1.0.0 registry.example.com/aitrader/frontend:1.0.0
docker tag aitrader/api-gateway:1.0.0 registry.example.com/aitrader/api-gateway:1.0.0

# Push to registry
docker push registry.example.com/aitrader/frontend:1.0.0
docker push registry.example.com/aitrader/api-gateway:1.0.0
```

## Kubernetes Deployment (Optional)

### Helm Values File (values.prod.yaml)

```yaml
frontend:
  replicas: 3
  image: aitrader/frontend:1.0.0
  resources:
    requests:
      memory: "256Mi"
      cpu: "250m"
    limits:
      memory: "512Mi"
      cpu: "500m"
  ingress:
    enabled: true
    hosts:
      - aitrader.com
    tls:
      enabled: true

api_gateway:
  replicas: 3
  image: aitrader/api-gateway:1.0.0
  resources:
    requests:
      memory: "512Mi"
      cpu: "500m"
    limits:
      memory: "1Gi"
      cpu: "1000m"

postgresql:
  enabled: true
  auth:
    username: trading_user
    password: ${DB_PASSWORD}
  primary:
    persistence:
      size: 100Gi

redis:
  enabled: true
  auth:
    enabled: true
    password: ${REDIS_PASSWORD}
```

### Deploy to Kubernetes

```bash
helm install aitrader ./helm-chart -f values.prod.yaml
kubectl apply -f k8s/prod/
```

## Monitoring & Logging

### Prometheus Configuration

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'api-gateway'
    static_configs:
      - targets: ['localhost:9090']

  - job_name: 'user-service'
    static_configs:
      - targets: ['localhost:8000']

  - job_name: 'wallet-service'
    static_configs:
      - targets: ['localhost:8001']

  # ... all other services
```

### ELK Stack (Elasticsearch/Logstash/Kibana)

```bash
# Start ELK stack
docker compose -f docker-compose.elk.yml up -d

# Configure log shipping from services
# In each service, enable Filebeat to send logs to Elasticsearch
```

## Backup & Disaster Recovery

### Database Backup

```bash
# Daily backup script
#!/bin/bash
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR=/backups/postgresql
mkdir -p $BACKUP_DIR

# Full backup
pg_dump -U trading_user trading_platform | gzip > $BACKUP_DIR/db_$DATE.sql.gz

# Upload to S3
aws s3 cp $BACKUP_DIR/db_$DATE.sql.gz s3://aitrader-backups/database/

# Keep only last 30 days
find $BACKUP_DIR -type f -mtime +30 -delete
```

### Restore from Backup

```bash
# Restore from backup
gunzip -c /backups/postgresql/db_20250110_000000.sql.gz | psql -U trading_user trading_platform
```

## Security Hardening Checklist

- [ ] All services running with least privilege user (not root)
- [ ] Secrets stored in secure vault (AWS Secrets Manager, HashiCorp Vault)
- [ ] Database encrypted at rest and in transit
- [ ] API endpoints require authentication
- [ ] Rate limiting enforced (100 req/min per user)
- [ ] CORS configured for allowed origins only
- [ ] HTTPS/TLS enforced (no HTTP traffic)
- [ ] Security headers configured in Nginx
- [ ] DDoS protection enabled (CloudFlare, AWS Shield)
- [ ] WAF rules configured (AWS WAF, ModSecurity)
- [ ] Database backups encrypted and tested
- [ ] Log aggregation configured (ELK/Splunk)
- [ ] Alerting configured for critical events
- [ ] SSL/TLS certificates renewed automatically
- [ ] Security patches applied monthly
- [ ] Penetration testing completed
- [ ] Incident response plan documented
- [ ] GDPR/compliance audit completed

## Performance Optimization

### Frontend Optimization

```bash
# Build with optimization
npm run build

# Analyze bundle size
npm run analyze

# Enable caching headers in Nginx
expires 1y;  # For versioned assets
expires 5m;  # For static files
```

### Database Optimization

```sql
-- Create indexes for common queries
CREATE INDEX idx_trades_user_id_timestamp ON trades(user_id, created_at DESC);
CREATE INDEX idx_transactions_wallet_id ON transactions(wallet_id, created_at DESC);
CREATE INDEX idx_users_email ON users(email);

-- Analyze query performance
ANALYZE;
EXPLAIN ANALYZE SELECT ...;
```

### Caching Strategy

```bash
# Redis cache configuration
- Cache user profiles (TTL: 1 hour)
- Cache subscription tiers (TTL: 24 hours)
- Cache risk metrics (TTL: 5 minutes)
- Cache rate limit counters (TTL: 1 minute)
- Cache ML signals (TTL: 30 seconds)
```

## Monitoring & Alerting

### Key Metrics to Monitor

```
- API response time (p50, p95, p99)
- Error rate (4xx, 5xx)
- Database query latency
- Redis hit rate
- Cache miss rate
- Trade execution success rate
- Rate limit violations
- SSL certificate expiration
- Disk usage
- Memory usage
- CPU usage
```

### Alert Thresholds

```bash
AlertManager rules:
- API error rate > 5%: CRITICAL
- Response time p95 > 1000ms: WARNING
- Database latency > 500ms: WARNING
- Disk usage > 80%: WARNING
- Disk usage > 95%: CRITICAL
- Certificate expires < 30 days: WARNING
- Trade failure rate > 2%: CRITICAL
```

## Rollback Procedure

```bash
# If deployment fails
kubectl rollout undo deployment/aitrader-frontend
kubectl rollout undo deployment/aitrader-api-gateway
kubectl rollout undo statefulset/aitrader-postgres

# Verify rollback
kubectl get deployments
kubectl logs deployment/aitrader-frontend

# Manual database rollback (if needed)
pg_restore -d trading_platform /backups/postgresql/db_before_change.sql.gz
```

## Post-Deployment Checklist

- [ ] All services health checks passing
- [ ] Frontend loads without errors
- [ ] Can login with test account
- [ ] Can execute a complete trading flow
- [ ] Dashboard displays correct data
- [ ] Alerts configured and working
- [ ] Backups verified
- [ ] Monitoring dashboards visible
- [ ] DNS resolved correctly
- [ ] SSL certificate valid
- [ ] Rate limiting working
- [ ] Error tracking operational
- [ ] Analytics working
- [ ] Email notifications operational
- [ ] Support team trained

