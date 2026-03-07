"""
Kubernetes Configuration Templates (Phase F)

Generates production-ready K8s manifests for:
- Deployments with proper resource limits
- Services for internal/external communication
- ConfigMaps for environment configuration
- Secrets for sensitive data
- Horizontal Pod Autoscaling
- Ingress for external traffic routing
- Network Policies for security

This file contains YAML templates - extract and apply as needed.
"""

# ==================================================
# KUBERNETES DEPLOYMENT TEMPLATES
# ==================================================

DEPLOYMENT_TEMPLATE = """
apiVersion: apps/v1
kind: Deployment
metadata:
  name: {service_name}
  namespace: trading
  labels:
    app: {service_name}
    version: v1
spec:
  replicas: {replicas}
  selector:
    matchLabels:
      app: {service_name}
  template:
    metadata:
      labels:
        app: {service_name}
      annotations:
        prometheus.io/scrape: "true"
        prometheus.io/port: "{port}"
        prometheus.io/path: "/metrics"
    spec:
      # Service account with minimal permissions
      serviceAccountName: {service_name}-sa
      
      # Security context for pod
      securityContext:
        runAsNonRoot: true
        runAsUser: 1000
        fsGroup: 1000
      
      # Init container to check dependencies
      initContainers:
      - name: check-db
        image: busybox:1.28
        command: ['sh', '-c', 'until nc -z postgres.default 5432; do echo waiting for postgres...; sleep 2; done']
      
      containers:
      - name: {service_name}
        image: ai-trader/{service_name}:latest
        imagePullPolicy: Always
        
        # Container security context
        securityContext:
          allowPrivilegeEscalation: false
          readOnlyRootFilesystem: true
          capabilities:
            drop:
              - ALL
        
        # Port exposure
        ports:
        - name: http
          containerPort: {port}
          protocol: TCP
        - name: metrics
          containerPort: {metrics_port}
          protocol: TCP
        
        # Environment variables from ConfigMap
        envFrom:
        - configMapRef:
            name: {service_name}-config
        - secretRef:
            name: {service_name}-secrets
        
        # Resource limits (important for cost control)
        resources:
          limits:
            cpu: {cpu_limit}
            memory: {memory_limit}
          requests:
            cpu: {cpu_request}
            memory: {memory_request}
        
        # Health checks
        livenessProbe:
          httpGet:
            path: /health
            port: http
          initialDelaySeconds: 30
          periodSeconds: 10
          timeoutSeconds: 3
          failureThreshold: 3
        
        readinessProbe:
          httpGet:
            path: /health
            port: http
          initialDelaySeconds: 10
          periodSeconds: 5
          timeoutSeconds: 3
          failureThreshold: 2
        
        # Volume mounts
        volumeMounts:
        - name: tmp
          mountPath: /tmp
        - name: cache
          mountPath: /app/cache
      
      # Volumes
      volumes:
      - name: tmp
        emptyDir: {{}}
      - name: cache
        emptyDir: {{}}
      
      # Pod tolerations for advanced scheduling
      tolerations:
      - key: "workload"
        operator: "Equal"
        value: "trading"
        effect: "NoSchedule"
"""

# Service for pod exposure
SERVICE_TEMPLATE = """
apiVersion: v1
kind: Service
metadata:
  name: {service_name}
  namespace: trading
  labels:
    app: {service_name}
spec:
  type: {service_type}
  selector:
    app: {service_name}
  ports:
  - name: http
    port: 80
    targetPort: {port}
    protocol: TCP
  - name: metrics
    port: 9090
    targetPort: {metrics_port}
    protocol: TCP
"""

# ConfigMap for configuration
CONFIGMAP_TEMPLATE = """
apiVersion: v1
kind: ConfigMap
metadata:
  name: {service_name}-config
  namespace: trading
data:
  SERVICE_NAME: {service_name}
  SERVICE_PORT: "{port}"
  LOG_LEVEL: "INFO"
  DATABASE_URL: "postgresql://user:password@postgres:5432/{db_name}"
  KAFKA_BROKERS: "kafka-0:9092,kafka-1:9092,kafka-2:9092"
  REDIS_URL: "redis://redis:6379/0"
  API_GATEWAY_URL: "http://api-gateway:8000"
  HEALTH_CHECK_INTERVAL: "30"
  METRICS_PORT: "{metrics_port}"
"""

# Secret for sensitive data
SECRET_TEMPLATE = """
apiVersion: v1
kind: Secret
metadata:
  name: {service_name}-secrets
  namespace: trading
type: Opaque
stringData:
  JWT_SECRET: "your-jwt-secret-key-change-in-production"
  SERVICE_SECRET: "your-service-secret-key-change-in-production"
  DATABASE_PASSWORD: "secure-database-password"
  API_KEYS: "api-key-for-external-services"
"""

# Horizontal Pod Autoscaler
HPA_TEMPLATE = """
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: {service_name}-hpa
  namespace: trading
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: {service_name}
  minReplicas: {min_replicas}
  maxReplicas: {max_replicas}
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
  behavior:
    scaleDown:
      stabilizationWindowSeconds: 300
      policies:
      - type: Percent
        value: 50
        periodSeconds: 15
    scaleUp:
      stabilizationWindowSeconds: 0
      policies:
      - type: Percent
        value: 100
        periodSeconds: 15
      - type: Pods
        value: 4
        periodSeconds: 15
      selectPolicy: Max
"""

# Ingress for external traffic
INGRESS_TEMPLATE = """
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: api-gateway-ingress
  namespace: trading
  annotations:
    cert-manager.io/cluster-issuer: letsencrypt-prod
    nginx.ingress.kubernetes.io/rate-limit: "100"
    nginx.ingress.kubernetes.io/ssl-redirect: "true"
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - api.trading.example.com
    secretName: trading-tls
  rules:
  - host: api.trading.example.com
    http:
      paths:
      - path: /
        pathType: Prefix
        backend:
          service:
            name: api-gateway
            port:
              number: 80
"""

# Network Policy for security
NETWORK_POLICY_TEMPLATE = """
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: {service_name}-network-policy
  namespace: trading
spec:
  podSelector:
    matchLabels:
      app: {service_name}
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          name: trading
    ports:
    - protocol: TCP
      port: {port}
  egress:
  - to:
    - namespaceSelector: {{}}
    ports:
    - protocol: TCP
      port: 53  # DNS
    - protocol: UDP
      port: 53
  - to:
    - namespaceSelector:
        matchLabels:
          name: trading
    ports:
    - protocol: TCP
      port: 5432  # PostgreSQL
    - protocol: TCP
      port: 6379  # Redis
    - protocol: TCP
      port: 9092  # Kafka
"""

# ServiceAccount with RBAC
SERVICE_ACCOUNT_TEMPLATE = """
apiVersion: v1
kind: ServiceAccount
metadata:
  name: {service_name}-sa
  namespace: trading
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: {service_name}-role
  namespace: trading
rules:
- apiGroups: [""]
  resources: ["configmaps"]
  verbs: ["get", "list", "watch"]
- apiGroups: [""]
  resources: ["secrets"]
  verbs: ["get"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: {service_name}-rolebinding
  namespace: trading
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: {service_name}-role
subjects:
- kind: ServiceAccount
  name: {service_name}-sa
  namespace: trading
"""

# Stateless database for persistent storage (PostgreSQL example)
STATEFULSET_TEMPLATE = """
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: postgres
  namespace: trading
spec:
  serviceName: postgres
  replicas: 1
  selector:
    matchLabels:
      app: postgres
  template:
    metadata:
      labels:
        app: postgres
    spec:
      containers:
      - name: postgres
        image: postgres:15-alpine
        ports:
        - containerPort: 5432
        env:
        - name: POSTGRES_PASSWORD
          valueFrom:
            secretKeyRef:
              name: postgres-secret
              key: password
        volumeMounts:
        - name: postgres-storage
          mountPath: /var/lib/postgresql/data
          subPath: postgres
        resources:
          requests:
            cpu: 500m
            memory: 1Gi
          limits:
            cpu: 2
            memory: 4Gi
  volumeClaimTemplates:
  - metadata:
      name: postgres-storage
    spec:
      accessModes: [ "ReadWriteOnce" ]
      storageClassName: fast-ssd
      resources:
        requests:
          storage: 50Gi
"""

# PersistentVolume for data
PV_TEMPLATE = """
apiVersion: v1
kind: PersistentVolume
metadata:
  name: {pv_name}
  namespace: trading
spec:
  capacity:
    storage: {size}
  accessModes:
    - ReadWriteOnce
  storageClassName: fast-ssd
  hostPath:
    path: "/mnt/data/{pv_name}"
    type: DirectoryOrCreate
"""

# PersistentVolumeClaim
PVC_TEMPLATE = """
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: {service_name}-pvc
  namespace: trading
spec:
  accessModes:
    - ReadWriteOnce
  storageClassName: fast-ssd
  resources:
    requests:
      storage: {size}
"""


# ==================================================
# NAMESPACE SETUP
# ==================================================

NAMESPACE_TEMPLATE = """
apiVersion: v1
kind: Namespace
metadata:
  name: trading
  labels:
    name: trading
    monitoring: enabled
"""


# ==================================================
# DEPLOYMENT CONFIGURATION HELPER
# ==================================================

SERVICE_CONFIGS = {
    "api_gateway": {
        "replicas": 3,
        "port": 8000,
        "metrics_port": 9000,
        "cpu_request": "100m",
        "cpu_limit": "500m",
        "memory_request": "256Mi",
        "memory_limit": "512Mi",
        "min_replicas": 2,
        "max_replicas": 10
    },
    "wallet_service": {
        "replicas": 2,
        "port": 8008,
        "metrics_port": 9001,
        "cpu_request": "200m",
        "cpu_limit": "1000m",
        "memory_request": "512Mi",
        "memory_limit": "1Gi",
        "min_replicas": 2,
        "max_replicas": 5
    },
    "execution_service": {
        "replicas": 2,
        "port": 8005,
        "metrics_port": 9002,
        "cpu_request": "200m",
        "cpu_limit": "1000m",
        "memory_request": "512Mi",
        "memory_limit": "1Gi",
        "min_replicas": 2,
        "max_replicas": 5
    },
    "risk_service": {
        "replicas": 2,
        "port": 8006,
        "metrics_port": 9003,
        "cpu_request": "200m",
        "cpu_limit": "1000m",
        "memory_request": "512Mi",
        "memory_limit": "1Gi",
        "min_replicas": 2,
        "max_replicas": 5
    },
    "strategy_service": {
        "replicas": 2,
        "port": 8004,
        "metrics_port": 9004,
        "cpu_request": "500m",
        "cpu_limit": "2000m",
        "memory_request": "1Gi",
        "memory_limit": "2Gi",
        "min_replicas": 1,
        "max_replicas": 10
    },
}


# ==================================================
# HELPER FUNCTIONS
# ==================================================

def generate_manifest(template: str, **kwargs) -> str:
    """Generate K8s manifest from template."""
    return template.format(**kwargs)


def generate_service_manifests(service_name: str) -> dict:
    """Generate all K8s manifests for a service."""
    if service_name not in SERVICE_CONFIGS:
        raise ValueError(f"Unknown service: {service_name}")
    
    config = SERVICE_CONFIGS[service_name]
    
    return {
        "deployment": generate_manifest(DEPLOYMENT_TEMPLATE, service_name=service_name, **config),
        "service": generate_manifest(SERVICE_TEMPLATE, service_name=service_name, **config),
        "configmap": generate_manifest(CONFIGMAP_TEMPLATE, service_name=service_name, **config),
        "secret": generate_manifest(SECRET_TEMPLATE, service_name=service_name),
        "hpa": generate_manifest(HPA_TEMPLATE, service_name=service_name, **config),
        "network_policy": generate_manifest(NETWORK_POLICY_TEMPLATE, service_name=service_name, **config),
        "service_account": generate_manifest(SERVICE_ACCOUNT_TEMPLATE, service_name=service_name),
    }


# ==================================================
# DEPLOYMENT ORDER
# ==================================================

"""
1. Create namespace:
   kubectl apply -f - <<EOF
   apiVersion: v1
   kind: Namespace
   metadata:
     name: trading
   EOF

2. Deploy database (StatefulSet):
   kubectl apply -f postgres-statefulset.yaml
   kubectl apply -f postgres-secret.yaml

3. Deploy supporting services (Redis, Kafka):
   helm install redis bitnami/redis -n trading
   helm install kafka bitnami/kafka -n trading

4. Deploy core services:
   Stage 1: health_service, auth_service, user_service
   Stage 2: wallet_service, accounting_service
   Stage 3: data_service, feature_service
   Stage 4: strategy_service, risk_service
   Stage 5: execution_service
   Stage 6: api_gateway (last, depends on all others)

5. Deploy monitoring:
   kubectl apply -f prometheus-stack.yaml
   kubectl apply -f grafana-dashboards.yaml

6. Apply Ingress:
   kubectl apply -f ingress.yaml
"""

