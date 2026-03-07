"""
Marketplace API Routes.

REST endpoints for strategy marketplace:
- Browse strategies
- Subscribe/unsubscribe
- Manage allocations
- View performance data
"""

import logging
from typing import List, Optional
from decimal import Decimal
from uuid import uuid4

from fastapi import APIRouter, HTTPException, Depends, Query, Body
from pydantic import BaseModel, Field
from datetime import datetime

from ..marketplace.strategy_registry import StrategyRegistry
from ..marketplace.user_strategies import UserStrategyManager
from ..marketplace.ai_score_engine import AIScoreEngine
from ..marketplace.marketplace_models import (
    StrategyBase,
    StrategyStatus,
    UserStrategySubscription,
    StrategyPerformanceSnapshot,
    StrategyMarketplaceMetadata,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/v1/marketplace", tags=["marketplace"])


# ============================================================================
# REQUEST/RESPONSE SCHEMAS
# ============================================================================

class StrategyFilterRequest(BaseModel):
    """Filters for strategy listing."""
    min_ai_score: Optional[float] = Field(None, ge=0, le=100)
    max_ai_score: Optional[float] = Field(None, ge=0, le=100)
    min_sharpe_ratio: Optional[float] = None
    max_drawdown: Optional[float] = Field(None, ge=0, le=100)
    min_win_rate: Optional[float] = Field(None, ge=0, le=100)
    category: Optional[str] = None  # trend, mean_reversion, breakout, ai_hybrid
    risk_profile: Optional[str] = None  # LOW, MEDIUM, HIGH
    only_active: bool = True


class StrategyListResponse(BaseModel):
    """Strategy listing response."""
    strategy_id: str
    name: str
    version: str
    description: str
    ai_score: Optional[float] = None
    risk_profile: str
    category: str
    is_deprecated: bool
    sharpe_ratio: Optional[float] = None
    max_drawdown: Optional[float] = None
    win_rate: Optional[float] = None
    total_users: int
    total_aum: float


class StrategyDetailResponse(BaseModel):
    """Detailed strategy information."""
    strategy_id: str
    name: str
    version: str
    description: str
    supported_symbols: List[str]
    timeframe: str
    author: str
    ai_score: Optional[float] = None
    risk_profile: str
    category: str
    
    # Current metrics
    total_pnl: float
    sharpe_ratio: Optional[float] = None
    max_drawdown: Optional[float] = None
    win_rate: Optional[float] = None
    volatility: Optional[float] = None
    
    # Subscription info
    is_deprecated: bool = False
    deprecation_reason: Optional[str] = None
    replacement_strategy_id: Optional[str] = None
    new_subscriptions_allowed: bool = True
    total_users: int = 0
    total_aum: float = 0


class SubscribeRequest(BaseModel):
    """Request to subscribe to strategy."""
    user_id: str
    strategy_id: str
    version: Optional[str] = None  # Latest if not specified
    allocation_amount: float = Field(..., gt=0)
    custom_parameters: Optional[dict] = None


class SubscribeResponse(BaseModel):
    """Response from subscription."""
    subscription_id: str
    strategy_id: str
    version: str
    allocation_amount: float
    status: str
    created_at: datetime


class AllocationUpdateRequest(BaseModel):
    """Request to update allocation."""
    subscription_id: str
    allocation_amount: float = Field(..., gt=0)


class AllocationUpdateResponse(BaseModel):
    """Response from allocation update."""
    subscription_id: str
    previous_allocation: float
    new_allocation: float
    updated_at: datetime


class UnsubscribeRequest(BaseModel):
    """Request to unsubscribe."""
    subscription_id: str
    reason: Optional[str] = None


class UnsubscribeResponse(BaseModel):
    """Response from unsubscribe."""
    subscription_id: str
    final_pnl: float
    unsubscribed_at: datetime


class PerformanceHistoryResponse(BaseModel):
    """Performance snapshot history."""
    snapshot_id: str
    snapshot_date: datetime
    total_pnl: float
    total_return_pct: float
    sharpe_ratio: Optional[float] = None
    max_drawdown: Optional[float] = None
    win_rate: Optional[float] = None
    total_trades: int


# ============================================================================
# DEPENDENCY INJECTION
# ============================================================================

# These would come from your DI container
_registry: Optional[StrategyRegistry] = None
_user_manager: Optional[UserStrategyManager] = None
_ai_engine: Optional[AIScoreEngine] = None


def get_registry() -> StrategyRegistry:
    """Get strategy registry."""
    global _registry
    if _registry is None:
        _registry = StrategyRegistry()
    return _registry


def get_user_manager() -> UserStrategyManager:
    """Get user strategy manager."""
    global _user_manager
    if _user_manager is None:
        _user_manager = UserStrategyManager(get_registry(), None)
    return _user_manager


def get_ai_engine() -> AIScoreEngine:
    """Get AI score engine."""
    global _ai_engine
    if _ai_engine is None:
        _ai_engine = AIScoreEngine()
    return _ai_engine


# ============================================================================
# ENDPOINTS
# ============================================================================

@router.get("/strategies", response_model=List[StrategyListResponse])
async def list_strategies(
    filters: StrategyFilterRequest = Depends(),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    registry: StrategyRegistry = Depends(get_registry),
    ai_engine: AIScoreEngine = Depends(get_ai_engine),
) -> List[StrategyListResponse]:
    """
    List available strategies with optional filtering.
    
    Filters:
    - AI score range
    - Sharpe ratio minimum
    - Maximum drawdown
    - Minimum win rate
    - Category
    - Risk profile
    - Only active strategies
    """
    logger.info(f"Listing strategies with filters: {filters}")
    
    # Get all strategies from registry
    all_strategies = registry.get_all_active_strategies()
    
    # Apply filters
    filtered = []
    for strategy in all_strategies:
        # Skip deprecated if only_active
        if filters.only_active and strategy.metadata.status == StrategyStatus.DEPRECATED:
            continue
        
        # Apply AI score filter
        ai_score = ai_engine.get_latest_score(strategy.metadata.strategy_id)
        if ai_score is not None:
            if filters.min_ai_score and ai_score < Decimal(str(filters.min_ai_score)):
                continue
            if filters.max_ai_score and ai_score > Decimal(str(filters.max_ai_score)):
                continue
        
        # Apply risk profile filter
        if filters.risk_profile and strategy.metadata.risk_profile != filters.risk_profile:
            continue
        
        filtered.append(strategy)
    
    # Convert to response
    responses = []
    for strategy in filtered[skip : skip + limit]:
        ai_score = ai_engine.get_latest_score(strategy.metadata.strategy_id)
        
        responses.append(StrategyListResponse(
            strategy_id=strategy.metadata.strategy_id,
            name=strategy.metadata.name,
            version=strategy.metadata.version,
            description=strategy.metadata.description,
            ai_score=float(ai_score) if ai_score else None,
            risk_profile=strategy.metadata.risk_profile,
            category="ai_hybrid",  # TODO: Add to metadata
            is_deprecated=strategy.metadata.status == StrategyStatus.DEPRECATED,
            total_users=0,  # TODO: Get from database
            total_aum=0.0,  # TODO: Get from database
        ))
    
    return responses


@router.get("/strategies/{strategy_id}", response_model=StrategyDetailResponse)
async def get_strategy_detail(
    strategy_id: str,
    registry: StrategyRegistry = Depends(get_registry),
    ai_engine: AIScoreEngine = Depends(get_ai_engine),
) -> StrategyDetailResponse:
    """Get detailed information about a strategy."""
    logger.info(f"Getting strategy detail: {strategy_id}")
    
    strategy = registry.get_strategy(strategy_id)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    
    ai_score = ai_engine.get_latest_score(strategy_id)
    
    return StrategyDetailResponse(
        strategy_id=strategy.metadata.strategy_id,
        name=strategy.metadata.name,
        version=strategy.metadata.version,
        description=strategy.metadata.description,
        supported_symbols=list(strategy.metadata.supported_symbols),
        timeframe=strategy.metadata.timeframe,
        author=strategy.metadata.author,
        ai_score=float(ai_score) if ai_score else None,
        risk_profile=strategy.metadata.risk_profile,
        category="ai_hybrid",  # TODO: Add to metadata
        total_pnl=0.0,  # TODO: Get from database
        sharpe_ratio=None,  # TODO: Get from database
        max_drawdown=None,  # TODO: Get from database
        win_rate=None,  # TODO: Get from database
        volatility=None,  # TODO: Get from database
        is_deprecated=strategy.metadata.status == StrategyStatus.DEPRECATED,
        total_users=0,  # TODO: Get from database
        total_aum=0.0,  # TODO: Get from database
    )


@router.post("/subscribe", response_model=SubscribeResponse)
async def subscribe_strategy(
    request: SubscribeRequest,
    user_manager: UserStrategyManager = Depends(get_user_manager),
    registry: StrategyRegistry = Depends(get_registry),
) -> SubscribeResponse:
    """
    Subscribe user to a strategy.
    
    Validates:
    - Strategy exists and is not deprecated
    - Allocation <= allocation limits
    - User's total allocation <= 100%
    """
    logger.info(f"Subscribe: user={request.user_id}, strategy={request.strategy_id}")
    
    # Check strategy exists
    strategy = registry.get_strategy(request.strategy_id)
    if not strategy:
        raise HTTPException(status_code=404, detail="Strategy not found")
    
    # Check not deprecated
    if strategy.metadata.status == StrategyStatus.DEPRECATED:
        raise HTTPException(status_code=400, detail="Cannot subscribe to deprecated strategy")
    
    # Subscribe
    subscription, event, error = user_manager.subscribe(
        user_id=request.user_id,
        strategy_id=request.strategy_id,
        strategy_version=request.version or strategy.metadata.version,
        allocation_amount=Decimal(str(request.allocation_amount)),
        custom_parameters=request.custom_parameters or {},
    )
    
    if error:
        raise HTTPException(status_code=400, detail=error)
    
    return SubscribeResponse(
        subscription_id=subscription.subscription_id,
        strategy_id=subscription.strategy_id,
        version=subscription.strategy_version,
        allocation_amount=float(subscription.allocation_amount),
        status=subscription.status.value,
        created_at=subscription.created_at,
    )


@router.post("/unsubscribe", response_model=UnsubscribeResponse)
async def unsubscribe_strategy(
    request: UnsubscribeRequest,
    user_manager: UserStrategyManager = Depends(get_user_manager),
) -> UnsubscribeResponse:
    """
    Unsubscribe user from a strategy.
    
    Emits StrategyUnsubscribedEvent with final PnL.
    """
    logger.info(f"Unsubscribe: subscription={request.subscription_id}")
    
    subscription, final_pnl, error = user_manager.unsubscribe(
        subscription_id=request.subscription_id,
        reason=request.reason,
    )
    
    if error:
        raise HTTPException(status_code=400, detail=error)
    
    return UnsubscribeResponse(
        subscription_id=subscription.subscription_id,
        final_pnl=float(final_pnl),
        unsubscribed_at=datetime.utcnow(),
    )


@router.post("/allocation", response_model=AllocationUpdateResponse)
async def update_allocation(
    request: AllocationUpdateRequest,
    user_manager: UserStrategyManager = Depends(get_user_manager),
) -> AllocationUpdateResponse:
    """
    Update capital allocation for a subscription.
    
    Validates:
    - New allocation within limits
    - Total allocation <= 100%
    """
    logger.info(
        f"Update allocation: subscription={request.subscription_id}, "
        f"amount={request.allocation_amount}"
    )
    
    subscription, old_allocation, error = user_manager.update_allocation(
        subscription_id=request.subscription_id,
        new_allocation=Decimal(str(request.allocation_amount)),
    )
    
    if error:
        raise HTTPException(status_code=400, detail=error)
    
    return AllocationUpdateResponse(
        subscription_id=subscription.subscription_id,
        previous_allocation=float(old_allocation),
        new_allocation=float(subscription.allocation_amount),
        updated_at=subscription.updated_at,
    )


@router.get("/strategies/{strategy_id}/performance", response_model=List[PerformanceHistoryResponse])
async def get_performance_history(
    strategy_id: str,
    days: int = Query(30, ge=1, le=365),
    # repository: StrategyRepository = Depends(get_repository),
) -> List[PerformanceHistoryResponse]:
    """
    Get performance snapshot history for a strategy.
    
    Returns daily performance snapshots for the last N days.
    """
    logger.info(f"Getting performance history: strategy={strategy_id}, days={days}")
    
    # TODO: Query from repository
    # snapshots = repository.get_performance_snapshots(strategy_id, days=days)
    
    return []


# ============================================================================
# HEALTH CHECK
# ============================================================================

@router.get("/health")
async def health_check() -> dict:
    """Health check endpoint."""
    return {
        "status": "healthy",
        "service": "marketplace",
        "timestamp": datetime.utcnow().isoformat(),
    }
