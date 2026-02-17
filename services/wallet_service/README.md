# Wallet Service Documentation

## Overview

The Wallet Service manages user cryptocurrency wallets, deposits, withdrawals, and maintains the ledger of all balance changes.

## Architecture

### Core Principles

1. **Ledger as Source of Truth**: Every balance change creates an immutable ledger entry
2. **Fund Segregation**: Each user/asset pair has one wallet with available/locked balances
3. **Event Sourcing**: All transactions emit deterministic events for audit and replay
4. **Atomic Transactions**: Balance updates transactional with ledger entries
5. **Reconciliation**: Daily balance verification against blockchain

### Models

#### Wallet
- `wallet_id`: UUID (PK)
- `user_id`: UUID (FK)
- `asset`: String (BTC, USDT, ETH)
- `balance`: Decimal (total = available + locked)
- `available_balance`: Decimal (can withdraw)
- `locked_balance`: Decimal (pending operations)
- `status`: ACTIVE, FROZEN, CLOSED
- `deposit_address`: String (unique blockchain address)
- `created_at`, `updated_at`: Timestamps

#### LedgerEntry (Source of Truth)
- `ledger_entry_id`: UUID (PK)
- `wallet_id`: UUID (FK)
- `event_id`: UUID (foreign key to event)
- `delta`: Decimal (change amount, positive or negative)
- `balance_after`: Decimal (wallet balance after transaction)
- `reason`: String (withdrawal_requested, deposit_confirmed, etc)
- `reference_id`: UUID (withdrawal_id or deposit_id)
- `created_at`: Timestamp

Invariant: `balance = Σ(all deltas for wallet)`

#### Deposit
- `deposit_id`: UUID (PK)
- `wallet_id`: UUID (FK)
- `tx_hash`: String (blockchain transaction)
- `from_address`: String (sender)
- `to_address`: String (deposit address)
- `amount`: Decimal
- `confirmations`: Int (current block confirmations)
- `required_confirmations`: Int (6 for production)
- `status`: PENDING, CONFIRMING, CONFIRMED, FAILED
- `created_at`, `confirmed_at`: Timestamps

#### Withdrawal
- `withdrawal_id`: UUID (PK)
- `wallet_id`: UUID (FK)
- `to_address`: String (recipient)
- `amount`: Decimal
- `fee`: Decimal (0.1% by default)
- `status`: PENDING, APPROVED, PROCESSING, EXECUTED, FAILED, CANCELLED
- `tx_hash`: String (blockchain transaction, set on execution)
- `approved_by`: UUID (admin user who approved)
- `approved_at`: Timestamp
- `created_at`, `executed_at`: Timestamps

#### AddressWhitelist
- `id`: UUID (PK)
- `user_id`: UUID (FK)
- `asset`: String
- `address`: String (whitelisted address)
- `label`: String (user-provided description)
- `verified`: Boolean
- `created_at`: Timestamp

## API Endpoints

### Wallet Management

#### POST /wallets/create
Create a new wallet for a user/asset pair.

**Request:**
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "asset": "BTC"
}
```

**Response (200):**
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
  "created_at": "2024-01-01T00:00:00"
}
```

#### GET /wallets
List user wallets.

**Query Parameters:**
- `user_id`: User ID (required)

**Response (200):**
```json
[
  {
    "wallet_id": "550e8400-e29b-41d4-a716-446655440010",
    "user_id": "550e8400-e29b-41d4-a716-446655440000",
    "asset": "BTC",
    "balance": 1.5,
    "available_balance": 1.5,
    "locked_balance": 0.0,
    "status": "ACTIVE",
    "deposit_address": "1A1z7agoat6Rt8CTvP5QYq4qr4KoyJJ78u",
    "created_at": "2024-01-01T00:00:00"
  }
]
```

#### GET /wallets/{wallet_id}
Get wallet details.

**Response (200):**
```json
{
  "wallet_id": "550e8400-e29b-41d4-a716-446655440010",
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "asset": "BTC",
  "balance": 1.5,
  "available_balance": 1.5,
  "locked_balance": 0.0,
  "status": "ACTIVE",
  "deposit_address": "1A1z7agoat6Rt8CTvP5QYq4qr4KoyJJ78u",
  "created_at": "2024-01-01T00:00:00"
}
```

### Withdrawals

#### POST /wallets/{wallet_id}/withdraw
Request withdrawal from wallet.

**Request:**
```json
{
  "user_id": "550e8400-e29b-41d4-a716-446655440000",
  "to_address": "1A1z7agoat6Rt8CTvP5QYq4qr4KoyJJ78u",
  "amount": 0.5
}
```

**Response (200):**
```json
{
  "withdrawal_id": "550e8400-e29b-41d4-a716-446655440020",
  "status": "PENDING",
  "amount": 0.5,
  "fee": 0.0005,
  "to_address": "1A1z7agoat6Rt8CTvP5QYq4qr4KoyJJ78u"
}
```

**Errors:**
- 400: Invalid amount or insufficient balance
- 404: Wallet not found
- 403: Unauthorized (user mismatch)

### Transaction History

#### POST /wallets/{wallet_id}/history
Get complete wallet transaction history.

**Query Parameters:**
- `skip`: Offset (default: 0)
- `limit`: Number of entries (default: 100)

**Response (200):**
```json
{
  "wallet": { ... },
  "ledger_entries": [
    {
      "ledger_entry_id": "550e8400-e29b-41d4-a716-446655440030",
      "wallet_id": "550e8400-e29b-41d4-a716-446655440010",
      "event_id": "550e8400-e29b-41d4-a716-446655440040",
      "delta": 0.5,
      "balance_after": 1.5,
      "reason": "deposit_confirmed",
      "reference_id": "550e8400-e29b-41d4-a716-446655440050",
      "created_at": "2024-01-01T00:00:00"
    }
  ],
  "deposits": [...],
  "withdrawals": [...]
}
```

### Admin Operations

#### POST /wallets/admin/reconcile
Daily balance reconciliation.

**Response (200):**
```json
{
  "date": "2024-01-01T00:00:00",
  "total_user_balance": 100.5,
  "exchange_balance": 100.5,
  "difference": 0.0,
  "status": "reconciled",
  "message": "Reconciliation successful"
}
```

#### POST /wallets/admin/whitelist
Add address to whitelist for withdrawals.

**Request:**
```json
{
  "address": "1A1z7agoat6Rt8CTvP5QYq4qr4KoyJJ78u",
  "label": "My Cold Wallet"
}
```

**Response (200):**
```json
{
  "message": "Address whitelisted"
}
```

## Event Types

### WalletCreatedEvent
Emitted when wallet is created.

### DepositConfirmedEvent
Emitted when deposit blockchain confirmations reached.

### WithdrawalRequestedEvent
Emitted when user requests withdrawal.

### WithdrawalExecutedEvent
Emitted when withdrawal is confirmed on blockchain.

### BalanceUpdatedEvent
Emitted when balance changes (from ledger entry).

## Fund Segregation

Every wallet maintains capital invariant:

```
balance = available_balance + locked_balance
```

### Withdrawal Flow

1. **PENDING**: User requests withdrawal
   - `available_balance -= amount`
   - `locked_balance += amount`
   - Ledger entry created with delta = -amount

2. **APPROVED**: Admin approves withdrawal (optional step)

3. **PROCESSING**: Transaction sent to blockchain
   - `locked_balance` unchanged (awaiting confirmation)

4. **EXECUTED**: Transaction confirmed on blockchain
   - `locked_balance -= amount`
   - `balance -= amount`
   - Ledger entry created with delta = -fee

### Deposit Flow

1. **PENDING**: Blockchain transaction detected
   - No balance change yet
   - Waiting for confirmations

2. **CONFIRMING**: Accumulating block confirmations
   - Still waiting, no balance change

3. **CONFIRMED**: Required confirmations reached (e.g., 6)
   - `available_balance += amount`
   - `balance += amount`
   - Ledger entry created with delta = +amount

## Reconciliation

Daily reconciliation process:

1. **Sum all wallets** by asset and user
2. **Fetch exchange balance** from blockchain
3. **Compare totals** - should match exactly
4. **Alert if mismatch** - indicates bug or fraud

Invariants checked:
- No wallet has negative balance
- All ledger entries match blockchain transactions
- Total user balance ≤ exchange balance

## Configuration

```
DATABASE_URL=postgresql://wallet_user:password@localhost:5432/wallet_db
BLOCKCHAIN_RPC_URL=https://rpc.polygon.com
MIN_DEPOSIT_CONFIRMATIONS=6
MAX_WITHDRAWAL_AMOUNT=1000000
WITHDRAWAL_FEE_PERCENT=0.1
LOG_LEVEL=INFO
```

## Running

```bash
pip install -r requirements.txt
python -m uvicorn app.main:app --host 0.0.0.0 --port 8011
```

## Testing

```bash
pytest conftest.py -v
```
