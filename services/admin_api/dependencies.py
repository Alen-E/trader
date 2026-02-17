"""Admin API dependencies."""

from typing import Optional
from governance.rbac import UserRole, Role, Permission


# Mock current user - in production, use JWT/OAuth
_current_user: Optional[UserRole] = None


def set_current_user(user: UserRole) -> None:
    """Set current user for testing.

    Args:
        user: UserRole instance.
    """
    global _current_user
    _current_user = user


def get_current_user() -> UserRole:
    """Get current user.

    Returns:
        UserRole instance.

    Raises:
        HTTPException: If not authenticated.
    """
    if _current_user is None:
        # Default admin user for development
        admin = UserRole(
            user_id="admin",
            username="admin",
            roles={Role.ADMIN},
        )
        # Auto-assign permissions
        from governance.rbac import assign_role_permissions
        for role in admin.roles:
            assign_role_permissions(admin, role)
        return admin

    return _current_user


def require_permission(permission: Permission):
    """Require specific permission.

    Args:
        permission: Required permission.

    Returns:
        Dependency function.
    """
    def check(user: UserRole = None) -> UserRole:
        """Check permission.

        Args:
            user: Current user.

        Returns:
            User if authorized.

        Raises:
            HTTPException: If not authorized.
        """
        if user is None:
            user = get_current_user()

        if not user.has_permission(permission):
            from fastapi import HTTPException
            raise HTTPException(
                status_code=403,
                detail=f"Requires {permission.value}",
            )
        return user

    return check
