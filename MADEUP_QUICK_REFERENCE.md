# MADEUP.MD - Quick Reference & User Guide

## System Overview

The AI Trading Platform is a multi-user SaaS trading application with role-based access control, real-time dashboards, and automated trading capabilities.

### Key Concepts

**Roles:**
- **ADMIN**: Full system access, user management, system monitoring
- **TRADER**: Personal trading, strategy management, backtest execution
- **COMPLIANCE**: Audit access, compliance reporting

**Isolation:**
- Each trader has completely isolated data
- No trader can see another trader's trades or positions
- All data filtered by user_id at the database level

---

## For Traders

### Getting Started

1. **Register**
   - Go to http://localhost:3000/register
   - Enter email and password (minimum 8 characters)
   - Click "Register"

2. **Login**
   - Go to http://localhost:3000/login
   - Enter registered email and password
   - Click "Sign In"

3. **Access Dashboard**
   - After login, you'll see your personal trading dashboard
   - Dashboard shows: balance, positions, orders, and P&L

### Trading

1. **Execute Trade**
   - Go to Trading section in dashboard
   - Select symbol (e.g., AAPL)
   - Choose BUY or SELL
   - Enter quantity and price
   - Submit order

2. **Monitor Positions**
   - View active positions in dashboard
   - See real-time P&L
   - Monitor margin and risk metrics

3. **View History**
   - Click "History" to see past trades
   - Filter by date or symbol
   - Export trade data

4. **Run Backtest**
   - Go to Backtest section
   - Select strategy
   - Set parameters and date range
   - Run backtest to see performance

### Strategy Management

1. **Create Strategy**
   - Go to Strategy Control in dashboard
   - Click "New Strategy"
   - Configure parameters
   - Save strategy

2. **Activate Strategy**
   - Click "Start" on strategy
   - Monitor performance in real-time
   - Adjust parameters as needed

3. **Stop Strategy**
   - Click "Stop" to halt trading
   - View final performance report

---

## For Admins

### System Control

1. **Access Admin Dashboard**
   - Login as admin
   - Go to http://localhost:3000/dashboard/admin
   - See full system overview

2. **Dashboard Metrics**
   - **Total Users**: Count of registered users
   - **Active Today**: Traders active in last 24 hours
   - **Total Volume**: Total USD traded
   - **System Health**: Overall system status

### User Management

1. **View All Users**
   - Click "Users" tab in admin dashboard
   - See email, subscription level, status
   - View user details and trading history

2. **Create Trader**
   - Click "Create Trader" button
   - Enter email and password
   - Trader account created immediately

3. **Manage User Status**
   - View active/suspended users
   - Suspend user account if needed
   - Monitor account activity

4. **View All Trades**
   - Click "Trades" tab
   - See all trades across platform
   - Monitor for anomalies
   - Export for compliance

### System Monitoring

1. **Service Status**
   - Click "System" tab
   - See status of all services:
     - API Gateway
     - Auth Service
     - Execution Service
     - Database
   - Check response times and error rates

2. **Performance Metrics**
   - Monitor uptime percentage
   - View average response times
   - Track error rates
   - Database size and health

3. **Support Queue**
   - View pending support tickets
   - Assign to team members
   - Track resolution status

---

## API Reference

### Authentication Endpoints

**Register User**
```bash
POST /auth/register
Content-Type: application/json

{
  "email": "trader@example.com",
  "password": "SecurePassword123!"
}

Response: 200 OK
{
  "user_id": "uuid",
  "email": "trader@example.com",
  "role": "TRADER"
}
```

**Login**
```bash
POST /auth/login
Content-Type: application/json

{
  "email": "trader@example.com",
  "password": "SecurePassword123!"
}

Response: 200 OK
{
  "access_token": "eyJhbGc...",
  "refresh_token": "eyJhbGc..."
}
```

**Refresh Token**
```bash
POST /auth/refresh
Content-Type: application/json

{
  "refresh_token": "eyJhbGc..."
}

Response: 200 OK
{
  "access_token": "eyJhbGc...",
  "refresh_token": "eyJhbGc..."
}
```

**Get Current User**
```bash
GET /auth/me
Authorization: Bearer <access_token>

Response: 200 OK
{
  "user_id": "uuid",
  "email": "trader@example.com",
  "role": "TRADER"
}
```

### Trading Endpoints

**Execute Order**
```bash
POST /api/v1/execute
Authorization: Bearer <access_token>
Content-Type: application/json

{
  "symbol": "AAPL",
  "side": "BUY",
  "quantity": 10,
  "price": 150.00,
  "order_type": "LIMIT"
}

Response: 200 OK
{
  "order_id": "uuid",
  "status": "FILLED",
  "symbol": "AAPL",
  "quantity": 10,
  "fill_price": 150.05
}
```

**Get Positions**
```bash
GET /api/v1/positions
Authorization: Bearer <access_token>

Response: 200 OK
[
  {
    "position_id": "uuid",
    "symbol": "AAPL",
    "quantity": 100,
    "average_price": 145.50,
    "current_price": 152.00,
    "pnl": 650.00
  }
]
```

**Get Balance**
```bash
GET /api/v1/balance
Authorization: Bearer <access_token>

Response: 200 OK
{
  "balance": 100000.00,
  "equity": 102500.00,
  "margin_used": 15000.00,
  "margin_available": 85000.00,
  "buying_power": 340000.00
}
```

**Get Trade History**
```bash
GET /api/trade/history
Authorization: Bearer <access_token>

Response: 200 OK
[
  {
    "trade_id": "uuid",
    "symbol": "AAPL",
    "side": "BUY",
    "quantity": 10,
    "price": 150.05,
    "pnl": 50.00,
    "timestamp": "2026-02-25T10:30:00Z"
  }
]
```

---

## Security Features

### Your Data Protection

1. **Password Security**
   - Passwords hashed with Argon2
   - Never stored in plain text
   - Minimum 8 characters required

2. **Session Security**
   - Access tokens expire after 15 minutes
   - Refresh tokens valid for 7 days
   - Log out to invalidate tokens

3. **Data Isolation**
   - Your trades are only visible to you
   - Admins cannot see trader positions
   - Strict database-level isolation

4. **Encryption**
   - All communication over HTTPS in production
   - JWT tokens signed with secure key
   - Sensitive data never logged

### Best Practices

1. **Account Security**
   - Use strong, unique passwords
   - Never share your login credentials
   - Log out after each session
   - Enable 2FA when available

2. **Trading Safety**
   - Always verify order details before submitting
   - Set appropriate position limits
   - Use stop losses to manage risk
   - Never trade more than you can afford to lose

3. **API Usage**
   - Keep API keys secret
   - Rotate tokens regularly
   - Use appropriate rate limiting
   - Monitor for unusual activity

---

## Troubleshooting

### Can't Login?
1. Verify email address is correct
2. Check password (case-sensitive)
3. Ensure account is not suspended
4. Try resetting password if forgotten

### Trading Orders Failing?
1. Check sufficient balance
2. Verify position limits not exceeded
3. Confirm symbol is valid
4. Check market hours
5. Review risk limits

### Dashboard Not Loading?
1. Clear browser cache
2. Check internet connection
3. Verify token is still valid
4. Try incognito/private mode
5. Check console for errors

### Can't See Positions?
1. Verify trades were executed
2. Check settlement status
3. Ensure correct account selected
4. Refresh dashboard
5. Check notification for errors

---

## Support

**Documentation:**
- Full API documentation: `/docs` (Swagger UI)
- Architecture guide: `MADEUP_DEPLOYMENT_GUIDE.md`
- Implementation details: `MADEUP_COMPLETION_SUMMARY.md`

**Getting Help:**
1. Check FAQ in documentation
2. Review API error messages
3. Check system status page
4. Contact support team
5. Submit support ticket through dashboard

---

## Keyboard Shortcuts (Coming Soon)

Currently working on keyboard shortcuts for power users. Stay tuned!

---

**Last Updated:** February 25, 2026  
**Platform Version:** 1.0  
**Documentation Version:** 1.0
