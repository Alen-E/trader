"""Permission management and enforcement."""

from enum import Enum
from typing import Set
from dataclasses import dataclass


class Permissions(str, Enum):
    """All available permissions."""

    # Strategy
    STRATEGY_CREATE = "strategy:create"
    STRATEGY_READ = "strategy:read"
    STRATEGY_UPDATE = "strategy:update"
    STRATEGY_DELETE = "strategy:delete"
    STRATEGY_ACTIVATE = "strategy:activate"
    STRATEGY_DEACTIVATE = "strategy:deactivate"

    # Risk
    RISK_VIEW = "risk:view"
    RISK_OVERRIDE = "risk:override"
    RISK_ADJUST = "risk:adjust"

    # Trading
    TRADE_EXECUTE = "trade:execute"
    TRADE_CANCEL = "trade:cancel"

    # Emergency
    EMERGENCY_STOP = "emergency:stop"
    CIRCUIT_BREAK = "emergency:circuit_break"

    # Audit
    AUDIT_VIEW = "audit:view"
    AUDIT_EXPORT = "audit:export"

    # Admin
    ADMIN = "admin"
    USER_MANAGE = "admin:user_manage"


@dataclass
class PermissionSet:
    """Set of permissions for a role."""

    role_name: str
    permissions: Set[Permissions]

    def has_permission(self, permission: Permissions) -> bool:
        """Check if permission is in set.

        Args:
            permission: Permission to check.

        Returns:
            True if permission is in set.
        """
        return permission in self.permissions

    def add_permission(self, permission: Permissions) -> None:
        """Add permission to set.

        Args:
            permission: Permission to add.
        """
        self.permissions.add(permission)

    def remove_permission(self, permission: Permissions) -> None:
        """Remove permission from set.

        Args:
            permission: Permission to remove.
        """
        self.permissions.discard(permission)
