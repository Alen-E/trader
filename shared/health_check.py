"""
Standardized health check endpoints for all services.

Provides reusable health check, readiness check, and dependency validation.
Every service must use these patterns to ensure consistency.
"""

import logging
from datetime import datetime
from typing import Optional, Dict, Any
from enum import Enum
import asyncio

logger = logging.getLogger(__name__)


class HealthStatus(str, Enum):
    """Health status enum."""
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"


class DependencyType(str, Enum):
    """Dependency types."""
    DATABASE = "database"
    REDIS = "redis"
    HTTP = "http"
    MESSAGE_QUEUE = "message_queue"
    EXTERNAL_API = "external_api"


class DependencyCheck:
    """Check a single dependency."""
    
    def __init__(self, name: str, dep_type: DependencyType, check_fn):
        self.name = name
        self.dep_type = dep_type
        self.check_fn = check_fn
        self.last_status = None
        self.last_error = None
    
    async def check(self) -> bool:
        """Check dependency status."""
        try:
            result = await self.check_fn() if asyncio.iscoroutinefunction(self.check_fn) else self.check_fn()
            self.last_status = True
            self.last_error = None
            return result
        except Exception as e:
            self.last_status = False
            self.last_error = str(e)
            logger.error(f"Dependency check failed for {self.name}: {e}")
            return False


class HealthChecker:
    """Centralized health checking for services."""
    
    def __init__(self, service_name: str, service_version: str = "1.0.0"):
        self.service_name = service_name
        self.service_version = service_version
        self.dependencies: Dict[str, DependencyCheck] = {}
        self.startup_time = datetime.utcnow()
    
    def register_dependency(self, name: str, dep_type: DependencyType, check_fn):
        """Register a dependency check."""
        self.dependencies[name] = DependencyCheck(name, dep_type, check_fn)
        logger.info(f"Registered dependency check: {name} ({dep_type.value})")
    
    async def get_health(self) -> Dict[str, Any]:
        """
        Get health status. Returns 200 if process alive.
        
        This is the minimal health check - service is alive if it responds.
        """
        return {
            "status": HealthStatus.HEALTHY,
            "service": self.service_name,
            "version": self.service_version,
            "timestamp": datetime.utcnow().isoformat(),
            "uptime_seconds": (datetime.utcnow() - self.startup_time).total_seconds()
        }
    
    async def get_readiness(self) -> Dict[str, Any]:
        """
        Get readiness status. Returns 503 if dependencies unavailable.
        
        Checks:
        - DB connection
        - Cache connection
        - External API connectivity
        - Required ENV variables
        """
        # Check all dependencies
        dependency_results = {}
        all_healthy = True
        
        for name, dep_check in self.dependencies.items():
            is_available = await dep_check.check()
            dependency_results[name] = {
                "available": is_available,
                "type": dep_check.dep_type.value,
                "error": dep_check.last_error if not is_available else None
            }
            if not is_available:
                all_healthy = False
        
        overall_status = HealthStatus.HEALTHY if all_healthy else HealthStatus.UNHEALTHY
        
        return {
            "status": overall_status,
            "service": self.service_name,
            "version": self.service_version,
            "timestamp": datetime.utcnow().isoformat(),
            "dependencies": dependency_results,
            "ready": all_healthy
        }


class FastAPIHealthCheckMixin:
    """Mixin to add health checks to FastAPI app."""
    
    def __init__(self, app, service_name: str, version: str = "1.0.0"):
        self.app = app
        self.checker = HealthChecker(service_name, version)
    
    def register_dependency(self, name: str, dep_type: DependencyType, check_fn):
        """Register a dependency check."""
        self.checker.register_dependency(name, dep_type, check_fn)
    
    def setup_health_endpoints(self):
        """Setup /health and /ready endpoints on FastAPI app."""
        
        @self.app.get("/health")
        async def health():
            """Health endpoint - service is alive."""
            return await self.checker.get_health()
        
        @self.app.get("/ready")
        async def ready():
            """Readiness endpoint - all dependencies available."""
            readiness = await self.checker.get_readiness()
            if readiness["ready"]:
                return readiness
            else:
                # Return 503 if not ready
                from fastapi import Response
                return Response(
                    content=str(readiness),
                    status_code=503,
                    media_type="application/json"
                )


# Common dependency check functions
async def check_database(db_session) -> bool:
    """Check database connectivity."""
    try:
        # Simple query to verify connection
        db_session.execute("SELECT 1")
        return True
    except Exception as e:
        logger.error(f"Database check failed: {e}")
        return False


async def check_redis(redis_client) -> bool:
    """Check Redis connectivity."""
    try:
        redis_client.ping()
        return True
    except Exception as e:
        logger.error(f"Redis check failed: {e}")
        return False


async def check_http_service(url: str, timeout: int = 5) -> bool:
    """Check HTTP service availability."""
    try:
        import httpx
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(f"{url}/health")
            return response.status_code == 200
    except Exception as e:
        logger.error(f"HTTP service check failed for {url}: {e}")
        return False


async def check_external_api(url: str, timeout: int = 10) -> bool:
    """Check external API availability."""
    try:
        import httpx
        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.head(url)
            return response.status_code < 500
    except Exception as e:
        logger.error(f"External API check failed for {url}: {e}")
        return False
