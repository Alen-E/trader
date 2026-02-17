# Quick Start: User & Wallet Services

## Prerequisites

- Python 3.13+
- PostgreSQL 13+
- pip

## 1. Setup Databases

```bash
# Connect to PostgreSQL
psql -U postgres

# Create databases
CREATE DATABASE user_db;
CREATE USER user_service WITH PASSWORD 'password';
ALTER ROLE user_service SET client_encoding TO 'utf8';
ALTER ROLE user_service SET default_transaction_isolation TO 'read committed';
GRANT ALL PRIVILEGES ON DATABASE user_db TO user_service;

CREATE DATABASE wallet_db;
CREATE USER wallet_user WITH PASSWORD 'password';
ALTER ROLE wallet_user SET client_encoding TO 'utf8';
ALTER ROLE wallet_user SET default_transaction_isolation TO 'read committed';
GRANT ALL PRIVILEGES ON DATABASE wallet_db TO wallet_user;
```

## 2. Start User Service

```bash
cd services/user_service

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env with your database credentials

# Run service
python -m uvicorn app.main:app --host 0.0.0.0 --port 8010 --reload
```

Visit: http://localhost:8010/docs (Swagger UI)

## 3. Start Wallet Service

In a new terminal:

```bash
cd services/wallet_service

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Create .env file
cp .env.example .env
# Edit .env with your database credentials

# Run service
python -m uvicorn app.main:app --host 0.0.0.0 --port 8011 --reload
```

Visit: http://localhost:8011/docs (Swagger UI)

## 4. Test the Flow

### Register User

```bash
curl -X POST http://localhost:8010/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "alice@example.com",
    "password": "SecurePass123"
  }'
```

Response:
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "email": "alice@example.com",
  "role": "USER",
  "status": "PENDING_KYC",
  "kyc_status": "NOT_VERIFIED",
  "created_at": "2024-01-01T12:00:00",
  "last_login_at": null
}
```

Save the `user_id` for next steps.

### Login

```bash
curl -X POST http://localhost:8010/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "alice@example.com",
    "password": "SecurePass123"
  }'
```

Response:
```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "refresh_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...",
  "token_type": "bearer"
}
```

Save the `access_token`.

### Create Wallet

```bash
curl -X POST http://localhost:8011/wallets/create \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "asset": "BTC"
  }'
```

Response:
```json
{
  "wallet_id": "550e8400-e29b-41d4-a716-446655440010",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "asset": "BTC",
  "balance": 0.0,
  "available_balance": 0.0,
  "locked_balance": 0.0,
  "status": "ACTIVE",
  "deposit_address": "1A1z7agoat6Rt8CTvP5QYq4qr4KoyJJ78u",
  "created_at": "2024-01-01T12:00:00"
}
```

Save the `wallet_id`.

### List Wallets

```bash
curl -X GET "http://localhost:8011/wallets?user_id=550e8400-e29b-41d4-a716-446655440000" \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

### Request Withdrawal

```bash
curl -X POST http://localhost:8011/wallets/550e8400-e29b-41d4-a716-446655440010/withdraw \
  -H "Content-Type: application/json" \
  -d '{
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "to_address": "1A1z7agoat6Rt8CTvP5QYq4qr4KoyJJ78u",
    "amount": 0.5
  }'
```

Expected error (insufficient balance):
```json
{
  "detail": "Insufficient available balance"
}
```

### Get User Profile

```bash
curl -X GET http://localhost:8010/me \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

## 5. Setup 2FA (Optional)

### Generate TOTP Secret

```bash
curl -X POST http://localhost:8010/2fa/setup \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

Response:
```json
{
  "secret": "JBSWY3DPEBLW64TMMQ======",
  "provisioning_uri": "otpauth://totp/alice@example.com?secret=JBSWY3DPEBLW64TMMQ=====&issuer=AITrader"
}
```

### Scan QR Code

Scan the provisioning URI with:
- Google Authenticator
- Microsoft Authenticator
- Authy
- FreeOTP

### Confirm 2FA

Get 6-digit code from app and run:

```bash
curl -X POST http://localhost:8010/2fa/confirm \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..." \
  -H "Content-Type: application/json" \
  -d '{
    "code": "123456"
  }'
```

## 6. Run Tests

### User Service Tests

```bash
cd services/user_service
pytest conftest.py -v
```

### Wallet Service Tests

```bash
cd services/wallet_service
pytest conftest.py -v
```

## 7. Database Management

### Check User

```bash
psql -U user_service -d user_db
SELECT * FROM users;
```

### Check Wallet

```bash
psql -U wallet_user -d wallet_db
SELECT * FROM wallets;
SELECT * FROM ledger_entries;
```

## 8. Health Checks

```bash
# User Service
curl http://localhost:8010/health

# Wallet Service
curl http://localhost:8011/health
```

## Environment Variables

### User Service (.env)

```
DATABASE_URL=postgresql://user_service:password@localhost:5432/user_db
JWT_SECRET_KEY=your-super-secret-key-change-in-production
JWT_ALGORITHM=HS256
JWT_EXPIRATION_MINUTES=15
REFRESH_TOKEN_EXPIRATION_DAYS=7
LOG_LEVEL=INFO
```

### Wallet Service (.env)

```
DATABASE_URL=postgresql://wallet_user:password@localhost:5432/wallet_db
BLOCKCHAIN_RPC_URL=https://rpc.polygon.com
MIN_DEPOSIT_CONFIRMATIONS=6
MAX_WITHDRAWAL_AMOUNT=1000000
WITHDRAWAL_FEE_PERCENT=0.1
LOG_LEVEL=INFO
```

## Troubleshooting

### "Cannot connect to database"
- Check PostgreSQL is running
- Verify DATABASE_URL is correct
- Ensure user/password match

### "Port 8010 already in use"
- Kill process: `lsof -ti:8010 | xargs kill -9`
- Or use different port: `--port 8012`

### "JWT validation failed"
- Ensure JWT_SECRET_KEY is set and same for all services
- Check token hasn't expired (15 minutes)

### "Insufficient available balance"
- This is expected without deposits
- In production, deposit crypto to wallet address first

## Next Steps

1. **Read Integration Guide**: [INTEGRATION_GUIDE.md](INTEGRATION_GUIDE.md)
2. **Deploy Services**: Move to production with Kubernetes/Docker
3. **Enable Monitoring**: Add Prometheus metrics
4. **Setup Events**: Connect to Kafka for event streaming
5. **Implement 2FA**: Verify TOTP codes on login

## Documentation

- [User Service README](services/user_service/README.md)
- [Wallet Service README](services/wallet_service/README.md)
- [Integration Guide](INTEGRATION_GUIDE.md)
