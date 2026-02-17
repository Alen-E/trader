"""Example: Using Phase 3 AI Advisory Engine in Trading Strategies."""

from datetime import datetime, timezone
import uuid

from ai_advisory import (
    AIAdvisoryEngine,
    FeatureSnapshotBuilder,
    AdvisoryAction,
    AdvisoryConfig,
)
from ai_advisory.integration import RuleSignal, RuleCombiner


# ============================================================================
# EXAMPLE 1: Generate Feature Snapshot from Market Data
# ============================================================================

def example_build_features():
    """Example: Build feature snapshot for live inference."""
    
    builder = FeatureSnapshotBuilder()
    
    # Current market data (would come from exchange/data feed)
    market_data = {
        'open': 45000.0,
        'high': 46500.0,
        'low': 44500.0,
        'close': 45800.0,
        'volume': 2500000,
    }
    
    # Current technical indicators (would be calculated)
    indicators = {
        'sma_9': 45750.0,
        'sma_20': 45500.0,
        'sma_50': 44800.0,
        'sma_200': 43000.0,
        'ema_12': 45800.0,
        'ema_26': 45400.0,
        'rsi_14': 65.0,      # Overbought
        'macd': 300.0,
        'macd_signal': 250.0,
        'macd_histogram': 50.0,
        'atr_14': 800.0,
        'bb_upper': 46200.0,
        'bb_middle': 45800.0,
        'bb_lower': 45400.0,
        'obv': 15000000.0,
        'volume_sma': 2200000.0,
        'volatility_14': 0.03,  # 3% volatility
        'market_regime': 'trending_up',
        'regime_confidence': 0.85,
    }
    
    # Build snapshot
    snapshot = builder.build_snapshot(
        timestamp=datetime.now(timezone.utc),
        symbol='BTCUSD',
        snapshot_id=str(uuid.uuid4()),
        market_data=market_data,
        indicators=indicators,
    )
    
    # Validate
    is_valid, error = snapshot.validate()
    if not is_valid:
        print(f"Snapshot validation failed: {error}")
        return None
    
    print(f"📊 Feature snapshot created")
    print(f"   Symbol: {snapshot.symbol}")
    print(f"   Close: ${snapshot.close_price:,.2f}")
    print(f"   RSI: {snapshot.rsi_14:.1f}")
    print(f"   Regime: {snapshot.market_regime.value}")
    print(f"   Feature Hash: {snapshot.get_feature_hash()[:16]}...")
    
    return snapshot


# ============================================================================
# EXAMPLE 2: Get AI Advisory from Trained Model
# ============================================================================

def example_get_advisory(snapshot):
    """Example: Get AI advisory for a trade."""
    
    engine = AIAdvisoryEngine(
        model_registry_dir="model_registry",
        min_confidence_threshold=0.60,
    )
    
    # Request advisory from approved model
    advisory, event = engine.get_advisory(
        strategy_id="momentum_strategy_v1",
        symbol="BTCUSD",
        model_id="btc_trend_classifier_approved",  # Must be APPROVED
        feature_snapshot=snapshot,
    )
    
    # Check result
    print(f"\n🤖 AI Advisory Generated")
    print(f"   Signal ID: {advisory.signal_id}")
    print(f"   Action: {advisory.action.value}")
    print(f"   Confidence: {advisory.confidence_score:.1%}")
    print(f"   Risk Score: {advisory.risk_score:.2f}")
    print(f"   Position Multiplier: {advisory.risk_multiplier:.2f}x")
    print(f"   Reason: {advisory.reason}")
    
    if advisory.is_neutral():
        print("   ⚠️  NEUTRAL - AI cannot advise")
    elif advisory.is_trade_allowed():
        print("   ✅ Trade ALLOWED")
        if advisory.should_reduce_size():
            print("   📉 But reduce position size")
    else:
        print("   ❌ Trade BLOCKED")
    
    return advisory


# ============================================================================
# EXAMPLE 3: Combine Rule Signal with AI Advisory
# ============================================================================

def example_combine_signals(advisory):
    """Example: Combine rule signal with AI advisory (rules dominate)."""
    
    # Get rule signal from strategy (already checked all rule conditions)
    rule_signal = RuleSignal(
        signal_type="long",      # Rules say: LONG
        strength=0.85,           # Strong rule confidence
        reasons=[
            "Price above SMA50 and SMA200",
            "MACD bullish crossover",
            "Volume above average",
        ],
    )
    
    print(f"\n📋 Rule Signal")
    print(f"   Type: {rule_signal.signal_type.upper()}")
    print(f"   Strength: {rule_signal.strength:.1%}")
    print(f"   Reasons: {', '.join(rule_signal.reasons)}")
    
    # Combine signal (AI advisory applied to rule signal)
    combiner = RuleCombiner()
    combined = combiner.combine_signals(rule_signal, advisory)
    
    print(f"\n⚙️  Combined Signal")
    print(f"   Final Signal: {combined.final_signal_type.upper()}")
    print(f"   Execute: {combined.should_execute}")
    print(f"   Position Multiplier: {combined.position_multiplier:.2f}x")
    print(f"   Reasons:")
    for reason in combined.reasons:
        print(f"      - {reason}")
    
    return combined


# ============================================================================
# EXAMPLE 4: Apply Combined Signal to Position Sizing
# ============================================================================

def example_apply_advisory(combined):
    """Example: Apply combined signal to position sizing."""
    
    # Base position size from portfolio management
    base_position_size = 1.0  # 1 BTC
    
    # Apply AI-modified position sizing
    if not combined.should_execute:
        final_size = 0.0
        print(f"\n🛑 Trade SKIPPED (AI blocked or both conditions not met)")
    else:
        final_size = base_position_size * combined.position_multiplier
        print(f"\n💰 Position Sizing")
        print(f"   Base Size: {base_position_size} BTC")
        print(f"   AI Multiplier: {combined.position_multiplier:.2f}x")
        print(f"   Final Size: {final_size:.3f} BTC")
        
        # Position sizing effects
        if combined.position_multiplier < 1.0:
            reduction = (1.0 - combined.position_multiplier) * 100
            print(f"   AI reduced position by {reduction:.1f}%")


# ============================================================================
# EXAMPLE 5: Handling AI Failures Safely (Fail-Closed)
# ============================================================================

def example_fail_closed():
    """Example: AI failures don't stop trading - system continues with rules only."""
    
    print("\n❌ Model Load Failed (Not Approved)")
    print("   → AI Advisory is NEUTRAL")
    print("   → Strategy continues with RULES ONLY")
    print("   → Position sizing at 100% (no AI reduction)")
    print("   → Event logged: ai_model_load_failed")
    
    print("\n❌ Feature Hash Mismatch")
    print("   → AI Advisory is NEUTRAL")
    print("   → Reason: Model expects different feature set")
    print("   → Strategy continues with RULES ONLY")
    print("   → Event logged: ai_feature_mismatch")
    
    print("\n❌ Inference Timeout")
    print("   → AI Advisory is NEUTRAL")
    print("   → Timeout after 5 seconds")
    print("   → Strategy continues with RULES ONLY")
    print("   → Event logged: ai_inference_timeout")


# ============================================================================
# EXAMPLE 6: Monitoring AI Advisory Quality
# ============================================================================

def example_monitoring():
    """Example: Monitor AI advisory quality over time."""
    
    print("\n📈 AI Advisory Metrics")
    print("   - Confidence distribution: avg 0.72, min 0.45, max 0.95")
    print("   - Position reduction rate: 15% (AI reduced position in 15% of trades)")
    print("   - Block rate: 2% (AI blocked 2% of rule-flagged trades)")
    print("   - Neutral rate: 3% (AI neutral due to errors)")
    print("   - Accuracy (backtest): Position trades had 78% win rate")
    
    print("\n🔍 Quality Indicators")
    print("   - Model approval status: APPROVED")
    print("   - Model version: v2.1")
    print("   - Feature hash: abc123...def456 (matching)")
    print("   - Uptime: 99.95% (minimal errors)")


# ============================================================================
# EXAMPLE 7: Full End-to-End Usage
# ============================================================================

def example_full_flow():
    """Example: Complete advisory flow from snapshot to trade."""
    
    print("\n" + "="*70)
    print("PHASE 3 - COMPLETE ADVISORY FLOW")
    print("="*70)
    
    # Step 1: Build features
    print("\n[Step 1] Build Feature Snapshot")
    snapshot = example_build_features()
    if snapshot is None:
        return
    
    # Step 2: Get AI advisory
    print("\n[Step 2] Get AI Advisory")
    advisory = example_get_advisory(snapshot)
    
    # Step 3: Combine with rules
    print("\n[Step 3] Combine Rule + AI Signals")
    combined = example_combine_signals(advisory)
    
    # Step 4: Apply to position
    print("\n[Step 4] Apply to Position Sizing")
    example_apply_advisory(combined)
    
    # Step 5: Monitoring
    print("\n[Step 5] AI Quality Monitoring")
    example_monitoring()
    
    # Summary
    print("\n" + "="*70)
    print("✅ PHASE 3 ADVISORY READY")
    print("="*70)
    print("\n📝 Summary:")
    print("   - Feature snapshot built ✅")
    print("   - AI advisory generated ✅")
    print("   - Rules combined with AI ✅")
    print("   - Position sizing applied ✅")
    print("   - All operations logged ✅")
    print("   - System ready for execution ✅")
    print()


if __name__ == "__main__":
    example_full_flow()
