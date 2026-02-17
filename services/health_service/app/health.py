from fastapi import APIRouter
from datetime import datetime

router = APIRouter()

@router.get("/health/live")
def liveness():
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat()
    }

@router.get("/health/ready")
def readiness():
    # In future phases: check DB, Redis, event bus
    return {
        "status": "ready",
        "checks": {
            "config_loaded": True
        }
    }
