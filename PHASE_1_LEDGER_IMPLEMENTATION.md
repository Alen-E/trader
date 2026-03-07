# Phase 1: Custodial Trading Wallet with Double-Entry Ledger
## Implementation Analysis & Plan

### 1. EXISTING ARCHITECTURE ANALYSIS

#### ORM & Database
- **ORM**: SQLAlchemy 2.0.23
- **Database**: PostgreSQL (with SQLite fallback for local testing)
- **Connection**: Configured in `wallet_service/app/database.py`
- **Session Manager**: Using `sessionmaker` with auto-commit disabled

#### Existing Models (wallet_service/app/models/wallet.py)
- ✅ `Wallet` - Basic wallet model with Float balance
- ✅ `LedgerEntry` - Single entry model (not double-entry)
- ✅ `Deposit` - Deposit tracking
- ✅ `Withdrawal` - Withdrawal tracking
- ✅ `AddressWhitelist` - Whitelisted addresses
- ❌ No `LedgerAccount` model
- ❌ No `LedgerTransaction` model
- ⚠️ Uses Float (needs NUMERIC(30,10))

#### Existing Services/Routes
- Routes in: `wallet_service/app/routes/wallets.py` (415 lines)
- No dedicated service layer
- Events emitted but not used for ledger validation
- Notification client attempted but with fallback

#### Folder Structure
```
services/wallet_service/
├── app/
│   ├── database.py           (DB config)
│   ├── main.py              (FastAPI app)
│   ├── models/              (wallet.py - needs expansion)
│   ├── routes/              (wallets.py - routes)
│   ├── schemas/             (Pydantic models)
│   ├── events.py            (Event definitions)
│   └── notification_client.py
├── tests/
├── requirements.txt
├── Dockerfile
└── README.md
```

---

### 2. REQUIRED MODIFICATIONS

#### A. Model Layer Changes
1. **Create new ledger models**:
   - `LedgerAccount` - Accounts (asset/user/type combination)
   - `LedgerTransaction` - Transaction header (groups entries)
   - `LedgerEntry` - Individual debit/credit entries (refactor)

2. **Change data types**:
   - Replace all `Float` with `NUMERIC(30,10)` using SQLAlchemy's `Numeric` type
   - Ensure precision: 30 digits total, 10 after decimal point

3. **Add constraints**:
   - Unique constraints on account combinations
   - Foreign key constraints (strict)
   - Indexes on commonly queried fields
   - Idempotency key unique constraint

#### B. Service Layer (New)
1. **LedgerService**:
   - `createTransaction()` - Atomic transaction wrapper
   - `validateBalance()` - Check invariants
   - `getAccountBalance()` - Get balance for account
   - `processDeposit()` - Deposit transaction
   - `processWithdrawal()` - Withdrawal transaction

2. **WalletService**:
   - `createWallet()` - Creates wallet + accounts
   - `getWalletBalance()` - Gets balance
   - `simulateDeposit()` - Deposit (no commit)
   - `requestWithdrawal()` - Request withdrawal

#### C. Route Changes
- Update routes to use service layer
- Add proper error handling
- Add transaction safety
- Implement idempotency

---

### 3. DATABASE SCHEMA

#### Tables to Create/Modify

**ledger_accounts**
```
- account_id: UUID (PK)
- asset: VARCHAR (BTC, USDT, ETH)
- account_type: VARCHAR (CASH, TREASURY, ESCROW, DEFERRED)
- user_id: UUID (FK to users)
- status: VARCHAR (ACTIVE, FROZEN, CLOSED)
- created_at: TIMESTAMP
- updated_at: TIMESTAMP
UNIQUE: (user_id, asset, account_type)
```

**ledger_transactions**
```
- transaction_id: UUID (PK)
- reference_type: VARCHAR (DEPOSIT, WITHDRAWAL, TRADE, FEE)
- external_reference: VARCHAR (tx_hash, order_id)
- idempotency_key: VARCHAR (UNIQUE)
- description: TEXT
- created_at: TIMESTAMP
UNIQUE: (idempotency_key)
```

**ledger_entries**
```
- entry_id: UUID (PK)
- transaction_id: UUID (FK)
- account_id: UUID (FK)
- debit_amount: NUMERIC(30,10)
- credit_amount: NUMERIC(30,10)
- balance_after: NUMERIC(30,10)
- created_at: TIMESTAMP
CHECK: (debit_amount >= 0 AND credit_amount >= 0)
CHECK: (debit_amount = 0 OR credit_amount = 0)  -- Not both
```

**wallets**
```
- wallet_id: UUID (PK)
- user_id: UUID (FK to users)
- asset: VARCHAR
- status: VARCHAR
- deposit_address: VARCHAR
- created_at: TIMESTAMP
- updated_at: TIMESTAMP
```

---

### 4. CRITICAL IMPLEMENTATION RULES

✅ **Ledger Invariant**: SUM(debit) - SUM(credit) = 0 for every transaction
✅ **Account Balance**: SUM(debit - credit) per account
✅ **No Negative Balances**: Constraints + validation
✅ **Transaction Safety**: All DB writes wrapped in transactions
✅ **Idempotency**: Idempotency key prevents duplicate posting
✅ **Race Condition Safety**: SELECT FOR UPDATE on account balance locks
✅ **Asset Consistency**: Same asset for all entries in transaction

---

### 5. VALIDATION CHECKLIST

After implementation, verify:
- [ ] All ledger transactions balance (SUM(debit) = SUM(credit))
- [ ] No negative account balances
- [ ] Deposits create proper entries (treasury debit → user credit)
- [ ] Withdrawals create proper entries (user debit → treasury credit)
- [ ] Idempotent keys prevent duplicate processing
- [ ] Concurrent transactions don't cause race conditions
- [ ] No orphaned entries (all entries have valid transaction_id)
- [ ] Asset is consistent within transaction
- [ ] All queries return precise NUMERIC values

---

### 6. TESTING STRATEGY

**Unit Tests**:
- Ledger invariant validation
- Account balance calculation
- Deposit/withdrawal entry creation
- Idempotency key enforcement

**Integration Tests**:
- Deposit flow (full transaction)
- Withdrawal flow (full transaction)
- Concurrent withdrawal attempts
- Account balance queries
- Ledger reconciliation

**Safety Tests**:
- Double-credit prevention
- Race condition handling
- Negative balance prevention
- Orphaned entry detection

---

### 7. IMPLEMENTATION SEQUENCE

1. ✅ Create new ledger models (ledger_accounts, ledger_transactions)
2. ✅ Refactor ledger_entries with proper debit/credit
3. ✅ Create LedgerService class
4. ✅ Create WalletService class
5. ✅ Create database migrations
6. ✅ Update routes to use services
7. ✅ Create comprehensive tests
8. ✅ Create running instructions
9. ✅ Verify all invariants

**Next Steps After Implementation**:
- Run local tests
- Verify invariants
- Load test with concurrent transactions
- Document ledger operations
- Prepare for Phase 2 (trading engine)

