"""Role-based access control (RBAC)."""

from enum import Enum
from typing import List, Set, Optional
from dataclasses import dataclass, field
from functools import wraps

from fastapi import HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthCredentials


class Role(str, Enum):
    """User roles."""

    ADMIN = "admin"
    RISK_MANAGER = "risk_manager"
    TRADER = "trader"
    AUDITOR = "auditor"


class Permission(str, Enum):
    """Permissions."""

    # Strategy permissions
    STRATEGY_CREATE = "strategy:create"
    STRATEGY_READ = "strategy:read"
    STRATEGY_UPDATE = "strategy:update"
    STRATEGY_DELETE = "strategy:delete"
    STRATEGY_ACTIVATE = "strategy:activate"
    STRATEGY_DEACTIVATE = "strategy:deactivate"

    # Risk management
    RISK_OVERRIDE = "risk:override"
    RISK_ADJUST_LIMITS = "risk:adjust_limits"
    RISK_VIEW = "risk:view"

    # Trading
    TRADE_EXECUTE = "trade:execute"
    TRADE_CANCEL = "trade:cancel"

    # Emergency controls
    KILL_SWITCH = "control:kill_switch"
    CIRCUIT_BREAKER = "control:circuit_breaker"

    # Audit & compliance
    AUDIT_READ = "audit:read"
    AUDIT_EXPORT = "audit:export"

    # Admin
    ADMIN_ACCESS = "admin:access"
    USER_MANAGE = "admin:user_manage"
    CONFIG_CHANGE = "admin:config_change"


@dataclass
class UserRole:
    """User with roles and permissions."""

    user_id: str
    username: str
    roles: Set[Role] = field(default_factory=set)
    permissions: Set[Permission] = field(default_factory=set)

    def has_role(self, role: Role) -> bool:
        """Check if user has role.

        Args:
            role: Role to check.

        Returns:
            True if user has role.
        """
        return role in self.roles

    def has_permission(self, permission: Permission) -> bool:
        """Check if user has permission.

        Args:
            permission: Permission to check.

        Returns:
            True if user has permission.
        """
        # Admin has all permissions
        if self.has_role(Role.ADMIN):
            return True
        return permission in self.permissions

    def add_role(self, role: Role) -> None:
        """Add role to user.

        Args:
            role: Role to add.
        """
        self.roles.add(role)

    def remove_role(self, role: Role) -> None:
        """Remove role from user.

        Args:
            role: Role to remove.
        """
        self.roles.discard(role)


# Default role permissions
ROLE_PERMISSIONS = {
    Role.ADMIN: {
        Permission.STRATEGY_CREATE,
        Permission.STRATEGY_READ,
        Permission.STRATEGY_UPDATE,
        Permission.STRATEGY_DELETE,
        Permission.STRATEGY_ACTIVATE,
        Permission.STRATEGY_DEACTIVATE,
        Permission.RISK_OVERRIDE,
        Permission.RISK_ADJUST_LIMITS,
        Permission.RISK_VIEW,
        Permission.TRADE_EXECUTE,
        Permission.TRADE_CANCEL,
        Permission.KILL_SWITCH,
        Permission.CIRCUIT_BREAKER,
        Permission.AUDIT_READ,
        Permission.AUDIT_EXPORT,
        Permission.ADMIN_ACCESS,
        Permission.USER_MANAGE,
        Permission.CONFIG_CHANGE,
    },
    Role.RISK_MANAGER: {
        Permission.STRATEGY_READ,
        Permission.RISK_OVERRIDE,
        Permission.RISK_ADJUST_LIMITS,
        Permission.RISK_VIEW,
        Permission.KILL_SWITCH,
        Permission.CIRCUIT_BREAKER,
        Permission.AUDIT_READ,
    },
    Role.TRADER: {
        Permission.STRATEGY_READ,
        Permission.STRATEGY_ACTIVATE,
        Permission.STRATEGY_DEACTIVATE,
        Permission.TRADE_EXECUTE,
        Permission.TRADE_CANCEL,
        Permission.RISK_VIEW,
        Permission.AUDIT_READ,
    },
    Role.AUDITOR: {
        Permission.STRATEGY_READ,
        Permission.RISK_VIEW,
        Permission.AUDIT_READ,
        Permission.AUDIT_EXPORT,
    },
}


def assign_role_permissions(user: UserRole, role: Role) -> None:
    """Assign default permissions for a role.

    Args:
        user: User to assign permissions to.
        role: Role to assign.
    """
    permissions = ROLE_PERMISSIONS.get(role, set())
    user.permissions.update(permissions)


def enforce_permission(required_permission: Permission):
    """Enforce permission requirement.

    Args:
        required_permission: Permission required.

    Returns:
        Dependency function.
    """

    def check_permission(user: UserRole = Depends()) -> UserRole:
        """Check if user has permission.

        Args:
            user: User to check.

        Returns:
            User if authorized.

        Raises:
            HTTPException: If not authorized.
        """
        if not user.has_permission(required_permission):
            raise HTTPException(
                status_code=403,
                detail=f"Permission denied: requires {required_permission.value}",
            )
        return user

    return check_permission


def enforce_role(required_role: Role):
    """Enforce role requirement.

    Args:
        required_role: Role required.

    Returns:
        Dependency function.
    """

    def check_role(user: UserRole = Depends()) -> UserRole:
        """Check if user has role.

        Args:
            user: User to check.

        Returns:
            User if authorized.

        Raises:
            HTTPException: If not authorized.
        """
        if not user.has_role(required_role):
            raise HTTPException(
                status_code=403,
                detail=f"Access denied: requires {required_role.value} role",
            )
        return user

    return check_role
