#!/usr/bin/env python3
"""
Generate production-grade Dockerfiles for all services.
Run this script to create standardized, optimized Dockerfiles.
"""

import os
from pathlib import Path

DOCKER_TEMPLATE = '''# {service_name} Service - Dockerfile
# Multi-stage build for production-grade deterministic build

ARG PYTHON_VERSION=3.11

# ============ BUILD STAGE ============
FROM python:${{PYTHON_VERSION}}-slim AS builder

WORKDIR /build
ENV PYTHONDONTWRITEBYTECODE=1 \\
    PYTHONUNBUFFERED=1 \\
    PIP_NO_CACHE_DIR=1 \\
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \\
    build-essential \\
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip setuptools wheel && \\
    pip install --no-cache-dir --default-timeout=1000 --retries=5 -r requirements.txt

# ============ RUNTIME STAGE ============
FROM python:${{PYTHON_VERSION}}-slim

LABEL maintainer="AI Trading Platform DevOps Team" \\
      service="{service_lower}" \\
      version="1.0"

ENV PYTHONDONTWRITEBYTECODE=1 \\
    PYTHONUNBUFFERED=1 \\
    TZ=UTC \\
    LANG=C.UTF-8 \\
    LC_ALL=C.UTF-8 \\
    SERVICE_PORT={service_port} \\
    DEBIAN_FRONTEND=noninteractive

RUN ln -snf /usr/share/zoneinfo/UTC /etc/localtime && echo UTC > /etc/timezone

RUN apt-get update && apt-get install -y --no-install-recommends \\
    libpq5 curl netcat-openbsd ca-certificates && \\
    rm -rf /var/lib/apt/lists/*

RUN groupadd -r -g 1000 appuser && \\
    useradd -r -u 1000 -g appuser appuser && \\
    mkdir -p /app /home/appuser && \\
    chown -R appuser:appuser /app /home/appuser

WORKDIR /app

COPY --from=builder /usr/local/lib/python${{PYTHON_VERSION}}/site-packages /usr/local/lib/python${{PYTHON_VERSION}}/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

COPY --chown=appuser:appuser app ./app
COPY --chown=appuser:appuser data ./data 2>/dev/null || true

USER appuser:appuser

HEALTHCHECK --interval=30s --timeout=3s --start-period=40s --retries=3 \\
    CMD curl -f http://localhost:{service_port}/health 2>/dev/null || exit 1

EXPOSE {service_port}

CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "{service_port}"]
'''

ENV_TEMPLATE = '''# {service_name} Service Environment Configuration
# Copy this file to .env and fill in values

# Core Configuration
SERVICE_NAME={service_lower}
SERVICE_PORT={service_port}
LOG_LEVEL=INFO
DEBUG=false

# Database (if applicable)
DATABASE_URL=postgresql://user:password@localhost:5432/{service_lower}_db
DATABASE_POOL_SIZE=10
DATABASE_POOL_TIMEOUT=30

# Shared Services
NOTIFICATION_SERVICE_URL=http://notification_service:8300

# Feature Flags
FEATURE_FLAG_STRICT_VALIDATION=true
FEATURE_FLAG_AUDIT_LOGGING=true

# Monitoring
METRICS_ENABLED=true
TRACING_ENABLED=true

# Security
SECRET_KEY=change-me-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRATION_HOURS=24

# Service-specific settings
# Add your service-specific configuration here
'''

# Services and their ports
SERVICES = {
    'data_service': 8000,
    'strategy_service': 8001,
    'execution_service': 8002,
    'user_service': 8007,
    'wallet_service': 8008,
    'accounting_service': 8009,
    'fee_service': 8010,
    'risk_service': 8011,
    'notification_service': 8300,
    'health_service': 8400,
    'feature_service': 8500,
    'audit_service': 8600,
    'backtest_service': 8700,
}

def generate_dockerfiles():
    """Generate Dockerfiles for all services."""
    base_path = Path(__file__).parent / 'services'
    
    for service, port in SERVICES.items():
        service_path = base_path / service
        
        if not service_path.exists():
            print(f"⚠️  Service path not found: {service_path}")
            continue
        
        # Generate Dockerfile
        dockerfile_path = service_path / 'Dockerfile'
        service_name = service.replace('_', ' ').title()
        service_lower = service.lower()
        
        dockerfile_content = DOCKER_TEMPLATE.format(
            service_name=service_name,
            service_lower=service_lower,
            service_port=port
        )
        
        dockerfile_path.write_text(dockerfile_content)
        print(f"✅ Generated: {dockerfile_path}")
        
        # Generate .env.example if it doesn't exist or is empty
        env_example_path = service_path / '.env.example'
        if not env_example_path.exists():
            env_content = ENV_TEMPLATE.format(
                service_name=service_name,
                service_lower=service_lower,
                service_port=port
            )
            env_example_path.write_text(env_content)
            print(f"✅ Generated: {env_example_path}")

if __name__ == '__main__':
    generate_dockerfiles()
    print("\n✨ All Dockerfiles and .env.example files generated successfully!")
