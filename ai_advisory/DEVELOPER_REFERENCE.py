"""Phase 3 Developer Reference - Core APIs and Usage Patterns."""

# ============================================================================
# PHASE 3 DEVELOPER REFERENCE
# ============================================================================


# ============================================================================
# 1. FEATURE SNAPSHOT BUILDER API
# ============================================================================

class FeatureSnapshotBuilderAPI:
    """Build deterministic feature snapshots for AI inference."""
    
    # Import
    from ai_advisory.features import FeatureSnapshotBuilder, FeatureSnapshot
    
    # Usage
    builder = FeatureSnapshotBuilder()
    
    snapshot = builder.build_snapshot(
        timestamp=datetime.now(timezone.utc),
        symbol="BTCUSD",
        snapshot_id=uuid.uuid4(),
        
        # Market data (required)
        market_data={
            'open': 45000.0,
            'high': 46500.0,
            'low': 44500.0,
            'close': 45800.0,
            'volume': 2500000,
        },
        
        # Technical indicators (required)
        indicators={
            'sma_9': 45750.0,
            'sma_20': 45500.0,
            'sma_50': 44800.0,
            'sma_200': 43000.0,
            'ema_12': 45800.0,
            'ema_26': 45400.0,
            'rsi_14': 65.0,
            'macd': 300.0,
            'macd_signal': 250.0,
            'macd_histogram': 50.0,
            'atr_14': 800.0,
            'bb_upper': 46200.0,
            'bb_middle': 45800.0,
            'bb_lower': 45400.0,
            'obv': 15000000.0,
            'volume_sma': 2200000.0,
            'volatility_14': 0.03,
            'market_regime': 'trending_up',     # or 'trending_down', 'ranging', 'choppy', 'breakout'
            'regime_confidence': 0.85,
        },
    )
    
    # Validate snapshot
    is_valid, error = snapshot.validate()
    if not is_valid:
        # Handle validation error (missing fields, bad values, etc)
        pass
    
    # Get feature hash for registry matching
    feature_hash = snapshot.get_feature_hash()  # Returns SHA256 hex string
    
    # Get data as model input (numpy-compatible)
    model_input = snapshot.to_model_input()
    
    # Serialize for logging
    snapshot_dict = snapshot.to_dict()
    
    # Snapshot properties
    print(f"Symbol: {snapshot.symbol}")
    print(f"Close: {snapshot.close_price}")
    print(f"RSI: {snapshot.rsi_14}")
    print(f"Regime: {snapshot.market_regime}")  # MarketRegime enum
    print(f"Completeness: {snapshot.data_completeness_score}")


# ============================================================================
# 2. FEATURE VALIDATOR API
# ============================================================================

class FeatureValidatorAPI:
    """Validate features against model requirements."""
    
    from ai_advisory.features import FeatureValidator
    
    validator = FeatureValidator()
    
    # Validate snapshot (checks NaN, ranges, valid values)
    is_valid, errors = validator.validate_snapshot(snapshot)
    if not is_valid:
        for error in errors:
            print(f"Validation error: {error}")
    
    # Validate feature hash matches model requirements
    is_match, error = validator.validate_feature_hash(
        feature_hash=snapshot.get_feature_hash(),
        expected_hash="abc123def456...",  # From model registry
    )
    if not is_match:
        print(f"Feature mismatch: {error}")
    
    # Validate data quality (not too many missing values)
    is_quality_ok, error = validator.validate_data_quality(
        completeness_score=snapshot.data_completeness_score,
        missing_indicators_count=0,
    )
    if not is_quality_ok:
        print(f"Quality issue: {error}")


# ============================================================================
# 3. AI ADVISORY ENGINE API
# ============================================================================

class AIAdvisoryEngineAPI:
    """Main inference orchestrator - get AI advisory for trades."""
    
    from ai_advisory.engine import AIAdvisoryEngine
    
    # Initialize engine
    engine = AIAdvisoryEngine(
        model_registry_dir="ai_training/registry",
        min_confidence_threshold=0.60,        # Only act if >= 60% confident
        timeout_seconds=5.0,                   # Fail-closed after 5s
        enforce_feature_hash=True,             # Require hash match
        fail_closed_on_error=True,             # Errors → NEUTRAL
    )
    
    # Get advisory (main method)
    advisory, event = engine.get_advisory(
        strategy_id="momentum_strategy_v1",
        symbol="BTCUSD",
        model_id="btc_trend_classifier_approved",  # Must be APPROVED status
        feature_snapshot=snapshot,                 # From FeatureSnapshotBuilder
    )
    
    # Check advisory result
    print(f"Signal: {advisory.signal_id}")
    print(f"Action: {advisory.action}")  # AdvisoryAction enum
    print(f"Confidence: {advisory.confidence_score}")  # 0.0-1.0
    print(f"Risk Score: {advisory.risk_score}")        # 0.0-1.0
    print(f"Position Multiplier: {advisory.risk_multiplier}")  # >= 0.0
    
    # Check advisory decision helpers
    if advisory.is_trade_allowed():
        print("✅ Trade ALLOWED")
        if advisory.should_reduce_size():
            print("📉 Reduce position size")
    elif advisory.is_neutral():
        print("⚠️ NEUTRAL - AI cannot advise")
    else:
        print("❌ Trade BLOCKED")
    
    # Log event (always logged)
    event_store.append(event)
    
    # Possible events returned
    # - AIAdvisoryGeneratedEvent: Normal advisory
    # - AIAdvisorySkippedEvent: Skipped due to rules
    # - AIModelLoadFailedEvent: Model not approved/found
    # - AIFeatureMismatchEvent: Feature hash mismatch
    # - AIInferenceErrorEvent: Exception during inference
    # - AIInferenceTimeoutEvent: Timeout waiting for model


# ============================================================================
# 4. ADVISORY SIGNAL API
# ============================================================================

class AdvisorySignalAPI:
    """Advisory signal output contract - immutable and frozen."""
    
    from ai_advisory.engine import AIAdvisorySignal, AdvisoryAction
    
    # Created by AIAdvisoryEngine.get_advisory()
    advisory: AIAdvisorySignal
    
    # Properties (all immutable - frozen dataclass)
    signal_id: str = "uuid-..."          # Unique signal ID
    action: AdvisoryAction               # ALLOW, ALLOW_REDUCED, NEUTRAL, WARN, BLOCK
    confidence_score: float              # 0.0-1.0, how sure is model
    risk_score: float                    # 0.0-1.0, perceived market risk
    risk_multiplier: float              # >= 0.0, position size multiplier
    reason: str                         # Why this action
    model_version: str                  # Which model generated this
    feature_hash: str                   # SHA256 of features used
    timestamp: datetime                 # When generated
    
    # Helper methods
    advisory.is_trade_allowed()          # action in (ALLOW, ALLOW_REDUCED)
    advisory.should_reduce_size()        # action == ALLOW_REDUCED
    advisory.is_neutral()                # action == NEUTRAL
    
    # Serialize
    advisory_dict = advisory.to_dict()


# ============================================================================
# 5. RULE COMBINER API
# ============================================================================

class RuleCombinerAPI:
    """Combine rule signals with AI advisory (rules dominate)."""
    
    from ai_advisory.integration import RuleCombiner, RuleSignal, CombinedSignal
    
    # Create rule signal (from strategy)
    rule_signal = RuleSignal(
        signal_type="long",          # 'long', 'short', 'neutral'
        strength=0.85,               # 0.0-1.0
        reasons=[
            "Price above SMA50",
            "MACD bullish",
        ],
    )
    
    # Combine with AI advisory
    combiner = RuleCombiner()
    combined = combiner.combine_signals(
        rule_signal=rule_signal,
        advisory_signal=advisory,
    )
    
    # Properties of combined signal
    combined.final_signal_type: str     # 'long', 'short', 'neutral'
    combined.should_execute: bool       # True if trade should execute
    combined.position_multiplier: float # >= 0.0, size multiplier from AI
    combined.confidence: float          # Final confidence 0.0-1.0
    combined.reasons: list              # All decision reasons
    
    # Apply to position sizing
    base_size = 1.0  # BTC
    final_size = base_size * combined.position_multiplier
    
    # Rule dominance examples:
    # Rule: LONG (long_strength=0.9)
    #   AI:   ALLOW (multiplier=1.0) → Execute at 100% size
    #   AI:   ALLOW_REDUCED (mult=0.5) → Execute at 50% size
    #   AI:   NEUTRAL (mult=0.0) → Skip trade
    #   AI:   BLOCK (mult=0.0) → Skip trade
    #
    # Rule: NEUTRAL (no trade)
    #   AI:   ALLOW → No execution (rules block it)
    #   AI:   BLOCK → No execution (both block)


# ============================================================================
# 6. STRATEGY ADAPTER API
# ============================================================================

class StrategyAdapterAPI:
    """Bridge existing strategy to AI advisory system."""
    
    from ai_advisory.integration import StrategyAdapter
    
    adapter = StrategyAdapter(strategy_name="momentum_v1")
    
    # Adapt strategy signal with AI advisory
    final_signal = adapter.adapt_strategy_signal(
        rule_signal=rule_signal,
        advisory_signal=advisory,
        base_position_size=1.0,
    )
    
    # Apply result
    execute = final_signal.should_execute
    position_size = final_signal.position_multiplier * 1.0
    
    # Methods
    adapter.skip_trade_if_blocked()     # Check if AI blocks trade
    adapter.reduce_position_size()      # Apply AI multiplier


# ============================================================================
# 7. DETERMINISM GUARD API
# ============================================================================

class DeterminismGuardAPI:
    """Enforce deterministic behavior invariants."""
    
    from ai_advisory.guards import DeterminismGuard
    
    guard = DeterminismGuard()
    
    # Validate inputs
    is_valid = guard.validate_deterministic_input(
        feature_snapshot=snapshot,
        model_id="btc_trend_classifier",
    )
    
    # Validate feature hash format
    is_valid_hash = guard.validate_feature_hash_format(
        feature_hash=snapshot.get_feature_hash(),  # Must be 64-char hex
    )
    
    # Check model approval status
    is_approved = guard.check_model_approval_status(
        model_id="btc_trend_classifier",
        approval_status="approved",  # Only "approved" allowed
    )
    
    # Validate event sequence
    is_sequence_ok = guard.validate_event_sequence_continuity(
        previous_sequence=100,
        current_sequence=101,  # Must be exactly +1
    )
    
    # Create deterministic hash
    event_hash = guard.create_deterministic_event_hash(
        event_type="ai_advisory_generated",
        timestamp="2024-01-15T10:30:00Z",
        content_hash="abc123...",
    )
    
    # Fail-closed policy
    always_true = guard.fail_closed_policy()  # Always returns True
    # Usage: if not guard.fail_closed_policy(): 
    #            return NEUTRAL  # Always executes, but shows intent


# ============================================================================
# 8. AI ADVISORY EVENTS API
# ============================================================================

class AIAdvisoryEventsAPI:
    """Deterministic events for advisory operations."""
    
    from ai_advisory.events import (
        AIAdvisoryGeneratedEvent,
        AIAdvisorySkippedEvent,
        AIModelLoadFailedEvent,
        AIFeatureMismatchEvent,
        AIInferenceErrorEvent,
        AIInferenceTimeoutEvent,
    )
    
    # All events extend DeterministicEvent base class
    # Properties: event_id, event_type, sequence, event_time, source_service, payload
    
    # Event 1: Advisory successfully generated
    event = AIAdvisoryGeneratedEvent(
        event_id="uuid-...",
        sequence=1,
        event_time=datetime.now(timezone.utc),
        payload={
            'advisory_signal_id': advisory.signal_id,
            'action': 'ALLOW_REDUCED',
            'confidence': 0.72,
            'risk_multiplier': 0.8,
        },
    )
    
    # Event 2: Advisory skipped (e.g., rules don't trade)
    event = AIAdvisorySkippedEvent(
        event_id="uuid-...",
        sequence=2,
        event_time=datetime.now(timezone.utc),
        payload={'reason': 'rule_signal_neutral'},
    )
    
    # Event 3: Model not approved or not found
    event = AIModelLoadFailedEvent(
        event_id="uuid-...",
        sequence=3,
        event_time=datetime.now(timezone.utc),
        payload={
            'model_id': 'btc_classifier',
            'reason': 'not_in_approved_registry',
        },
    )
    
    # Event 4: Feature hash mismatch
    event = AIFeatureMismatchEvent(
        event_id="uuid-...",
        sequence=4,
        event_time=datetime.now(timezone.utc),
        payload={
            'expected_hash': 'abc123...',
            'actual_hash': 'def456...',
        },
    )
    
    # Event 5: Inference raised exception
    event = AIInferenceErrorEvent(
        event_id="uuid-...",
        sequence=5,
        event_time=datetime.now(timezone.utc),
        payload={
            'error_type': 'ValueError',
            'error_message': 'Invalid input shape',
        },
    )
    
    # Event 6: Inference timed out
    event = AIInferenceTimeoutEvent(
        event_id="uuid-...",
        sequence=6,
        event_time=datetime.now(timezone.utc),
        payload={'timeout_seconds': 5.0},
    )


# ============================================================================
# 9. ADVISORY CONFIG API
# ============================================================================

class AdvisoryConfigAPI:
    """Configure advisory engine behavior."""
    
    from ai_advisory.configs import AdvisoryConfig
    
    config = AdvisoryConfig(
        model_registry_dir="ai_training/registry",        # Where models stored
        min_confidence_threshold=0.60,                    # Min confidence to act
        timeout_seconds=5.0,                              # Inference timeout
        enforce_feature_hash=True,                        # Require hash match
        fail_closed_on_error=True,                        # Errors → NEUTRAL
    )
    
    # Use in engine
    engine = AIAdvisoryEngine(
        model_registry_dir=config.model_registry_dir,
        min_confidence_threshold=config.min_confidence_threshold,
        timeout_seconds=config.timeout_seconds,
        enforce_feature_hash=config.enforce_feature_hash,
        fail_closed_on_error=config.fail_closed_on_error,
    )
    
    # Serialize
    config_dict = config.to_dict()


# ============================================================================
# 10. COMPLETE WORKFLOW EXAMPLE
# ============================================================================

def complete_workflow_example():
    """Full end-to-end Phase 3 advisory workflow."""
    
    from ai_advisory import (
        AIAdvisoryEngine,
        FeatureSnapshotBuilder,
    )
    from ai_advisory.integration import RuleCombiner, RuleSignal
    
    # 1. Build features
    builder = FeatureSnapshotBuilder()
    snapshot = builder.build_snapshot(
        timestamp=datetime.now(timezone.utc),
        symbol="BTCUSD",
        snapshot_id=uuid.uuid4(),
        market_data={
            'open': 45000.0,
            'high': 46500.0,
            'low': 44500.0,
            'close': 45800.0,
            'volume': 2500000,
        },
        indicators={
            # ... 25 indicators ...
        },
    )
    
    # 2. Validate
    is_valid, error = snapshot.validate()
    if not is_valid:
        return  # Skip if invalid
    
    # 3. Get AI advisory
    engine = AIAdvisoryEngine()
    advisory, event = engine.get_advisory(
        strategy_id="momentum_v1",
        symbol="BTCUSD",
        model_id="btc_trend_classifier_approved",
        feature_snapshot=snapshot,
    )
    
    # 4. Log event
    event_store.append(event)
    
    # 5. Get rule signal from strategy
    rule_signal = RuleSignal(
        signal_type="long",
        strength=0.85,
        reasons=["Price above SMA50"],
    )
    
    # 6. Combine signals
    combiner = RuleCombiner()
    combined = combiner.combine_signals(rule_signal, advisory)
    
    # 7. Apply to position
    base_size = 1.0
    final_size = base_size * combined.position_multiplier
    
    # 8. Execute trade (if allowed)
    if combined.should_execute:
        place_order(symbol="BTCUSD", size=final_size)
    
    # Done!
    print(f"✅ Trade {combined.final_signal_type.upper()} at {final_size} BTC")


# ============================================================================
# QUICK REFERENCE: METHOD SIGNATURES
# ============================================================================

QUICK_REFERENCE = """
# Feature Snapshot Building
snapshot = builder.build_snapshot(
    timestamp, symbol, snapshot_id,
    market_data={'open', 'high', 'low', 'close', 'volume'},
    indicators={25 technical indicators}
)

# Feature Validation
is_valid, errors = validator.validate_snapshot(snapshot)
is_match, error = validator.validate_feature_hash(hash, expected)
is_quality_ok, error = validator.validate_data_quality(completeness, missing)

# Get Advisory
advisory, event = engine.get_advisory(
    strategy_id, symbol, model_id, feature_snapshot
)

# Check Decision
advisory.is_trade_allowed()    # True if action in (ALLOW, ALLOW_REDUCED)
advisory.should_reduce_size()  # True if action == ALLOW_REDUCED
advisory.is_neutral()          # True if action == NEUTRAL

# Combine Signals
combined = combiner.combine_signals(rule_signal, advisory)
combined.should_execute        # True if trade should execute
combined.position_multiplier   # Size multiplier

# Apply Position Sizing
final_size = base_size * combined.position_multiplier

# Log Events
event_store.append(event)      # Always append advisory event
"""


if __name__ == "__main__":
    print("="*70)
    print("PHASE 3 DEVELOPER REFERENCE")
    print("="*70)
    print(QUICK_REFERENCE)
    print("\nSee individual classes above for detailed API documentation.")
