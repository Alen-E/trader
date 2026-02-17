"""Notification Service README."""

# Notification Service

Production-grade notification system for the AI Trading Platform.

## Features

- **Multiple Channels**: Email, Webhook, SMS
- **Idempotent Sends**: Duplicate detection using idempotency keys
- **Retry Logic**: Automatic retries with exponential backoff
- **Trigger Types**:
  - Deposit confirmed
  - Withdrawal executed
  - Trade completed
  - Fees deducted
  - Security alerts

## Setup

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On Unix:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

## Configuration

Create a `.env` file with your SMTP settings:

```
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SENDER_EMAIL=your-email@gmail.com
SENDER_PASSWORD=your-app-password
```

## Running

```bash
python -m uvicorn app.main:app --host 0.0.0.0 --port 8012
```

## API Endpoints

### Create Notification
```
POST /api/notifications/create
```

### Send Notification
```
POST /api/notifications/send
```

### Get Notification
```
GET /api/notifications/{notification_id}
```

### List User Notifications
```
GET /api/notifications/user/{user_id}
```

### List Failed Notifications
```
GET /api/notifications/admin/failed
```

### Health Check
```
GET /health
```
