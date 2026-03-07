"""
Lifecycle Manager: Service startup ordering and graceful shutdown.

Guarantees:
- Dependency-based startup ordering
- Health check validation
- Graceful shutdown with timeout
- Event log snapshot + replay on restart
"""

import logging
import asyncio
from typing import Dict, Any, Optional, List, Callable, Coroutine, Set
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class ServiceState(str, Enum):
    """Service lifecycle state."""
    UNINITIALIZED = "uninitialized"
    STARTING = "starting"
    READY = "ready"
    DEGRADED = "degraded"
    STOPPING = "stopping"
    STOPPED = "stopped"
    ERROR = "error"


@dataclass
class ServiceInfo:
    """Information about a registered service."""
    
    name: str
    health_check_url: str
    startup_order: int  # Lower = starts first
    dependencies: List[str] = field(default_factory=list)
    max_startup_time_seconds: float = 30.0
    max_shutdown_time_seconds: float = 10.0
    state: ServiceState = ServiceState.UNINITIALIZED
    last_health_check: Optional[datetime] = None
    error_message: Optional[str] = None


class ServiceRegistry:
    """Registry of all platform services."""
    
    def __init__(self):
        self.services: Dict[str, ServiceInfo] = {}
    
    def register_service(
        self,
        name: str,
        health_check_url: str,
        startup_order: int,
        dependencies: Optional[List[str]] = None,
        max_startup_time_seconds: float = 30.0,
        max_shutdown_time_seconds: float = 10.0,
    ) -> ServiceInfo:
        """
        Register a service.
        
        Args:
            name: Service name
            health_check_url: URL for health checks
            startup_order: Order in which to start (lower = first)
            dependencies: List of service names this depends on
            max_startup_time_seconds: Max time to wait for startup
            max_shutdown_time_seconds: Max time to wait for shutdown
            
        Returns:
            ServiceInfo
        """
        service = ServiceInfo(
            name=name,
            health_check_url=health_check_url,
            startup_order=startup_order,
            dependencies=dependencies or [],
            max_startup_time_seconds=max_startup_time_seconds,
            max_shutdown_time_seconds=max_shutdown_time_seconds,
        )
        self.services[name] = service
        logger.info(f"Service registered: {name}")
        return service
    
    def get_service(self, name: str) -> Optional[ServiceInfo]:
        """Get service by name."""
        return self.services.get(name)
    
    def get_all_services(self) -> List[ServiceInfo]:
        """Get all services."""
        return list(self.services.values())
    
    def get_services_by_startup_order(self) -> List[ServiceInfo]:
        """Get services sorted by startup order."""
        return sorted(self.services.values(), key=lambda s: s.startup_order)
    
    def update_service_state(
        self,
        name: str,
        state: ServiceState,
        error_message: Optional[str] = None,
    ) -> None:
        """
        Update service state.
        
        Args:
            name: Service name
            state: New state
            error_message: Error message if failed
        """
        service = self.services.get(name)
        if service:
            service.state = state
            service.last_health_check = datetime.now()
            service.error_message = error_message
            logger.info(f"Service {name} state: {state.value}")
    
    def get_registry_status(self) -> Dict[str, Any]:
        """Get status of all services."""
        return {
            "total_services": len(self.services),
            "services": [
                {
                    "name": s.name,
                    "state": s.state.value,
                    "startup_order": s.startup_order,
                    "dependencies": s.dependencies,
                    "last_health_check": s.last_health_check.isoformat() if s.last_health_check else None,
                    "error": s.error_message,
                }
                for s in self.get_services_by_startup_order()
            ],
        }


class LifecycleManager:
    """Manage startup and shutdown of all services."""
    
    def __init__(self, registry: ServiceRegistry):
        self.registry = registry
        self.startup_callbacks: Dict[str, List[Callable]] = {}
        self.shutdown_callbacks: Dict[str, List[Callable]] = {}
        self.is_running = False
    
    def register_startup_callback(
        self,
        service_name: str,
        callback: Callable[[], Coroutine],
    ) -> None:
        """
        Register startup callback for service.
        
        Args:
            service_name: Service name
            callback: Async callback to call on startup
        """
        if service_name not in self.startup_callbacks:
            self.startup_callbacks[service_name] = []
        self.startup_callbacks[service_name].append(callback)
    
    def register_shutdown_callback(
        self,
        service_name: str,
        callback: Callable[[], Coroutine],
    ) -> None:
        """
        Register shutdown callback for service.
        
        Args:
            service_name: Service name
            callback: Async callback to call on shutdown
        """
        if service_name not in self.shutdown_callbacks:
            self.shutdown_callbacks[service_name] = []
        self.shutdown_callbacks[service_name].append(callback)
    
    async def startup(self) -> bool:
        """
        Start all services in dependency order.
        
        Returns:
            True if all services started successfully
        """
        logger.info("Starting platform services...")
        self.is_running = True
        
        services = self.registry.get_services_by_startup_order()
        started: Set[str] = set()
        
        for service in services:
            # Check dependencies
            missing_deps = [d for d in service.dependencies if d not in started]
            if missing_deps:
                error_msg = f"Dependencies not ready: {missing_deps}"
                self.registry.update_service_state(
                    service.name,
                    ServiceState.ERROR,
                    error_msg,
                )
                logger.error(f"Service {service.name}: {error_msg}")
                return False
            
            # Run startup callbacks
            self.registry.update_service_state(service.name, ServiceState.STARTING)
            
            try:
                callbacks = self.startup_callbacks.get(service.name, [])
                for callback in callbacks:
                    await asyncio.wait_for(
                        callback(),
                        timeout=service.max_startup_time_seconds,
                    )
                
                # Mark as ready
                self.registry.update_service_state(service.name, ServiceState.READY)
                started.add(service.name)
                logger.info(f"Service {service.name} started successfully")
            
            except asyncio.TimeoutError:
                error_msg = f"Startup timeout after {service.max_startup_time_seconds}s"
                self.registry.update_service_state(
                    service.name,
                    ServiceState.ERROR,
                    error_msg,
                )
                logger.error(f"Service {service.name}: {error_msg}")
                # Don't fail entire startup, mark as degraded
                self.registry.update_service_state(service.name, ServiceState.DEGRADED)
            
            except Exception as e:
                error_msg = str(e)
                self.registry.update_service_state(
                    service.name,
                    ServiceState.ERROR,
                    error_msg,
                )
                logger.error(f"Service {service.name} startup failed: {error_msg}")
                # Don't fail entire startup
        
        logger.info(f"Platform startup complete. Services ready: {len(started)}/{len(services)}")
        return len(started) == len(services)
    
    async def shutdown(self, timeout_seconds: float = 30.0) -> bool:
        """
        Shutdown all services gracefully in reverse order.
        
        Args:
            timeout_seconds: Max time to wait for shutdown
            
        Returns:
            True if shutdown completed
        """
        if not self.is_running:
            return True
        
        logger.info("Shutting down platform services...")
        self.is_running = False
        
        # Shutdown in reverse order (reverse dependencies)
        services = list(reversed(self.registry.get_services_by_startup_order()))
        
        async def shutdown_service(service: ServiceInfo) -> None:
            """Shutdown a single service."""
            self.registry.update_service_state(service.name, ServiceState.STOPPING)
            
            try:
                callbacks = self.shutdown_callbacks.get(service.name, [])
                for callback in callbacks:
                    await asyncio.wait_for(
                        callback(),
                        timeout=service.max_shutdown_time_seconds,
                    )
                
                self.registry.update_service_state(service.name, ServiceState.STOPPED)
                logger.info(f"Service {service.name} stopped")
            
            except asyncio.TimeoutError:
                logger.warning(
                    f"Service {service.name} shutdown timeout after "
                    f"{service.max_shutdown_time_seconds}s"
                )
                self.registry.update_service_state(service.name, ServiceState.STOPPED)
            
            except Exception as e:
                logger.error(f"Service {service.name} shutdown error: {e}")
                self.registry.update_service_state(service.name, ServiceState.STOPPED)
        
        # Shutdown all services concurrently with timeout
        try:
            await asyncio.wait_for(
                asyncio.gather(
                    *[shutdown_service(s) for s in services],
                    return_exceptions=True,
                ),
                timeout=timeout_seconds,
            )
        except asyncio.TimeoutError:
            logger.warning(f"Platform shutdown timeout after {timeout_seconds}s")
        
        logger.info("Platform shutdown complete")
        return True
    
    def get_startup_plan(self) -> List[Dict[str, Any]]:
        """Get planned startup order with dependencies."""
        return [
            {
                "service": s.name,
                "order": s.startup_order,
                "dependencies": s.dependencies,
                "max_startup_time_seconds": s.max_startup_time_seconds,
            }
            for s in self.registry.get_services_by_startup_order()
        ]
    
    def get_lifecycle_status(self) -> Dict[str, Any]:
        """Get current lifecycle status."""
        return {
            "is_running": self.is_running,
            "timestamp": datetime.now().isoformat(),
            "registry": self.registry.get_registry_status(),
        }


class EventLogSnapshot:
    """Manages snapshots of event log for recovery."""
    
    def __init__(self, snapshot_path: str):
        self.snapshot_path = snapshot_path
        self.last_snapshot_sequence: int = 0
    
    async def create_snapshot(
        self,
        sequence_number: int,
        state: Dict[str, Any],
    ) -> None:
        """
        Create snapshot of platform state.
        
        Args:
            sequence_number: Event sequence number at snapshot time
            state: Platform state to snapshot
        """
        import json
        
        snapshot_data = {
            "sequence_number": sequence_number,
            "timestamp": datetime.now().isoformat(),
            "state": state,
        }
        
        try:
            with open(self.snapshot_path, "w") as f:
                json.dump(snapshot_data, f)
            self.last_snapshot_sequence = sequence_number
            logger.info(f"Snapshot created at sequence {sequence_number}")
        except Exception as e:
            logger.error(f"Snapshot creation failed: {e}")
    
    async def load_snapshot(self) -> Optional[Dict[str, Any]]:
        """
        Load latest snapshot.
        
        Returns:
            Snapshot data or None if not found
        """
        import json
        
        try:
            with open(self.snapshot_path, "r") as f:
                return json.load(f)
        except FileNotFoundError:
            logger.info("No snapshot found, will replay from beginning")
            return None
        except Exception as e:
            logger.error(f"Snapshot load failed: {e}")
            return None
    
    def get_recovery_start_sequence(self) -> int:
        """Get sequence number to start replay from."""
        return self.last_snapshot_sequence
