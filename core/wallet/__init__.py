"""
Phase 5: Multi-user Custodial Wallet and Performance Fee System

A complete, regulatory-audit-ready financial infrastructure for multi-user
trading platforms.

COMPONENTS:

1. User Account System (Phase 5.1)
   - Multi-user authentication with secure password hashing
   - Mandatory two-factor authentication (TOTP)
   - Role-based access control (ADMIN, USER, AUDITOR)
   - Encrypted API key management
   - KYC/AML compliance tracking
   - Immutable audit logging

2. Custodial Wallet & Double-Entry Ledger (Phase 5.2)
   - Virtual multi-asset wallets (balances derived from ledger)
   - Double-entry accounting (Assets = Liabilities + Equity)
   - Immutable ledger entries (append-only)
   - Complete deposit/withdrawal workflow
   - Trade settlement and reconciliation
   - Full event linkage for audit trail

3. Performance Fee Engine (Phase 5.3)
   - High-water mark tracking per strategy
   - 20% performance fee on new profits (configurable)
   - Losses carried forward (no fee until recovery)
   - Fee transparency and per-user reporting
   - Fee wallet segregation

ARCHITECTURAL PRINCIPLES:

• Event-Driven: All state changes emit events
• Immutable: Critical records (audit, ledger) are frozen
• Single Source of Truth: Ledger is authoritative; wallets derived
• Double-Entry: Every transaction balanced
• Append-Only: No modification, only addition
• Event-Linked: All ledger entries link to source events
• Decimal Precision: No floats; all arithmetic via Decimal

EXAMPLE USAGE:

    from core.wallet import UserAccountService, DoubleEntryLedger, PerformanceFeeEngine

    # Create users
    user_service = UserAccountService()
    user_id = user_service.create_user("user@example.com", "password", role=UserRole.USER)

    # Deposit funds
    ledger = DoubleEntryLedger()
    ledger.record_deposit(user_id, "USD", Decimal("10000"), tx_hash="0x...")

    # Track fees
    fee_engine = PerformanceFeeEngine()
    fee_engine.set_high_water_mark(user_id, Decimal("10000"))
    charge = fee_engine.calculate_performance_fee(user_id, Decimal("12000"))

KEY CLASSES:

User Account System:
  - UserAccountService: Main service for user management
  - User: User profile with auth, 2FA, KYC, API keys
  - APIKey: Immutable API key record (hash-based, never plaintext)
  - AuditLogEntry: Immutable audit trail
  - UserRole: ADMIN, USER, AUDITOR
  - KYCStatus: PENDING, VERIFIED, REJECTED

Ledger Engine:
  - DoubleEntryLedger: Main ledger service
  - LedgerAccount: 6 accounts (USER_AVAILABLE, USER_LOCKED, EXCHANGE_MARGIN, etc.)
  - LedgerEntry: Immutable ledger entry (frozen dataclass)
  - Wallet: Virtual wallet (balances derived from ledger)

Fee Engine:
  - PerformanceFeeEngine: Main fee calculation service
  - HighWaterMark: High-water mark snapshot (immutable)
  - PerformanceFeeCharge: Frozen fee charge record
  - PerformanceFeeConfig: Fee configuration

REGULATORY COMPLIANCE:

✓ Immutable audit trail (AuditLogEntry frozen)
✓ Double-entry accounting (Assets = Liabilities + Equity)
✓ Append-only ledger (entries never modified, only added)
✓ Event linkage (full traceability)
✓ KYC/AML tracking (submission, verification, rejection)
✓ Secure authentication (PBKDF2-HMAC-SHA256, random salts)
✓ API key security (hashed, never plaintext)
✓ Fee transparency (per-user reporting)
✓ Reconciliation (daily balance verification)

TESTING:

Run Phase 5 tests:

    python -m pytest core/wallet/phase5_test.py -v

Run example flows:

    python core/wallet/phase5_example.py

DOCUMENTATION:

See related documents:
  - PHASE_5_ARCHITECTURE.md
  - PHASE_5_IMPLEMENTATION_GUIDE.md
  - REGULATORY_COMPLIANCE_CHECKLIST.md
"""

from .user_account import (
    UserAccountService,
    User,
    APIKey,
    AuditLogEntry,
    UserRole,
    KYCStatus,
    AuditActionType,
)

from .ledger_engine import (
    DoubleEntryLedger,
    LedgerEntry,
    Wallet,
    LedgerAccount,
)

from .fee_engine import (
    PerformanceFeeEngine,
    PerformanceFeeConfig,
    HighWaterMark,
    PerformanceFeeCharge,
)

__all__ = [
    # User Account System
    "UserAccountService",
    "User",
    "APIKey",
    "AuditLogEntry",
    "UserRole",
    "KYCStatus",
    "AuditActionType",
    
    # Ledger Engine
    "DoubleEntryLedger",
    "LedgerEntry",
    "Wallet",
    "LedgerAccount",
    
    # Fee Engine
    "PerformanceFeeEngine",
    "PerformanceFeeConfig",
    "HighWaterMark",
    "PerformanceFeeCharge",
]

__version__ = "5.0.0"
__author__ = "AI Trading Platform"
__description__ = "Multi-user Custodial Wallet and Performance Fee System"
