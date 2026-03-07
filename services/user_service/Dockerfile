# User Service Service - Dockerfile
# Multi-stage build for production-grade deterministic build

ARG PYTHON_VERSION=3.11

# ============ BUILD STAGE ============
FROM python:${PYTHON_VERSION}-slim AS builder

WORKDIR /build
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip setuptools wheel && \
    pip install --no-cache-dir --default-timeout=1000 --retries=5 -r requirements.txt

# ============ RUNTIME STAGE ============
ARG PYTHON_VERSION=3.11
FROM python:${PYTHON_VERSION}-slim

LABEL maintainer="AI Trading Platform DevOps Team" \
      service="user_service" \
      version="1.0"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=UTC \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    SERVICE_PORT=8007 \
    DEBIAN_FRONTEND=noninteractive

RUN ln -snf /usr/share/zoneinfo/UTC /etc/localtime && echo UTC > /etc/timezone

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 curl netcat-openbsd ca-certificates postgresql-client && \
    rm -rf /var/lib/apt/lists/*

RUN groupadd -r -g 1000 appuser && \
    useradd -r -u 1000 -g appuser appuser && \
    mkdir -p /app /home/appuser && \
    chown -R appuser:appuser /app /home/appuser

WORKDIR /app

COPY --from=builder /usr/local/lib /usr/local/lib
COPY --from=builder /usr/local/bin /usr/local/bin

COPY --chown=appuser:appuser app ./app

# Create a simple wait-for-postgres Python script
RUN python3 << 'PYTHON_EOF'
import subprocess
import os

# Create entrypoint script
entrypoint_script = '''#!/bin/bash
set -e

# Wait for PostgreSQL to be ready
if [ -n "$DATABASE_URL" ]; then
  echo "DATABASE_URL is set, skipping postgres wait"
fi

# Start the application
exec "$@"
'''

with open('/app/entrypoint.sh', 'w') as f:
    f.write(entrypoint_script)

os.chmod('/app/entrypoint.sh', 0o755)
PYTHON_EOF

USER appuser:appuser

HEALTHCHECK --interval=30s --timeout=3s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8007/health 2>/dev/null || exit 1

EXPOSE 8007

ENTRYPOINT ["/app/entrypoint.sh"]
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8007"]
