"""Phase 3 Troubleshooting Guide - Debug AI Advisory Issues."""

# ============================================================================
# PHASE 3 TROUBLESHOOTING & DEBUGGING GUIDE
# ============================================================================


# ============================================================================
# 1. IMPORT ERRORS
# ============================================================================

IMPORT_ERRORS = {
    "ModuleNotFoundError: No module named 'ai_advisory'": {
        "cause": "ai_advisory directory not in Python path or not found",
        "solutions": [
            "1. Verify ai_advisory/ exists in workspace root",
            "   ls -la ai_advisory/",
            "",
            "2. Add to PYTHONPATH if running from elsewhere",
            "   export PYTHONPATH=$PYTHONPATH:$(pwd)",
            "",
            "3. Run from correct directory",
            "   cd ai_trader2",
            "   python test_advisory_engine.py",
            "",
            "4. Verify __init__.py files exist in all subdirectories",
            "   ls -la ai_advisory/__init__.py",
            "   ls -la ai_advisory/features/__init__.py",
            "   ls -la ai_advisory/engine/__init__.py",
            "   ls -la ai_advisory/events/__init__.py",
            "   ls -la ai_advisory/guards/__init__.py",
            "   ls -la ai_advisory/integration/__init__.py",
            "   ls -la ai_advisory/configs/__init__.py",
        ],
    },
    
    "ImportError: cannot import name 'AIAdvisoryEngine'": {
        "cause": "Wrong import path or typo in class name",
        "solutions": [
            "1. Check exact import path",
            "   ✗ from ai_advisory import AIAdvisoryEngine  # Wrong if not in __init__.py",
            "   ✓ from ai_advisory.engine.advisory_engine import AIAdvisoryEngine",
            "   ✓ from ai_advisory import AIAdvisoryEngine  # If exported in __init__.py",
            "",
            "2. Verify class exists in file",
            "   grep -n 'class AIAdvisoryEngine' ai_advisory/engine/advisory_engine.py",
            "",
            "3. Check __init__.py exports",
            "   cat ai_advisory/engine/__init__.py",
            "   Should include: from .advisory_engine import AIAdvisoryEngine",
        ],
    },
    
    "AttributeError: module 'ai_advisory' has no attribute 'X'": {
        "cause": "Component not exported in __init__.py",
        "solutions": [
            "1. Find the correct import",
            "   from ai_advisory.features import FeatureSnapshotBuilder",
            "",
            "2. Or verify it's exported in ai_advisory/__init__.py",
            "   cat ai_advisory/__init__.py | grep -i FeatureSnapshotBuilder",
            "",
            "3. Add missing export if needed",
            "   echo 'from .features import FeatureSnapshotBuilder' >> ai_advisory/__init__.py",
        ],
    },
}


# ============================================================================
# 2. RUNTIME ERRORS
# ============================================================================

RUNTIME_ERRORS = {
    "TypeError: missing required argument in build_snapshot()": {
        "cause": "Missing required parameters",
        "solutions": [
            "Check required parameters:",
            "  - timestamp (datetime)",
            "  - symbol (str)",
            "  - snapshot_id (str/uuid)",
            "  - market_data (dict with OHLCV)",
            "  - indicators (dict with 25+ indicators)",
            "",
            "Example:",
            "  snapshot = builder.build_snapshot(",
            "    timestamp=datetime.now(timezone.utc),",
            "    symbol='BTCUSD',",
            "    snapshot_id=str(uuid.uuid4()),",
            "    market_data={",
            "      'open': 45000.0,",
            "      'high': 46500.0,",
            "      'low': 44500.0,",
            "      'close': 45800.0,",
            "      'volume': 2500000,",
            "    },",
            "    indicators={...25 indicators...},",
            "  )",
        ],
    },
    
    "ValueError: Feature snapshot validation failed": {
        "cause": "Invalid snapshot data (NaN, out of range, missing fields)",
        "solutions": [
            "1. Check validation result",
            "   is_valid, errors = snapshot.validate()",
            "   for error in errors:",
            "       print(error)",
            "",
            "2. Common issues:",
            "   - NaN values: price or volume is None/NaN",
            "   - Negative volume: Volume must be >= 0",
            "   - Price <= 0: Close, Open, High, Low must be > 0",
            "   - Missing fields: One of 25 indicators missing",
            "   - Bad enum: market_regime not in enum",
            "",
            "3. Fix data before building snapshot",
            "   if pd.isna(close):",
            "       close = previous_close  # Use last known",
            "   if volume < 0:",
            "       volume = 0  # Use zero",
        ],
    },
    
    "KeyError: 'close_price' or similar": {
        "cause": "Snapshot validation failed, property doesn't exist",
        "solutions": [
            "Verify snapshot is valid before access",
            "  is_valid, _ = snapshot.validate()",
            "  if is_valid:",
            "      price = snapshot.close_price",
            "",
            "Check property names:",
            "  snapshot.close_price, snapshot.volume,",
            "  snapshot.rsi_14, snapshot.sma_9, etc.",
        ],
    },
    
    "TypeError: object of type NoneType has no len()": {
        "cause": "get_advisory() returned None or unexpected result",
        "solutions": [
            "Check return values",
            "  advisory, event = engine.get_advisory(...)",
            "  if advisory is None:",
            "      handle_error()",
            "",
            "Verify get_advisory() signature:",
            "  def get_advisory(",
            "      self,",
            "      strategy_id: str,",
            "      symbol: str,",
            "      model_id: str,",
            "      feature_snapshot: FeatureSnapshot,",
            "  ) -> Tuple[AIAdvisorySignal, DeterministicEvent]:",
        ],
    },
}


# ============================================================================
# 3. FEATURE/MODEL ERRORS
# ============================================================================

FEATURE_ERRORS = {
    "ValueError: Feature hash mismatch - expected X but got Y": {
        "cause": "Feature schema doesn't match what model expects",
        "solutions": [
            "1. Check Phase 1 schema exactly matches",
            "   Your indicators must have ALL 25 indicators",
            "   In EXACT order/naming",
            "",
            "2. Verify feature hash computation",
            "   hash1 = snapshot.get_feature_hash()",
            "   # Should be consistent for same data",
            "",
            "3. Check model registry expected hash",
            "   from ai_training.registry import ModelRegistry",
            "   reg = ModelRegistry('ai_training/registry')",
            "   model = reg.get_model('btc_trend_classifier')",
            "   expected = model.required_feature_hash",
            "   actual = snapshot.get_feature_hash()",
            "   if expected != actual:",
            "       print(f'Mismatch! {actual} vs {expected}')",
        ],
    },
    
    "ValueError: Model not found or not approved": {
        "cause": "Model ID doesn't exist or not in APPROVED status",
        "solutions": [
            "1. List approved models",
            "   from ai_training.registry import ModelRegistry",
            "   reg = ModelRegistry('ai_training/registry')",
            "   approved = reg.list_approved_models()",
            "   print(approved)",
            "",
            "2. Register model if missing",
            "   reg.register_model(",
            "       model_id='btc_trend_classifier',",
            "       status='approved',",
            "       version='v2.1',",
            "   )",
            "",
            "3. Check model status",
            "   model = reg.get_model('btc_trend_classifier')",
            "   print(f'Status: {model.approval_status}')",
            "   # Should be ApprovalStatus.APPROVED",
        ],
    },
    
    "FileNotFoundError: Model file not found at path": {
        "cause": "Model registry path incorrect or model not saved",
        "solutions": [
            "1. Verify registry directory exists",
            "   ls -la ai_training/registry/",
            "",
            "2. Check model file exists",
            "   ls -la ai_training/registry/models/",
            "",
            "3. Verify registry config points to right directory",
            "   config.model_registry_dir = 'ai_training/registry'",
            "",
            "4. Train and save model if missing",
            "   python ai_training/train_model.py",
        ],
    },
}


# ============================================================================
# 4. DETERMINISM ERRORS
# ============================================================================

DETERMINISM_ERRORS = {
    "AssertionError: Trades not deterministic (replay differs)": {
        "cause": "Same conditions produce different advisories",
        "solutions": [
            "1. Check for randomness in feature building",
            "   - Avoid using random.random() or np.random",
            "   - All indicators must be deterministic (SMA, EMA, etc.)",
            "",
            "2. Check model predictions are deterministic",
            "   - Set random seeds before loading model",
            "   - np.random.seed(42)",
            "   - random.seed(42)",
            "",
            "3. Verify feature hash consistent",
            "   hash1 = snapshot.get_feature_hash()",
            "   hash2 = snapshot.get_feature_hash()",
            "   assert hash1 == hash2  # Must be identical",
            "",
            "4. Check snapshot immutability",
            "   # Should raise error",
            "   snapshot.close_price = 99999  # FrozenInstanceError",
        ],
    },
    
    "AssertionError: Event sequence not monotonic": {
        "cause": "Event sequence numbers not increasing by 1",
        "solutions": [
            "Check sequence numbers in log",
            "  sequence: 100, 101, 103  # ERROR: gap at 102",
            "",
            "Verify DeterminismGuard validation",
            "  is_valid = guard.validate_event_sequence_continuity(",
            "      previous_sequence=100,",
            "      current_sequence=101,  # Must be exactly +1",
            "  )",
        ],
    },
}


# ============================================================================
# 5. INTEGRATION ERRORS
# ============================================================================

INTEGRATION_ERRORS = {
    "Integration failed: Strategy service won't start": {
        "cause": "Import error or missing dependency in strategy service",
        "solutions": [
            "1. Check imports in strategy.py",
            "   from ai_advisory import AIAdvisoryEngine",
            "",
            "2. Verify ai_advisory is in sys.path",
            "   python -c 'import sys; print(sys.path)'",
            "",
            "3. Test import directly",
            "   cd services/strategy_service",
            "   python -c 'from ai_advisory import AIAdvisoryEngine; print(OK)'",
            "",
            "4. Check for circular imports",
            "   strategy.py -> ai_advisory -> ??? -> strategy.py",
        ],
    },
    
    "Integration failed: Event not logged to store": {
        "cause": "Event store doesn't accept AI advisory events",
        "solutions": [
            "1. Verify event_store accepts DeterministicEvent subclasses",
            "   from ai_advisory.events import AIAdvisoryGeneratedEvent",
            "   event = AIAdvisoryGeneratedEvent(...)",
            "   event_store.append(event)",
            "",
            "2. Check event type is registered",
            "   cat event_store.py | grep -i AIAdvisory",
            "",
            "3. Add event type if missing",
            "   event_store.register_event_type(AIAdvisoryGeneratedEvent)",
        ],
    },
    
    "Integration failed: Position sizing not applied": {
        "cause": "AI multiplier not being used in position calculation",
        "solutions": [
            "Verify multiplier applied BEFORE risk check",
            "  # In strategy execute() method:",
            "  combined = combiner.combine_signals(rule, advisory)",
            "  position_size *= combined.position_multiplier  # <- HERE",
            "  ",
            "  # Then risk service validates final size",
            "  risk_service.validate(position_size)",
            "",
            "Check position_multiplier is not zero",
            "  mult = combined.position_multiplier",
            "  if mult == 0.0:",
            "      print('WARNING: Multiplier is zero, trade will skip')",
        ],
    },
}


# ============================================================================
# 6. PERFORMANCE/TIMEOUT ERRORS
# ============================================================================

PERFORMANCE_ERRORS = {
    "TimeoutError: Model inference exceeded 5 seconds": {
        "cause": "Model taking too long (network, compute, queue)",
        "solutions": [
            "1. Increase timeout in config",
            "   config.timeout_seconds = 10.0  # Up from 5.0",
            "",
            "2. Profile inference time",
            "   import time",
            "   start = time.time()",
            "   result = model.predict(features)",
            "   elapsed = time.time() - start",
            "   print(f'Inference took {elapsed:.2f}s')",
            "",
            "3. Optimize model",
            "   - Use smaller model",
            "   - Quantize for speed",
            "   - Move to GPU",
            "   - Use model caching",
            "",
            "Note: Timeout → NEUTRAL advisory (fail-closed)",
            "System continues trading with rules only ✓",
        ],
    },
    
    "MemoryError: Cannot load model": {
        "cause": "Insufficient RAM for model",
        "solutions": [
            "1. Check available memory",
            "   python -c 'import psutil; print(psutil.virtual_memory())'",
            "",
            "2. Track memory usage",
            "   import tracemalloc",
            "   tracemalloc.start()",
            "   ...load model...",
            "   current, peak = tracemalloc.get_traced_memory()",
            "   print(f'Peak: {peak / 1024**2:.1f} MB')",
            "",
            "3. Solutions:",
            "   - Use smaller model",
            "   - Batch multiple trades",
            "   - Increase system RAM",
            "   - Use model quantization",
            "",
            "Note: Load failure → NEUTRAL advisory (fail-closed)",
        ],
    },
}


# ============================================================================
# 7. DATA QUALITY ERRORS
# ============================================================================

DATA_QUALITY_ERRORS = {
    "ValidationError: Data completeness < 70%": {
        "cause": "Too many missing indicators",
        "solutions": [
            "Check what's missing",
            "  is_valid, errors = snapshot.validate()",
            "  print(errors)",
            "",
            "Requirements:",
            "  - 25 indicators required",
            "  - Max 5 indicators can be missing",
            "  - Completeness score must be >= 70%",
            "",
            "Fix missing indicators before snapshot",
            "  if indicators.get('sma_9') is None:",
            "      indicators['sma_9'] = calculate_sma(closes, 9)",
        ],
    },
    
    "ValidationError: RSI out of bounds (0-100)": {
        "cause": "RSI calculation incorrect",
        "solutions": [
            "RSI must be between 0 and 100",
            "  if rsi < 0 or rsi > 100:",
            "      raise ValueError(f'Invalid RSI: {rsi}')",
            "",
            "Recalculate RSI:",
            "  # Standard RSI formula",
            "  gains = [c - o for c, o in zip(closes[1:], closes[:-1]) if c > o]",
            "  losses = [o - c for c, o in zip(closes[1:], closes[:-1]) if c < o]",
            "  avg_gain = sum(gains) / 14",
            "  avg_loss = sum(losses) / 14",
            "  rs = avg_gain / avg_loss",
            "  rsi = 100 - (100 / (1 + rs))",
            "  assert 0 <= rsi <= 100",
        ],
    },
    
    "ValidationError: Price <= 0": {
        "cause": "Price data invalid (negative, zero, or null)",
        "solutions": [
            "Prices must be positive (> 0)",
            "  if price <= 0:",
            "      use_previous_price_or_skip()",
            "",
            "Check data source:",
            "  - Exchange API returning bad data?",
            "  - Data feed stalled?",
            "  - Network error?",
            "",
            "Fallback strategy:",
            "  if new_price <= 0:",
            "      price = last_valid_price",
            "  else:",
            "      price = new_price",
        ],
    },
}


# ============================================================================
# 8. DEBUGGING TECHNIQUES
# ============================================================================

DEBUGGING_TECHNIQUES = """
Technique 1: Add Debug Logging
─────────────────────────────────
import logging

logger = logging.getLogger('ai_advisory')
logger.setLevel(logging.DEBUG)

# In your code:
logger.debug(f'Features: {snapshot.to_dict()}')
logger.debug(f'Advisory: {advisory}')
logger.debug(f'Combined: {combined}')

# Run with logging enabled:
# LOGLEVEL=DEBUG python your_script.py


Technique 2: Test Individual Components
──────────────────────────────────────────
# Test snapshot builder
snapshot = builder.build_snapshot(...)
assert snapshot.validate()[0]
print(f'✓ Snapshot valid: {snapshot.symbol}')

# Test advisory engine
advisory, event = engine.get_advisory(...)
assert advisory is not None
print(f'✓ Advisory generated: {advisory.action}')

# Test combiner
combined = combiner.combine_signals(rule, advisory)
assert combined.should_execute is not None
print(f'✓ Combined signal OK')


Technique 3: Replay & Determinism Check
────────────────────────────────────────
# Run same snapshot through advisory multiple times
snapshot = build_snapshot(data)

advisories = []
for i in range(5):
    adv, _ = engine.get_advisory(
        strategy_id='test',
        symbol='BTCUSD',
        model_id='btc_classifier',
        feature_snapshot=snapshot,  # Same snapshot
    )
    advisories.append(adv.signal_id)

# All should be identical
assert len(set(advisories)) == 1
print(f'✓ Determinism verified: {len(set(advisories))} unique advisory')


Technique 4: Check System State
──────────────────────────────────
# Python version
python --version  # Should be 3.8+

# Package versions
pip list | grep -i numpy   # For math
pip list | grep -i pandas  # For data

# Available models
from ai_training.registry import ModelRegistry
reg = ModelRegistry()
models = reg.list_models()
approved = [m for m in models if m.status == 'approved']
print(f'{len(approved)} approved models available')

# Event store status
from event_store import EventStore
store = EventStore()
count = len(store.get_all_events())
print(f'{count} events logged')


Technique 5: Profile Performance
─────────────────────────────────
import time

# Time function execution
start = time.time()
advisory, event = engine.get_advisory(...)
elapsed = time.time() - start
print(f'Advisory generation took {elapsed:.3f}s')

# Expected: < 5s (timeout threshold)

# Per-component timing
start = time.time()
snapshot = builder.build_snapshot(...)
print(f'  Snapshot: {time.time()-start:.3f}s')

start = time.time()
adv, ev = engine.get_advisory(...)
print(f'  Advisory: {time.time()-start:.3f}s')

start = time.time()
combined = combiner.combine_signals(rule, adv)
print(f'  Combine: {time.time()-start:.3f}s')
"""


# ============================================================================
# 9. COMMON TROUBLESHOOTING CHECKLIST
# ============================================================================

TROUBLESHOOTING_CHECKLIST = """
Before reporting an issue, run through this:

□ Can Python import ai_advisory?
  python -c 'from ai_advisory import AIAdvisoryEngine; print("OK")'

□ Do all tests pass?
  python ai_advisory/test_advisory_engine.py
  Expected: 7 passed, 0 failed

□ Are all 7 subdirectory __init__.py files present?
  ls ai_advisory/*/__init__.py
  Should show 7 files

□ Can you create a basic snapshot?
  python -c "
    from ai_advisory.features import FeatureSnapshotBuilder
    b = FeatureSnapshotBuilder()
    # Try to build basic snapshot
  "

□ Does your data validate?
  is_valid, errors = snapshot.validate()
  if not is_valid:
      for e in errors: print(e)

□ Are models registered and approved?
  from ai_training.registry import ModelRegistry
  reg = ModelRegistry()
  approved = reg.list_approved_models()
  print(f'{len(approved)} models ready')

□ Can you load a model?
  model = engine._load_model_safe('btc_classifier')
  if model is None:
      print('Model load failed - check registry')

□ Does the model take 25 features?
  assert model.input_shape[1] == 25

□ Can you run single inference?
  outcome = model.predict([features_array])
  print(f'Prediction: {outcome}')

□ Does your final integration work?
  python -c "
    from ai_advisory import AIAdvisoryEngine
    engine = AIAdvisoryEngine()
    # Full test
  "

If all pass → Ready for production
If any fail → Focus on that specific area
"""


# ============================================================================
# 10. GETTING HELP
# ============================================================================

GETTING_HELP = """
When asking for help, include:

1. Error message (full stack trace)
2. What you were trying to do
3. Which step failed
4. Your environment
   - OS: Windows/Linux/Mac
   - Python version: python --version
   - What models are registered: python scripts/list_models.py

5. Steps to reproduce
   - Code that triggered error
   - Data you were using
   - Configuration values

6. What you expected vs what happened

Example good issue report:
──────────────────────────
I'm integrating Phase 3, and when calling engine.get_advisory(), 
I get this error:

    ValueError: Model 'btc_classifier' not found in registry

Steps to reproduce:
1. python -c "
    from ai_advisory import AIAdvisoryEngine
    engine = AIAdvisoryEngine('ai_training/registry')
    snapshot = ...
    adv, ev = engine.get_advisory(
        'strat1', 'BTCUSD', 'btc_classifier', snapshot
    )
   "

My environment:
- Windows 10
- Python 3.9
- ai_training/registry exists: ls ai_training/registry/
  → models/, registry.json (both present)

I expected: Advisory generated
I got: ValueError + Model not found
"""


if __name__ == "__main__":
    print("="*70)
    print("PHASE 3 TROUBLESHOOTING GUIDE")
    print("="*70)
    print("\nSections:")
    print("1. Import Errors")
    print("2. Runtime Errors")
    print("3. Feature/Model Errors")
    print("4. Determinism Errors")
    print("5. Integration Errors")
    print("6. Performance/Timeout Errors")
    print("7. Data Quality Errors")
    print("8. Debugging Techniques")
    print("9. Common Troubleshooting Checklist")
    print("10. Getting Help")
    print("\nFor detailed help, open this file in a text editor.")
