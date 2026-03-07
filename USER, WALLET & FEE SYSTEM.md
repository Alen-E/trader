You are a senior fintech engineer.

You are integrating a **multi-user custodial wallet and performance fee system** on top of an **existing deterministic, event-driven trading core**

You are working inside an existing production-grade, deterministic, event-driven AI crypto trading platform.
BEFORE writing any code:
1. Scan the entire repository.
2. Identify:
   - Existing services (strategy, execution, risk, ledger, events, determinism, chaos, PnL).
   - Existing database schemas, migrations, or persistence layers.
   - Existing event types and invariant validators.
   - Existing authentication or API gateway patterns.
3. Do NOT duplicate functionality.
4. Extend the system in a way that preserves:
   - Deterministic execution
   - Immutable ledgers
   - Idempotency
   - Capital conservation
   - Replayability
----------------------------------------
PHASE 5 — USER, WALLET & FEE SYSTEM
----------------------------------------

Design this as ADDITIVE modules/services.
Do NOT tightly couple to strategy logic.
Everything must be auditable and event-driven.
========================================
5.1 USER ACCOUNT SYSTEM
========================================
Implement a multi-user account system suitable for regulated crypto trading platforms.
Core requirements:
- Email-based authentication
- Mandatory 2FA (TOTP, RFC 6238)
- Role-based access control (RBAC):
  - USER
  - ADMIN
  - COMPLIANCE
  - SYSTEM
- Encrypted API key storage (exchange keys):
  - AES-256-GCM encryption
  - Keys never logged
  - Decrypt only at execution boundary
- KYC status flag:
  - NOT_STARTED
  - PENDING
  - VERIFIED
  - REJECTED
- Immutable audit logs for:
  - Login attempts
  - Role changes
  - API key updates
  - Security events
Implementation details:
- Create a `user` domain module or service
- Use password hashing (argon2 or bcrypt)
- Use secure session or JWT with rotation
- Emit deterministic events for all state changes:
  - UserCreated
  - UserAuthenticated
  - TwoFactorEnabled
  - ApiKeyAdded
  - RoleChanged
  - KycStatusUpdated
========================================
5.2 CUSTODIAL WALLET & LEDGER
========================================
Implement a custodial wallet system using an INTERNAL LEDGER.
This is NOT an on-chain wallet per user.
Core principles:
- Ledger is the source of truth
- Blockchain balances are observational only
- Exchange balances must reconcile to ledger
Requirements:
- Per-user wallet accounts
- Multi-asset support (BTC, ETH, USDT, etc.)
- Internal ledger entries:
  - CREDIT
  - DEBIT
  - LOCKED (for open positions / withdrawals)
- Deposit tracking:
  - Unique deposit addresses per user
  - Blockchain confirmation tracking
  - Idempotent deposit processing
- Withdrawal workflow:
  - Request → Review → Approve → Execute
  - Address whitelisting
  - Velocity & limit checks
- Hot / cold wallet separation:
  - Hot wallet for operations
  - Cold wallet for reserves
- Reconciliation:
  - Daily reconciliation with:
    - Exchange balances
    - Blockchain balances
    - Internal ledger totals
- Immutable transaction history:
  - Append-only ledger
  - No UPDATEs or DELETEs
  - Corrections via compensating entries only

Implementation details:
- Create `wallet` and `ledger` modules
- All balance changes must emit deterministic ledger events:
  - LedgerEntryCreated
  - BalanceUpdated
  - DepositConfirmed
  - WithdrawalRequested
  - WithdrawalApproved
  - WithdrawalExecuted
- Ledger entries must be hash-chainable (optional but recommended)
========================================
5.3 FEE ENGINE
========================================
Implement a performance-fee-only engine.
NO:
- Trading fees
- Deposit fees
- Withdrawal fees (unless explicitly configured)
YES:
- Performance fees on profits only
Requirements:
- High-water mark per:
  - User
  - Strategy
- Fee charged ONLY on net new profits
- Losses reduce high-water mark, not charged
- Per-strategy fee accounting
- Fee wallet segregation:
  - Fees credited to platform fee wallet
  - Never mixed with user balances
- Transparent fee reporting:
  - Fee calculation breakdown
  - Historical fee statements
  - Realized vs unrealized PnL
Implementation details:
- Create `fee_engine` module
- Fee calculation must be deterministic and replayable
- Fee deductions must be ledger-backed
- Emit events:
  - PerformanceFeeCalculated
  - PerformanceFeeCharged
  - HighWaterMarkUpdated
- Integrate with existing PnL & execution services
- Ensure duplicate fills do NOT duplicate fees (idempotency)
========================================
NON-FUNCTIONAL REQUIREMENTS
========================================
- Full type hints
- Explicit error handling
- No silent failures
- Structured logging
- Unit tests for:
  - User auth & 2FA
  - Ledger balance invariants
  - Fee calculations
- Integration tests:
  - Trade → PnL → Fee → Ledger
- Respect existing chaos & invariant framework

========================================
DELIVERABLES
========================================
- New modules/services added cleanly
- Database schema/migrations (if applicable)
- Event definitions integrated into existing event system
- Tests passing
- No breaking changes to existing trading flow
If a design decision is unclear:
- Default to safety
- Default to fail-closed
- Default to capital preservation
