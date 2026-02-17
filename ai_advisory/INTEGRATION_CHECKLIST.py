"""Phase 3 Integration Checklist - Connect AI Advisory to Phase 0 Platform."""

# ============================================================================
# PHASE 3 TO PHASE 0 INTEGRATION CHECKLIST
# ============================================================================

INTEGRATION_CHECKLIST = {
    "1. VERIFY DEPENDENCIES": {
        "description": "Ensure all Phase 3 dependencies are available",
        "tasks": [
            "✓ ai_training.registry.ModelRegistry exists (Phase 2)",
            "✓ Phase 1 dataset schema accessible",
            "✓ DeterministicEvent base class available",
            "✓ Strategy service imports working",
            "✓ Risk service accessible",
        ],
        "verification": "python -c 'from ai_advisory import AIAdvisoryEngine; print(\"OK\")'",
    },
    
    "2. REGISTER AI MODELS": {
        "description": "Add trained Phase 2 models to registry with APPROVED status",
        "tasks": [
            "cd ai_training/registry",
            "python -c \"",
            "  from registry import ModelRegistry",
            "  reg = ModelRegistry('path/to/models')",
            "  reg.register_model(",
            "    model_id='btc_trend_classifier',",
            "    status='approved',",
            "    version='v2.1',",
            "    required_features=['open', 'close', 'volume', ...],",
            "  )\"",
            "Verify: registry.json shows ApprovalStatus.APPROVED",
        ],
        "files_to_update": ["ai_training/registry/registry.json"],
    },
    
    "3. CONNECT TO STRATEGY SERVICE": {
        "description": "Integrate AIAdvisoryEngine into StrategyEngine",
        "tasks": [
            "File: services/strategy_service/app/core/strategy.py",
            "",
            "Add import:",
            "  from ai_advisory import AIAdvisoryEngine, FeatureSnapshotBuilder",
            "",
            "In StrategyEngine.__init__, add:",
            "  self.advisory_engine = AIAdvisoryEngine(",
            "    model_registry_dir='ai_training/registry',",
            "    min_confidence_threshold=0.60,",
            "  )",
            "  self.feature_builder = FeatureSnapshotBuilder()",
            "",
            "In execute_strategy method, add BEFORE risk check:",
            "  # Build feature snapshot",
            "  snapshot = self.feature_builder.build_snapshot(",
            "    timestamp=datetime.now(timezone.utc),",
            "    symbol=position.symbol,",
            "    market_data=market_data,",
            "    indicators=indicators,",
            "  )",
            "",
            "  # Get AI advisory",
            "  advisory, event = self.advisory_engine.get_advisory(",
            "    strategy_id=self.strategy_id,",
            "    symbol=position.symbol,",
            "    model_id=model_id,",
            "    feature_snapshot=snapshot,",
            "  )",
            "",
            "  # Log event to event store",
            "  self.event_store.append(event)",
            "",
            "  # Combine with rule signal",
            "  from ai_advisory.integration import RuleCombiner",
            "  combiner = RuleCombiner()",
            "  combined = combiner.combine_signals(rule_signal, advisory)",
            "  ",
            "  # Apply multiplier to position sizing",
            "  position_size *= combined.position_multiplier",
        ],
        "files_to_update": ["services/strategy_service/app/core/strategy.py"],
    },
    
    "4. CONNECT TO EVENT STORE": {
        "description": "Ensure AI advisory events logged to event store",
        "tasks": [
            "File: event_store.py",
            "Verify AI event types are imported:",
            "  from ai_advisory.events import (",
            "    AIAdvisoryGeneratedEvent,",
            "    AIAdvisorySkippedEvent,",
            "    AIModelLoadFailedEvent,",
            "    AIFeatureMismatchEvent,",
            "    AIInferenceErrorEvent,",
            "    AIInferenceTimeoutEvent,",
            "  )",
            "",
            "Verify event_store.append() accepts all DeterministicEvent subclasses",
            "Test: python -c \"from event_store import EventStore; from ai_advisory.events import AIAdvisoryGeneratedEvent; e = EventStore(); e.append(AIAdvisoryGeneratedEvent(...))\"",
        ],
        "files_to_update": ["event_store.py"],
    },
    
    "5. CONFIGURE ADVISORY ENGINE": {
        "description": "Set advisory engine configuration in strategy config",
        "tasks": [
            "File: services/strategy_service/configs/strategy.json (or similar)",
            "Add AI advisory config block:",
            "  'ai_advisory': {",
            "    'enabled': true,",
            "    'model_registry_dir': 'ai_training/registry',",
            "    'min_confidence_threshold': 0.60,",
            "    'timeout_seconds': 5.0,",
            "    'enforce_feature_hash': true,",
            "    'fail_closed_on_error': true,",
            "  }",
        ],
        "files_to_update": ["services/strategy_service/configs/strategy.json"],
    },
    
    "6. UPDATE STRATEGY ADAPTER": {
        "description": "Ensure StrategyAdapter properly bridges strategy to AI",
        "tasks": [
            "From ai_advisory.integration import StrategyAdapter",
            "",
            "Use StrategyAdapter to:",
            "  - Convert strategy signals to RuleSignal",
            "  - Combine with AIAdvisorySignal",
            "  - Apply final position sizing",
            "",
            "adapter = StrategyAdapter(strategy_name='momentum_v1')",
            "final_signal = adapter.adapt_strategy_signal(",
            "  rule_signal=rule_signal,",
            "  advisory_signal=advisory,",
            "  base_position_size=1.0,",
            ")",
        ],
        "files_to_update": ["services/strategy_service/app/core/strategy.py"],
    },
    
    "7. RISK SERVICE INTEGRATION": {
        "description": "Ensure risk checks still apply after AI advisory",
        "tasks": [
            "Verify risk service checks AFTER AI advisory applied",
            "Risk checks should work on final_position_size (after AI multiplier)",
            "",
            "Order of operations:",
            "  1. Rule engine computes rule_signal",
            "  2. AI advisory applied → combined_signal",
            "  3. Position sizing with multiplier",
            "  4. Risk service validates final position",
            "  5. Order execution",
            "",
            "Verification: Risk limits still enforced ✓",
        ],
        "files_to_update": ["services/risk_service/app/risk.py"],
    },
    
    "8. TESTING & VERIFICATION": {
        "description": "Run integration tests to verify Phase 3 ↔ Phase 0 connection",
        "tasks": [
            "Run existing strategy tests (should still pass):",
            "  cd services/strategy_service",
            "  pytest tests/",
            "",
            "Verify deterministic replay:",
            "  python -c \"",
            "    from ai_advisory import *",
            "    # Generate advisory X times with same snapshot",
            "    # Verify all advisories identical\"",
            "",
            "Verify fail-closed behavior:",
            "  python -c \"",
            "    # Test with bad model → neutral advisory",
            "    # Test with timeout → neutral advisory",
            "    # Test with feature mismatch → neutral advisory\"",
            "",
            "Verify event logging:",
            "  cat event_store.json | grep AIAdvisory",
            "  Should show all advisory events ✓",
        ],
        "files_to_update": ["tests/integration/test_phase3_integration.py"],
    },
    
    "9. PERFORMANCE & MONITORING": {
        "description": "Monitor AI advisory performance in live system",
        "tasks": [
            "Add metrics collection:",
            "  - Advisory latency (should be < 5s timeout)",
            "  - Position reduction rate",
            "  - Block rate (% of rules blocked)",
            "  - Neutral rate (% errors)",
            "",
            "Add dashboards:",
            "  - AI advisory action distribution",
            "  - Confidence scores over time",
            "  - Model approval status",
            "  - Error rates by type",
            "",
            "Alert thresholds:",
            "  - Error rate > 5% → investigate",
            "  - Neutral rate > 10% → model issue",
            "  - Latency > 3s → timeout risk",
        ],
        "files_to_update": ["services/monitoring/metrics.py"],
    },
    
    "10. DEPLOYMENT": {
        "description": "Deploy Phase 3 to production",
        "tasks": [
            "1. Backup existing strategy config",
            "   cp services/strategy_service/configs/strategy.json strategy.json.backup",
            "",
            "2. Deploy Phase 3 code files:",
            "   cp -r ai_advisory/ deployed_services/",
            "   mkdir -p deployed_services/ai_advisory",
            "",
            "3. Update strategy service:",
            "   git add services/strategy_service/app/core/strategy.py",
            "   git commit -m 'Phase 3: AI Advisory integration'",
            "",
            "4. Deploy models to registry:",
            "   python ai_training/registry/register_models.py",
            "",
            "5. Start fresh event store (or migrate):",
            "   python scripts/migrate_event_store.py",
            "",
            "6. Run integration smoke tests:",
            "   pytest tests/integration/test_phase3_integration.py -v",
            "",
            "7. Monitor initial trades for AI advisory events",
            "",
            "8. Verify deterministic replay:",
            "   python scripts/verify_replay_determinism.py",
        ],
        "files_to_update": ["scripts/deploy_phase3.sh"],
    },
}


# ============================================================================
# INTEGRATION ORDER
# ============================================================================

INTEGRATION_ORDER = """
1. Verify Dependencies (5 min)
   ↓
2. Register AI Models (10 min)
   ↓
3. Connect to Event Store (10 min)
   ↓
4. Configure Advisory Engine (5 min)
   ↓
5. Connect to Strategy Service (20 min)
   ↓
6. Update Strategy Adapter (10 min)
   ↓
7. Risk Service Integration (10 min)
   ↓
8. Testing & Verification (30 min)
   ↓
9. Performance & Monitoring (20 min)
   ↓
10. Deployment (15 min)

Total: ~2.5 hours
"""


# ============================================================================
# KEY INTEGRATION POINTS
# ============================================================================

KEY_INTEGRATION_POINTS = {
    "Strategy Service": {
        "file": "services/strategy_service/app/core/strategy.py",
        "what_to_add": "AIAdvisoryEngine + FeatureSnapshotBuilder in execute_strategy",
        "expected_change": "+50 lines",
        "breaking": False,
        "fallback": "If advisory fails, continue with rules only",
    },
    
    "Event Store": {
        "file": "event_store.py",
        "what_to_add": "Accept AI advisory event types",
        "expected_change": "+10 lines",
        "breaking": False,
        "fallback": "Events logged to separate file if store unavailable",
    },
    
    "Model Registry": {
        "file": "ai_training/registry/registry.json",
        "what_to_add": "Register APPROVED models",
        "expected_change": "New JSON entries",
        "breaking": False,
        "fallback": "If no approved models, advisory is NEUTRAL",
    },
    
    "Risk Service": {
        "file": "services/risk_service/app/risk.py",
        "what_to_add": "Work with AI-adjusted position sizes",
        "expected_change": "0 lines (just use final size)",
        "breaking": False,
        "fallback": "Risk checks unchanged, applied to final position",
    },
    
    "Strategy Config": {
        "file": "services/strategy_service/configs/strategy.json",
        "what_to_add": "AI advisory config block",
        "expected_change": "+10 lines",
        "breaking": False,
        "fallback": "Use default config from advisory_config.py",
    },
}


# ============================================================================
# VALIDATION CHECKLIST
# ============================================================================

VALIDATION_CHECKLIST = """
Before deploying Phase 3, verify:

□ Phase 1 schema defined with 25 features
□ Phase 2 models trained and registered with APPROVED status
□ DeterministicEvent base class exists and usable
□ Strategy service architecture understood
□ Risk service understood
□ Event store schema supports AI events

□ AI advisory code compiles: python -m py_compile ai_advisory/*.py
□ Test suite passes: python ai_advisory/test_advisory_engine.py
□ All 7 tests passing: 7 passed, 0 failed
□ No import errors with existing services
□ Feature snapshot matches Phase 1 schema exactly (25 indicators)
□ Advisory signal immutable (frozen dataclass)
□ Events conform to DeterministicEvent pattern
□ Determinism guards enabled
□ Fail-closed policy active
□ Registry firewall enforced (APPROVED only)

□ Integration endpoints identified (strategy service, event store, registry)
□ Config files prepared (advisory_config.py, strategy.json)
□ Monitoring dashboards set up
□ Alerting thresholds defined
□ Backup/rollback plan documented
□ Team trained on Phase 3 architecture

✅ All checks passed → Ready for integration
"""


# ============================================================================
# QUICK START: FIRST INTEGRATION
# ============================================================================

QUICK_START = """
Fastest path to Phase 3 integration:

1. Copy Phase 3 code:
   cp -r ai_advisory/ services/

2. Update strategy service (ONE method):
   - In StrategyEngine.execute_strategy():
     - Add: advisory = self.advisory_engine.get_advisory(...)
     - Add: combined = combiner.combine_signals(rule, advisory)
     - Multiply: position_size *= combined.position_multiplier
   - 15 lines of code

3. Register a model:
   python -c "
     from ai_training.registry import ModelRegistry
     reg = ModelRegistry()
     reg.register_model('model_v1', status='approved')
   "

4. Test:
   pytest tests/integration/test_phase3_integration.py

5. Deploy:
   git push origin phase3-integration

Time estimate: 1 hour (with testing)
"""


# ============================================================================
# ROLLBACK PLAN
# ============================================================================

ROLLBACK_PLAN = """
If Phase 3 integration breaks production:

1. Immediate (< 5 min):
   - Set ai_advisory.enabled = false in config
   - Restart strategy service
   - Trading continues with rules only
   - No data loss

2. Diagnostic (5-15 min):
   - Check error logs: tail logs/ai_advisory.log
   - Verify event store: python scripts/check_events.py
   - Check model registry: python scripts/check_models.py

3. Recovery (< 30 min):
   Option A - Config fix:
     - Update strategy.json
     - Restart service
     - Resume with Phase 3 enabled
   
   Option B - Code rollback:
     - git revert <phase3-commit>
     - Restart service
     - Trading continues with rules only

4. Root cause analysis:
   - Review integration logs
   - Run diagnostic tests
   - Fix and re-deploy

Key: Fail-closed design means trading always continues →
     Never a production outage from AI integration
"""


if __name__ == "__main__":
    import json
    
    print("="*70)
    print("PHASE 3 TO PHASE 0 INTEGRATION CHECKLIST")
    print("="*70)
    print()
    
    for checkpoint, details in INTEGRATION_CHECKLIST.items():
        print(f"\n{checkpoint}")
        print(f"  Description: {details['description']}")
        if 'tasks' in details:
            for task in details['tasks']:
                print(f"  • {task}")
        if 'files_to_update' in details:
            files = ", ".join(details['files_to_update'])
            print(f"  Files: {files}")
    
    print("\n" + "="*70)
    print("INTEGRATION ORDER")
    print("="*70)
    print(INTEGRATION_ORDER)
    
    print("\nQUICK START")
    print("-"*70)
    print(QUICK_START)
    
    print("\nROLLBACK PLAN")
    print("-"*70)
    print(ROLLBACK_PLAN)
    
    print("\n" + "="*70)
    print("✅ INTEGRATION READY")
    print("="*70)
