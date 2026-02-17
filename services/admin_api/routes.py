"""Admin API routes."""

from fastapi import APIRouter, Depends, HTTPException
from governance.rbac import UserRole, Permission

from .schemas import (
    KillSwitchRequest,
    StrategyStatusUpdate,
    RiskLimitUpdate,
    ApprovalRequest,
    CircuitBreakerReset,
    StatusResponse,
)
from .dependencies import get_current_user, require_permission


router = APIRouter(prefix="/admin", tags=["admin"])

# Global state - in production, inject via FastAPI app
_emergency_controls = None
_risk_enforcer = None
_alert_manager = None
_audit_logger = None
_approval_manager = None


def set_services(emergency_controls, risk_enforcer, alert_manager, audit_logger, approval_manager):
    """Set service instances (dependency injection).

    Args:
        emergency_controls: EmergencyControls instance.
        risk_enforcer: RealTimeRiskEnforcer instance.
        alert_manager: AlertManager instance.
        audit_logger: AuditLogger instance.
        approval_manager: ApprovalManager instance.
    """
    global _emergency_controls, _risk_enforcer, _alert_manager, _audit_logger, _approval_manager
    _emergency_controls = emergency_controls
    _risk_enforcer = risk_enforcer
    _alert_manager = alert_manager
    _audit_logger = audit_logger
    _approval_manager = approval_manager


# Health check
@router.get("/health", response_model=StatusResponse)
async def health_check() -> StatusResponse:
    """Health check endpoint."""
    return StatusResponse(status="ok", message="Admin API is running")


# Kill switch controls
@router.post("/kill-switch", response_model=StatusResponse)
async def toggle_kill_switch(
    req: KillSwitchRequest,
    user: UserRole = Depends(require_permission(Permission.KILL_SWITCH)),
) -> StatusResponse:
    """Activate or deactivate global kill switch.

    Args:
        req: Kill switch request.
        user: Current user.

    Returns:
        Status response.
    """
    if _emergency_controls is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    if req.action == "activate":
        from safety.kill_switch import KillSwitchReason
        _emergency_controls.activate_global_kill_switch(
            reason=KillSwitchReason.MANUAL,
            triggered_by=user.user_id,
            force_close=req.force_close,
        )
        return StatusResponse(
            status="ok",
            message="Kill switch activated",
            data=_emergency_controls.kill_switch_manager.get_status(),
        )
    elif req.action == "deactivate":
        _emergency_controls.deactivate_global_kill_switch(user.user_id)
        return StatusResponse(
            status="ok",
            message="Kill switch deactivated",
            data=_emergency_controls.kill_switch_manager.get_status(),
        )
    else:
        raise HTTPException(status_code=400, detail="Invalid action")


@router.get("/kill-switch/status", response_model=StatusResponse)
async def get_kill_switch_status(
    user: UserRole = Depends(get_current_user),
) -> StatusResponse:
    """Get kill switch status."""
    if _emergency_controls is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    return StatusResponse(
        status="ok",
        data=_emergency_controls.kill_switch_manager.get_status(),
    )


# Strategy controls
@router.post("/strategies/{strategy_id}/status", response_model=StatusResponse)
async def update_strategy_status(
    strategy_id: str,
    req: StrategyStatusUpdate,
    user: UserRole = Depends(require_permission(Permission.STRATEGY_DEACTIVATE)),
) -> StatusResponse:
    """Enable or disable strategy."""
    if _emergency_controls is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    if req.action == "enable":
        _emergency_controls.enable_strategy(strategy_id)
        return StatusResponse(
            status="ok",
            message=f"Strategy {strategy_id} enabled",
        )
    elif req.action == "disable":
        _emergency_controls.disable_strategy(
            strategy_id,
            req.reason or "Admin action",
        )
        return StatusResponse(
            status="ok",
            message=f"Strategy {strategy_id} disabled",
        )
    else:
        raise HTTPException(status_code=400, detail="Invalid action")


# Circuit breaker controls
@router.post("/circuit-breakers/reset", response_model=StatusResponse)
async def reset_circuit_breaker(
    req: CircuitBreakerReset,
    user: UserRole = Depends(require_permission(Permission.CIRCUIT_BREAKER)),
) -> StatusResponse:
    """Reset circuit breaker(s)."""
    if _emergency_controls is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    if req.symbol:
        _emergency_controls.circuit_breaker_manager.reset_all()
        return StatusResponse(
            status="ok",
            message=f"Circuit breaker reset for {req.symbol}",
        )
    else:
        _emergency_controls.circuit_breaker_manager.reset_all()
        return StatusResponse(
            status="ok",
            message="All circuit breakers reset",
        )


# Risk management
@router.post("/risk/limits", response_model=StatusResponse)
async def update_risk_limits(
    req: RiskLimitUpdate,
    user: UserRole = Depends(require_permission(Permission.RISK_ADJUST_LIMITS)),
) -> StatusResponse:
    """Update risk limits."""
    if _risk_enforcer is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    if req.max_portfolio_size:
        from decimal import Decimal
        _risk_enforcer.limits.max_portfolio_size = Decimal(str(req.max_portfolio_size))

    if req.max_position_size:
        from decimal import Decimal
        _risk_enforcer.limits.max_position_size = Decimal(str(req.max_position_size))

    if req.max_daily_loss:
        from decimal import Decimal
        _risk_enforcer.limits.max_daily_loss = Decimal(str(req.max_daily_loss))

    if req.max_drawdown_pct:
        _risk_enforcer.limits.max_drawdown_pct = req.max_drawdown_pct

    if req.symbol_limits:
        from decimal import Decimal
        for symbol, limit in req.symbol_limits.items():
            _risk_enforcer.limits.set_symbol_limit(symbol, Decimal(str(limit)))

    return StatusResponse(
        status="ok",
        message="Risk limits updated",
        data=_risk_enforcer.get_status(),
    )


@router.get("/risk/status", response_model=StatusResponse)
async def get_risk_status(
    user: UserRole = Depends(require_permission(Permission.RISK_VIEW)),
) -> StatusResponse:
    """Get risk status."""
    if _risk_enforcer is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    return StatusResponse(
        status="ok",
        data=_risk_enforcer.get_status(),
    )


# Alerts
@router.get("/alerts", response_model=StatusResponse)
async def get_alerts(
    user: UserRole = Depends(get_current_user),
) -> StatusResponse:
    """Get current alerts."""
    if _alert_manager is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    return StatusResponse(
        status="ok",
        data=_alert_manager.get_status(),
    )


# Approvals
@router.get("/approvals/pending", response_model=StatusResponse)
async def get_pending_approvals(
    user: UserRole = Depends(get_current_user),
) -> StatusResponse:
    """Get pending approvals."""
    if _approval_manager is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    pending = _approval_manager.get_pending_approvals()
    return StatusResponse(
        status="ok",
        data=[
            {
                "request_id": req.request_id,
                "type": req.approval_type.value,
                "description": req.description,
                "requested_by": req.requested_by,
                "created_at": req.created_at.isoformat(),
            }
            for req in pending
        ],
    )


@router.post("/approvals/{request_id}/approve", response_model=StatusResponse)
async def approve_request(
    request_id: str,
    user: UserRole = Depends(require_permission(Permission.RISK_OVERRIDE)),
) -> StatusResponse:
    """Approve a request."""
    if _approval_manager is None:
        raise HTTPException(status_code=503, detail="Services not initialized")

    success = _approval_manager.approve_request(
        request_id,
        user.user_id,
        f"Approved by {user.username}",
    )

    if not success:
        raise HTTPException(status_code=404, detail="Request not found")

    return StatusResponse(
        status="ok",
        message="Request approved",
    )


# System status
@router.get("/status", response_model=StatusResponse)
async def get_system_status(
    user: UserRole = Depends(get_current_user),
) -> StatusResponse:
    """Get overall system status."""
    data = {}

    if _emergency_controls:
        data["emergency_controls"] = _emergency_controls.get_status()

    if _risk_enforcer:
        data["risk"] = _risk_enforcer.get_status()

    if _alert_manager:
        data["alerts"] = _alert_manager.get_status()

    return StatusResponse(
        status="ok",
        data=data,
    )
