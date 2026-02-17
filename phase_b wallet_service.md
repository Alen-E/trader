You are implementing a production-grade Wallet & Custody Service
for a multi-user crypto trading platform.

CRITICAL SAFETY RULES:
- User funds must be fully segregated
- Ledger is the source of truth
- No balance mutation without deterministic event
- Exchange balances must reconcile with user balances

Implement:

1. Wallet model:
   - wallet_id
   - user_id
   - asset (BTC, USDT, ETH)
   - balance
   - available_balance
   - locked_balance

2. Ledger model:
   - ledger_entry_id
   - wallet_id
   - event_id
   - delta
   - balance_after
   - reason

3. Deposit handling:
   - Unique deposit address per user+asset
   - Blockchain confirmation tracking
   - Idempotent deposit processing
   - DepositConfirmedEvent

4. Withdrawal handling:
   - User withdrawal requests
   - Address whitelist
   - Velocity limits
   - Manual/admin approval
   - WithdrawalRequestedEvent
   - WithdrawalExecutedEvent

5. Internal transfers:
   - Wallet ↔ trading account
   - No cross-user transfers without audit event

6. Events:
   - WalletCreatedEvent
   - DepositDetectedEvent
   - DepositConfirmedEvent
   - WithdrawalRequestedEvent
   - WithdrawalApprovedEvent
   - WithdrawalExecutedEvent

7. API:
   - /wallets
   - /wallets/deposit
   - /wallets/withdraw
   - /wallets/history

8. Reconciliation:
   - Daily balance checks
   - Alert on mismatch
