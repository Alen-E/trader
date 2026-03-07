# Phase 1 Quick Start - Running & Validating

## Quick Setup (5 minutes)

### 1. Install Dependencies

```bash
cd services/wallet_service
pip install -r requirements.txt
```

### 2. Create Database

```bash
# SQLite (for local testing)
python migrations/001_create_ledger.py

# OR PostgreSQL
export DATABASE_URL="postgresql://user:password@localhost:5432/ai_trader_phase1"
python migrations/001_create_ledger.py
```

### 3. Run Tests

```bash
pytest app/services/test_ledger_wallet.py -v
```

**Expected Output:**
```
test_create_account PASSED
test_duplicate_account_raises_error PASSED
test_get_or_create_account_existing PASSED
test_zero_balance_on_new_account PASSED
test_deposit_transaction_creates_balanced_entries PASSED
test_imbalanced_transaction_raises_error PASSED
test_negative_balance_prevents_overdraft PASSED
test_idempotency_prevents_duplicate_posting PASSED
test_balance_after_tracks_correctly PASSED
... (25+ more tests)

35+ passed in 0.45s
```

---

## Key Operations

### Create Wallet

```python
from uuid import uuid4
from app.services import LedgerService, WalletService
from app.database import SessionLocal

db = SessionLocal()
ledger_service = LedgerService(db)
wallet_service = WalletService(db, ledger_service)

user_id = uuid4()
wallet = wallet_service.create_wallet(user_id, "BTC", initial_balance=1.5)

print(f"Created wallet: {wallet.wallet_id}")
print(f"Balance: {wallet_service.get_available_balance(user_id, 'BTC')} BTC")
```

### Deposit Funds

```python
from decimal import Decimal

transaction = wallet_service.deposit(
    user_id=user_id,
    asset="BTC",
    amount=Decimal('2.0'),
    external_reference="deposit-tx-123"
)

print(f"Transaction ID: {transaction.transaction_id}")
print(f"Status: {transaction.is_balanced}")
print(f"New balance: {wallet_service.get_wallet_balance(user_id, 'BTC')} BTC")
```

### Request Withdrawal

```python
txn, withdrawal_id = wallet_service.request_withdrawal(
    user_id=user_id,
    asset="BTC",
    amount=Decimal('0.5'),
    destination="1A1z7agoat7tmdWkWjJUAtWQbZZ8ea8k2L"
)

print(f"Withdrawal ID: {withdrawal_id}")
print(f"Available: {wallet_service.get_available_balance(user_id, 'BTC')} BTC")
print(f"Escrow: {wallet_service.get_escrow_balance(user_id, 'BTC')} BTC")
```

### Check Portfolio

```python
summary = wallet_service.get_user_portfolio_summary(user_id)
print(summary)
# {
#     'BTC': {'available': '1.5', 'escrow': '0.5', 'total': '2.0'},
#     'ETH': {'available': '10', 'escrow': '0', 'total': '10'},
# }
```

---

## Invariant Validation

### Validate Specific Transaction

```python
# After creating a transaction
is_balanced, error_msg = ledger_service.validate_balance(transaction.transaction_id)

if is_balanced:
    print("✓ Transaction is balanced")
else:
    print(f"✗ Transaction is NOT balanced: {error_msg}")
```

### Validate Specific Account

```python
# After operations on an account
is_correct, error_msg = ledger_service.validate_account_balance(account_id)

if is_correct:
    print("✓ Account balance tracking is correct")
else:
    print(f"✗ Account balance tracking is CORRUPTED: {error_msg}")
```

### Validate Entire System

```python
# Full system audit
results = ledger_service.validate_all_invariants()

print(f"System Valid: {results['all_valid']}")

if results['invalid_transactions']:
    print("Invalid Transactions:")
    for txn in results['invalid_transactions']:
        print(f"  {txn['transaction_id']}: {txn['error']}")

if results['invalid_accounts']:
    print("Invalid Accounts:")
    for acc in results['invalid_accounts']:
        print(f"  {acc['account_id']}: {acc['error']}")

if results['all_valid']:
    print("✓ All financial ledger invariants verified")
```

---

## Error Handling

### Insufficient Balance

```python
from app.services import InsufficientBalanceException

wallet_service.deposit(user_id, "BTC", Decimal('1.0'))

try:
    wallet_service.request_withdrawal(user_id, "BTC", Decimal('2.0'))
except InsufficientBalanceException as e:
    print(f"Cannot withdraw: {e}")
    # Output: Cannot withdraw: Insufficient balance. Available: 1.0, Requested: 2.0
```

### Duplicate Posting

```python
from app.services import IdempotencyException

try:
    wallet_service.deposit(
        user_id, "BTC", Decimal('1.0'),
        idempotency_key="unique-key-123"
    )
    
    # Try same again
    wallet_service.deposit(
        user_id, "BTC", Decimal('1.0'),
        idempotency_key="unique-key-123"  # Same key!
    )
except IdempotencyException as e:
    print(f"Double posting prevented: {e}")
```

### Imbalanced Transaction

```python
from app.services import InvariantViolationException

try:
    # This should fail - entries don't balance
    ledger_service.create_transaction(
        entries=[
            {'account_id': acc1, 'debit_amount': 1.0, 'credit_amount': None},
            {'account_id': acc2, 'debit_amount': None, 'credit_amount': 0.5},  # Mismatch!
        ],
        reference_type=TransactionType.DEPOSIT
    )
except InvariantViolationException as e:
    print(f"Transaction rejected: {e}")
    # Output: Transaction rejected: Transaction not balanced: debits=1.0, credits=0.5
```

### Overdraft Prevention

```python
from app.services import NegativeBalanceException

try:
    # Try to withdraw more than available
    ledger_service.create_transaction(
        entries=[
            {'account_id': cash_acc, 'debit_amount': 2.0, 'credit_amount': None},
            {'account_id': treasury_acc, 'debit_amount': None, 'credit_amount': 2.0},
        ],
        reference_type=TransactionType.WITHDRAWAL
    )
except NegativeBalanceException as e:
    print(f"Overdraft prevented: {e}")
    # Output: Overdraft prevented: Account ... would have negative balance: -1.5
```

---

## Database Inspection

### Check Accounts

```bash
# PostgreSQL
psql -d ai_trader_phase1 -c "SELECT account_id, user_id, asset, account_type, status FROM ledger_accounts LIMIT 10;"

# SQLite
sqlite3 wallet_service.db "SELECT account_id, user_id, asset, account_type FROM ledger_accounts LIMIT 10;"
```

### Check Transactions

```bash
sqlite3 wallet_service.db "SELECT transaction_id, reference_type, is_balanced, asset FROM ledger_transactions LIMIT 10;"
```

### Check Entries

```bash
sqlite3 wallet_service.db "SELECT entry_id, transaction_id, account_id, debit_amount, credit_amount, balance_after FROM ledger_entries LIMIT 20;"
```

### Verify Balance Consistency

```sql
-- For each account, check that balance_after values are correct
SELECT 
    a.account_id,
    a.asset,
    MAX(le.balance_after) as stored_balance,
    SUM(le.debit_amount - le.credit_amount) as calculated_balance
FROM ledger_accounts a
LEFT JOIN ledger_entries le ON a.account_id = le.account_id
GROUP BY a.account_id
HAVING MAX(le.balance_after) != SUM(le.debit_amount - le.credit_amount);

-- If query returns 0 rows: All balances are consistent ✓
-- If query returns rows: Corruption detected ✗
```

---

## Production Checklist

- [ ] Database created and migrated
- [ ] All tests passing (35+ tests)
- [ ] System invariants validated
- [ ] Initial deposits working
- [ ] Withdrawals working
- [ ] Idempotency preventing duplicates
- [ ] Error handling working
- [ ] Portfolio summaries generating correctly
- [ ] Database backups configured
- [ ] Monitoring/alerts set up

---

## Common Issues & Solutions

### Issue: "Imbalanced transaction" on seemingly correct entries

**Solution**: Check that totals truly balance:
```python
debits = sum(e.get('debit_amount') or 0 for e in entries)
credits = sum(e.get('credit_amount') or 0 for e in entries)
assert debits == credits, f"Debits {debits} != Credits {credits}"
```

### Issue: "Negative balance" even with sufficient funds

**Solution**: Check if you're using same account for debit/credit:
```python
# WRONG - tries to debit and credit same account
entries = [
    {'account_id': acc_a, 'debit_amount': 1.0, 'credit_amount': None},
    {'account_id': acc_a, 'debit_amount': None, 'credit_amount': 1.0},  # Same account!
]

# RIGHT - different accounts
entries = [
    {'account_id': acc_a, 'debit_amount': 1.0, 'credit_amount': None},
    {'account_id': acc_b, 'debit_amount': None, 'credit_amount': 1.0},  # Different account
]
```

### Issue: Wallet not found after creation

**Solution**: Make sure to refresh database session:
```python
db.refresh(wallet)  # Refresh from DB
# OR
wallet = wallet_service.get_wallet(user_id, "BTC")  # Re-query
```

### Issue: Tests failing with IntegrityError

**Solution**: Clear database between test runs:
```bash
rm wallet_service.db  # SQLite
# OR
dropdb ai_trader_phase1 && createdb ai_trader_phase1  # PostgreSQL
```

---

## Monitoring & Alerting

### Alert Conditions

1. **Invariant Violation**: `validate_all_invariants()` returns `all_valid=False`
2. **Negative Balance**: Any account with balance < 0
3. **Idempotency Conflict**: Same transaction posted twice
4. **Balance Discrepancy**: `validate_account_balance()` fails

### Example Monitor Script

```python
from app.services import LedgerService
from app.database import SessionLocal
import time

def monitor_ledger():
    db = SessionLocal()
    ledger = LedgerService(db)
    
    while True:
        results = ledger.validate_all_invariants()
        
        if not results['all_valid']:
            # ALERT!
            print("⚠️  LEDGER INVARIANT VIOLATION DETECTED")
            print(results)
            # TODO: Send alert to monitoring system
        
        time.sleep(60)  # Run every minute

if __name__ == "__main__":
    monitor_ledger()
```

---

## Performance Considerations

### Indexes

Pre-created indexes optimize queries:
- `idx_account_user_asset`: Fast wallet lookups
- `idx_entry_account`: Fast balance queries
- `idx_transaction_reference`: Fast reference lookups
- `idx_entry_created`: Fast chronological queries

### Query Optimization

```python
# GOOD - uses index
balance = ledger_service.get_account_balance(account_id)

# BAD - full table scan
entries = db.query(LedgerEntry).filter(
    LedgerEntry.debit_amount > 0
).all()
```

### Scaling Notes

For high-volume systems:
1. Use PostgreSQL (not SQLite)
2. Enable connection pooling
3. Archive old transactions to cold storage
4. Use read replicas for reporting
5. Implement sharding by asset type

---

## API Integration (When Ready)

### FastAPI Endpoints (To Be Implemented)

```python
# POST /wallets
# Create newallet
{
    "user_id": "<uuid>",
    "asset": "BTC"
}

# POST /wallets/:user_id/:asset/deposits
# Deposit to wallet
{
    "amount": "1.5",
    "external_reference": "tx-hash-123"
}

# POST /wallets/:user_id/:asset/withdrawals
# Request withdrawal
{
    "amount": "0.5",
    "destination": "1A1z7agoat..."
}

# GET /wallets/:user_id/:asset/balance
# Get balance
Response: {
    "available": "1.0",
    "escrow": "0.5",
    "total": "1.5"
}

# GET /wallets/:user_id/portfolio
# Get portfolio summary
Response: {
    "BTC": {"available": "1.5", "escrow": "0", "total": "1.5"},
    "ETH": {"available": "10", "escrow": "0.5", "total": "10.5"}
}
```

---

## Next Phase (3.md)

Ready to implement Trading Engine once 3.md is provided.

Expected Phase 2 additions:
- Trade execution with ledger posting
- Fee collection
- Asset exchange logic
- Portfolio rebalancing
- Risk management

All trading operations will use `LedgerService.create_transaction()` ensuring perfect accounting.

