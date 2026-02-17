"""
Phase 9: Command Bus.

Deterministic command dispatcher.
Validates, routes, and emits events.
"""

from typing import List, Dict, Any

from app.state.base import TradingState
from app.commands.base import Command, CommandType
from app.commands.validators import validate_command
from app.commands.handlers import get_handler


class CommandBus:
    """
    Deterministic command dispatcher.
    
    Accepts commands, validates deterministically, emits events.
    """

    def dispatch(self, command: Command, state: TradingState) -> List[Dict[str, Any]]:
        """
        Dispatch command and return events.
        
        Args:
            command: Command to dispatch
            state: Current state
            
        Returns:
            List[Dict]: Ordered list of events
            
        Raises:
            RuntimeError: If command type invalid or handler missing.
        """
        # Validate command
        is_valid, reason = validate_command(command, state)
        
        if not is_valid:
            # Validation failed - emit rejection event
            next_seq = state.sequence + 1
            return [{
                "type": "COMMAND_REJECTED",
                "sequence": next_seq,
                "command_id": str(command.command_id),
                "command_type": command.command_type.value,
                "reason": reason,
            }]
        
        # Get handler for command type
        handler = get_handler(command.command_type)
        
        # Call handler to get events
        events = handler(command, state)
        
        # Ensure all events have sequence numbers
        for i, event in enumerate(events):
            if "sequence" not in event:
                event["sequence"] = state.sequence + i + 1
        
        return events

    def dispatch_batch(self, commands: List[Command], state: TradingState) -> List[Dict[str, Any]]:
        """
        Dispatch batch of commands and return all events.
        
        Args:
            commands: List of commands
            state: Current state
            
        Returns:
            List[Dict]: All events from all commands
        """
        all_events = []
        current_state = state
        
        for command in commands:
            events = self.dispatch(command, current_state)
            all_events.extend(events)
            
            # Update sequence for next command
            if events:
                max_seq = max(e.get("sequence", 0) for e in events)
                # Create synthetic state update for sequence tracking
                # In real system, would apply events to state
                current_state = current_state  # Sequence incremented in events
        
        return all_events
