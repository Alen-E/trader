"""
Phase 9: Command Handlers.

Each handler accepts (command, state) and returns LIST of DeterministicEvents.
No mutations, no side effects, no external calls.
"""

from typing import List, Dict, Any

from app.state.base import TradingState
from app.commands.base import (
    Command,
    CommandType,
    PlaceOrderCommand,
    CancelOrderCommand,
    ClosePositionCommand,
    AdjustRiskLimitsCommand,
    ActivateKillSwitchCommand,
    DeactivateKillSwitchCommand,
)


def handle_place_order(command: PlaceOrderCommand, state: TradingState) -> List[Dict[str, Any]]:
    """
    Handle place order command.
    
    Emits ORDER_PLACED event if valid.
    
    Args:
        command: PlaceOrderCommand
        state: Current state
        
    Returns:
        List[Dict]: Event list
    """
    events = []
    
    payload = command.payload
    symbol = payload["symbol"]
    side = payload["side"]
    quantity = payload["quantity"]
    price = payload["price"]
    
    # Generate order ID
    order_id = f"ord_{command.command_id.hex[:8]}"
    
    # Emit ORDER_PLACED event
    next_seq = state.sequence + 1
    events.append({
        "type": "ORDER_PLACED",
        "sequence": next_seq,
        "order_id": order_id,
        "symbol": symbol,
        "side": side,
        "quantity": quantity,
        "price": price,
    })
    
    return events


def handle_cancel_order(command: CancelOrderCommand, state: TradingState) -> List[Dict[str, Any]]:
    """
    Handle cancel order command.
    
    Emits ORDER_CANCELLED event.
    
    Args:
        command: CancelOrderCommand
        state: Current state
        
    Returns:
        List[Dict]: Event list
    """
    events = []
    
    payload = command.payload
    order_id = payload["order_id"]
    
    # Emit ORDER_CANCELLED event
    next_seq = state.sequence + 1
    events.append({
        "type": "ORDER_CANCELLED",
        "sequence": next_seq,
        "order_id": order_id,
    })
    
    return events


def handle_close_position(command: ClosePositionCommand, state: TradingState) -> List[Dict[str, Any]]:
    """
    Handle close position command.
    
    Emits POSITION_CLOSED event.
    
    Args:
        command: ClosePositionCommand
        state: Current state
        
    Returns:
        List[Dict]: Event list
    """
    events = []
    
    payload = command.payload
    symbol = payload["symbol"]
    quantity = payload["quantity"]
    
    current_position = state.get_position(symbol)
    entry_price = 100.0  # Placeholder - would come from position tracking
    exit_price = 100.0   # Placeholder - would come from current market
    
    # Emit POSITION_CLOSED event
    next_seq = state.sequence + 1
    events.append({
        "type": "POSITION_CLOSED",
        "sequence": next_seq,
        "symbol": symbol,
        "quantity": quantity,
        "entry_price": entry_price,
        "exit_price": exit_price,
    })
    
    return events


def handle_adjust_risk_limits(command: AdjustRiskLimitsCommand, state: TradingState) -> List[Dict[str, Any]]:
    """
    Handle adjust risk limits command.
    
    Emits RISK_LIMITS_ADJUSTED event.
    
    Args:
        command: AdjustRiskLimitsCommand
        state: Current state
        
    Returns:
        List[Dict]: Event list
    """
    events = []
    
    payload = command.payload
    
    # Emit RISK_LIMITS_ADJUSTED event
    next_seq = state.sequence + 1
    events.append({
        "type": "RISK_LIMITS_ADJUSTED",
        "sequence": next_seq,
        "adjustments": payload,
    })
    
    return events


def handle_activate_kill_switch(command: ActivateKillSwitchCommand, state: TradingState) -> List[Dict[str, Any]]:
    """
    Handle activate kill switch command.
    
    Emits KILL_SWITCH_ACTIVATED event.
    
    Args:
        command: ActivateKillSwitchCommand
        state: Current state
        
    Returns:
        List[Dict]: Event list
    """
    events = []
    
    payload = command.payload
    reason = payload["reason"]
    
    # Emit KILL_SWITCH_ACTIVATED event
    next_seq = state.sequence + 1
    events.append({
        "type": "KILL_SWITCH_ACTIVATED",
        "sequence": next_seq,
        "reason": reason,
    })
    
    return events


def handle_deactivate_kill_switch(command: DeactivateKillSwitchCommand, state: TradingState) -> List[Dict[str, Any]]:
    """
    Handle deactivate kill switch command.
    
    Emits KILL_SWITCH_DEACTIVATED event.
    
    Args:
        command: DeactivateKillSwitchCommand
        state: Current state
        
    Returns:
        List[Dict]: Event list
    """
    events = []
    
    payload = command.payload
    reason = payload["reason"]
    
    # Emit KILL_SWITCH_DEACTIVATED event
    next_seq = state.sequence + 1
    events.append({
        "type": "KILL_SWITCH_DEACTIVATED",
        "sequence": next_seq,
        "reason": reason,
    })
    
    return events


# Handler registry
HANDLERS = {
    CommandType.PLACE_ORDER: handle_place_order,
    CommandType.CANCEL_ORDER: handle_cancel_order,
    CommandType.CLOSE_POSITION: handle_close_position,
    CommandType.ADJUST_RISK_LIMITS: handle_adjust_risk_limits,
    CommandType.ACTIVATE_KILL_SWITCH: handle_activate_kill_switch,
    CommandType.DEACTIVATE_KILL_SWITCH: handle_deactivate_kill_switch,
}


def get_handler(command_type: CommandType):
    """
    Get handler for command type.
    
    Args:
        command_type: CommandType
        
    Returns:
        Callable: Handler function
        
    Raises:
        RuntimeError: If handler not found.
    """
    if command_type not in HANDLERS:
        raise RuntimeError(f"No handler found for command type: {command_type}")
    
    return HANDLERS[command_type]
