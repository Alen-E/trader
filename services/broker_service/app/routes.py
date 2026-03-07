"""Broker Service API Routes

Exposes endpoints for:
- Order placement (market, limit, stop-loss, take-profit)
- Order cancellation
- Order status
- Account balance
- Open positions
- Exchange information
"""

import logging
from decimal import Decimal
from typing import Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Header
from sqlalchemy.orm import Session
from pydantic import BaseModel, Field

from app.database import get_db, BrokerOrder, BrokerFill, BrokerBalance, BrokerAuditLog, ExchangeInfo
from app.binance_client import BinanceClient, BinanceClientError

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/broker", tags=["broker"])


# ============================================================
# SCHEMAS
# ============================================================

class OrderRequest(BaseModel):
    """Order placement request"""
    user_id: str
    symbol: str
    side: str  # BUY or SELL
    order_type: str  # market, limit, stop_loss, take_profit
    quantity: Decimal
    price: Optional[Decimal] = None
    stop_price: Optional[Decimal] = None
    client_order_id: Optional[str] = None


class OrderResponse(BaseModel):
    """Order response"""
    order_id: str
    broker_order_id: str
    symbol: str
    side: str
    order_type: str
    quantity: Decimal
    price: Optional[Decimal]
    status: str
    created_at: datetime


class CancelOrderRequest(BaseModel):
    """Cancel order request"""
    user_id: str
    symbol: str
    order_id: str


class AccountResponse(BaseModel):
    """Account info response"""
    balances: dict  # {asset: {free, locked, total}}
    total_usd_value: Decimal
    timestamp: datetime


class ExchangeInfoResponse(BaseModel):
    """Exchange info response"""
    symbols: list
    filters: dict
    timestamp: datetime


# ============================================================
# HELPER FUNCTIONS
# ============================================================

async def get_binance_client(
    user_id: str,
    db: Session = Depends(get_db)
) -> BinanceClient:
    """Get configured Binance client for user.
    
    Args:
        user_id: User ID
        db: Database session
        
    Returns:
        Configured BinanceClient
    """
    # In production, fetch API keys from secure vault for user
    # For now, use environment variables
    testnet = os.getenv("BINANCE_TESTNET", "true").lower() == "true"
    client = BinanceClient(testnet=testnet)
    return client


def audit_log(
    db: Session,
    user_id: str,
    operation: str,
    success: bool,
    message: str = None,
    order_id: str = None,
    symbol: str = None,
    ip_address: str = None
):
    """Log operation to audit trail.
    
    Args:
        db: Database session
        user_id: User ID
        operation: Operation name
        success: Whether operation succeeded
        message: Optional message
        order_id: Optional order ID
        symbol: Optional symbol
        ip_address: Request IP
    """
    log = BrokerAuditLog(
        user_id=user_id,
        broker_type="binance",
        operation=operation,
        success=success,
        message=message,
        order_id=order_id,
        symbol=symbol,
        ip_address=ip_address
    )
    db.add(log)
    db.commit()


# ============================================================
# ORDER ENDPOINTS
# ============================================================

@router.post("/orders", response_model=OrderResponse)
async def place_order(
    request: OrderRequest,
    db: Session = Depends(get_db),
    x_forwarded_for: Optional[str] = Header(None)
):
    """Place an order on Binance.
    
    Supported order types:
    - market: Market order (price not required)
    - limit: Limit order (price required)
    - stop_loss: Stop-loss order (stop_price required)
    - take_profit: Take-profit order (stop_price required)
    
    Args:
        request: Order details
        db: Database session
        x_forwarded_for: Client IP for audit logging
        
    Returns:
        Order confirmation
        
    Raises:
        HTTPException: If order placement fails
    """
    try:
        # Validate request
        if request.order_type == "limit" and not request.price:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="price required for limit orders"
            )
        
        if request.order_type in ["stop_loss", "take_profit"] and not request.stop_price:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="stop_price required for stop orders"
            )
        
        # Get Binance client
        client = await get_binance_client(request.user_id, db)
        
        # Place order on Binance
        binance_response = await client.place_order(
            symbol=request.symbol,
            side=request.side,
            order_type=request.order_type,
            quantity=request.quantity,
            price=request.price,
            client_order_id=request.client_order_id,
            stop_price=request.stop_price
        )
        
        # Record in database
        broker_order = BrokerOrder(
            user_id=request.user_id,
            broker_type="binance",
            internal_order_id=request.client_order_id or f"ORD-{int(time.time()*1000)}",
            broker_order_id=str(binance_response.get("orderId")),
            client_order_id=request.client_order_id,
            symbol=request.symbol,
            side=request.side,
            order_type=request.order_type,
            quantity=request.quantity,
            price=request.price,
            stop_price=request.stop_price,
            status="open"
        )
        
        db.add(broker_order)
        db.commit()
        db.refresh(broker_order)
        
        # Audit log
        audit_log(
            db, request.user_id, "place_order", True,
            f"Placed {request.order_type} {request.side} order",
            str(broker_order.id), request.symbol, x_forwarded_for
        )
        
        await client.close()
        
        return OrderResponse(
            order_id=str(broker_order.id),
            broker_order_id=broker_order.broker_order_id,
            symbol=request.symbol,
            side=request.side,
            order_type=request.order_type,
            quantity=request.quantity,
            price=request.price,
            status="open",
            created_at=broker_order.created_at
        )
    
    except BinanceClientError as e:
        audit_log(db, request.user_id, "place_order", False, str(e), symbol=request.symbol, ip_address=x_forwarded_for)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    
    except Exception as e:
        logger.exception(f"Order placement error: {e}")
        audit_log(db, request.user_id, "place_order", False, str(e), symbol=request.symbol, ip_address=x_forwarded_for)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Order placement failed")


@router.delete("/orders/{order_id}")
async def cancel_order(
    order_id: str,
    request: CancelOrderRequest,
    db: Session = Depends(get_db),
    x_forwarded_for: Optional[str] = Header(None)
):
    """Cancel an order.
    
    Args:
        order_id: Internal order ID or Binance order ID
        request: Cancellation details
        db: Database session
        x_forwarded_for: Client IP
        
    Returns:
        Cancellation confirmation
    """
    try:
        # Get order from database
        order = db.query(BrokerOrder).filter(BrokerOrder.id == order_id).first()
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
        
        # Get Binance client
        client = await get_binance_client(request.user_id, db)
        
        # Cancel on Binance
        await client.cancel_order(
            symbol=request.symbol,
            order_id=order.broker_order_id
        )
        
        # Update database
        order.status = "cancelled"
        order.cancelled_at = datetime.utcnow()
        db.commit()
        
        # Audit log
        audit_log(db, request.user_id, "cancel_order", True, "Order cancelled", str(order.id), request.symbol, x_forwarded_for)
        
        await client.close()
        
        return {"message": "Order cancelled", "order_id": order_id}
    
    except BinanceClientError as e:
        audit_log(db, request.user_id, "cancel_order", False, str(e), order_id, request.symbol, x_forwarded_for)
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    
    except Exception as e:
        logger.exception(f"Order cancellation error: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Cancellation failed")


@router.get("/orders/{order_id}")
async def get_order_status(
    order_id: str,
    user_id: str,
    symbol: str,
    db: Session = Depends(get_db)
):
    """Get order status.
    
    Args:
        order_id: Order ID
        user_id: User ID for authorization
        symbol: Trading pair
        db: Database session
        
    Returns:
        Order details
    """
    try:
        # Get order from database
        order = db.query(BrokerOrder).filter(
            BrokerOrder.id == order_id,
            BrokerOrder.user_id == user_id
        ).first()
        
        if not order:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
        
        # Get latest status from Binance
        client = await get_binance_client(user_id, db)
        binance_order = await client.get_order(symbol=symbol, order_id=order.broker_order_id)
        
        # Update local status
        order.status = binance_order.get("status", "").lower()
        order.filled_quantity = Decimal(binance_order.get("executedQty", 0))
        db.commit()
        
        await client.close()
        
        return {
            "order_id": order_id,
            "symbol": symbol,
            "side": order.side,
            "quantity": order.quantity,
            "filled_quantity": order.filled_quantity,
            "price": order.price,
            "status": order.status,
            "created_at": order.created_at,
            "filled_at": order.filled_at
        }
    
    except BinanceClientError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.exception(f"Error fetching order status: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to fetch order status")


# ============================================================
# ACCOUNT ENDPOINTS
# ============================================================

@router.get("/account")
async def get_account_info(
    user_id: str,
    db: Session = Depends(get_db)
) -> AccountResponse:
    """Get account information and balances.
    
    Args:
        user_id: User ID
        db: Database session
        
    Returns:
        Account info with balances
    """
    try:
        client = await get_binance_client(user_id, db)
        account_data = await client.get_account()
        
        # Process balances
        balances = {}
        total_usd = Decimal(0)
        
        for balance in account_data.get("balances", []):
            asset = balance["asset"]
            free = Decimal(balance["free"])
            locked = Decimal(balance["locked"])
            
            balances[asset] = {
                "free": float(free),
                "locked": float(locked),
                "total": float(free + locked)
            }
        
        # Store balance snapshot
        for asset, amounts in balances.items():
            balance_record = BrokerBalance(
                user_id=user_id,
                broker_type="binance",
                asset=asset,
                free_balance=Decimal(amounts["free"]),
                locked_balance=Decimal(amounts["locked"]),
                total_balance=Decimal(amounts["total"]),
                synced_at=datetime.utcnow(),
                is_latest=True
            )
            db.add(balance_record)
        
        db.commit()
        await client.close()
        
        return AccountResponse(
            balances=balances,
            total_usd_value=total_usd,
            timestamp=datetime.utcnow()
        )
    
    except BinanceClientError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.exception(f"Error fetching account info: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to fetch account info")


@router.get("/open-orders")
async def get_open_orders(
    user_id: str,
    symbol: Optional[str] = None,
    db: Session = Depends(get_db)
):
    """Get open orders.
    
    Args:
        user_id: User ID
        symbol: Optional symbol filter
        db: Database session
        
    Returns:
        List of open orders
    """
    try:
        client = await get_binance_client(user_id, db)
        orders = await client.get_open_orders(symbol=symbol)
        
        await client.close()
        
        return [
            {
                "order_id": o.get("orderId"),
                "symbol": o.get("symbol"),
                "side": o.get("side"),
                "price": o.get("price"),
                "quantity": o.get("origQty"),
                "filled": o.get("executedQty"),
                "status": o.get("status"),
                "time": o.get("time")
            }
            for o in orders
        ]
    
    except BinanceClientError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.exception(f"Error fetching open orders: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to fetch open orders")


# ============================================================
# EXCHANGE INFO ENDPOINTS
# ============================================================

@router.get("/exchange-info")
async def get_exchange_info(
    symbol: Optional[str] = None,
    db: Session = Depends(get_db)
) -> ExchangeInfoResponse:
    """Get exchange information (trading rules, precision, etc).
    
    Args:
        symbol: Optional symbol filter
        db: Database session
        
    Returns:
        Exchange info
    """
    try:
        client = BinanceClient()
        info = await client.get_exchange_info(symbol=symbol)
        
        cache = ExchangeInfo(
            broker_type="binance",
            symbols=info.get("symbols", []),
            filters=info.get("filters", {}),
            synced_at=datetime.utcnow()
        )
        
        db.add(cache)
        db.commit()
        
        await client.close()
        
        return ExchangeInfoResponse(
            symbols=info.get("symbols", []),
            filters=info.get("filters", {}),
            timestamp=datetime.utcnow()
        )
    
    except BinanceClientError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.exception(f"Error fetching exchange info: {e}")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to fetch exchange info")


# ============================================================
# HEALTH ENDPOINTS
# ============================================================

@router.get("/health")
async def health_check():
    """Health check endpoint.
    
    Returns:
        Service status
    """
    try:
        client = BinanceClient()
        is_healthy = await client.ping()
        await client.close()
        
        if is_healthy:
            return {"status": "healthy", "broker": "binance"}
        else:
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Brokerconnection failed")
    
    except Exception as e:
        logger.exception(f"Health check failed: {e}")
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Health check failed")


import os
import time
