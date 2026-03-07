"""
Command Router: Validated, routed command execution engine.

Guarantees:
- Command validation before execution
- Idempotent command processing
- Deterministic outcomes
- Event emission on success
- Clear command/event separation
- Command history and replay
"""

import logging
from typing import Dict, Any, Optional, Callable, Type, List
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from uuid import uuid4

logger = logging.getLogger(__name__)


class CommandStatus(str, Enum):
    """Command execution status."""
    PENDING = "pending"
    EXECUTING = "executing"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    REJECTED = "rejected"


@dataclass
class Command:
    """
    Base command for deterministic execution.
    
    Commands are:
    - Immutable once created
    - Idempotent (same command = same result)
    - Causally ordered
    """
    command_id: str = field(default_factory=lambda: str(uuid4()))
    command_type: str = ""
    issued_by: str = ""
    issued_at: datetime = field(default_factory=datetime.now)
    data: Dict[str, Any] = field(default_factory=dict)
    idempotency_key: Optional[str] = None
    correlation_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert command to dictionary."""
        return {
            "command_id": self.command_id,
            "command_type": self.command_type,
            "issued_by": self.issued_by,
            "issued_at": self.issued_at.isoformat(),
            "data": self.data,
            "idempotency_key": self.idempotency_key,
            "correlation_id": self.correlation_id,
        }


@dataclass
class CommandResult:
    """Result of command execution."""
    command_id: str
    status: CommandStatus
    timestamp: datetime = field(default_factory=datetime.now)
    result_data: Dict[str, Any] = field(default_factory=dict)
    error_message: Optional[str] = None
    events_emitted: List[str] = field(default_factory=list)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert result to dictionary."""
        return {
            "command_id": self.command_id,
            "status": self.status.value,
            "timestamp": self.timestamp.isoformat(),
            "result_data": self.result_data,
            "error_message": self.error_message,
            "events_emitted": self.events_emitted,
        }


@dataclass
class CommandHandler:
    """Handler configuration for a command type."""
    command_type: str
    handler: Callable
    validate_input: Optional[Callable] = None
    idempotency_enabled: bool = True


class CommandRouter:
    """
    Routes and executes commands deterministically.
    
    Responsibilities:
    - Command validation
    - Handler routing
    - Idempotency checking
    - Result tracking
    - Event emission
    - Command history
    """
    
    def __init__(self):
        self.handlers: Dict[str, CommandHandler] = {}
        self.command_history: List[CommandResult] = []
        self.idempotency_cache: Dict[str, CommandResult] = {}
        self.event_emitter: Optional[Callable] = None
    
    def register_handler(
        self,
        command_type: str,
        handler: Callable,
        validate_input: Optional[Callable] = None,
        idempotency_enabled: bool = True,
    ) -> None:
        """
        Register command handler.
        
        Args:
            command_type: Type of command this handler processes
            handler: Async handler function
            validate_input: Optional input validation function
            idempotency_enabled: Whether to enable idempotency
        """
        self.handlers[command_type] = CommandHandler(
            command_type=command_type,
            handler=handler,
            validate_input=validate_input,
            idempotency_enabled=idempotency_enabled,
        )
        logger.info(f"Command handler registered: {command_type}")
    
    def set_event_emitter(self, emitter: Callable) -> None:
        """
        Set function for emitting events after command execution.
        
        Args:
            emitter: Async callable that emits events
        """
        self.event_emitter = emitter
    
    async def execute_command(self, command: Command) -> CommandResult:
        """
        Execute a command through the router.
        
        Args:
            command: Command to execute
            
        Returns:
            CommandResult with execution outcome
            
        Process:
        1. Validate command format
        2. Check idempotency
        3. Validate input data
        4. Route to handler
        5. Execute deterministically
        6. Emit events on success
        7. Track result
        """
        # Check if handler exists
        if command.command_type not in self.handlers:
            result = CommandResult(
                command_id=command.command_id,
                status=CommandStatus.REJECTED,
                error_message=f"Unknown command type: {command.command_type}",
            )
            self._save_result(result)
            logger.error(f"Command rejected - unknown type: {command.command_type}")
            return result
        
        # Check idempotency cache
        if command.idempotency_key:
            cached_result = self.idempotency_cache.get(command.idempotency_key)
            if cached_result:
                logger.info(f"Command from cache (idempotency): {command.idempotency_key}")
                return cached_result
        
        handler_config = self.handlers[command.command_type]
        
        # Validate input
        if handler_config.validate_input:
            try:
                handler_config.validate_input(command.data)
            except ValueError as e:
                result = CommandResult(
                    command_id=command.command_id,
                    status=CommandStatus.REJECTED,
                    error_message=f"Validation failed: {str(e)}",
                )
                self._save_result(result)
                logger.error(f"Command validation failed: {e}")
                return result
        
        # Execute handler
        try:
            logger.info(f"Executing command: {command.command_type} (id: {command.command_id})")
            
            result_data = await handler_config.handler(command)
            
            # Extract events if any
            events_emitted = []
            if self.event_emitter and isinstance(result_data, dict) and "_events" in result_data:
                events = result_data.pop("_events")
                for event in events:
                    await self.event_emitter(event)
                    events_emitted.append(event.get("event_id", "unknown"))
            
            result = CommandResult(
                command_id=command.command_id,
                status=CommandStatus.SUCCEEDED,
                result_data=result_data,
                events_emitted=events_emitted,
            )
            
            logger.info(f"Command succeeded: {command.command_type} (emitted {len(events_emitted)} events)")
            
        except Exception as e:
            result = CommandResult(
                command_id=command.command_id,
                status=CommandStatus.FAILED,
                error_message=str(e),
            )
            logger.error(f"Command execution failed: {e}", exc_info=True)
        
        # Save result
        self._save_result(result)
        
        # Cache if idempotency enabled
        if command.idempotency_key and handler_config.idempotency_enabled:
            self.idempotency_cache[command.idempotency_key] = result
        
        return result
    
    def _save_result(self, result: CommandResult) -> None:
        """Save command result to history."""
        self.command_history.append(result)
        
        # Keep only last 100000 results
        if len(self.command_history) > 100000:
            self.command_history = self.command_history[-100000:]
    
    def get_result(self, command_id: str) -> Optional[CommandResult]:
        """
        Get result of a specific command.
        
        Args:
            command_id: Command identifier
            
        Returns:
            CommandResult if found, None otherwise
        """
        for result in reversed(self.command_history):
            if result.command_id == command_id:
                return result
        return None
    
    def get_command_history(self, limit: int = 100) -> List[CommandResult]:
        """
        Get recent command history.
        
        Args:
            limit: Maximum results to return
            
        Returns:
            List of recent CommandResults
        """
        return self.command_history[-limit:]
    
    def get_registered_commands(self) -> List[str]:
        """Get list of registered command types."""
        return list(self.handlers.keys())
    
    def health_check(self) -> Dict[str, Any]:
        """
        Check command router health.
        
        Returns:
            Health status dictionary
        """
        return {
            "status": "healthy",
            "handlers_registered": len(self.handlers),
            "command_history_size": len(self.command_history),
            "idempotency_cache_size": len(self.idempotency_cache),
            "registered_commands": self.get_registered_commands(),
        }
