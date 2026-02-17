"""API routes for execution service."""

from datetime import datetime, timedelta
from typing import List
import logging

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse

from app.core.config import config
from app.core.exceptions import ExecutionError
from app.api.schemas import (
    OrderRequest,
    OrderResponse,
    PositionResponse,
    BalanceResponse,
    LedgerResponse,
    LedgerEntry,
    ExecutionResponse,
    ErrorResponse,
)
from app.engine.execution_engine import ExecutionEngine

# Import notification client from main
try:
    from app.main import notification_client
except ImportError:
    logging.warning("Notification client not available in routes")
    notification_client = None

logger = logging.getLogger(__name__)


# Global engine instance
_engine: ExecutionEngine = None


def get_engine() -> ExecutionEngine:
    """Get execution engine instance.

    Returns:
        ExecutionEngine
    """
    global _engine
    if _engine is None:
        _engine = ExecutionEngine()
    return _engine


def set_engine(engine: ExecutionEngine) -> None:
    """Set execution engine instance.

    Args:
        engine: ExecutionEngine instance
    """
    global _engine
    _engine = engine


router = APIRouter(prefix="/api/v1", tags=["execution"])


@router.post("/execute", response_model=ExecutionResponse)
async def execute_order(
    order_req: OrderRequest,
    engine: ExecutionEngine = Depends(get_engine),
) -> ExecutionResponse:
    """Submit and execute order.

    Args:
        order_req: Order submission request
        engine: Execution engine

    Returns:
        ExecutionResponse with order and fill details

    Raises:
        HTTPException: On execution error
    """
    try:
        order, fill = await engine.execute_order(order_req)

        # Send trade notification on successful execution
        if notification_client:
            try:
                notification_client.send_trade_notification(
                    user_id="execution_service",
                    symbol=order_req.symbol,
                    side=order_req.side,
                    quantity=order_req.quantity,
                    price=order_req.price if order_req.price else "market",
                    message=f"Order {order.order_id} executed successfully"
                )
            except Exception as e:
                logger.warning(f"Failed to send execution notification: {e}")

        return ExecutionResponse(
            success=True,
            order=order.to_response(),
            fill=fill.to_dict() if fill else None,
            message=f"Order {order.order_id} executed successfully",
        )

    except ExecutionError as e:
        # Send security alert on execution errors
        if notification_client:
            try:
                notification_client.send_security_alert(
                    user_id="execution_service",
                    alert_type="execution_error",
                    severity="medium",
                    message=f"Order execution error: {str(e)}"
                )
            except Exception as notif_err:
                logger.warning(f"Failed to send execution error notification: {notif_err}")
        
        raise HTTPException(
            status_code=e.http_status,
            detail=e.to_dict(),
        )
    except Exception as e:
        # Send critical alert on unexpected errors
        if notification_client:
            try:
                notification_client.send_security_alert(
                    user_id="execution_service",
                    alert_type="execution_critical_error",
                    severity="high",
                    message=f"Critical order execution error: {str(e)}"
                )
            except Exception as notif_err:
                logger.warning(f"Failed to send critical error notification: {notif_err}")
        
        raise HTTPException(
            status_code=500,
            detail={
                "error_code": "INTERNAL_ERROR",
                "message": str(e),
                "context": {},
            },
        )


@router.get("/orders/{order_id}", response_model=OrderResponse)
async def get_order(
    order_id: str,
    engine: ExecutionEngine = Depends(get_engine),
) -> OrderResponse:
    """Get order status.

    Args:
        order_id: Order ID
        engine: Execution engine

    Returns:
        OrderResponse

    Raises:
        HTTPException: If order not found
    """
    try:
        order = engine.get_order(order_id)
        return order.to_response()
    except ExecutionError as e:
        raise HTTPException(
            status_code=e.http_status,
            detail=e.to_dict(),
        )


@router.get("/positions", response_model=List[PositionResponse])
async def get_positions(
    engine: ExecutionEngine = Depends(get_engine),
) -> List[PositionResponse]:
    """Get open positions.

    Args:
        engine: Execution engine

    Returns:
        List of PositionResponse
    """
    positions = engine.positions.get_all_positions()
    return [
        PositionResponse(
            symbol=pos.symbol,
            side=pos.side,
            quantity=pos.quantity,
            entry_price=pos.entry_price,
            current_price=30000.0,  # Mock current price
            unrealized_pnl=0.0,  # Mock PnL
            realized_pnl=pos.realized_pnl,
            timestamp=pos.timestamp,
        )
        for pos in positions
    ]


@router.get("/balance", response_model=BalanceResponse)
async def get_balance(
    engine: ExecutionEngine = Depends(get_engine),
) -> BalanceResponse:
    """Get account balance.

    Args:
        engine: Execution engine

    Returns:
        BalanceResponse
    """
    acc = engine.account
    return BalanceResponse(
        balance=acc.balance,
        equity=acc.equity,
        used_margin=acc.used_margin,
        free_margin=acc.free_margin,
        timestamp=acc.timestamp,
    )


@router.get("/ledger", response_model=LedgerResponse)
async def get_ledger(
    engine: ExecutionEngine = Depends(get_engine),
) -> LedgerResponse:
    """Get trade ledger.

    Args:
        engine: Execution engine

    Returns:
        LedgerResponse
    """
    entries = engine.ledger.get_all()
    stats = engine.ledger.get_stats()

    return LedgerResponse(
        entries=[
            LedgerEntry(
                order_id=e.order_id,
                client_order_id=e.client_order_id,
                symbol=e.symbol,
                side=e.side,
                quantity=e.quantity,
                price=e.price,
                fees=e.fees,
                pnl=e.pnl,
                timestamp=e.timestamp,
                status=e.status,
            )
            for e in entries
        ],
        total_trades=stats.get("total_trades", 0),
        total_fees=stats.get("total_fees", 0),
        total_pnl=stats.get("total_pnl", 0),
        timestamp=datetime.utcnow(),
    )


@router.post("/reset")
async def reset_account(
    engine: ExecutionEngine = Depends(get_engine),
) -> dict:
    """Reset paper account.

    Args:
        engine: Execution engine

    Returns:
        Status dict
    """
    engine.reset_account()
    return {
        "status": "success",
        "message": "Account reset to initial state",
        "balance": engine.account.balance,
        "timestamp": datetime.utcnow().isoformat(),
    }


@router.get("/health")
async def health_check(
    engine: ExecutionEngine = Depends(get_engine),
) -> dict:
    """Health check.

    Args:
        engine: Execution engine

    Returns:
        Health status
    """
    return {
        "status": "healthy",
        "service": config.SERVICE_NAME,
        "environment": config.ENVIRONMENT,
        "mode": config.EXECUTION_MODE,
        "timestamp": datetime.utcnow().isoformat(),
    }
