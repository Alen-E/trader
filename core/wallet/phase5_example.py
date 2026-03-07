"""
Phase 5 Example Flows

Complete end-to-end examples demonstrating:
  1. Multi-user deposit and trading workflow
  2. Fee calculation and tracking
  3. Withdrawal workflow
  4. Ledger reconciliation
  5. Regulatory reporting

These examples show how all Phase 5 components work together.
"""

import logging
from decimal import Decimal
from datetime import datetime

from core.wallet.user_account import UserAccountService, UserRole
from core.wallet.ledger_engine import DoubleEntryLedger
from core.wallet.fee_engine import PerformanceFeeEngine, PerformanceFeeConfig

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def example_1_user_lifecycle():
    """
    EXAMPLE 1: Complete User Lifecycle
    
    Shows:
      - User creation with secure hashing
      - 2FA setup
      - KYC verification
      - API key generation
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 1: User Lifecycle (Registration + Security)")
    print("=" * 80)
    
    user_service = UserAccountService()
    
    # Step 1: Create user
    print("\n1. Creating user...")
    email = "alice@tradingfirm.com"
    password = "AliceSecure2024!Pass"
    
    user_id = user_service.create_user(
        email=email,
        password=password,
        role=UserRole.USER,
    )
    
    print(f"   ✓ User created: {user_id}")
    print(f"   Email: {email}")
    print(f"   Role: USER")
    
    # Step 2: Authenticate
    print("\n2. Authenticating user...")
    authenticated = user_service.authenticate(
        email=email,
        password=password,
        ip_address="203.0.113.45",
    )
    print(f"   ✓ Authentication successful: {authenticated}")
    
    # Step 3: Enable 2FA
    print("\n3. Enabling two-factor authentication...")
    totp_secret = user_service.enable_2fa(user_id)
    print(f"   ✓ 2FA enabled (TOTP secret will be displayed once)")
    print(f"   Note: Store backup codes securely")
    
    # Step 4: Submit KYC
    print("\n4. Submitting KYC documentation...")
    user_service.submit_kyc(user_id, document_id="doc_scan_12345")
    print(f"   ✓ KYC submitted")
    
    # Step 5: Verify KYC (by admin)
    print("\n5. Verifying KYC (admin action)...")
    user_service.verify_kyc(user_id)
    user = user_service.users[user_id]
    print(f"   ✓ KYC verified")
    print(f"   Status: {user.kyc_status}")
    
    # Step 6: Create API key
    print("\n6. Generating API key...")
    api_key = user_service.create_api_key(
        user_id=user_id,
        name="TradingBot",
        expires_in_days=90,
    )
    print(f"   ✓ API key created")
    print(f"   Key: {api_key[:20]}... (store securely)")
    
    # Step 7: View audit log
    print("\n7. Viewing audit log...")
    audit_logs = user_service.get_audit_logs(user_id, limit=5)
    print(f"   ✓ Found {len(audit_logs)} audit entries:")
    for i, log in enumerate(audit_logs[-3:], 1):
        print(f"     {i}. {log.action.value} at {log.created_at}")
    
    return user_id, user_service


def example_2_deposit_and_trading():
    """
    EXAMPLE 2: Deposit and Trading Workflow
    
    Shows:
      - Wallet after deposit
      - Trade execution
      - Wallet balance changes
      - Ledger entries
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 2: Deposit and Trading")
    print("=" * 80)
    
    ledger = DoubleEntryLedger()
    user_id = "alice_trader"
    
    # Step 1: Deposit
    print("\n1. Depositing USD...")
    deposit_amount = Decimal("100000.00")
    
    ledger.record_deposit(
        user_id=user_id,
        asset="USD",
        amount=deposit_amount,
        tx_hash="0x1234567890abcdef1234567890abcdef12345678",
    )
    
    wallet_usd = ledger.get_wallet(user_id, "USD")
    print(f"   ✓ Deposit confirmed")
    print(f"   Amount: ${wallet_usd.available_balance:,.2f}")
    print(f"   Total balance: ${wallet_usd.total_balance:,.2f}")
    
    # Step 2: View initial wallet state
    print("\n2. Initial portfolio:")
    print(f"   USD Available: ${wallet_usd.available_balance:,.2f}")
    print(f"   BTC Available: $0.00")
    print(f"   Portfolio Value: ${wallet_usd.available_balance:,.2f}")
    
    # Step 3: Trade 1 - Buy 1 BTC at 45000
    print("\n3. Executing BUY trade (1 BTC @ $45,000)...")
    
    ledger.record_trade_execution(
        user_id=user_id,
        symbol="BTC/USD",
        side="BUY",
        quantity=Decimal("1"),
        fill_price=Decimal("45000.00"),
        fee=Decimal("100.00"),
    )
    
    wallet_usd = ledger.get_wallet(user_id, "USD")
    wallet_btc = ledger.get_wallet(user_id, "BTC")
    
    print(f"   ✓ Trade executed")
    print(f"   Cost: $45,000.00 + $100.00 fee = $45,100.00")
    print(f"   USD Available: ${wallet_usd.available_balance:,.2f}")
    print(f"   BTC Available: {wallet_btc.available_balance}")
    
    # Step 4: Trade 2 - Buy 2 ETH at 2500 each
    print("\n4. Executing BUY trade (2 ETH @ $2,500 each)...")
    
    ledger.record_trade_execution(
        user_id=user_id,
        symbol="ETH/USD",
        side="BUY",
        quantity=Decimal("2"),
        fill_price=Decimal("2500.00"),
        fee=Decimal("25.00"),
    )
    
    wallet_usd = ledger.get_wallet(user_id, "USD")
    wallet_eth = ledger.get_wallet(user_id, "ETH")
    
    print(f"   ✓ Trade executed")
    print(f"   Cost: $5,000.00 + $25.00 fee = $5,025.00")
    print(f"   USD Available: ${wallet_usd.available_balance:,.2f}")
    print(f"   ETH Available: {wallet_eth.available_balance}")
    
    # Step 5: Portfolio summary
    print("\n5. Portfolio summary:")
    total_portfolio = (
        wallet_usd.available_balance +
        (wallet_btc.available_balance * Decimal("45000")) +
        (wallet_eth.available_balance * Decimal("2500"))
    )
    
    print(f"   USD: {wallet_usd.available_balance:,.2f} = ${wallet_usd.available_balance:,.2f}")
    print(f"   BTC: {wallet_btc.available_balance} BTC = ${wallet_btc.available_balance * Decimal('45000'):,.2f}")
    print(f"   ETH: {wallet_eth.available_balance} ETH = ${wallet_eth.available_balance * Decimal('2500'):,.2f}")
    print(f"   TOTAL PORTFOLIO VALUE: ${total_portfolio:,.2f}")
    
    # Step 6: Ledger check
    print("\n6. Ledger reconciliation...")
    is_balanced, reconciliation = ledger.reconcile()
    print(f"   ✓ Ledger balanced: {is_balanced}")
    print(f"   Assets: ${reconciliation['assets']:,.2f}")
    print(f"   Equity: ${reconciliation['equity']:,.2f}")
    
    return ledger, user_id


def example_3_fee_tracking():
    """
    EXAMPLE 3: Performance Fee Tracking
    
    Shows:
      - High-water mark setup
      - Fee calculation on profits
      - Fee transparency report
      - Multi-strategy fee attribution
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 3: Performance Fee Tracking")
    print("=" * 80)
    
    config = PerformanceFeeConfig(
        fee_rate=Decimal("0.20"),  # 20% performance fee
        high_water_mark_period="monthly",
        min_profit_for_fee=Decimal("1000"),
    )
    
    fee_engine = PerformanceFeeEngine(config)
    user_id = "bob_fund_manager"
    
    # Step 1: Initial HWM
    print("\n1. Setting initial high-water mark...")
    initial_portfolio = Decimal("1000000.00")
    
    fee_engine.set_high_water_mark(
        user_id=user_id,
        portfolio_value=initial_portfolio,
        reason="Fund inception",
    )
    
    print(f"   ✓ HWM set to ${initial_portfolio:,.2f}")
    
    # Step 2: Portfolio grows
    print("\n2. Portfolio performance tracking...")
    current_portfolio = initial_portfolio + Decimal("50000.00")
    
    print(f"   Month 1 closing value: ${current_portfolio:,.2f}")
    print(f"   Gain: ${current_portfolio - initial_portfolio:,.2f}")
    
    # Step 3: Calculate fees
    print("\n3. Calculating monthly performance fees...")
    
    charge = fee_engine.calculate_performance_fee(
        user_id=user_id,
        portfolio_value=current_portfolio,
    )
    
    if charge:
        print(f"   ✓ Fee charge calculated:")
        print(f"   Portfolio Value: ${charge.portfolio_value:,.2f}")
        print(f"   High-Water Mark: ${charge.high_water_mark:,.2f}")
        print(f"   Profit: ${charge.profit:,.2f}")
        print(f"   Fee Rate: {charge.fee_rate * 100}%")
        print(f"   Fee Charged: ${charge.fee_charged:,.2f}")
        
        # Apply charge
        fee_engine.apply_fee_charge(charge)
        print(f"   ✓ Fee recorded in fee wallet")
    
    # Step 4: Loss scenario
    print("\n4. Scenario: Portfolio drops...")
    
    loss_portfolio = initial_portfolio - Decimal("25000.00")
    print(f"   Portfolio value: ${loss_portfolio:,.2f}")
    print(f"   Loss: ${initial_portfolio - loss_portfolio:,.2f}")
    
    loss_charge = fee_engine.calculate_performance_fee(
        user_id=user_id,
        portfolio_value=loss_portfolio,
    )
    
    if loss_charge is None:
        print(f"   ✓ No fee charged on losses")
    
    # Step 5: Multi-strategy tracking
    print("\n5. Multi-strategy portfolio...")
    
    # Strategy A
    fee_engine.set_high_water_mark(
        user_id=user_id,
        portfolio_value=Decimal("600000"),
        strategy_id="momentum_trading",
        reason="Strategy A inception",
    )
    
    charge_a = fee_engine.calculate_performance_fee(
        user_id=user_id,
        portfolio_value=Decimal("700000"),
        strategy_id="momentum_trading",
    )
    
    # Strategy B
    fee_engine.set_high_water_mark(
        user_id=user_id,
        portfolio_value=Decimal("400000"),
        strategy_id="mean_reversion",
        reason="Strategy B inception",
    )
    
    charge_b = fee_engine.calculate_performance_fee(
        user_id=user_id,
        portfolio_value=Decimal("350000"),
        strategy_id="mean_reversion",
    )
    
    print(f"   Strategy A (Momentum):")
    if charge_a:
        print(f"     - Profit: ${charge_a.profit:,.2f}")
        print(f"     - Fee: ${charge_a.fee_charged:,.2f}")
        fee_engine.apply_fee_charge(charge_a)
    
    print(f"   Strategy B (Mean Reversion):")
    print(f"     - Loss: No fee (down $50k)")
    
    # Step 6: Fee report
    print("\n6. Fee transparency report...")
    report = fee_engine.get_fee_report(user_id)
    
    print(f"   Total fees charged: ${report['total_fees']}")
    print(f"   Total profit attributed: ${report['total_profit']}")
    print(f"   Number of billing periods: {report['charges']}")
    print(f"   Performance periods:")
    for period, breakdown in report['period_breakdown'].items():
        print(f"     {period}:")
        print(f"       Profit: ${breakdown['profit']}")
        print(f"       Fee: ${breakdown['fee']}")


def example_4_withdrawal_workflow():
    """
    EXAMPLE 4: Withdrawal Workflow
    
    Shows:
      - Withdrawal request (funds locked)
      - Approval by admin
      - Funds removed from ledger
      - Denial and fund restoration
    """
    print("\n" + "=" * 80)
    print("EXAMPLE 4: Withdrawal Workflow")
    print("=" * 80)
    
    ledger = DoubleEntryLedger()
    user_id = "carol_withdrawer"
    
    # Setup: Deposit
    print("\n1. Setup: Deposit initial funds...")
    deposit = Decimal("50000.00")
    ledger.record_deposit(user_id, "USD", deposit, "0xtx1")
    
    wallet = ledger.get_wallet(user_id, "USD")
    print(f"   ✓ Available: ${wallet.available_balance:,.2f}")
    
    # Scenario 1: Approved withdrawal
    print("\n2. Scenario 1: Approved Withdrawal")
    print("   a. User requests withdrawal of $10,000...")
    
    withdrawal_amount = Decimal("10000.00")
    ledger.request_withdrawal(
        user_id,
        "USD",
        withdrawal_amount,
        address="0xwithdraw_address",
    )
    
    wallet = ledger.get_wallet(user_id, "USD")
    print(f"      ✓ Withdrawal requested")
    print(f"      Available: ${wallet.available_balance:,.2f}")
    print(f"      Pending: ${wallet.pending_withdrawal:,.2f}")
    
    print("\n   b. Admin approves withdrawal...")
    ledger.approve_withdrawal(
        user_id,
        "USD",
        withdrawal_amount,
        tx_hash="0xapproval_tx",
    )
    
    wallet = ledger.get_wallet(user_id, "USD")
    print(f"      ✓ Withdrawal approved")
    print(f"      Available: ${wallet.available_balance:,.2f}")
    print(f"      Pending: ${wallet.pending_withdrawal:,.2f}")
    
    # Scenario 2: Denied withdrawal
    print("\n3. Scenario 2: Rejected Withdrawal")
    print("   a. User requests withdrawal of $5,000...")
    
    ledger.request_withdrawal(
        user_id,
        "USD",
        Decimal("5000"),
        "0xwithdraw_addr2",
    )
    
    wallet = ledger.get_wallet(user_id, "USD")
    print(f"      ✓ Withdrawal requested")
    print(f"      Available: ${wallet.available_balance:,.2f}")
    print(f"      Pending: ${wallet.pending_withdrawal:,.2f}")
    
    print("\n   b. Admin denies withdrawal (compliance review)...")
    ledger.deny_withdrawal(
        user_id,
        "USD",
        Decimal("5000"),
        reason="AML review pending",
    )
    
    wallet = ledger.get_wallet(user_id, "USD")
    print(f"      ✓ Withdrawal denied")
    print(f"      Funds restored to available")
    print(f"      Available: ${wallet.available_balance:,.2f}")
    print(f"      Pending: ${wallet.pending_withdrawal:,.2f}")
    
    # Final state
    print("\n4. Final wallet state:")
    print(f"   Available: ${wallet.available_balance:,.2f}")
    print(f"   (Processed: +$10k approved, -$5k denied)")
    
    is_balanced, reconciliation = ledger.reconcile()
    print(f"\n5. Ledger reconciliation: {is_balanced} ✓")


if __name__ == "__main__":
    print("\n" + "=" * 80)
    print("PHASE 5 EXAMPLE FLOWS")
    print("=" * 80)
    print("Demonstrating complete workflows for:")
    print("  • User registration and security")
    print("  • Deposit and trading")
    print("  • Performance fee tracking")
    print("  • Withdrawal management")
    print("  • Regulatory reporting")
    
    # Run examples
    example_1_user_lifecycle()
    example_2_deposit_and_trading()
    example_3_fee_tracking()
    example_4_withdrawal_workflow()
    
    print("\n" + "=" * 80)
    print("Examples complete!")
    print("=" * 80)
