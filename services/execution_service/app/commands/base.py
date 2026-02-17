"""
Phase 9: Command Base Classes and Enums.

Commands are INTENT - the user/AI wants something to happen.
Commands are NOT replayed, NOT state.
Commands produce EVENTS (facts).
"""

from dataclasses import dataclass
from enum import Enum
from typing import Dict, Any, Optional
from uuid import UUID, uuid4


class CommandType(Enum):
    """All possible command types."""
    
    PLACE_ORDER = "PLACE_ORDER"
    CANCEL_ORDER = "CANCEL_ORDER"
    CLOSE_POSITION = "CLOSE_POSITION"
    ADJUST_RISK_LIMITS = "ADJUST_RISK_LIMITS"
    ACTIVATE_KILL_SWITCH = "ACTIVATE_KILL_SWITCH"
    DEACTIVATE_KILL_SWITCH = "DEACTIVATE_KILL_SWITCH"


class CommandSource(Enum):
    """Source of command."""
    
    USER = "USER"
    STRATEGY = "STRATEGY"
    AI = "AI"
    SYSTEM = "SYSTEM"


@dataclass(frozen=True)
class Command:
    """
    Base command class.
    
    Commands are INTENT - they express what we want to happen.
    They are NOT replayed.
    They produce EVENTS.
    
    Attributes:
        command_id: Unique command identifier
        command_type: Type of command
        source: Origin of command
        payload: Command-specific data
        requested_sequence: Optional sequence requirement
    """
    
    command_id: UUID
    command_type: CommandType
    source: CommandSource
    payload: Dict[str, Any]
    requested_sequence: Optional[int] = None

    def __post_init__(self) -> None:
        """Validate command structure."""
        if not isinstance(self.command_id, UUID):
            raise RuntimeError("command_id must be UUID")
        if not isinstance(self.command_type, CommandType):
            raise RuntimeError("command_type must be CommandType")
        if not isinstance(self.source, CommandSource):
            raise RuntimeError("source must be CommandSource")
        if not isinstance(self.payload, dict):
            raise RuntimeError("payload must be dict")
        if self.requested_sequence is not None and self.requested_sequence < 0:
            raise RuntimeError("requested_sequence must be non-negative")

    @classmethod
    def create(
        cls,
        command_type: CommandType,
        source: CommandSource,
        payload: Dict[str, Any],
        requested_sequence: Optional[int] = None,
    ) -> "Command":
        """
        Factory method to create command.
        
        Args:
            command_type: Type of command
            source: Origin
            payload: Command data
            requested_sequence: Optional sequence requirement
            
        Returns:
            Command: New command with UUID
        """
        return cls(
            command_id=uuid4(),
            command_type=command_type,
            source=source,
            payload=payload,
            requested_sequence=requested_sequence,
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert command to dict."""
        return {
            "command_id": str(self.command_id),
            "command_type": self.command_type.value,
            "source": self.source.value,
            "payload": self.payload,
            "requested_sequence": self.requested_sequence,
        }


@dataclass(frozen=True)
class PlaceOrderCommand(Command):
    """Place order command."""
    
    @classmethod
    def create(
        cls,
        symbol: str,
        side: str,
        quantity: float,
        price: float,
        source: CommandSource = CommandSource.USER,
    ) -> "PlaceOrderCommand":
        """
        Create place order command.
        
        Args:
            symbol: Asset symbol
            side: BUY or SELL
            quantity: Order quantity
            price: Order price
            source: Command source
            
        Returns:
            PlaceOrderCommand: New command
        """
        payload = {
            "symbol": symbol,
            "side": side,
            "quantity": quantity,
            "price": price,
        }
        base = Command.create(
            command_type=CommandType.PLACE_ORDER,
            source=source,
            payload=payload,
        )
        return cls(
            command_id=base.command_id,
            command_type=base.command_type,
            source=base.source,
            payload=base.payload,
            requested_sequence=base.requested_sequence,
        )


@dataclass(frozen=True)
class CancelOrderCommand(Command):
    """Cancel order command."""
    
    @classmethod
    def create(
        cls,
        order_id: str,
        source: CommandSource = CommandSource.USER,
    ) -> "CancelOrderCommand":
        """
        Create cancel order command.
        
        Args:
            order_id: Order to cancel
            source: Command source
            
        Returns:
            CancelOrderCommand: New command
        """
        payload = {"order_id": order_id}
        base = Command.create(
            command_type=CommandType.CANCEL_ORDER,
            source=source,
            payload=payload,
        )
        return cls(
            command_id=base.command_id,
            command_type=base.command_type,
            source=base.source,
            payload=base.payload,
            requested_sequence=base.requested_sequence,
        )


@dataclass(frozen=True)
class ClosePositionCommand(Command):
    """Close position command."""
    
    @classmethod
    def create(
        cls,
        symbol: str,
        quantity: float,
        source: CommandSource = CommandSource.USER,
    ) -> "ClosePositionCommand":
        """
        Create close position command.
        
        Args:
            symbol: Asset symbol
            quantity: Quantity to close
            source: Command source
            
        Returns:
            ClosePositionCommand: New command
        """
        payload = {
            "symbol": symbol,
            "quantity": quantity,
        }
        base = Command.create(
            command_type=CommandType.CLOSE_POSITION,
            source=source,
            payload=payload,
        )
        return cls(
            command_id=base.command_id,
            command_type=base.command_type,
            source=base.source,
            payload=base.payload,
            requested_sequence=base.requested_sequence,
        )


@dataclass(frozen=True)
class AdjustRiskLimitsCommand(Command):
    """Adjust risk limits command."""
    
    @classmethod
    def create(
        cls,
        max_position_size: Optional[float] = None,
        max_daily_loss: Optional[float] = None,
        max_leverage: Optional[float] = None,
        source: CommandSource = CommandSource.SYSTEM,
    ) -> "AdjustRiskLimitsCommand":
        """
        Create adjust risk limits command.
        
        Args:
            max_position_size: New max position size
            max_daily_loss: New max daily loss
            max_leverage: New max leverage
            source: Command source
            
        Returns:
            AdjustRiskLimitsCommand: New command
        """
        payload = {}
        if max_position_size is not None:
            payload["max_position_size"] = max_position_size
        if max_daily_loss is not None:
            payload["max_daily_loss"] = max_daily_loss
        if max_leverage is not None:
            payload["max_leverage"] = max_leverage
        
        base = Command.create(
            command_type=CommandType.ADJUST_RISK_LIMITS,
            source=source,
            payload=payload,
        )
        return cls(
            command_id=base.command_id,
            command_type=base.command_type,
            source=base.source,
            payload=base.payload,
            requested_sequence=base.requested_sequence,
        )


@dataclass(frozen=True)
class ActivateKillSwitchCommand(Command):
    """Activate kill switch command."""
    
    @classmethod
    def create(
        cls,
        reason: str,
        source: CommandSource = CommandSource.SYSTEM,
    ) -> "ActivateKillSwitchCommand":
        """
        Create activate kill switch command.
        
        Args:
            reason: Reason for activation
            source: Command source
            
        Returns:
            ActivateKillSwitchCommand: New command
        """
        payload = {"reason": reason}
        base = Command.create(
            command_type=CommandType.ACTIVATE_KILL_SWITCH,
            source=source,
            payload=payload,
        )
        return cls(
            command_id=base.command_id,
            command_type=base.command_type,
            source=base.source,
            payload=base.payload,
            requested_sequence=base.requested_sequence,
        )


@dataclass(frozen=True)
class DeactivateKillSwitchCommand(Command):
    """Deactivate kill switch command."""
    
    @classmethod
    def create(
        cls,
        reason: str,
        source: CommandSource = CommandSource.SYSTEM,
    ) -> "DeactivateKillSwitchCommand":
        """
        Create deactivate kill switch command.
        
        Args:
            reason: Reason for deactivation
            source: Command source
            
        Returns:
            DeactivateKillSwitchCommand: New command
        """
        payload = {"reason": reason}
        base = Command.create(
            command_type=CommandType.DEACTIVATE_KILL_SWITCH,
            source=source,
            payload=payload,
        )
        return cls(
            command_id=base.command_id,
            command_type=base.command_type,
            source=base.source,
            payload=base.payload,
            requested_sequence=base.requested_sequence,
        )
