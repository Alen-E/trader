# Environment Variables Reference Guide

## Overview
This guide documents all environment variables required for the production-grade custodial AI crypto trading platform. Variables are split by service and category.

## ⚠️ SECURITY REQUIREMENTS

### CRITICAL - Change Before Production
```env
# In infra/.env or .env.prod
JWT_SECRET_KEY=use-strong-random-string-minimum-32-chars-recommended-64
BINANCE_API_KEY=your-actual-api-key
BINANCE_SECRET_KEY=your-actual-secret-key
```

### Use External Secret Management
- **Development**: `.env.local` (git-ignored)
- **Staging**: AWS Secrets Manager / HashiCorp Vault
- **Production**: AWS Secrets Manager with encryption at rest

---

## Required Variables by Category

### 1. GLOBAL CONFIGURATION

```env
# Platform environment
ENV=prod                    # Values: dev, staging, prod (required pattern matching)
NODE_ENV=production         # For frontend
LOG_LEVEL=INFO             # Values: DEBUG, INFO, WARNING, ERROR

# Core authentication
JWT_SECRET_KEY=your-secret-key-change-in-production  # Min 32 chars
JWT_ALGORITHM=HS256        # HMAC SHA256 (default)
JWT_EXPIRATION_HOURS=24    # Token expires after 24 hours

# Subscription tiers (managed by billing)
MAX_TRADES_PER_DAY=3       # Rate limit for all users
PLATFORM_FEE_PERCENT=0.1   # 0.1% to 0.5% depending on tier
```

### 2. USER SERVICE (Port 8000)

```env
# Service identification
SERVICE_NAME=user_service
SERVICE_PORT=8000
USER_SERVICE_LOG_LEVEL=INFO
USER_SERVICE_URL=http://user-service:8000  # For inter-service calls

# Database (SQLite for development, PostgreSQL for production)
USER_SERVICE_DATABASE_URL=sqlite:///./data/user_service.db
# Production: postgresql://user:pass@postgres-host:5432/user_service

# Credentials & Auth
JWT_SECRET_KEY=your-secret-key  # Shared with all services
JWT_ALGORITHM=HS256
PASSWORD_HASH_ALGORITHM=bcrypt
PASSWORD_MIN_LENGTH=12

# Email configuration (for verification & notifications)
SMTP_HOST=smtp.gmail.com        # Email provider
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SENDER_EMAIL=noreply@ai-trader.com

# RBAC (Role-Based Access Control)
ADMIN_ROLE_PERMISSIONS=*        # Full access
TRADER_ROLE_PERMISSIONS=read_market,create_order,view_portfolio
VIEWER_ROLE_PERMISSIONS=read_only
```

### 3. WALLET SERVICE (Port 8001)

```env
# Service identification
SERVICE_NAME=wallet_service
SERVICE_PORT=8001
WALLET_SERVICE_LOG_LEVEL=INFO
WALLET_SERVICE_URL=http://wallet-service:8001

# Database
WALLET_SERVICE_DATABASE_URL=sqlite:///./data/wallet_service.db

# Ledger configuration (double-entry)
LEDGER_ENTRY_TYPE=double_entry  # Strict double-entry enforcement
REQUIRE_LEDGER_BALANCE=true      # Reject if debits ≠ credits
MULTI_CURRENCY_SUPPORT=true      # Support USD, EUR, GBP, etc.

# Constraints
MIN_WITHDRAWAL_AMOUNT=0.01       # Minimum withdrawal in base currency
MAX_WITHDRAWAL_PERCENT=95        # Can't withdraw more than 95% (keep 5% min)
DAILY_WITHDRAWAL_LIMIT=100000    # In base currency
REQUIRE_2FA_FOR_WITHDRAWAL=true  # 2FA for security

# Integration
USER_SERVICE_URL=http://user-service:8000
ACCOUNTING_SERVICE_URL=http://accounting-service:8008
NOTIFICATION_SERVICE_URL=http://notification-service:8015
```

### 4. DATA SERVICE (Port 8002)

```env
# Service identification
SERVICE_NAME=data_service
SERVICE_PORT=8002
DATA_SERVICE_LOG_LEVEL=INFO
DATA_SERVICE_URL=http://data-service:8002

# Database
DATA_SERVICE_DATABASE_URL=sqlite:///./data/data_service.db

# Market data sources
BINANCE_TESTNET_URL=https://testnet.binance.vision/api
BINANCE_MAINNET_URL=https://api.binance.com/api    # For production only
DATA_FETCH_INTERVAL_SECONDS=60  # Update OHLCV every 60 seconds
SUPPORTED_TRADING_PAIRS=BTC/USDT,ETH/USDT,BNB/USDT,SOL/USDT,ADA/USDT
CANDLE_INTERVALS=1m,5m,15m,1h,4h,1d  # Timeframes to store

# Data retention (storage optimization)
KEEP_TICK_DATA_DAYS=30   # Keep raw ticks for 30 days
KEEP_OHLCV_DATA_YEARS=5  # Keep OHLCV for 5 years
AUTO_ARCHIVE_ENABLED=true
```

### 5. FEATURE SERVICE (Port 8003)

```env
# Service identification
SERVICE_NAME=feature_service
SERVICE_PORT=8003
FEATURE_SERVICE_LOG_LEVEL=INFO
FEATURE_SERVICE_URL=http://feature-service:8003

# Database
FEATURE_SERVICE_DATABASE_URL=sqlite:///./data/feature_service.db

# Feature engineering configuration
FEATURE_SET=technical_indicators  # technical_indicators, ml_features, hybrid
LOOKBACK_WINDOW_MINUTES=1440      # 24 hours of historical data
FEATURE_CALCULATION_INTERVAL=60   # Recalculate every 60 seconds

# Technical indicators
INCLUDE_SMA=true                  # Simple Moving Average
INCLUDE_EMA=true                  # Exponential Moving Average
INCLUDE_RSI=true                  # Relative Strength Index
INCLUDE_MACD=true                 # MACD
INCLUDE_BOLLINGER_BANDS=true
INCLUDE_VOLUME_PROFILE=true

# ML features (optional)
INCLUDE_ML_FEATURES=true
ML_MODEL_PATH=/app/models/feature_extractor.pkl

# Integration
DATA_SERVICE_URL=http://data-service:8002
```

### 6. STRATEGY SERVICE (Port 8004)

```env
# Service identification
SERVICE_NAME=strategy_service
SERVICE_PORT=8004
STRATEGY_SERVICE_LOG_LEVEL=INFO
STRATEGY_SERVICE_URL=http://strategy-service:8004

# Database
STRATEGY_SERVICE_DATABASE_URL=sqlite:///./data/strategy_service.db

# Strategy configuration
ACTIVE_STRATEGIES=trend_following,mean_reversion,momentum
DEFAULT_STRATEGY=trend_following
AI_MODEL_TYPE=neural_network     # Options: neural_network, xgboost, ensemble
AI_MODEL_VERSION=v2.1.0          # Version number for reproducibility

# Model paths
AI_MODEL_PATH=/app/models/trading_model_v2.1.0.pkl
FEATURE_SCALER_PATH=/app/models/feature_scaler.pkl
MODEL_UPDATE_FREQUENCY_DAYS=7    # Retrain weekly

# Signal generation
SIGNAL_CONFIDENCE_THRESHOLD=0.65  # Only signals > 65% confidence
BUY_SIGNAL_WEIGHT=1.0
SELL_SIGNAL_WEIGHT=1.0
HOLD_SIGNAL_WEIGHT=0.5

# CRITICAL: AI cannot execute trades directly
AI_CAN_EXECUTE_DIRECTLY=false    # Must be false - risk engine decides
SIGNAL_REQUIRES_RISK_APPROVAL=true

# Integration
DATA_SERVICE_URL=http://data-service:8002
FEATURE_SERVICE_URL=http://feature-service:8003
BACKTEST_SERVICE_URL=http://backtest-service:8012
```

### 7. EXECUTION SERVICE (Port 8005)

```env
# Service identification
SERVICE_NAME=execution_service
SERVICE_PORT=8005
EXECUTION_SERVICE_LOG_LEVEL=INFO
EXECUTION_SERVICE_URL=http://execution-service:8005

# Database
EXECUTION_SERVICE_DATABASE_URL=sqlite:///./data/execution_service.db

# Exchange configuration (Binance Testnet)
EXCHANGE_NAME=binance
BINANCE_TESTNET_ENABLED=true     # Use testnet in dev/staging
BINANCE_MAINNET_ENABLED=false    # Disable mainnet until production
BINANCE_TESTNET_URL=https://testnet.binance.vision/api
BINANCE_API_KEY=testnet-key
BINANCE_SECRET_KEY=testnet-secret

# Order defaults
DEFAULT_ORDER_TYPE=market         # market or limit
DEFAULT_TIME_IN_FORCE=fok         # fok: fill-or-kill, gtc: good-till-cancel
MAX_ORDER_VALUE_USDT=50000        # Max single order size
MIN_ORDER_VALUE_USDT=10           # Min order size

# Slippage & fees
MAX_ACCEPTABLE_SLIPPAGE_PERCENT=0.5   # Reject if >0.5% slippage
EXCHANGE_FEE_PERCENT=0.075            # Binance maker fee
PLATFORM_FEE_PERCENT=0.1              # Platform fee

# Retry logic
MAX_ORDER_RETRY_ATTEMPTS=3
RETRY_DELAY_SECONDS=5
TIMEOUT_SECONDS=30

# Rate limiting
ORDERS_PER_MINUTE=10
ORDERS_PER_HOUR=100

# Integration
STRATEGY_SERVICE_URL=http://strategy-service:8004
RISK_SERVICE_URL=http://risk-service:8006
ACCOUNTING_SERVICE_URL=http://accounting-service:8008
NOTIFICATION_SERVICE_URL=http://notification-service:8015
```

### 8. RISK SERVICE (Port 8006) - CRITICAL FOR TRADE APPROVAL

```env
# Service identification
SERVICE_NAME=risk_service
SERVICE_PORT=8006
RISK_SERVICE_LOG_LEVEL=INFO
RISK_SERVICE_URL=http://risk-service:8006

# Database
RISK_SERVICE_DATABASE_URL=sqlite:///./data/risk_service.db

# CRITICAL: Risk Engine has final authority over trades
RISK_ENGINE_AUTHORITY=true        # Risk can override AI signals
AI_HAS_OVERRIDE_AUTHORITY=false   # AI cannot override risk decisions

# Trade limits
MAX_TRADES_PER_DAY=3              # Subscription-based limit
DAILY_LOSS_LIMIT_PERCENT=10       # Stop trading if down 10% daily
WEEKLY_LOSS_LIMIT_PERCENT=20      # Stop trading if down 20% weekly

# Position sizing constraints
MAX_POSITION_SIZE_PERCENT=15      # No single position > 15% of portfolio
MAX_SECTOR_EXPOSURE_PERCENT=40    # No sector > 40% of portfolio
MAX_CORRELATED_PAIRS=2            # Max 2 highly correlated pairs
CORRELATION_THRESHOLD=0.85        # Consider correlated if r > 0.85

# Withdrawal constraints
REQUIRE_WITHDRAWAL_APPROVAL=true
WITHDRAWAL_APPROVAL_DELAY_HOURS=24  # 24-hour review period
MAX_DAILY_WITHDRAWAL_PERCENT=20     # Max 20% of portfolio per day

# Integration
WALLET_SERVICE_URL=http://wallet-service:8001
EXECUTION_SERVICE_URL=http://execution-service:8005
AUDIT_SERVICE_URL=http://audit-service:8010
```

### 9. ACCOUNTING SERVICE (Port 8008)

```env
# Service identification
SERVICE_NAME=accounting_service
SERVICE_PORT=8008
ACCOUNTING_SERVICE_LOG_LEVEL=INFO
ACCOUNTING_SERVICE_URL=http://accounting-service:8008

# Database
ACCOUNTING_SERVICE_DATABASE_URL=sqlite:///./data/accounting_service.db

# Double-entry ledger enforcement
ENFORCE_DOUBLE_ENTRY=true         # CRITICAL: Must be true
REQUIRE_BALANCED_ENTRIES=true     # Debits must equal credits
IMMUTABLE_AUDIT_TRAIL=true        # Cannot delete entries

# Account structure
CHART_OF_ACCOUNTS=standard_retail  # Account scheme
ENABLE_MULTI_CURRENCY=true        # Support multiple currencies
BASE_CURRENCY=USD

# Reconciliation
AUTO_RECONCILIATION_ENABLED=true
RECONCILIATION_INTERVAL_HOURS=1   # Check balances every hour
ALERT_ON_IMBALANCE=true           # Alert if debits ≠ credits

# Integration
WALLET_SERVICE_URL=http://wallet-service:8001
AUDIT_SERVICE_URL=http://audit-service:8010
```

### 10. FEE SERVICE (Port 8009)

```env
# Service identification
SERVICE_NAME=fee_service
SERVICE_PORT=8009
FEE_SERVICE_LOG_LEVEL=INFO
FEE_SERVICE_URL=http://fee-service:8009

# Database
FEE_SERVICE_DATABASE_URL=sqlite:///./data/fee_service.db

# Fee structure (subscription-based)
TIER_BASIC_PERCENT=0.5           # 0.5% per trade
TIER_PRO_PERCENT=0.25            # 0.25% per trade
TIER_ENTERPRISE_PERCENT=0.1      # 0.1% per trade

# Exchange fees (Binance)
EXCHANGE_MAKER_FEE=0.0001        # 0.01%
EXCHANGE_TAKER_FEE=0.001         # 0.1%

# Billing
INVOICE_EMAIL=billing@ai-trader.com
BILLING_CYCLE=monthly            # monthly, quarterly, annual
AUTO_CHARGE_ON_DAY=1             # Charge on 1st of month
GRACE_PERIOD_DAYS=3              # 3-day grace before suspension

# Integration
ACCOUNTING_SERVICE_URL=http://accounting-service:8008
WALLET_SERVICE_URL=http://wallet-service:8001
NOTIFICATION_SERVICE_URL=http://notification-service:8015
```

### 11. AUDIT SERVICE (Port 8010)

```env
# Service identification
SERVICE_NAME=audit_service
SERVICE_PORT=8010
AUDIT_SERVICE_LOG_LEVEL=INFO
AUDIT_SERVICE_URL=http://audit-service:8010

# Database
AUDIT_SERVICE_DATABASE_URL=sqlite:///./data/audit_service.db

# Audit trail configuration
AUDIT_ALL_OPERATIONS=true        # Log everything
IMMUTABLE_RECORDS=true           # Cannot modify/delete records
RETAIN_YEARS=7                   # Legal requirement (SEC)

# Ledger verification
VERIFY_DOUBLE_ENTRY_INVARIANTS=true
CHECK_INTERVAL_HOURS=1
AUTO_ALERT_ON_INVARIANT_BREAK=true

# Compliance logging
LOG_TRADE_EXECUTION=true
LOG_WITHDRAWALS=true
LOG_USER_LOGINS=true
LOG_PERMISSION_CHANGES=true

# Reports
GENERATE_DAILY_RECONCILIATION=true
GENERATE_WEEKLY_COMPLIANCE_REPORT=true
SEND_TO_EMAIL=compliance@ai-trader.com
```

### 12. HEALTH SERVICE (Port 8011)

```env
# Service identification
SERVICE_NAME=health_service
SERVICE_PORT=8011
HEALTH_SERVICE_LOG_LEVEL=INFO

# Health checks
HEALTH_CHECK_INTERVAL_SECONDS=30
TIMEOUT_SECONDS=5
ALERT_ON_FAILURE=true

# Service dependencies to check
CHECK_SERVICES=user_service,wallet_service,data_service,strategy_service,execution_service,risk_service,accounting_service,fee_service,audit_service,backtest_service,notification_service

# Alerting
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
ALERT_EMAIL=alerts@ai-trader.com
```

### 13. NOTIFICATION SERVICE (Port 8015)

```env
# Service identification
SERVICE_NAME=notification_service
SERVICE_PORT=8015
NOTIFICATION_SERVICE_LOG_LEVEL=INFO
NOTIFICATION_SERVICE_URL=http://notification-service:8015

# Database
NOTIFICATION_SERVICE_DATABASE_URL=sqlite:///./data/notification_service.db

# Email configuration
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password
SENDER_EMAIL=notifications@ai-trader.com

# Slack integration (optional)
SLACK_ENABLED=true
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
SLACK_CHANNEL=#trading-alerts

# Webhook configuration
ENABLE_USER_WEBHOOKS=true        # Users can configure their own webhooks
WEBHOOK_TIMEOUT_SECONDS=10
WEBHOOK_RETRY_ATTEMPTS=3

# Notification templates
NOTIFY_ON_TRADE_EXECUTED=true
NOTIFY_ON_TRADE_FAILED=true
NOTIFY_ON_WITHDRAWAL_REQUEST=true
NOTIFY_ON_WITHDRAWAL_APPROVED=true
NOTIFY_ON_RISK_CHECK_FAILED=true
NOTIFY_ON_ACCOUNT_LOCKED=true
```

### 14. BACKTEST SERVICE (Port 8012)

```env
# Service identification
SERVICE_NAME=backtest_service
SERVICE_PORT=8012
BACKTEST_SERVICE_LOG_LEVEL=INFO
BACKTEST_SERVICE_URL=http://backtest-service:8012

# Database
BACKTEST_SERVICE_DATABASE_URL=sqlite:///./data/backtest_service.db

# Backtest configuration
BACKTEST_START_DATE=2022-01-01
BACKTEST_END_DATE=2024-12-31
INITIAL_CAPITAL=100000           # $100,000 starting capital
TRADING_PAIRS=BTC/USDT,ETH/USDT

# Performance metrics
CALCULATE_SHARPE_RATIO=true
CALCULATE_MAX_DRAWDOWN=true
CALCULATE_WIN_RATE=true
CALCULATE_PROFIT_FACTOR=true

# Integration
DATA_SERVICE_URL=http://data-service:8002
STRATEGY_SERVICE_URL=http://strategy-service:8004
```

### 15. FRONTEND (Next.js, Port 3000)

```env
# Frontend configuration
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_ENVIRONMENT=production
NODE_ENV=production

# Feature flags
NEXT_PUBLIC_ENABLE_2FA=true
NEXT_PUBLIC_ENABLE_WEBHOOKS=true
NEXT_PUBLIC_ENABLE_BACKTEST_UI=true
NEXT_PUBLIC_ENABLE_RISK_DASHBOARD=true

# Analytics (optional)
NEXT_PUBLIC_GA_ID=UA-XXXXXXXX-X
NEXT_PUBLIC_SENTRY_DSN=https://your-sentry-dsn

# API configuration
NEXT_PUBLIC_API_TIMEOUT_MS=30000
NEXT_PUBLIC_RETRY_ATTEMPTS=3
```

---

## Docker Environment File Example

Create `infra/.env` with all variables above:

```bash
# Copy the template
cp infra/.env.example infra/.env

# Edit with your values
nano infra/.env

# Verify syntax
docker-compose config > /dev/null && echo "✓ Valid config"
```

---

## Production Deployment Checklist

- [ ] Change `JWT_SECRET_KEY` to strong random string (64+ chars)
- [ ] Set `ENV=prod` (not `dev` or `staging`)
- [ ] Configure real Binance API keys (if using mainnet)
- [ ] Set real email credentials (SMTP)
- [ ] Configure Slack webhook for alerts
- [ ] Use PostgreSQL (not SQLite)
- [ ] Enable HTTPS for all endpoints
- [ ] Set up SSL certificates
- [ ] Configure database backups
- [ ] Set up monitoring and alerting
- [ ] Run security audit
- [ ] Load test with expected traffic
- [ ] Test all audit invariants
- [ ] Perform penetration testing

