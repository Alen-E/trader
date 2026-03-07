"""Routes init."""
from fastapi import APIRouter
from .users import router as users_router
from .admin import router as admin_router
from .auth import router as auth_router
from .auth_sessions import router as auth_sessions_router

router = APIRouter()
router.include_router(auth_router)
router.include_router(auth_sessions_router)
router.include_router(users_router)
router.include_router(admin_router)

__all__ = ["router"]
