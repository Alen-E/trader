# Production Deployment Guide - AI Trading Platform

This guide provides comprehensive instructions for deploying the AI Trading Platform to production environments.

---

## Table of Contents

1. [Pre-Deployment Checklist](#pre-deployment-checklist)
2. [Production Architecture](#production-architecture)
3. [Security Hardening](#security-hardening)
4. [Database Setup](#database-setup)
5. [Container Registry](#container-registry)
6. [Deployment Methods](#deployment-methods)
7. [Monitoring & Logging](#monitoring--logging)
8. [Scaling](#scaling)
9. [Disaster Recovery](#disaster-recovery)
10. [Troubleshooting](#troubleshooting)

---

## Pre-Deployment Checklist

### Code & Dependencies
- [ ] All services built with specific (pinned) dependency versions
- [ ] All tests passing (unit, integration, e2e)
- [ ] Code reviewed and approved
- [ ] No debug mode enabled
- [ ] All logging configured appropriately
- [ ] No hardcoded credentials anywhere

### Infrastructure
- [ ] Production database provisioned and backed up
- [ ] DNS records configured
- [ ] SSL/TLS certificates obtained and installed
- [ ] Container registry credentials configured
- [ ] Load balancer configured
- [ ] Backup strategy implemented

### Operations
- [ ] Health check endpoints verified
- [ ] Monitoring and alerting configured
- [ ] Log aggregation system ready
- [ ] Runbooks for common failures prepared
- [ ] On-call rotation established
- [ ] Incident response plan documented

### Security
- [ ] Secrets stored in secure vault (Vault, AWS Secrets Manager, etc.)
- [ ] Database encryption enabled
- [ ] TLS/SSL in transit
- [ ] Network segmentation configured
- [ ] DDoS protection enabled
- [ ] Security scanning passed

### Performance
- [ ] Load testing completed
- [ ] Capacity planning done
- [ ] Cache configured
- [ ] Database optimized (indexes, query optimization)
- [ ] CDN configured for static assets

---

## Production Architecture

### High-Level Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                        INTERNET                             │
└────────────┬──────────────────────────────┬─────────────────┘
             │                              │
        ┌────▼─────┐               ┌────────▼────┐
        │   CDN    │               │ DDoS Guard  │
        └────┬─────┘               └────────┬────┘
             │                              │
        ┌────▼──────────────────────────────▼────┐
        │        Load Balancer / Reverse Proxy    │
        │   (Nginx, HAProxy, AWS ALB/NLB)         │
        └────┬─────────────────────────────┬──────┘
             │                             │
    ┌────────▼──────────┐      ┌──────────▼──────────┐
    │  Kubernetes Cluster│      │   Docker Swarm     │
    │  or VM Cluster     │      │   or VM Cluster    │
    │                    │      │                    │
    │  ┌──────────────┐  │      │  ┌──────────────┐  │
    │  │ Service Pod 1│  │      │  │ Service 1    │  │
    │  ├──────────────┤  │      │  ├──────────────┤  │
    │  │ Service Pod 2│  │      │  │ Service 2    │  │
    │  └──────────────┘  │      │  └──────────────┘  │
    │                    │      │                    │
    └────┬───────────────┘      └────────┬───────────┘
         │                               │
    ┌────▼───────────────────────────────▼─────┐
    │         Shared Services Layer             │
    │  ┌──────────┐  ┌──────────┐  ┌─────────┐ │
    │  │PostgreSQL│  │  Redis   │  │ MongoDB │ │
    │  │ Cluster  │  │ Cluster  │  │ Cluster │ │
    │  └──────────┘  └──────────┘  └─────────┘ │
    └────┬───────────────────────────────┬──────┘
         │                               │
    ┌────▼───────────────┬───────────────▼────┐
    │  Log Aggregation   │  Metrics Collection │
    │  (ELK/Splunk)      │  (Prometheus)       │
    └────────────────────┴────────────────────┘
```

### Recommended Setup

**For Small to Medium Deployments (< 1M transactions/day):**
- Docker Swarm on 3-5 dedicated servers
- PostgreSQL with streaming replication
- Redis for caching
- Nginx as reverse proxy
- ELK stack for logging
- Prometheus + Grafana for monitoring

**For Large Deployments (> 1M transactions/day):**
- Kubernetes cluster (EKS, GKE, AKS, or self-hosted)
- RDS/CloudSQL PostgreSQL
- Cloud-managed Redis/ElastiCache
- Cloud Load Balancer
- Cloud Logging (CloudWatch, Stackdriver, Datadog)
- Cloud Monitoring

---

## Security Hardening

### Network Security

#### Firewall Rules
```bash
# SSH (restricted to admin IPs)
Allow 22 from ADMIN_IP_RANGE

# HTTP/HTTPS
Allow 80, 443 from 0.0.0.0/0

# Service-to-Service (internal only)
Allow 8000-8700 from SERVICE_SUBNET only

# Database (internal only)
Allow 5432 from SERVICE_SUBNET only

# Deny all else
Deny 0.0.0.0/0
```

#### Kubernetes Network Policy Example
```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: service-to-service
spec:
  podSelector: {}
  policyTypes:
  - Ingress
  ingress:
  - from:
    - podSelector: {}
    - namespaceSelector:
        matchLabels:
          name: trading-system
```

### Secrets Management

#### Use Secret Vault
```bash
# Option 1: HashiCorp Vault
vault kv put secret/prod/trading-platform \
  database_password=xxx \
  jwt_secret=xxx \
  api_keys=xxx

# Option 2: AWS Secrets Manager
aws secretsmanager create-secret \
  --name prod/trading-platform \
  --secret-string '{"db_pass":"xxx","jwt_secret":"xxx"}'

# Option 3: Kubernetes Secrets
kubectl create secret generic trading-secrets \
  --from-literal=DATABASE_PASSWORD=xxx \
  --from-literal=JWT_SECRET=xxx
```

#### Never in Docker Image
❌ Don't include secrets in Dockerfile
❌ Don't commit .env files with secrets
✅ Inject at runtime via environment variables
✅ Use volume mounts for secret files

### Image Security

#### Scan Images for Vulnerabilities
```bash
# Using Trivy
trivy image ai-trading-platform/data-service:1.0
trivy image --severity HIGH,CRITICAL ai-trading-platform/data-service:1.0

# Using Grype
grype ai-trading-platform/data-service:1.0

# In CI/CD
docker scan ai-trading-platform/data-service:1.0
```

#### Sign Images
```bash
# Using Cosign
cosign sign --key cosign.key ai-trading-platform/data-service:1.0

# Verify signature
cosign verify --key cosign.pub ai-trading-platform/data-service:1.0
```

---

## Database Setup

### PostgreSQL High Availability

#### Streaming Replication
```yaml
# docker-compose.prod.yml
version: '3.9'

services:
  postgres-primary:
    image: postgres:15-alpine
    environment:
      POSTGRES_DB: trading_db
      POSTGRES_USER: admin
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
      - ./postgresql.conf:/etc/postgresql/postgresql.conf
    command: postgres -c config_file=/etc/postgresql/postgresql.conf
    ports:
      - "5432:5432"
    secrets:
      - db_password
    networks:
      - trading_network
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U admin"]
      interval: 10s
      timeout: 5s
      retries: 5

  postgres-replica:
    image: postgres:15-alpine
    environment:
      POSTGRES_USER: admin
      POSTGRES_PASSWORD_FILE: /run/secrets/db_password
    volumes:
      - postgres_replica_data:/var/lib/postgresql/data
    command: >
      bash -c "pg_basebackup -h postgres-primary -D /var/lib/postgresql/data -U admin -v -P
      && pg_ctl -D /var/lib/postgresql/data -l logfile start
      && tail -f logfile"
    depends_on:
      - postgres-primary
    secrets:
      - db_password
    networks:
      - trading_network
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U admin"]
      interval: 10s
      timeout: 5s
      retries: 5

volumes:
  postgres_data:
  postgres_replica_data:

secrets:
  db_password:
    file: ./secrets/db_password.txt

networks:
  trading_network:
    driver: bridge
```

#### Backup Strategy
```bash
#!/bin/bash
# Daily backup script

BACKUP_DIR="/backups/postgres"
RETENTION_DAYS=30
DATABASE="trading_db"
USER="admin"

# Create backup
BACKUP_FILE="$BACKUP_DIR/$(date +%Y%m%d_%H%M%S)_${DATABASE}.sql.gz"
pg_dump -U $USER $DATABASE | gzip > $BACKUP_FILE

# Upload to S3
aws s3 cp $BACKUP_FILE s3://trading-backups/prod/

# Clean old backups
find $BACKUP_DIR -type f -mtime +$RETENTION_DAYS -delete

echo "Backup completed: $BACKUP_FILE"
```

---

## Container Registry

### Push to Registry

```bash
# Tag image
docker tag ai-trading-platform/data-service:latest \
  registry.example.com/ai-trading/data-service:1.0.0

# Push image
docker push registry.example.com/ai-trading/data-service:1.0.0

# Docker Hub
docker tag ai-trading-platform/data-service:latest \
  myusername/ai-trading-data-service:1.0.0
docker push myusername/ai-trading-data-service:1.0.0

# AWS ECR
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin <ACCOUNT>.dkr.ecr.us-east-1.amazonaws.com

docker tag ai-trading-platform/data-service:latest \
  <ACCOUNT>.dkr.ecr.us-east-1.amazonaws.com/ai-trading/data-service:1.0.0

docker push <ACCOUNT>.dkr.ecr.us-east-1.amazonaws.com/ai-trading/data-service:1.0.0
```

### Registry Authentication in Kubernetes
```bash
# Create docker registry secret
kubectl create secret docker-registry regcred \
  --docker-server=<REGISTRY> \
  --docker-username=<USERNAME> \
  --docker-password=<PASSWORD> \
  --docker-email=<EMAIL>

# Reference in deployment
kubectl apply -f - <<EOF
apiVersion: v1
kind: Pod
metadata:
  name: foo
spec:
  containers:
  - name: foo
    image: registry.example.com/ai-trading/data-service:1.0
  imagePullSecrets:
  - name: regcred
EOF
```

---

## Deployment Methods

### Docker Swarm Deployment

```bash
# Initialize swarm
docker swarm init

# Create config for environment
docker config create app-config .env

# Deploy stack
docker stack deploy -c docker-compose.prod.yml trading

# Check deployment
docker stack ps trading
docker service logs trading_data_service
```

### Kubernetes Deployment

```yaml
# deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: data-service
spec:
  replicas: 3
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  selector:
    matchLabels:
      app: data-service
  template:
    metadata:
      labels:
        app: data-service
    spec:
      containers:
      - name: data-service
        image: registry.example.com/ai-trading/data-service:1.0.0
        imagePullPolicy: Always
        ports:
        - containerPort: 8000
        env:
        - name: LOG_LEVEL
          value: INFO
        envFrom:
        - configMapRef:
            name: app-config
        - secretRef:
            name: app-secrets
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 40
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 20
          periodSeconds: 5
        resources:
          limits:
            cpu: 2
            memory: 2Gi
          requests:
            cpu: 1
            memory: 1Gi
      imagePullSecrets:
      - name: regcred
---
apiVersion: v1
kind: Service
metadata:
  name: data-service
spec:
  type: ClusterIP
  ports:
  - port: 80
    targetPort: 8000
  selector:
    app: data-service
---
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: data-service-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: data-service
  minReplicas: 2
  maxReplicas: 10
  metrics:
  - type: Resource
    resource:
      name: cpu
      target:
        type: Utilization
        averageUtilization: 70
  - type: Resource
    resource:
      name: memory
      target:
        type: Utilization
        averageUtilization: 80
```

Deploy to Kubernetes:
```bash
kubectl apply -f deployment.yaml
kubectl rollout status deployment/data-service
```

---

## Monitoring & Logging

### Prometheus Metrics Collection

```yaml
# prometheus.yml
global:
  scrape_interval: 15s

scrape_configs:
  - job_name: 'trading-services'
    static_configs:
      - targets:
          - 'data-service:8000'
          - 'strategy-service:8001'
          - 'execution-service:8002'
          # ... add all services
```

### ELK Stack Setup

```bash
# Docker Compose with ELK
docker-compose up -d elasticsearch logstash kibana

# Configure Logstash to collect Docker logs
# Kibana available at http://localhost:5601
```

### Application Monitoring

```python
# In your FastAPI service
from prometheus_client import Counter, Histogram
import time

# Define metrics
request_count = Counter(
    'trading_requests_total',
    'Total trading requests',
    ['method', 'endpoint']
)

request_duration = Histogram(
    'trading_request_duration_seconds',
    'Trading request duration in seconds'
)

@app.middleware("http")
async def metrics_middleware(request, call_next):
    method = request.method
    path = request.url.path
    
    start = time.time()
    response = await call_next(request)
    duration = time.time() - start
    
    request_count.labels(method=method, endpoint=path).inc()
    request_duration.observe(duration)
    
    return response
```

---

## Scaling

### Horizontal Scaling

```bash
# Docker Swarm
docker service scale trading_data_service=5

# Kubernetes
kubectl scale deployment data-service --replicas=5

# Auto-scaling based on metrics
kubectl autoscale deployment data-service \
  --min=2 --max=10 --cpu-percent=70
```

### Vertical Scaling

```yaml
# Kubernetes resource limits
resources:
  requests:
    cpu: 2
    memory: 2Gi
  limits:
    cpu: 4
    memory: 4Gi
```

---

## Disaster Recovery

### Backup & Restore

```bash
# Daily backup to cloud storage
0 2 * * * docker-compose exec -T postgres \
  pg_dump -U admin trading_db | \
  gzip | aws s3 cp - s3://backups/prod/$(date +\%Y\%m\%d).sql.gz

# Restore from backup
aws s3 cp s3://backups/prod/20240217.sql.gz - | \
  gunzip | docker-compose exec -T postgres \
  psql -U admin trading_db
```

### Blue-Green Deployment

```bash
# Deploy new version to "green" environment
docker-compose -f docker-compose.prod.yml \
  -f docker-compose.prod.green.yml up -d

# Wait for health checks to pass
sleep 30
docker-compose ps | grep green

# Switch traffic from "blue" to "green"
# Update load balancer config
load_balancer.update_backend(green_servers)

# Keep blue running for quick rollback
```

### Rollback Procedure

```bash
# If deployment fails, rollback to previous version

# Docker Swarm
docker service rollback trading_data_service

# Kubernetes
kubectl rollout undo deployment/data-service

# Check rollback status
kubectl rollout status deployment/data-service
```

---

## Troubleshooting

### Memory Leaks

```bash
# Monitor memory usage
docker stats

# Check process memory in container
docker-compose exec data_service \
  ps aux --sort=-%mem | head -10

# Enable memory limits
# Set maxmemory in Redis/PostgreSQL configs
# Configure JVM heap for Java services
```

### High CPU Usage

```bash
# Profile CPU usage
docker-compose exec data_service \
  python -m cProfile -s cumulative app/main.py

# Check for long-running queries
docker-compose exec postgres \
  psql -U admin -c "SELECT pid, duration, query FROM pg_stat_statements ORDER BY duration DESC LIMIT 10;"

# Enable query logging
# SET log_min_duration_statement = 1000; -- log queries > 1s
```

### Database Connection Exhaustion

```bash
# Check active connections
docker-compose exec postgres \
  psql -U admin -c "SELECT datname, count(*) FROM pg_stat_activity GROUP BY datname;"

# Increase connection pool
# Set max_connections in postgresql.conf
# Use connection pooling (PgBouncer)
```

### Service Restart Loops

```bash
# Check service logs
docker-compose logs service_name

# Check startup health check
docker-compose exec service_name curl localhost:PORT/health

# Increase health check grace period
# healthcheck.start_period = 60s (in docker-compose.yml)
```

---

## References

- [Docker Security Best Practices](https://docs.docker.com/engine/security/)
- [Kubernetes Production Best Practices](https://kubernetes.io/docs/concepts/production/)
- [PostgreSQL Replication](https://www.postgresql.org/docs/current/warm-standby.html)
- [Prometheus Alerting](https://prometheus.io/docs/alerting/latest/overview/)

---

For additional help, see [DOCKER.md](DOCKER.md) and [DOCKER_QUICK_START.md](DOCKER_QUICK_START.md)
