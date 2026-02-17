#!/bin/bash
# Generic health check script for AI Trading Platform services
# Checks HTTP endpoint health or defaults to check if port is listening

PORT="${SERVICE_PORT:-8000}"
HEALTH_ENDPOINT="${HEALTH_ENDPOINT:-/health}"

# Try health endpoint first
if [ -n "$HEALTH_ENDPOINT" ]; then
    curl -f http://localhost:$PORT$HEALTH_ENDPOINT > /dev/null 2>&1
    if [ $? -eq 0 ]; then
        exit 0
    fi
fi

# Fall back to port check
nc -z localhost $PORT > /dev/null 2>&1
exit $?
