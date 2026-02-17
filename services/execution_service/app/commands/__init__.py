"""Phase 9: Command Engine Module."""

from app.commands.base import (
    Command,
    CommandType,
    CommandSource,
    PlaceOrderCommand,
    CancelOrderCommand,
    ClosePositionCommand,
    AdjustRiskLimitsCommand,
    ActivateKillSwitchCommand,
    DeactivateKillSwitchCommand,
)
from app.commands.validators import validate_command
from app.commands.handlers import (
    handle_place_order,
    handle_cancel_order,
    handle_close_position,
    handle_adjust_risk_limits,
    handle_activate_kill_switch,
    handle_deactivate_kill_switch,
)
from app.commands.bus import CommandBus

__all__ = [
    "Command",
    "CommandType",
    "CommandSource",
    "PlaceOrderCommand",
    "CancelOrderCommand",
    "ClosePositionCommand",
    "AdjustRiskLimitsCommand",
    "ActivateKillSwitchCommand",
    "DeactivateKillSwitchCommand",
    "validate_command",
    "handle_place_order",
    "handle_cancel_order",
    "handle_close_position",
    "handle_adjust_risk_limits",
    "handle_activate_kill_switch",
    "handle_deactivate_kill_switch",
    "CommandBus",
]
