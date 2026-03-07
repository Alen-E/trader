"""
Frontend Integration Guide (Phase D)

Provides:
- API endpoint specifications
- Authentication flow
- Response schemas
- Error handling patterns
- WebSocket setup for real-time updates
"""

from typing import Optional, List, Dict, Any
from pydantic import BaseModel
from datetime import datetime
from decimal import Decimal
from enum import Enum


# ============================================
# AUTHENTICATION SCHEMAS
# ============================================

class LoginRequest(BaseModel):
    """Login request payload."""
    username: str
    password: str


class LoginResponse(BaseModel):
    """Login response with JWT token."""
    access_token: str
    token_type: str = "bearer"
    expires_in: int        # Seconds
    user: "UserProfile"


class UserProfile(BaseModel):
    """User profile returned after login."""
    user_id: str
    username: str
    email: str
    subscription_tier: str  # free, premium, enterprise
    created_at: datetime
    kyc_status: str        # unverified, pending, verified


class SignupRequest(BaseModel):
    """Signup request payload."""
    username: str
    email: str
    password: str
    ref_code: Optional[str] = None       # Referral code


class SignupResponse(BaseModel):
    """Signup response."""
    user_id: str
    username: str
    email: str
    message: str = "Signup successful. Please verify your email."


class RefreshTokenRequest(BaseModel):
    """Token refresh request."""
    refresh_token: str


class RefreshTokenResponse(BaseModel):
    """Token refresh response."""
    access_token: str
    expires_in: int


# ============================================
# WALLET & BALANCE SCHEMAS
# ============================================

class AssetBalance(BaseModel):
    """Balance for single asset."""
    asset: str              # BTC, ETH, USDT
    available: Decimal     # Spendable balance
    escrow: Decimal        # In-transit/locked
    total: Decimal         # Available + escrow
    currency_value: Decimal # USD equivalent (optional)
    updated_at: datetime


class PortfolioSummary(BaseModel):
    """User's complete portfolio."""
    user_id: str
    total_usd_value: Decimal
    balances: List[AssetBalance]
    updated_at: datetime


class DepositRequest(BaseModel):
    """Request to initiate deposit."""
    asset: str
    amount: Decimal
    payment_method: Optional[str] = None  # credit_card, wire, etc.


class DepositResponse(BaseModel):
    """Response to deposit request."""
    deposit_id: str
    status: str            # initiated, pending, confirmed, failed
    asset: str
    amount: Decimal
    blockchain_address: Optional[str] = None  # For crypto deposits
    expires_at: Optional[datetime] = None     # Payment window
    created_at: datetime


class WithdrawalRequest(BaseModel):
    """Request to withdraw funds."""
    asset: str
    amount: Decimal
    destination: str       # Wallet address, bank account, etc.


class WithdrawalResponse(BaseModel):
    """Response to withdrawal request."""
    withdrawal_id: str
    status: str            # pending, processing, completed, failed
    asset: str
    amount: Decimal
    destination: str
    fee: Decimal           # Network/processing fee
    created_at: datetime
    expected_at: Optional[datetime] = None


class WalletTransaction(BaseModel):
    """Single wallet transaction."""
    transaction_id: str
    type: str              # deposit, withdrawal, trade, fee
    asset: str
    amount: Decimal
    fee: Decimal
    status: str            # completed, pending, failed
    description: str
    timestamp: datetime
    related_trade_id: Optional[str] = None


class TransactionHistory(BaseModel):
    """Wallet transaction history."""
    transactions: List[WalletTransaction]
    total_count: int
    page: int
    page_size: int


# ============================================
# TRADE SCHEMAS
# ============================================

class TradeSignal(BaseModel):
    """AI-generated trade signal (informational only)."""
    signal_id: str
    asset: str
    signal_type: str       # BUY, SELL, HOLD
    confidence: float      # 0.0 - 1.0
    entry_price: Decimal
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None
    reasoning: str         # Explanation of signal
    generated_at: datetime


class TradeRequest(BaseModel):
    """Request to execute trade."""
    asset: str
    order_type: str        # market, limit
    side: str              # buy, sell
    quantity: Decimal
    price: Optional[Decimal] = None  # For limit orders
    stop_loss: Optional[Decimal] = None
    take_profit: Optional[Decimal] = None


class TradeResponse(BaseModel):
    """Response to trade execution request."""
    trade_id: str
    status: str            # submitted, risk_checking, approved, executing, executed, cancelled, failed
    asset: str
    side: str
    quantity: Decimal
    entry_price: Decimal
    current_price: Optional[Decimal] = None
    pnl: Optional[Decimal] = None       # Profit/loss in USD
    pnl_percent: Optional[float] = None  # Profit/loss percentage
    created_at: datetime
    executed_at: Optional[datetime] = None


class Trade(BaseModel):
    """Complete trade information."""
    trade_id: str
    asset: str
    side: str              # buy, sell
    quantity: Decimal
    entry_price: Decimal
    exit_price: Optional[Decimal] = None
    status: str
    pnl: Optional[Decimal] = None
    pnl_percent: Optional[float] = None
    duration: Optional[int] = None     # Seconds held
    created_at: datetime
    closed_at: Optional[datetime] = None


class TradeHistory(BaseModel):
    """User's trade history."""
    trades: List[Trade]
    total_count: int
    total_pnl: Decimal
    win_rate: float        # Percentage of winning trades
    page: int
    page_size: int


class TradeLimitStatus(BaseModel):
    """User's daily trade limit status."""
    subscription_tier: str  # free, premium, enterprise
    daily_limit: int
    trades_today: int
    remaining_trades: int
    limit_reset_time: datetime
    reset_in_seconds: int
    can_trade: bool
    reason: Optional[str] = None  # If can_trade=False


# ============================================
# RISK & LIMITS SCHEMAS
# ============================================

class PortfolioRisk(BaseModel):
    """Portfolio risk metrics."""
    value_at_risk: Decimal         # Max expected loss
    max_drawdown: Decimal          # Worst peak-to-trough
    sharpe_ratio: Optional[float] = None
    concentration_risk: Dict[str, float]  # % per asset
    leverage_used: float
    available_margin: Decimal


# ============================================
# SUBSCRIPTION & BILLING SCHEMAS
# ============================================

class SubscriptionTier(str, Enum):
    """Subscription tier options."""
    FREE = "free"
    PREMIUM = "premium"
    ENTERPRISE = "enterprise"


class SubscriptionPlan(BaseModel):
    """Subscription plan details."""
    tier: SubscriptionTier
    monthly_price: Decimal
    annual_price: Optional[Decimal] = None
    features: List[str]
    daily_trade_limit: int
    max_portfolio_value: Optional[Decimal] = None
    supports_api: bool
    support_level: str     # community, priority, dedicated


class CurrentSubscription(BaseModel):
    """User's current subscription."""
    tier: SubscriptionTier
    started_at: datetime
    renews_at: datetime
    billing_status: str    # active, past_due, cancelled
    profit_share_percent: float  # % of profits taken as fee


class BillingTransaction(BaseModel):
    """Billing/payment transaction."""
    transaction_id: str
    type: str              # subscription, profit_share, withdrawal_fee
    amount: Decimal
    status: str
    timestamp: datetime


# ============================================
# NOTIFICATIONS SCHEMAS
# ============================================

class Notification(BaseModel):
    """User notification."""
    notification_id: str
    type: str              # trade_executed, limit_exceeded, deposit_confirmed, etc.
    title: str
    message: str
    severity: str          # info, warning, error
    read: bool
    created_at: datetime
    action_url: Optional[str] = None


class NotificationPreferences(BaseModel):
    """User notification preferences."""
    email_trades: bool
    email_deposits: bool
    email_withdrawals: bool
    email_alerts: bool
    sms_critical: bool     # SMS for critical alerts only
    push_notifications: bool


# ============================================
# API ENDPOINT DOCUMENTATION
# ============================================

"""
AUTHENTICATION ENDPOINTS
========================

POST /auth/login
    Request: LoginRequest
    Response: LoginResponse
    Status: 200 OK
    Errors: 401 Unauthorized (invalid credentials)

POST /auth/signup
    Request: SignupRequest
    Response: SignupResponse
    Status: 201 Created
    Errors: 409 Conflict (username/email exists)

POST /auth/refresh
    Headers: Authorization: Bearer {refresh_token}
    Response: RefreshTokenResponse
    Status: 200 OK
    Errors: 401 Unauthorized (invalid token)

POST /auth/logout
    Headers: Authorization: Bearer {access_token}
    Status: 200 OK


WALLET ENDPOINTS
================

GET /wallet/balance/{user_id}
    Headers: Authorization: Bearer {token}
    Response: PortfolioSummary
    Status: 200 OK

GET /wallet/balance/{user_id}/{asset}
    Headers: Authorization: Bearer {token}
    Response: AssetBalance
    Status: 200 OK

GET /wallet/transactions/{user_id}?page=1&limit=50
    Headers: Authorization: Bearer {token}
    Response: TransactionHistory
    Status: 200 OK

POST /wallet/deposit
    Headers: Authorization: Bearer {token}
    Request: DepositRequest
    Response: DepositResponse
    Status: 201 Created

GET /wallet/deposit/{deposit_id}
    Headers: Authorization: Bearer {token}
    Response: DepositResponse
    Status: 200 OK

POST /wallet/withdrawal
    Headers: Authorization: Bearer {token}
    Request: WithdrawalRequest
    Response: WithdrawalResponse
    Status: 201 Created

GET /wallet/withdrawal/{withdrawal_id}
    Headers: Authorization: Bearer {token}
    Response: WithdrawalResponse
    Status: 200 OK


TRADE ENDPOINTS
===============

GET /trade/signals
    Headers: Authorization: Bearer {token}
    Response: List[TradeSignal]
    Status: 200 OK

POST /trade/execute
    Headers: Authorization: Bearer {token}
    Request: TradeRequest
    Response: TradeResponse
    Status: 201 Created

GET /trade/{trade_id}
    Headers: Authorization: Bearer {token}
    Response: Trade
    Status: 200 OK

GET /trade/history/{user_id}?page=1&limit=50
    Headers: Authorization: Bearer {token}
    Response: TradeHistory
    Status: 200 OK

GET /trade/limits
    Headers: Authorization: Bearer {token}
    Response: TradeLimitStatus
    Status: 200 OK

POST /trade/{trade_id}/cancel
    Headers: Authorization: Bearer {token}
    Status: 200 OK (if cancelled)
    Status: 400 Bad Request (if cannot cancel)


SUBSCRIPTION ENDPOINTS
======================

GET /subscription/plans
    Response: List[SubscriptionPlan]
    Status: 200 OK

GET /subscription/current
    Headers: Authorization: Bearer {token}
    Response: CurrentSubscription
    Status: 200 OK

POST /subscription/upgrade/{plan_id}
    Headers: Authorization: Bearer {token}
    Response: CurrentSubscription
    Status: 200 OK

GET /subscription/billing?page=1&limit=20
    Headers: Authorization: Bearer {token}
    Response: List[BillingTransaction]
    Status: 200 OK


NOTIFICATION ENDPOINTS
======================

GET /notifications?page=1&limit=20
    Headers: Authorization: Bearer {token}
    Response: List[Notification]
    Status: 200 OK

POST /notifications/{notification_id}/read
    Headers: Authorization: Bearer {token}
    Status: 200 OK

PUT /notifications/preferences
    Headers: Authorization: Bearer {token}
    Request: NotificationPreferences
    Response: NotificationPreferences
    Status: 200 OK


HEALTH ENDPOINTS
================

GET /health
    Response: {"status": "healthy"}
    Status: 200 OK

GET /gateway/status
    Response: {"status": "running", "services": [...]}
    Status: 200 OK


ERROR RESPONSE FORMAT
====================

{
    "detail": "Error message",
    "error_code": "INSUFFICIENT_BALANCE",
    "correlation_id": "uuid-here"
}

Common status codes:
- 200: Success
- 201: Created
- 400: Bad Request
- 401: Unauthorized
- 403: Forbidden
- 404: Not Found
- 409: Conflict
- 429: Too Many Requests (rate limited)
- 500: Internal Server Error
- 502: Bad Gateway
- 503: Service Unavailable


WEBSOCKET SUPPORT
=================

WS /ws/portfolio/{user_id}
    Authentication: ?token={jwt_token}
    Events:
        balance_updated: {asset, balance, timestamp}
        trade_executed: {trade_id, asset, pnl, timestamp}
        notification: {type, message, timestamp}

WS /ws/market
    Public market data stream (no auth required)
    Events:
        price_update: {asset, price, timestamp}
        volume: {asset, volume, timestamp}

"""

