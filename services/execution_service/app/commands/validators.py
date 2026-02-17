"""
Phase 9: Command Validators.

Deterministic validation - same command + same state = same result.
No randomness, no clocks, no external calls.
"""

from typing import Dict, Any, Tuple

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


class ValidationError(Exception):
    """Validation error."""
    pass


def validate_place_order(command: PlaceOrderCommand, state: TradingState) -> Tuple[bool, str]:
    """
    Validate place order command.
    
    Args:
        command: PlaceOrderCommand
        state: Current TradingState
        
    Returns:
        Tuple[bool, str]: (is_valid, reason)
    """
    payload = command.payload
    
    # Check required fields
    if "symbol" not in payload or "side" not in payload or "quantity" not in payload or "price" not in payload:
        return False, "Missing required fields: symbol, side, quantity, price"
    
    symbol = payload["symbol"]
    side = payload["side"]
    quantity = payload["quantity"]
    price = payload["price"]
    
    # Validate data types
    if not isinstance(symbol, str) or not symbol:
        return False, "symbol must be non-empty string"
    if not isinstance(side, str) or side not in ["BUY", "SELL"]:
        return False, "side must be 'BUY' or 'SELL'"
    if not isinstance(quantity, (int, float)) or quantity <= 0:
        return False, "quantity must be positive number"
    if not isinstance(price, (int, float)) or price <= 0:
        return False, "price must be positive number"
    
    # Check kill switch is not active
    if state.has_kill_switch:
        return False, "Kill switch is active - no orders allowed"
    
    # Check balance (simple check - must have enough for BUY order)
    if side == "BUY":
        required_balance = quantity * price
        available_balance = state.get_balance("USDT")
        if available_balance < required_balance:
            return False, f"Insufficient balance: need {required_balance}, have {available_balance}"
    
    return True, ""


def validate_cancel_order(command: CancelOrderCommand, state: TradingState) -> Tuple[bool, str]:
    """
    Validate cancel order command.
    
    Args:
        command: CancelOrderCommand
        state: Current TradingState
        
    Returns:
        Tuple[bool, str]: (is_valid, reason)
    """
    payload = command.payload
    
    # Check required fields
    if "order_id" not in payload:
        return False, "Missing required field: order_id"
    
    order_id = payload["order_id"]
    
    # Check order exists
    if order_id not in state.open_orders:
        return False, f"Order {order_id} not found or already filled"
    
    return True, ""


def validate_close_position(command: ClosePositionCommand, state: TradingState) -> Tuple[bool, str]:
    """
    Validate close position command.
    
    Args:
        command: ClosePositionCommand
        state: Current TradingState
        
    Returns:
        Tuple[bool, str]: (is_valid, reason)
    """
    payload = command.payload
    
    # Check required fields
    if "symbol" not in payload or "quantity" not in payload:
        return False, "Missing required fields: symbol, quantity"
    
    symbol = payload["symbol"]
    quantity = payload["quantity"]
    
    # Validate data types
    if not isinstance(symbol, str) or not symbol:
        return False, "symbol must be non-empty string"
    if not isinstance(quantity, (int, float)) or quantity <= 0:
        return False, "quantity must be positive number"
    
    # Check position exists and is large enough
    current_position = state.get_position(symbol)
    if abs(current_position) < quantity:
        return False, f"Position too small: have {abs(current_position)}, trying to close {quantity}"
    
    return True, ""


def validate_adjust_risk_limits(command: AdjustRiskLimitsCommand, state: TradingState) -> Tuple[bool, str]:
    """
    Validate adjust risk limits command.
    
    Args:
        command: AdjustRiskLimitsCommand
        state: Current TradingState
        
    Returns:
        Tuple[bool, str]: (is_valid, reason)
    """
    payload = command.payload
    
    # Check at least one field
    if not payload:
        return False, "Must specify at least one risk limit"
    
    # Validate each field if present
    if "max_position_size" in payload:
        if not isinstance(payload["max_position_size"], (int, float)) or payload["max_position_size"] <= 0:
            return False, "max_position_size must be positive number"
    
    if "max_daily_loss" in payload:
        if not isinstance(payload["max_daily_loss"], (int, float)) or payload["max_daily_loss"] <= 0:
            return False, "max_daily_loss must be positive number"
    
    if "max_leverage" in payload:
        if not isinstance(payload["max_leverage"], (int, float)) or payload["max_leverage"] <= 0:
            return False, "max_leverage must be positive number"
    
    return True, ""


def validate_activate_kill_switch(command: ActivateKillSwitchCommand, state: TradingState) -> Tuple[bool, str]:
    """
    Validate activate kill switch command.
    
    Args:
        command: ActivateKillSwitchCommand
        state: Current TradingState
        
    Returns:
        Tuple[bool, str]: (is_valid, reason)
    """
    payload = command.payload
    
    # Check required fields
    if "reason" not in payload:
        return False, "Missing required field: reason"
    
    reason = payload["reason"]
    if not isinstance(reason, str) or not reason:
        return False, "reason must be non-empty string"
    
    return True, ""


def validate_deactivate_kill_switch(command: DeactivateKillSwitchCommand, state: TradingState) -> Tuple[bool, str]:
    """
    Validate deactivate kill switch command.
    
    Args:
        command: DeactivateKillSwitchCommand
        state: Current TradingState
        
    Returns:
        Tuple[bool, str]: (is_valid, reason)
    """
    payload = command.payload
    
    # Check required fields
    if "reason" not in payload:
        return False, "Missing required field: reason"
    
    reason = payload["reason"]
    if not isinstance(reason, str) or not reason:
        return False, "reason must be non-empty string"
    
    return True, ""


# Validator registry
VALIDATORS = {
    CommandType.PLACE_ORDER: validate_place_order,
    CommandType.CANCEL_ORDER: validate_cancel_order,
    CommandType.CLOSE_POSITION: validate_close_position,
    CommandType.ADJUST_RISK_LIMITS: validate_adjust_risk_limits,
    CommandType.ACTIVATE_KILL_SWITCH: validate_activate_kill_switch,
    CommandType.DEACTIVATE_KILL_SWITCH: validate_deactivate_kill_switch,
}


def validate_command(command: Command, state: TradingState) -> Tuple[bool, str]:
    """
    Validate command against current state.
    
    Args:
        command: Command to validate
        state: Current TradingState
        
    Returns:
        Tuple[bool, str]: (is_valid, reason)
        
    Raises:
        RuntimeError: If command type not found.
    """
    if command.command_type not in VALIDATORS:
        raise RuntimeError(f"No validator for command type: {command.command_type}")
    
    validator = VALIDATORS[command.command_type]
    return validator(command, state)
