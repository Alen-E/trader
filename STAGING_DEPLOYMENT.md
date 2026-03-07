# Staging Deployment Guide: Kubernetes + Cloud Infrastructure

## Overview

This guide covers deploying the trading platform to a staging environment using Kubernetes, cloud infrastructure (AWS/GCP/Azure), and production-grade configurations.

---

## Prerequisites

### Cloud Account Setup
- AWS Account (ECS/EKS), GCP (GKE), or Azure (AKS)
- Container Registry (ECR, GCR, ACR)
- PostgreSQL Database Service
- Redis Cache Service
- Load Balancer (ALB/NLB)

### Tools Required
```bash
# Install kubectl
curl -LO "https://dl.k8s.io/release/$(curl -L -s https://dl.k8s.io/release/stable.txt)/bin/linux/amd64/kubectl"
sudo install -o root -g root -m 0755 kubectl /usr/local/bin/kubectl
kubectl version --client

# Install Helm (Kubernetes package manager)
curl https://raw.githubusercontent.com/helm/helm/main/scripts/get-helm-3 | bash
helm version

# Install kustomize (overlay management)
curl -s "https://raw.githubusercontent.com/kubernetes-sigs/kustomize/master/hack/install_kustomize.sh" | bash
sudo mv kustomize /usr/local/bin/

# For AWS: Install AWS CLI
aws --version

# For GCP: Install Google Cloud SDK
gcloud version

# For Azure: Install Azure CLI
az version
```

---

## Step 1: Prepare Docker Images for Registry

### Build & Push to Container Registry

#### AWS ECR
```bash
# Create ECR repository
aws ecr create-repository --repository-name ai-trader-user-service --region us-east-1

# Login to ECR
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin 123456789.dkr.ecr.us-east-1.amazonaws.com

# Build and tag all services
for service in user data wallet strategy execution risk accounting fee audit backtest health notification; do
  docker build -t ai-trader-${service}-service:latest services/${service}_service/
  docker tag ai-trader-${service}-service:latest 123456789.dkr.ecr.us-east-1.amazonaws.com/ai-trader-${service}-service:latest
  docker push 123456789.dkr.ecr.us-east-1.amazonaws.com/ai-trader-${service}-service:latest
done
```

#### GCP GCR
```bash
# Configure gcloud
gcloud config set project YOUR_PROJECT_ID
gcloud auth configure-docker

# Build and push
for service in user data wallet strategy execution risk accounting fee audit backtest health notification; do
  docker build -t gcr.io/YOUR_PROJECT_ID/ai-trader-${service}-service:latest services/${service}_service/
  docker push gcr.io/YOUR_PROJECT_ID/ai-trader-${service}-service:latest
done
```

#### Azure ACR
```bash
# Login to ACR
az acr login --name myregistry

# Build and push
az acr build --registry myregistry --image ai-trader-user-service:latest services/user_service/
```

---

## Step 2: Setup Cloud Infrastructure

### Option A: AWS with EKS

#### Create EKS Cluster
```bash
# Create cluster (takes ~15 minutes)
eksctl create cluster \
  --name ai-trader-staging \
  --version 1.27 \
  --region us-east-1 \
  --nodegroup-name standard-workers \
  --node-type t3.large \
  --nodes 3 \
  --nodes-min 2 \
  --nodes-max 5

# Verify cluster
kubectl cluster-info
kubectl get nodes
```

#### Setup RDS PostgreSQL
```bash
# Create RDS instance via AWS Console or CLI
aws rds create-db-instance \
  --db-instance-identifier ai-trader-postgres \
  --db-instance-class db.t3.medium \
  --engine postgres \
  --master-username admin \
  --master-user-password SecurePassword123 \
  --allocated-storage 100 \
  --storage-type gp3

# Get endpoint
aws rds describe-db-instances --db-instance-identifier ai-trader-postgres \
  --query 'DBInstances[0].Endpoint.Address'
```

#### Setup ElastiCache Redis
```bash
# Create Redis cluster
aws elasticache create-cache-cluster \
  --cache-cluster-id ai-trader-redis \
  --engine redis \
  --cache-node-type cache.t3.micro \
  --engine-version 7.0 \
  --num-cache-nodes 1

# Get endpoint
aws elasticache describe-cache-clusters --cache-cluster-id ai-trader-redis \
  --show-cache-node-info
```

### Option B: GCP with GKE

#### Create GKE Cluster
```bash
# Create cluster
gcloud container clusters create ai-trader-staging \
  --zone us-central1-a \
  --num-nodes 3 \
  --machine-type n1-standard-2 \
  --cluster-version 1.27

# Get credentials
gcloud container clusters get-credentials ai-trader-staging --zone us-central1-a
```

#### Setup Cloud SQL PostgreSQL
```bash
# Create instance
gcloud sql instances create ai-trader-postgres \
  --database-version POSTGRES_15 \
  --tier db-f1-micro \
  --region us-central1

# Set root password
gcloud sql users set-password postgres \
  --instance=ai-trader-postgres \
  --password=SecurePassword123
```

#### Setup Memorystore Redis
```bash
gcloud redis instances create ai-trader-redis \
  --size=1 \
  --region=us-central1 \
  --redis-version=7.0
```

### Option C: Azure with AKS

#### Create AKS Cluster
```bash
# Create resource group
az group create -n ai-trader-rg -l eastus

# Create AKS cluster
az aks create \
  --resource-group ai-trader-rg \
  --name ai-trader-staging \
  --node-count 3 \
  --vm-set-type VirtualMachineScaleSets \
  --enable-managed-identity

# Get credentials
az aks get-credentials --resource-group ai-trader-rg --name ai-trader-staging
```

#### Setup Database for PostgreSQL
```bash
az postgres server create \
  --name ai-trader-db \
  --resource-group ai-trader-rg \
  --admin-user admin \
  --admin-password SecurePassword123 \
  --sku-name B_Gen5_1
```

---

## Step 3: Create Kubernetes Manifests

### Create Namespace
```yaml
# k8s/namespaces/trading.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: ai-trader
  labels:
    name: ai-trader
```

### ConfigMap for Environment Variables
```yaml
# k8s/configmaps/app-config.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  namespace: ai-trader
  name: app-config
data:
  ENV: staging
  LOG_LEVEL: INFO
  DATABASE_POOL_SIZE: "20"
  MAX_TRADES_PER_DAY: "3"
  PLATFORM_FEE_PERCENT: "0.1"
  JWT_ALGORITHM: HS256
```

### Secrets for Sensitive Data
```yaml
# k8s/secrets/app-secrets.yaml
apiVersion: v1
kind: Secret
metadata:
  namespace: ai-trader
  name: app-secrets
type: Opaque
stringData:
  JWT_SECRET_KEY: your-production-secret-key-64-chars-minimum
  DATABASE_URL: postgresql://user:password@hostname:5432/trading_db
  REDIS_URL: redis://:password@hostname:6379
  BINANCE_API_KEY: your-binance-testnet-key
  BINANCE_SECRET_KEY: your-binance-testnet-secret
  SMTP_PASSWORD: your-email-password
  SLACK_WEBHOOK_URL: https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

### User Service Deployment
```yaml
# k8s/deployments/user-service.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  namespace: ai-trader
  name: user-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: user-service
  template:
    metadata:
      labels:
        app: user-service
        version: v1
    spec:
      serviceAccountName: app-sa
      containers:
      - name: user-service
        image: 123456789.dkr.ecr.us-east-1.amazonaws.com/ai-trader-user-service:latest
        imagePullPolicy: Always
        ports:
        - containerPort: 8000
          name: http
        env:
        - name: SERVICE_NAME
          value: user_service
        - name: SERVICE_PORT
          value: "8000"
        - name: ENV
          valueFrom:
            configMapKeyRef:
              name: app-config
              key: ENV
        - name: LOG_LEVEL
          valueFrom:
            configMapKeyRef:
              name: app-config
              key: LOG_LEVEL
        - name: JWT_SECRET_KEY
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: JWT_SECRET_KEY
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: DATABASE_URL
        resources:
          requests:
            cpu: 100m
            memory: 256Mi
          limits:
            cpu: 500m
            memory: 512Mi
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 5
          failureThreshold: 3
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          initialDelaySeconds: 20
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 2
        volumeMounts:
        - name: logs
          mountPath: /app/logs
      volumes:
      - name: logs
        emptyDir: {}
      affinity:
        podAntiAffinity:
          preferredDuringSchedulingIgnoredDuringExecution:
          - weight: 100
            podAffinityTerm:
              labelSelector:
                matchExpressions:
                - key: app
                  operator: In
                  values:
                  - user-service
              topologyKey: kubernetes.io/hostname
```

### Service for User Service
```yaml
# k8s/services/user-service.yaml
apiVersion: v1
kind: Service
metadata:
  namespace: ai-trader
  name: user-service
  labels:
    app: user-service
spec:
  type: ClusterIP
  selector:
    app: user-service
  ports:
  - port: 8000
    targetPort: 8000
    protocol: TCP
    name: http
```

### Wallet Service Deployment (Similar Pattern)
```yaml
# k8s/deployments/wallet-service.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  namespace: ai-trader
  name: wallet-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: wallet-service
  template:
    metadata:
      labels:
        app: wallet-service
    spec:
      containers:
      - name: wallet-service
        image: 123456789.dkr.ecr.us-east-1.amazonaws.com/ai-trader-wallet-service:latest
        ports:
        - containerPort: 8001
        env:
        - name: USER_SERVICE_URL
          value: "http://user-service:8000"
        resources:
          requests:
            cpu: 100m
            memory: 256Mi
          limits:
            cpu: 500m
            memory: 512Mi
        livenessProbe:
          httpGet:
            path: /health
            port: 8001
          initialDelaySeconds: 30
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8001
          initialDelaySeconds: 20
          periodSeconds: 5
```

### Ingress for External Access
```yaml
# k8s/ingress/main-ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  namespace: ai-trader
  name: trading-ingress
  annotations:
    kubernetes.io/ingress.class: nginx
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/rate-limit: "100"
spec:
  tls:
  - hosts:
    - staging.ai-trader.com
    secretName: trading-tls
  rules:
  - host: staging.ai-trader.com
    http:
      paths:
      - path: /api/auth
        pathType: Prefix
        backend:
          service:
            name: user-service
            port:
              number: 8000
      - path: /api/wallets
        pathType: Prefix
        backend:
          service:
            name: wallet-service
            port:
              number: 8001
      - path: /api/data
        pathType: Prefix
        backend:
          service:
            name: data-service
            port:
              number: 8002
      - path: /api/strategies
        pathType: Prefix
        backend:
          service:
            name: strategy-service
            port:
              number: 8004
      - path: /api/orders
        pathType: Prefix
        backend:
          service:
            name: execution-service
            port:
              number: 8005
      - path: /
        pathType: Prefix
        backend:
          service:
            name: frontend
            port:
              number: 3000
```

### Database Migrations
```yaml
# k8s/jobs/db-migration.yaml
apiVersion: batch/v1
kind: Job
metadata:
  namespace: ai-trader
  name: db-migration
spec:
  template:
    spec:
      serviceAccountName: app-sa
      containers:
      - name: migrate
        image: 123456789.dkr.ecr.us-east-1.amazonaws.com/ai-trader-user-service:latest
        command: ["python", "-m", "alembic", "upgrade", "head"]
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: app-secrets
              key: DATABASE_URL
      restartPolicy: Never
  backoffLimit: 3
```

### Persistent Volume for Data
```yaml
# k8s/storage/persistent-volume.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  namespace: ai-trader
  name: trading-data-pvc
spec:
  accessModes:
  - ReadWriteOnce
  resources:
    requests:
      storage: 100Gi
  storageClassName: ebs-sc  # AWS EBS, or gp3-sc for GCP, azure-disk for Azure
```

---

## Step 4: Deploy to Kubernetes

### Deploy All Services
```bash
# Login to Kubernetes cluster
kubectl cluster-info

# Create namespace
kubectl apply -f k8s/namespaces/trading.yaml

# Create secrets and configmaps
kubectl apply -f k8s/secrets/app-secrets.yaml
kubectl apply -f k8s/configmaps/app-config.yaml

# Create storage
kubectl apply -f k8s/storage/persistent-volume.yaml

# Create deployments (all services)
kubectl apply -f k8s/deployments/
kubectl apply -f k8s/services/

# Run database migrations
kubectl apply -f k8s/jobs/db-migration.yaml
kubectl logs -f job/db-migration -n ai-trader

# Create ingress
kubectl apply -f k8s/ingress/main-ingress.yaml

# Verify deployments
kubectl get deployments -n ai-trader
kubectl get pods -n ai-trader
kubectl get services -n ai-trader
```

### Check Deployment Status
```bash
# Watch rollout progress
kubectl rollout status deployment/user-service -n ai-trader
kubectl rollout status deployment/wallet-service -n ai-trader

# Check pod logs
kubectl logs -f deployment/user-service -n ai-trader
kubectl logs -f pod/user-service-xxxx -n ai-trader

# Describe pod (troubleshooting)
kubectl describe pod user-service-xxxx -n ai-trader
```

---

## Step 5: Setup Monitoring & Observability

### Install Prometheus
```bash
# Add Prometheus Helm repo
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update

# Install Prometheus
helm install prometheus prometheus-community/prometheus \
  -n monitoring --create-namespace \
  -f k8s/monitoring/prometheus-values.yaml
```

### Install Grafana
```bash
# Add Grafana Helm repo
helm repo add grafana https://grafana.github.io/helm-charts
helm repo update

# Install Grafana
helm install grafana grafana/grafana \
  -n monitoring \
  -f k8s/monitoring/grafana-values.yaml

# Get Grafana password
kubectl get secret --namespace monitoring grafana -o jsonpath="{.data.admin-password}" | base64 --decode ; echo
```

### Setup Alerting
```yaml
# k8s/monitoring/alerting-rules.yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  namespace: ai-trader
  name: trading-alerts
spec:
  groups:
  - name: trading.rules
    interval: 30s
    rules:
    - alert: PodNotHealthy
      expr: min_over_time(sum by (namespace, pod) (kube_pod_status_phase{phase=~"Pending|Unknown|Failed"})[15m:1m]) > 0
      for: 5m
      annotations:
        summary: Pod {{ $labels.pod }} in namespace {{ $labels.namespace }} is not healthy
    - alert: HighErrorRate
      expr: rate(http_requests_total{status=~"5.."}[5m]) > 0.05
      for: 10m
      annotations:
        summary: High error rate detected
```

---

## Step 6: Configuration for Staging

### Staging-Specific .env
```bash
# k8s/config/staging.env
ENV=staging
LOG_LEVEL=INFO
DATABASE_POOL_SIZE=20
MAX_CONNECTIONS_PER_SERVICE=100

# Staging database (smaller than production)
DATABASE_REPLICAS=2

# Reduced rate limits for staging
RATE_LIMIT_RPS=50  # 50 requests/second

# Staging binance testnet
BINANCE_USE_TESTNET=true
BINANCE_TESTNET_URL=https://testnet.binance.vision/api

# Debug endpoints enabled
DEBUG_ENDPOINTS_ENABLED=true
ENABLE_SWAGGER_UI=true

# Shorter data retention for staging
DATA_RETENTION_DAYS=14
```

---

## Step 7: Scaling Configuration

### Horizontal Pod Autoscaling
```yaml
# k8s/autoscaling/hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  namespace: ai-trader
  name: user-service-hpa
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: user-service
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

---

## Step 8: Backup & Disaster Recovery

### PostgreSQL Automated Backup
```bash
# AWS RDS automatic backup
aws rds modify-db-instance \
  --db-instance-identifier ai-trader-postgres \
  --backup-retention-period 30 \
  --preferred-backup-window "02:00-03:00"

# Create manual backup
aws rds create-db-snapshot \
  --db-instance-identifier ai-trader-postgres \
  --db-snapshot-identifier ai-trader-postgres-backup-20240221
```

### Kubernetes Resource Backup
```bash
# Backup all resources
kubectl get all -A -o yaml > backup-$(date +%Y%m%d-%H%M%S).yaml

# Restore from backup
kubectl apply -f backup-20240221-000000.yaml
```

---

## Verification Checklist

- [ ] Kubernetes cluster created and running
- [ ] Database and cache services provisioned
- [ ] Docker images built and pushed to registry
- [ ] Kubernetes manifests created
- [ ] Secrets and ConfigMaps configured
- [ ] All 13 services deployed and healthy
- [ ] Database migrations completed
- [ ] Ingress configured with SSL certificates
- [ ] Monitoring and logging enabled
- [ ] Health checks passing
- [ ] Load testing conducted
- [ ] Alerts configured
- [ ] Backup strategy verified
- [ ] DR plan documented

---

## Common Kubectl Commands

```bash
# Deployments
kubectl get deployments -n ai-trader
kubectl describe deployment user-service -n ai-trader
kubectl logs deployment/user-service -n ai-trader
kubectl scale deployment user-service --replicas=5 -n ai-trader
kubectl rollout restart deployment/user-service -n ai-trader

# Pods
kubectl get pods -n ai-trader
kubectl get pods -n ai-trader -o wide
kubectl logs pod/user-service-xxxx -n ai-trader
kubectl exec -it pod/user-service-xxxx -n ai-trader -- /bin/bash
kubectl port-forward pod/user-service-xxxx 8000:8000 -n ai-trader

# Services
kubectl get services -n ai-trader
kubectl describe service user-service -n ai-trader

# Events
kubectl get events -n ai-trader
kubectl get events -n ai-trader --sort-by='.lastTimestamp'

# Debug
kubectl debug pod/user-service-xxxx -n ai-trader -it --image=busybox:1.35
```

---

## Next Steps

1. Update DNS records to point to Ingress load balancer
2. Configure SSL/TLS certificates
3. Run integration tests against staging
4. Load test with 2000 concurrent users
5. Perform security audit
6. Get stakeholder sign-off
7. Plan production deployment

