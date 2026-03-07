"""
Phase 6: Integration Guide for Execution Service

This guide shows how to integrate the Phase 6 Simulator into the existing
execution service, enabling seamless switching between backtest and live modes.
"""

# ============================================================================
# PHASE 6 INTEGRATION GUIDE
# ============================================================================

INTEGRATION_GUIDE = """
╔════════════════════════════════════════════════════════════════════════════╗
║                   PHASE 6 - INTEGRATION GUIDE                             ║
║          Integrating Simulator into Execution Service                     ║
╚════════════════════════════════════════════════════════════════════════════╝

═══════════════════════════════════════════════════════════════════════════════
OVERVIEW
═══════════════════════════════════════════════════════════════════════════════

The Phase 6 Simulator implements the same ExchangeAdapter interface as:
  - Binance Adapter (Phase 5)
  - Bybit Adapter (Phase 5)
  - Mock Adapter (Phase 1)

This means you can:
  1. Test strategies in backtest mode (using SimulatorAdapter)
  2. Validate on paper trading (using MockExchange)
  3. Deploy to live trading (using BinanceAdapter or BybitAdapter)

WITHOUT CHANGING ANY CODE besides the adapter selection!

═══════════════════════════════════════════════════════════════════════════════
STEP 1: LOCATE EXECUTION SERVICE
═══════════════════════════════════════════════════════════════════════════════

File: core/execution/execution_service.py (or similar)

This file contains:
  - ExecutionService class
  - get_adapter() or similar function
  - ExecutionRouter or OrderRouter setup

Example current structure:

    class ExecutionService:
        def __init__(self, mode="live"):
            self.mode = mode
            self.adapter = self._get_adapter()
        
        def _get_adapter(self):
            if self.mode == "paper":
                return MockExchange(config)
            elif self.mode == "live":
                return BinanceAdapter(credentials)
            else:
                raise ValueError(f"Unknown mode: {self.mode}")

═══════════════════════════════════════════════════════════════════════════════
STEP 2: ADD SIMULATOR IMPORT
═══════════════════════════════════════════════════════════════════════════════

Add this import to execution_service.py:

    from core.simulator import SimulatorAdapter, SimulatorConfig
    from core.simulator import BacktestOrchestrator, StrategyConfig

═══════════════════════════════════════════════════════════════════════════════
STEP 3: MODIFY EXECUTION SERVICE
═══════════════════════════════════════════════════════════════════════════════

OLD CODE:
─────────

    class ExecutionService:
        def __init__(self, mode="live", credentials=None):
            self.mode = mode
            self.credentials = credentials
            self.adapter = self._get_adapter()
        
        def _get_adapter(self):
            if self.mode == "paper":
                return MockExchange()
            elif self.mode == "live":
                return BinanceAdapter(self.credentials)
            else:
                raise ValueError(f"Unknown mode: {self.mode}")


NEW CODE:
─────────

    class ExecutionService:
        def __init__(self, mode="live", credentials=None, backtest_config=None):
            self.mode = mode
            self.credentials = credentials
            self.backtest_config = backtest_config or SimulatorConfig()
            self.adapter = self._get_adapter()
        
        def _get_adapter(self):
            if self.mode == "backtest":                              # ← NEW
                return SimulatorAdapter(self.backtest_config)        # ← NEW
            elif self.mode == "paper":
                return MockExchange()
            elif self.mode == "live":
                return BinanceAdapter(self.credentials)
            else:
                raise ValueError(f"Unknown mode: {self.mode}")


Key Changes:
  1. Added "backtest" mode
  2. Added backtest_config parameter
  3. Added SimulatorAdapter creation for backtest mode
  4. All other code unchanged!

═══════════════════════════════════════════════════════════════════════════════
STEP 4: UPDATE CONFIGURATION
═══════════════════════════════════════════════════════════════════════════════

Your configuration file (config.yaml or config.py) should now support:

config.yaml:
───────────

    execution:
      mode: "backtest"  # or "paper" or "live"
      
      backtest:
        taker_fee: 0.001          # 0.1%
        maker_fee: 0.0005         # 0.05%
        slippage_bps: 10          # 0.1% base slippage
        slippage_per_percent_volume: 1  # Additional slippage per 1% volume
        latency_model: "fixed"    # or "instant" or "piecewise"
        latency_ms: 100
      
      live:
        exchange: "binance"
        credentials: "${BINANCE_API_KEY}"


config.py:
──────────

    from core.simulator import SimulatorConfig
    
    EXECUTION_CONFIG = {
        "mode": "backtest",  # Change to "live" for production
        
        "backtest_simulator": SimulatorConfig(
            taker_fee=Decimal("0.001"),
            maker_fee=Decimal("0.0005"),
            slippage_basis_points=10,
            slippage_per_percent_volume=Decimal("1"),
        ),
        
        "live_credentials": {
            "api_key": os.getenv("BINANCE_API_KEY"),
            "api_secret": os.getenv("BINANCE_API_SECRET"),
        },
    }

═══════════════════════════════════════════════════════════════════════════════
STEP 5: USAGE PATTERNS
═══════════════════════════════════════════════════════════════════════════════

PATTERN 1: Simple Mode Switch
──────────────────────────────

    # Backtest
    service = ExecutionService(mode="backtest")
    
    # Paper trading
    service = ExecutionService(mode="paper")
    
    # Live trading
    service = ExecutionService(
        mode="live",
        credentials={
            "api_key": "...",
            "api_secret": "...",
        }
    )


PATTERN 2: Configuration-Driven
────────────────────────────────

    from config import EXECUTION_CONFIG
    
    service = ExecutionService(
        mode=EXECUTION_CONFIG["mode"],
        credentials=EXECUTION_CONFIG.get("live_credentials"),
        backtest_config=EXECUTION_CONFIG.get("backtest_simulator"),
    )


PATTERN 3: Strategy Backtesting
────────────────────────────────

    # Setup
    service = ExecutionService(mode="backtest")
    orchestrator = BacktestOrchestrator()
    
    # Define strategy
    async def my_strategy(candle, state):
        # Your logic here
        return "BUY" or "SELL" or "HOLD"
    
    # Run backtest
    metrics = await orchestrator.backtest_strategy(
        strategy_config=StrategyConfig(
            strategy_id="my_strategy",
            strategy_func=my_strategy,
            initial_capital=Decimal("10000"),
            # ... other params
        ),
        market_data=historical_candles,
    )
    
    # Check results
    if metrics.return_percent > 10:
        # Good strategy! Deploy to paper/live
        service = ExecutionService(mode="live", credentials=...)
    else:
        # Needs work, optimize strategy
        pass


PATTERN 4: Determinism Validation
──────────────────────────────────

    # Run backtest multiple times
    results = []
    for i in range(3):
        metrics = await orchestrator.backtest_strategy(
            strategy_config=config,
            market_data=data,
            run_name=f"validation_{i}",
        )
        results.append(metrics)
    
    # Verify all runs identical
    is_deterministic = orchestrator.determinism_verifier.verify_determinism([
        "validation_0",
        "validation_1",
        "validation_2",
    ])
    
    if not is_deterministic:
        raise RuntimeError("Strategy is not deterministic!")

═══════════════════════════════════════════════════════════════════════════════
STEP 6: EXECUTION FLOW (UNCHANGED)
═══════════════════════════════════════════════════════════════════════════════

Your existing execution flow works EXACTLY the same:

    # All these calls work identically in backtest and live modes!
    success, response = await service.place_order(
        symbol="BTC/USD",
        side="BUY",
        quantity=Decimal("1"),
        price=Decimal("50000"),
        order_type="LIMIT",
    )
    
    success, orders = await service.get_open_orders("BTC/USD")
    success, fills = await service.get_fills("BTC/USD")
    success, balances = await service.get_balances()
    success = await service.cancel_order("BTC/USD", order_id)

The ONLY difference is:
  - Backtest mode: SimulatorAdapter responds instantly with simulated fills
  - Live mode: BinanceAdapter connects to real exchange

═══════════════════════════════════════════════════════════════════════════════
STEP 7: API ENDPOINT UPDATES (Optional)
═══════════════════════════════════════════════════════════════════════════════

If you have REST API endpoints, add backtest support:

OLD:
────

    @app.post("/api/strategy/execute")
    async def execute_strategy(request):
        mode = request.json.get("mode", "live")
        if mode == "live":
            return await execute_live(request)
        elif mode == "paper":
            return await execute_paper(request)


NEW:
────

    @app.post("/api/strategy/execute")
    async def execute_strategy(request):
        mode = request.json.get("mode", "live")
        
        if mode == "backtest":                          # ← NEW
            return await execute_backtest(request)      # ← NEW
        elif mode == "live":
            return await execute_live(request)
        elif mode == "paper":
            return await execute_paper(request)
    
    
    async def execute_backtest(request):
        """Run strategy backtest."""
        strategy_func = request.json.get("strategy")
        market_data = request.json.get("market_data")
        
        orchestrator = BacktestOrchestrator()
        metrics = await orchestrator.backtest_strategy(
            strategy_config=StrategyConfig(...),
            market_data=market_data,
        )
        
        return {
            "status": "success",
            "metrics": {
                "return_percent": float(metrics.return_percent),
                "total_trades": metrics.total_trades,
                "win_rate": float(metrics.win_rate),
                "max_drawdown": float(metrics.max_drawdown),
            }
        }

═══════════════════════════════════════════════════════════════════════════════
STEP 8: TESTING THE INTEGRATION
═══════════════════════════════════════════════════════════════════════════════

Test Script: test_integration.py
────────────────────────────────

    import asyncio
    from decimal import Decimal
    from datetime import datetime, timedelta
    from core.execution import ExecutionService
    from core.simulator import MarketCandle
    
    
    async def test_backtest_mode():
        """Test that backtest mode works."""
        print("Testing backtest mode...")
        
        service = ExecutionService(mode="backtest")
        
        # Simulate a candle update
        candle = MarketCandle(
            timestamp=datetime.now(),
            symbol="BTC/USD",
            open=Decimal("50000"),
            high=Decimal("50100"),
            low=Decimal("49900"),
            close=Decimal("50050"),
            volume=Decimal("100"),
        )
        
        # Try to place an order
        success, response = await service.place_order(
            symbol="BTC/USD",
            side="BUY",
            quantity=Decimal("1"),
            price=Decimal("50000"),
            order_type="LIMIT",
        )
        
        assert success, "Order placement failed"
        print(f"✅ Order placed: {response['order_id']}")
        
        # Check balances
        success, balances = await service.get_balances()
        assert success, "Get balances failed"
        print(f"✅ Balances retrieved: {balances}")
        
        # Get fills
        success, fills = await service.get_fills("BTC/USD")
        assert success, "Get fills failed"
        print(f"✅ Fills retrieved: {len(fills)} fills")
        
        return True
    
    
    async def test_adapter_compatibility():
        """Test that all adapters work with same code."""
        print("\nTesting adapter compatibility...")
        
        adapters = [
            ("backtest", ExecutionService(mode="backtest")),
            ("paper", ExecutionService(mode="paper")),
        ]
        
        for name, service in adapters:
            print(f"  Testing {name} mode...", end="")
            
            success, response = await service.place_order(
                symbol="BTC/USD",
                side="BUY",
                quantity=Decimal("1"),
                price=Decimal("50000"),
                order_type="LIMIT",
            )
            
            if success:
                print(" ✅")
            else:
                print(" ❌")
                raise AssertionError(f"{name} mode failed")
        
        return True
    
    
    async def main():
        await test_backtest_mode()
        await test_adapter_compatibility()
        print("\n✅ All integration tests passed!")
    
    
    if __name__ == "__main__":
        asyncio.run(main())

Run: python test_integration.py

═══════════════════════════════════════════════════════════════════════════════
STEP 9: DEPLOYMENT CHECKLIST
═══════════════════════════════════════════════════════════════════════════════

Before deploying to production:

  ☐ Execution service imports SimulatorAdapter
  ☐ _get_adapter() handles "backtest" mode
  ☐ Configuration includes backtest_config parameter
  ☐ Integration tests pass (all modes work)
  ☐ Existing live/paper code unmodified
  ☐ Strategy backtesting verified deterministic
  ☐ Documentation updated
  ☐ Team trained on new backtest capability

═══════════════════════════════════════════════════════════════════════════════
STEP 10: WORKFLOW AFTER INTEGRATION
═══════════════════════════════════════════════════════════════════════════════

New Development Workflow:
──────────────────────────

  1. DEVELOP STRATEGY
     async def my_strategy(candle, state):
         # Implement trading logic
         return "BUY" or "SELL" or "HOLD"

  2. BACKTEST
     mode = "backtest"
     service = ExecutionService(mode=mode)
     metrics = await backtest_strategy(my_strategy, historical_data)
     
     if metrics.return_percent < 5%:
         goto 1  # Refine strategy

  3. VALIDATE DETERMINISM
     is_det = verify_determinism([3 identical runs])
     if not is_det:
         goto 1  # Fix non-determinism

  4. PAPER TRADE
     mode = "paper"
     service = ExecutionService(mode=mode)
     # Run on testnet or paper trading account
     # Monitor live signals and fills

  5. DEPLOY TO PRODUCTION
     mode = "live"
     service = ExecutionService(mode=mode, credentials=...)
     # Same code, real money!

═══════════════════════════════════════════════════════════════════════════════
TROUBLESHOOTING INTEGRATION
═══════════════════════════════════════════════════════════════════════════════

Issue: "SimulatorAdapter not found"
Solution:
  - Check import: from core.simulator import SimulatorAdapter
  - Verify Phase 6 modules are in core/simulator/
  - Check __init__.py exports SimulatorAdapter

Issue: "mode='backtest' not recognized"
Solution:
  - Update _get_adapter() to handle "backtest"
  - Restart execution service
  - Check configuration

Issue: "Backtest returns different results each run"
Solution:
  - Use verify_determinism() in orchestrator
  - Check for floating-point arithmetic (use Decimal)
  - Check for random calls in strategy
  - Verify state dict doesn't have mutable defaults

Issue: "Live mode broken after adding simulator"
Solution:
  - Check that live code path unchanged
  - Verify credentials still passed correctly
  - Test with minimal strategy first

═══════════════════════════════════════════════════════════════════════════════
ADVANCED: DISTRIBUTED BACKTESTING
═══════════════════════════════════════════════════════════════════════════════

The simulator is stateless between runs, so you can parallelize:

    import concurrent.futures
    from core.simulator import BacktestOrchestrator, StrategyConfig
    
    
    def run_backtest(start_date, end_date, strategy_func):
        """Run single backtest in parallel."""
        orchestrator = BacktestOrchestrator()
        
        # Filter market data to date range
        candles = [c for c in all_candles 
                   if start_date <= c.timestamp <= end_date]
        
        metrics = await orchestrator.backtest_strategy(
            strategy_config=StrategyConfig(
                strategy_func=strategy_func,
                start_time=start_date,
                end_time=end_date,
                # ...
            ),
            market_data=candles,
        )
        
        return (start_date, metrics)
    
    
    # Run 10 years of data in parallel
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        futures = []
        
        for year in range(2014, 2024):
            start = datetime(year, 1, 1)
            end = datetime(year + 1, 1, 1)
            
            future = executor.submit(
                run_backtest,
                start,
                end,
                my_strategy
            )
            futures.append(future)
        
        results = [f.result() for f in futures]

═══════════════════════════════════════════════════════════════════════════════
NEXT STEPS
═══════════════════════════════════════════════════════════════════════════════

1. Modify execution_service.py to add backtest mode
2. Run test_integration.py to verify compatibility
3. Test with example_backtest.py
4. Deploy to staging environment
5. Have team test new backtest workflow
6. Deploy to production

═══════════════════════════════════════════════════════════════════════════════
SUPPORT
═══════════════════════════════════════════════════════════════════════════════

For questions or issues:
  - Check phase6_test.py for working examples
  - Review example_backtest.py for strategy patterns
  - Check PHASE_6_QUICK_START.md for usage
  - Review PHASE_6_COMPLETION.md for architecture

═══════════════════════════════════════════════════════════════════════════════
"""

print(INTEGRATION_GUIDE)
