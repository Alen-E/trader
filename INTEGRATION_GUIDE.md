# User & Wallet Service Integration Guide

## Architecture Overview

The AI Trader platform consists of two core services:

1. **User Service** (Port 8010) - Identity and authentication
2. **Wallet Service** (Port 8011) - Asset management and transactions

These services operate independently but must coordinate to ensure:
- Only registered users can own wallets
- Wallet operations are logged in user audit trails
- Security constraints are enforced across both services

## Service Interaction Flow

### User Registration → Wallet Creation

```
1. User calls: POST /register (user_service)
   ├─ Creates User record
   ├─ Emits UserCreatedEvent
   └─ Returns user_id + JWT tokens

2. User calls: POST /wallets/create (wallet_service)
   ├─ Verifies user exists (via user_id)
   ├─ Creates Wallet record
   ├─ Generates deposit_address
   ├─ Emits WalletCreatedEvent
   └─ Returns wallet_id
```

### Deposit Flow

```
1. Blockchain monitoring detects transaction to deposit_address
2. POST /wallets/deposit (wallet_service)
   ├─ Creates Deposit record (status=PENDING)
   ├─ Emits DepositRequestedEvent
   └─ Waits for confirmations

3. After 6 confirmations, internal process:
   ├─ Updates Deposit.status = CONFIRMED
   ├─ Creates LedgerEntry (delta = +amount)
   ├─ Updates Wallet.balance += amount
   ├─ Emits DepositConfirmedEvent
   └─ User's /wallets/{id} now shows new balance
```

### Withdrawal Flow

```
1. User calls: POST /wallets/{wallet_id}/withdraw (wallet_service)
   ├─ Verifies user via JWT token
   ├─ Validates available_balance >= amount
   ├─ Creates Withdrawal (status=PENDING)
   ├─ Updates Wallet.available_balance -= amount
   ├─ Creates LedgerEntry (delta = -amount)
   ├─ Emits WithdrawalRequestedEvent
   └─ Returns withdrawal_id

2. Admin approves (optional):
   ├─ POST /admin/approve/{withdrawal_id}
   ├─ Updates Withdrawal.status = APPROVED
   └─ Emits WithdrawalApprovedEvent

3. Background job executes withdrawal:
   ├─ Submits transaction to blockchain
   ├─ Updates Withdrawal.tx_hash
   ├─ Updates Withdrawal.status = PROCESSING
   └─ Polls for confirmation

4. On blockchain confirmation:
   ├─ Updates Withdrawal.status = EXECUTED
   ├─ Creates LedgerEntry (delta = -fee)
   ├─ Updates Wallet.locked_balance -= amount
   ├─ Emits WithdrawalExecutedEvent
   └─ Funds now show on user's blockchain address
```

## Event Flow

### Events as Audit Trail

Both services emit DeterministicEvents for every state change:

```python
class DeterministicEvent:
    event_id: UUID              # Unique identifier
    event_type: str             # "user_created", "deposit_confirmed", etc
    sequence: int               # Monotonic counter (global)
    event_time: datetime        # When event occurred
    source_service: str         # "user_service" or "wallet_service"
    payload: dict               # Event-specific data
```

### Event Persistence

Events should be stored in an event store for:
- **Audit**: Complete history of all state changes
- **Replay**: Reconstruct wallet/user state at any point
- **Integration**: Push events to message queue (Kafka/RabbitMQ) for other services

Current implementation logs to stdout; production should store in:
- PostgreSQL event_store table
- Kafka topic with retention
- S3 for long-term archive

### Example Event Sequence

```
Sequence  Time            Event                     User      Amount   Service
========  ==============  ========================  ========  =======  ==================
1         2024-01-01T00   UserCreatedEvent          user_123  -        user_service
2         2024-01-01T01   WalletCreatedEvent        user_123  -        wallet_service
3         2024-01-01T02   DepositConfirmedEvent     user_123  +1.5 BTC wallet_service
4         2024-01-01T03   WithdrawalRequestedEvent  user_123  -0.5 BTC wallet_service
5         2024-01-01T04   WithdrawalApprovedEvent   admin     -        wallet_service
6         2024-01-01T05   WithdrawalExecutedEvent   user_123  -0.5 BTC wallet_service
```

### Ledger as Single Source of Truth

The Wallet Service's LedgerEntry table is the single source of truth for balance:

```sql
-- Sum of all deltas = current balance
SELECT SUM(delta) as balance FROM ledger_entries WHERE wallet_id = 'xyz'

-- History of all changes
SELECT * FROM ledger_entries WHERE wallet_id = 'xyz' ORDER BY created_at
```

This design ensures:
- **Immutability**: Ledger entries are never updated, only created
- **Auditability**: Complete history of every balance change
- **Recoverability**: Can rebuild wallet state from ledger

## Database Schema

### User Service

```
users
├── user_id (UUID, PK)
├── email (String, UNIQUE)
├── password_hash (String)
├── role (ENUM: USER, ADMIN, COMPLIANCE)
├── status (ENUM: PENDING_KYC, ACTIVE, SUSPENDED)
├── kyc_status (ENUM: NOT_VERIFIED, VERIFIED, REJECTED)
├── totp_secret (String, nullable)
├── totp_enabled (Boolean)
├── created_at (DateTime)
└── updated_at (DateTime)
```

### Wallet Service

```
wallets
├── wallet_id (UUID, PK)
├── user_id (UUID, FK → users.user_id)
├── asset (String: BTC, USDT, ETH)
├── balance (Decimal)
├── available_balance (Decimal)
├── locked_balance (Decimal)
├── status (ENUM: ACTIVE, FROZEN, CLOSED)
├── deposit_address (String, UNIQUE)
├── created_at (DateTime)
└── updated_at (DateTime)

ledger_entries
├── ledger_entry_id (UUID, PK)
├── wallet_id (UUID, FK → wallets.wallet_id)
├── event_id (UUID, UNIQUE)
├── delta (Decimal)
├── balance_after (Decimal)
├── reason (String)
├── reference_id (UUID)
└── created_at (DateTime)

deposits
├── deposit_id (UUID, PK)
├── wallet_id (UUID, FK → wallets.wallet_id)
├── tx_hash (String)
├── from_address (String)
├── to_address (String)
├── amount (Decimal)
├── confirmations (Int)
├── required_confirmations (Int)
├── status (ENUM: PENDING, CONFIRMING, CONFIRMED, FAILED)
├── created_at (DateTime)
└── confirmed_at (DateTime, nullable)

withdrawals
├── withdrawal_id (UUID, PK)
├── wallet_id (UUID, FK → wallets.wallet_id)
├── to_address (String)
├── amount (Decimal)
├── fee (Decimal)
├── status (ENUM: PENDING, APPROVED, PROCESSING, EXECUTED, FAILED)
├── tx_hash (String, nullable)
├── approved_by (UUID, nullable)
├── created_at (DateTime)
└── executed_at (DateTime, nullable)

address_whitelist
├── id (UUID, PK)
├── user_id (UUID, FK → users.user_id)
├── asset (String)
├── address (String)
├── label (String)
├── verified (Boolean)
└── created_at (DateTime)
```

## API Authentication

### User Service JWT Tokens

User Service returns JWT tokens upon login:

```json
{
  "access_token": "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ1c2VyX2lkIjoiNTUwZTg0MDAtZTI5Yi00MWQ0LWE3MTYtNDQ2NjU1NDQwMDAwIiwiZXhwIjoxNzA0MTEwNDAwfQ.signature",
  "refresh_token": "...",
  "token_type": "bearer"
}
```

### Using JWT in Wallet Service

All Wallet Service endpoints that require authentication use Bearer tokens:

```bash
# Get wallet details
curl -X GET http://localhost:8011/wallets/550e8400-e29b-41d4-a716-446655440010 \
  -H "Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9..."
```

### Token Validation (Future Implementation)

Wallet Service should validate user tokens by calling back to User Service:

```python
# Pseudocode for future implementation
def verify_jwt_from_user_service(token: str):
    response = requests.get(
        "http://user_service:8010/verify-token",
        headers={"Authorization": f"Bearer {token}"}
    )
    if response.status_code == 200:
        return response.json()  # {"user_id": "..."}
    else:
        raise HTTPException(status_code=401)
```

## Deployment Architecture

```
┌─────────────────┐
│   PostgreSQL    │
│    Database     │
├─────────────────┤
│ users table     │
│ wallets table   │
│ ledger_entries  │
│ deposits        │
│ withdrawals     │
└─────────────────┘
         ↑
    ↙ ↓      ↓
┌─────────────────┐    ┌──────────────────┐
│ User Service    │    │ Wallet Service   │
│  (port 8010)    │    │  (port 8011)     │
├─────────────────┤    ├──────────────────┤
│ /register       │    │ /wallets/create  │
│ /login          │    │ /wallets/{id}    │
│ /me             │    │ /wallets/deposit │
│ /admin/users    │    │ /wallets/withdraw│
└─────────────────┘    └──────────────────┘
         ↑                      ↑
         └──────── ↑ ────────────┘
         API Gateway
```

## Running Both Services

### Terminal 1: User Service
```bash
cd services/user_service
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8010
```

### Terminal 2: Wallet Service
```bash
cd services/wallet_service
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8011
```

### Terminal 3: Test Integration
```bash
# Register user
curl -X POST http://localhost:8010/register \
  -H "Content-Type: application/json" \
  -d '{"email":"test@example.com","password":"SecurePass123"}'

# Create wallet
curl -X POST http://localhost:8011/wallets/create \
  -H "Content-Type: application/json" \
  -d '{"user_id":"<user_id_from_register>","asset":"BTC"}'

# Check wallet
curl http://localhost:8011/wallets?user_id=<user_id_from_register>
```

## Testing

### User Service Tests
```bash
cd services/user_service
pytest conftest.py::test_register_user -v
pytest conftest.py::test_login_user -v
pytest conftest.py -v  # Run all
```

### Wallet Service Tests
```bash
cd services/wallet_service
pytest conftest.py::test_create_wallet -v
pytest conftest.py::test_withdrawal_insufficient_balance -v
pytest conftest.py -v  # Run all
```

## Future Enhancements

1. **Message Queue**: Connect event emission to Kafka/RabbitMQ
2. **Event Store**: Persistent event storage with replay capability
3. **Service Discovery**: Replace hardcoded ports with Consul/Eureka
4. **Circuit Breaker**: Resilience when one service is down
5. **Distributed Tracing**: Correlation IDs across service boundaries
6. **Rate Limiting**: Prevent DoS attacks
7. **Metrics**: Prometheus integration for monitoring
8. **Contract Testing**: Verify API contracts between services
9. **Webhook Events**: Push deposit/withdrawal notifications to user webhook URLs
10. **Stablecoin Swaps**: Automated asset conversion (BTC ↔ USDT)

## Troubleshooting

### User Service won't start
- Check DATABASE_URL is correct
- Ensure PostgreSQL is running
- Check port 8010 is not in use

### Wallet Service won't start
- Check DATABASE_URL is correct
- Ensure PostgreSQL is running
- Check port 8011 is not in use
- Ensure User Service is running (will be required for JWT validation)

### Wallet balance incorrect
- Check ledger_entries table for all transactions
- Verify sum(delta) = current balance
- Run daily reconciliation

### Withdrawal stuck in PENDING
- Check withdrawal_id in database
- Verify approval status
- Check blockchain RPC connection
