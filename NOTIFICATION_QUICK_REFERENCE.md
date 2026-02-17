# Notification System - Quick Reference Guide

## 5-Minute Quick Start

### 1. Start the Service (One Command)
```powershell
cd c:\Users\HP\Desktop\x\ai_trader2
$env:PYTHONPATH="$PWD\services\notification_service"
c:\Users\HP\Desktop\x\ai_trader2\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8015
```

### 2. Test It Works
```powershell
Invoke-RestMethod -Uri "http://localhost:8015/health" -Method Get | ConvertTo-Json
```

Expected Response:
```json
{
  "status": "healthy",
  "service": "notification_service",
  "version": "1.0.0"
}
```

### 3. Create Your First Notification
```powershell
$payload = @{
    user_id = 'user123'
    trigger_type = 'deposit_confirmed'
    channel = 'webhook'
    recipient = 'https://example.com/webhook'
    body = 'Your deposit has been confirmed'
    idempotency_key = 'deposit-user123-1000'
} | ConvertTo-Json

Invoke-RestMethod -Uri 'http://localhost:8015/api/notifications/create' `
    -Method Post `
    -Body $payload `
    -ContentType 'application/json'
```

## Integrating in Your Service

### Option 1: Simple Python Integration
```python
import requests

def send_notification(user_id, email, message):
    payload = {
        "user_id": user_id,
        "trigger_type": "deposit_confirmed",
        "channel": "webhook",
        "recipient": "https://example.com/webhook",
        "body": message,
        "idempotency_key": f"notif-{user_id}-{time.time()}"
    }
    
    response = requests.post(
        "http://localhost:8015/api/notifications/create",
        json=payload
    )
    return response.json()
```

### Option 2: Use the Client Library
```python
from notification_client import get_notification_client

client = get_notification_client()

# Deposit notification
client.send_deposit_notification(
    user_id="user123",
    recipient_email="user@example.com",
    amount="1000",
    currency="USD"
)

# Withdrawal notification
client.send_withdrawal_notification(
    user_id="user123",
    recipient_email="user@example.com",
    amount="500",
    currency="USD",
    address="0x123..."
)

# Trade notification
client.send_trade_notification(
    user_id="user123",
    recipient_email="user@example.com",
    symbol="BTC",
    side="BUY",
    quantity="1",
    price="45000"
)

# Fee notification
client.send_fee_notification(
    user_id="user123",
    recipient_email="user@example.com",
    amount="25",
    currency="USD",
    reason="Monthly platform fee"
)

# Security alert
client.send_security_alert(
    user_id="user123",
    recipient_email="user@example.com",
    alert_type="unusual_activity",
    description="Login from new IP address: 192.168.1.1"
)
```

## API Endpoints Reference

### Create Notification
```
POST /api/notifications/create

Request:
{
    "user_id": "string",
    "trigger_type": "deposit_confirmed|withdrawal_executed|trade_completed|fee_deducted|security_alert",
    "channel": "email|webhook|sms",
    "recipient": "string",  # email, webhook URL, or phone
    "subject": "string",    # optional
    "body": "string",
    "idempotency_key": "string"  # optional
}

Response:
{
    "id": "string",
    "user_id": "string",
    "trigger_type": "string",
    "channel": "string",
    "recipient": "string",
    "status": "pending|sent|failed|retrying",
    "created_at": "iso-8601",
    ...
}
```

### Get Notification
```
GET /api/notifications/{notification_id}

Response: Single notification object
```

### List User Notifications
```
GET /api/notifications/user/{user_id}?skip=0&limit=10

Response:
{
    "count": "number",
    "notifications": [...]
}
```

### List Failed Notifications (Admin)
```
GET /api/notifications/admin/failed?skip=0&limit=10

Response:
{
    "count": "number",
    "notifications": [...]
}
```

### Health Check
```
GET /health

Response:
{
    "status": "healthy",
    "service": "notification_service",
    "version": "1.0.0"
}
```

## Common Use Cases

### When User Registers (User Service)
```python
# In user registration endpoint
client.send_webhook_notification(
    user_id=user.id,
    webhook_url=user.webhook_url,
    trigger_type="user_created",
    message=f"Welcome {user.name}!"
)
```

### When Deposit Confirmed (Wallet Service)
```python
# After deposit confirmation
client.send_deposit_notification(
    user_id=deposit.user_id,
    recipient_email=user.email,
    amount=str(deposit.amount),
    currency=deposit.currency
)
```

### When Trade Completes (Strategy Service)
```python
# After trade execution
client.send_trade_notification(
    user_id=trade.user_id,
    recipient_email=user.email,
    symbol=trade.symbol,
    side=trade.side,  # "BUY" or "SELL"
    quantity=str(trade.quantity),
    price=str(trade.price)
)
```

### When Fee Deducted (Fee Service)
```python
# After fee deduction
client.send_fee_notification(
    user_id=fee.user_id,
    recipient_email=user.email,
    amount=str(fee.amount),
    currency=fee.currency,
    reason=fee.reason
)
```

### On Security Event (Risk Service)
```python
# On security alert
client.send_security_alert(
    user_id=alert.user_id,
    recipient_email=user.email,
    alert_type=alert.type,
    description=alert.description
)
```

## Debugging Tips

### Check Service is Running
```bash
curl http://localhost:8015/health
```

### View Failed Notifications
```bash
curl http://localhost:8015/api/notifications/admin/failed
```

### Check Service Logs
- Look at console output when service is running
- Each log includes: timestamp, service name, level, message

### Common Issues

**Issue**: "Connection refused"
- **Fix**: Make sure service is running on port 8015

**Issue**: "ModuleNotFoundError: No module named 'app'"
- **Fix**: Set PYTHONPATH correctly:
  ```powershell
  $env:PYTHONPATH="$PWD\services\notification_service"
  ```

**Issue**: "Port 8015 already in use"
- **Fix**: Kill existing process or use different port:
  ```powershell
  Get-NetTCPConnection -LocalPort 8015
  Stop-Process -Id <PID> -Force
  ```

## Idempotency Key Best Practices

Always provide an `idempotency_key` to prevent duplicates:

```python
# Good - Unique key based on event
idempotency_key = f"deposit-{user_id}-{deposit_id}"

# Bad - Same key every time
idempotency_key = "notification"

# Good - Includes timestamp for uniqueness
idempotency_key = f"event-{user_id}-{event_type}-{timestamp}"
```

## Performance Notes

- SQLite for development
- PostgreSQL recommended for production
- Email delivery is synchronous
- Webhooks have 3 retry attempts
- Max response time: ~100ms for create
- Recommended: Use queues for async delivery in production

## Configuration

### Email Setup (SMTP)
```env
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SENDER_EMAIL=noreply@aitrader.com
SENDER_PASSWORD=your-app-specific-password
```

### SMS Setup (Optional)
```env
SMS_API_KEY=your-api-key
SMS_API_URL=https://api.provider.com/send
```

### Database
```env
DATABASE_URL=sqlite:///./notification_service.db
# For production: postgresql://user:pass@host:5432/dbname
```

## Files to Know

- `app/main.py` - FastAPI app setup
- `app/models.py` - Data models
- `app/routes.py` - API endpoints
- `app/service.py` - Business logic
- `notification_client.py` - Integration helper
- `.env` - Configuration

## Service Ports

- Notification Service: **8015**
- User Service: 8007
- Wallet Service: 8008
- Accounting Service: 8009
- Fee Service: 8010
- Risk Service: 8011
- Audit Service: 8013
- Strategy Service: 8014

## Support

- Documentation: See `NOTIFICATION_SERVICE_IMPLEMENTATION.md`
- Implementation Guide: See `IMPLEMENTATION_COMPLETE_NOTIFICATION_SYSTEM.md`
- Issues: Check service logs and failed notifications endpoint

---

**Quick Reference v1.0**
**Last Updated: February 3, 2026**
