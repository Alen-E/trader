# Kubernetes Deployment Guide (Phase F)

Production-grade Kubernetes configuration for AI Trading Platform.

## Files Overview

### Core Configuration
- **namespace.yaml** - Trading namespace with monitoring enabled
- **secrets.yaml** - All sensitive data (passwords, API keys, certificates)
- **configmaps.yaml** - Service configurations (10+ services)
- **rbac.yaml** - Service accounts and role-based access control (13 services)

### Deployments & Services
- **core-services-deployments.yaml** - 5 stateless service deployments:
  - API Gateway (3 replicas)
  - Wallet Service (2 replicas)
  - Execution Service (2 replicas)
  - Risk Service (2 replicas)
  - Strategy Service (2 replicas)
- **services.yaml** - 14 Kubernetes Services for service discovery

### Auto-Scaling & Security
- **hpa.yaml** - Horizontal Pod Autoscalers for 5 core services
  - API Gateway: 2-10 replicas (70% CPU target)
  - Wallet: 2-5 replicas (75% CPU target)
  - Execution: 2-5 replicas (75% CPU target)
  - Risk: 2-5 replicas (75% CPU target)
  - Strategy: 1-10 replicas (60% CPU target)
- **network-policies.yaml** - Micro-segmentation with 9 NetworkPolicy rules

### Ingress & Storage
- **ingress-storage.yaml**:
  - API Gateway Ingress (TLS, API + staging)
  - Monitoring Ingress (Prometheus, Grafana)
  - StorageClasses (fast-ssd, standard)
  - PersistentVolumeClaims (PostgreSQL 50Gi, Redis 10Gi, Kafka 20Gi x3, Logs 100Gi)

## Deployment Order

### Phase 1: Cluster Preparation (Day 0)
```bash
# 1. Create namespace
kubectl apply -f k8s/namespace.yaml

# 2. Create secrets
kubectl apply -f k8s/secrets.yaml

# 3. Create ConfigMaps
kubectl apply -f k8s/configmaps.yaml

# 4. Setup RBAC
kubectl apply -f k8s/rbac.yaml
```

### Phase 2: Storage Layer (Day 0)
```bash
# 5. Create storage classes and PVCs
kubectl apply -f k8s/ingress-storage.yaml

# 6. Deploy PostgreSQL database
helm repo add bitnami https://charts.bitnami.com/bitnami
helm install postgres bitnami/postgresql \
  --namespace trading \
  --set auth.password=CHANGE_ME \
  --set primary.persistence.size=50Gi

# 7. Deploy Redis
helm install redis bitnami/redis \
  --namespace trading \
  --set auth.password=CHANGE_ME \
  --set master.persistence.size=10Gi

# 8. Deploy Kafka
helm install kafka bitnami/kafka \
  --namespace trading \
  --set auth.sasl.password=CHANGE_ME \
  --set persistence.size=20Gi \
  --set replicaCount=3
```

### Phase 3: Core Services (Day 0-1)
```bash
# 9. Deploy network policies (lock down traffic)
kubectl apply -f k8s/network-policies.yaml

# 10. Build and push service images
docker build -t ai-trader/api-gateway:latest ./services/api_gateway
docker push ai-trader/api-gateway:latest
# Repeat for: wallet-service, execution-service, risk-service, strategy-service

# 11. Deploy core services
kubectl apply -f k8s/core-services-deployments.yaml

# 12. Deploy service discovery
kubectl apply -f k8s/services.yaml

# 13. Deploy autoscaling
kubectl apply -f k8s/hpa.yaml
```

### Phase 4: Ingress & Monitoring (Day 1)
```bash
# 14. Setup cert-manager for TLS
helm repo add jetstack https://charts.jetstack.io
helm install cert-manager jetstack/cert-manager \
  --namespace cert-manager \
  --create-namespace \
  --set installCRDs=true

# 15. Install Ingress Controller
helm repo add ingress-nginx https://kubernetes.github.io/ingress-nginx
helm install nginx-ingress ingress-nginx/ingress-nginx \
  --namespace ingress-nginx \
  --create-namespace

# 16. Deploy Ingress
kubectl apply -f k8s/ingress-storage.yaml

# 17. Deploy monitoring (Prometheus, Grafana)
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace monitoring \
  --create-namespace
```

## Pre-Deployment Checklist

### Security
- [ ] Update all SECRET values in k8s/secrets.yaml
- [ ] Generate real TLS certificate for trading-tls
- [ ] Create strong JWT_SECRET (min 32 chars)
- [ ] Create strong SERVICE_SECRET (min 32 chars)
- [ ] Update database password
- [ ] Update Redis password
- [ ] Update Kafka SASL password
- [ ] Setup API keys for exchange connections
- [ ] Enable NetworkPolicies

### Configuration
- [ ] Verify DATABASE_URL connections
- [ ] Validate KAFKA_BROKERS addresses
- [ ] Check Redis connection string
- [ ] Verify service port numbers
- [ ] Test JWT expiration settings
- [ ] Validate rate limiting settings
- [ ] Check resource limits match capacity

### Infrastructure
- [ ] Kubernetes cluster exists (1.22+)
- [ ] Node count meets HA requirements (3+ nodes)
- [ ] Storage provisioner configured (EBS/GCP/etc)
- [ ] Load balancer available
- [ ] DNS configured for api.trading.example.com
- [ ] Ingress controller installed
- [ ] Cert-manager ready

### Application
- [ ] All service images built and pushed
- [ ] Database schemas migrated
- [ ] Redis cleared/initialized
- [ ] Kafka topics created
- [ ] Feature store populated
- [ ] Market data service connected
- [ ] Exchange API credentials tested

## Service Port Mapping

| Service | Internal Port | Metrics | Replica Count |
|---------|---------------|---------|---------------|
| API Gateway | 8000 | 9000 | 3 (2-10 HPA) |
| Auth Service | 8002 | 9010 | Auto |
| Data Service | 8003 | 9005 | Auto |
| Strategy Service | 8004 | 9004 | 2 (1-10 HPA) |
| Execution Service | 8005 | 9002 | 2 (2-5 HPA) |
| Risk Service | 8006 | 9003 | 2 (2-5 HPA) |
| Fee Service | 8007 | 9011 | Auto |
| Wallet Service | 8008 | 9001 | 2 (2-5 HPA) |
| Feature Service | 8009 | 9006 | Auto |
| Notification Service | 8010 | 9007 | Auto |
| Audit Service | 8011 | 9008 | Auto |
| Governance Service | 8012 | 9012 | Auto |
| User Service | 8001 | 9009 | Auto |

## Resource Planning

### CPU Allocation
- **API Gateway**: 0.1 request, 0.5 limit = 0.3 GHz per pod × 3 min = 0.9 GHz minimum
- **Wallet Service**: 0.2 request, 1 limit = 0.6 GHz per pod × 2 min = 1.2 GHz minimum
- **Execution Service**: 0.2 request, 1 limit = 0.6 GHz per pod × 2 min = 1.2 GHz minimum
- **Risk Service**: 0.2 request, 1 limit = 0.6 GHz per pod × 2 min = 1.2 GHz minimum
- **Strategy Service**: 0.5 request, 2 limit = 1.5 GHz per pod × 2 min = 3 GHz minimum
- **Total Core Services**: ~8 GHz CPU (4 pods with 2 GHz each)

### Memory Allocation
- **API Gateway**: 256 request, 512 limit = 0.768 GB × 3 min = 2.3 GB minimum
- **Wallet Service**: 512 request, 1 limit = 1.5 GB × 2 min = 3 GB minimum
- **Execution Service**: 512 request, 1 limit = 1.5 GB × 2 min = 3 GB minimum
- **Risk Service**: 512 request, 1 limit = 1.5 GB × 2 min = 3 GB minimum
- **Strategy Service**: 1 request, 2 limit = 3 GB × 2 min = 6 GB minimum
- **PostgreSQL**: 4 GB minimum
- **Redis**: 2 GB minimum
- **Kafka (3 brokers)**: 3 GB × 3 = 9 GB minimum
- **Total Memory**: ~33 GB minimum

### Recommended Node Configuration
- **3 nodes** with 8 cores × 8 GHz and 16 GB RAM each
- **Or 4 nodes** with 4 cores × 4 GHz and 12 GB RAM each
- Use affinity rules to spread pods across nodes

## Network Architecture

### External Communication
```
Internet
  ↓ (HTTPS/TLS)
Ingress Controller (80/443)
  ↓
API Gateway Service
  ↓
API Gateway Pods (8000)
```

### Internal Communication
```
API Gateway → Other Services (80)
Strategy → Data, Feature, Risk, Execution (80)
Execution → Wallet, Risk, Fee, Audit (80)
Risk → Wallet (80)
All Services → Database (5432)
All Services → Redis (6379)
All Services → Kafka (9092)
```

### Network Policy Enforcement
- Default deny all ingress
- Default deny all egress
- Allow DNS to kube-system (required)
- Allow specific inter-service communication
- Allow database/cache/message broker access
- Allow metrics to monitoring stack

## Monitoring & Observability

### Prometheus Scraping
- API Gateway: `:9000/metrics`
- Wallet Service: `:9001/metrics`
- Execution Service: `:9002/metrics`
- Risk Service: `:9003/metrics`
- Strategy Service: `:9004/metrics`
- All services with `prometheus.io/scrape: "true"` annotation

### Key Metrics to Monitor
- Request latency (p50, p95, p99)
- Error rates (5xx, 4xx)
- Trade count per user per day
- Wallet balance consistency
- Event bus lag
- Pod restart count
- CPU/Memory utilization
- PVC usage
- Database connection pool

### Alerting Rules
- API Gateway error rate > 1%
- Service response time > 5s
- Pod restarts in 1h
- Memory > 80%
- CPU > 85%
- PVC > 85% full
- Database connections > 150
- Kafka partition lag > 1000

## Scaling Strategy

### Horizontal Scaling
- API Gateway scales on request volume (CPU 70% target)
- Strategy Service scales on model inference load
- Other services scale based on custom metrics

### Vertical Scaling
- Wallet Service may need more memory during peak
- Strategy Service benefits from larger resources
- Execution Service needs low latency (prefer 2 fast pods over 4 slow)

## Backup & Disaster Recovery

### Database Backups
```bash
# Daily backups to S3
kubectl exec -it postgres-0 -n trading -- pg_dump -U postgres trading | \
  aws s3 cp - s3://trading-backups/postgres/$(date +%Y-%m-%d).sql.gz
```

### Restore Procedure
```bash
# 1. Scale down application
kubectl scale deployment -n trading --all --replicas=0

# 2. Restore database
aws s3 cp s3://trading-backups/postgres/YYYY-MM-DD.sql.gz - | \
  kubectl exec -it postgres-0 -n trading -- psql -U postgres

# 3. Scale up application
kubectl scale deployment api-gateway -n trading --replicas=3
```

## Troubleshooting

### Pod won't start
```bash
kubectl logs -n trading deployment/api-gateway --tail=50
kubectl describe pod -n trading <pod-name>
kubectl exec -it pod/<pod-name> -n trading -- bash
```

### Service not reachable
```bash
kubectl get svc -n trading
kubectl get endpoints -n trading
kubectl logs -n trading svc/api-gateway
nslookup api-gateway.trading.svc.cluster.local
```

### High memory usage
```bash
kubectl top pods -n trading --sort-by=memory
kubectl get hpa -n trading
kubectl describe hpa -n trading wallet-service-hpa
```

## Upgrade Procedure

### Rolling Update
```bash
# Update image
kubectl set image deployment/api-gateway \
  api-gateway=ai-trader/api-gateway:v2.0 \
  -n trading --record

# Monitor rollout
kubectl rollout status deployment/api-gateway -n trading

# Rollback if needed
kubectl rollout undo deployment/api-gateway -n trading
```

## Performance Tuning

### Database Tuning
- Update `max_connections` based on service count
- Tune `shared_buffers`, `work_mem`, `maintenance_work_mem`
- Enable connection pooling (PgBouncer)
- Regular VACUUM and ANALYZE

### Kafka Tuning
- Partition strategy based on user ID
- Retention policy: 7 days for trading data
- Compression: snappy for throughput
- Replication factor: 3 for high availability

### Redis Tuning
- Memory eviction: allkeys-lru
- Appendonly: yes for persistence
- Save: 900 1, 300 10, 60 10000

## Cost Optimization

### Horizontal Pod Autoscaler Savings
- Target 70% CPU utilization (vs 50%)
- Scale down slowly (300s stabilization)
- Use spot instances for non-critical services
- Estimated savings: 30-40% vs static provisioning

### Storage Optimization
- PostgreSQL: 50Gi (adjust based on growth)
- Redis: 10Gi (should fit in memory)
- Kafka: 20Gi per broker (tune retention)
- Logs: 100Gi (rotate and archive)

### Network Optimization
- Use internal load balancing within cluster
- Cache frequently requested data in Redis
- Batch API requests where possible
- Monitor egress bandwidth costs

