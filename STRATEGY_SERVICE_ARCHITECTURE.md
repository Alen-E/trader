# Strategy Service - Architecture & Signal Generation Flow

## 📐 System Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                       STRATEGY SERVICE (Phase 3)                    │
│                    Port: 8000 | FastAPI + Uvicorn                   │
└─────────────────────────────────────────────────────────────────────┘

                              ↑ POST /signal/generate
                              ↓ TradeIntent Response
                          
┌─────────────────┐                                    ┌──────────────────┐
│  Phase 2: Data  │  POST FeatureData (19 indicators)  │  Phase 4: Risk   │
│  Service        │────────────────────────────────────→  Management      │
│  (OHLCV + Tech  │                                    │  (Position Size, │
│   Indicators)   │                                    │   Risk Checks)   │
└─────────────────┘                                    └──────────────────┘

```

---

## 🔄 Signal Generation Pipeline

```
┌──────────────────┐
│  FeatureData IN  │  (19 technical indicators)
│  - OHLC prices   │  
│  - RSI, MACD     │
│  - SMA, EMA      │
│  - ADX, ATR      │
│  - Volume, etc   │
└────────┬─────────┘
         │
         ▼
┌──────────────────────────────────────────────┐
│ 1. INPUT VALIDATION                          │
│    • Check timestamp not in future           │
│    • Verify all required fields present      │
│    • Validate data quality score (>0.7)      │
│    • Check data age (<5 minutes)             │
└────────┬─────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────┐
│ 2. REGIME CLASSIFICATION                     │
│    • Trend Detection: ADX > 25?              │
│      → TRENDING_UP or TRENDING_DOWN          │
│    • Ranging Detection: ADX < 20?            │
│      → RANGING                               │
│    • Volatility Check: ATR spike > 2.0x?     │
│      → VOLATILE_UNCERTAIN                    │
│    • Volume Check: Volume < 50% avg?         │
│      → LOW_LIQUIDITY                         │
│    Confidence: 0.0 - 1.0                     │
└────────┬─────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────┐
│ 3. SIGNAL GENERATION (ATMS Strategy)         │
│                                              │
│ For LONG Entry (8-check logic):              │
│  ✓ Trending up regime (ADX > 25)             │
│  ✓ Price > SMA200 (above MA)                 │
│  ✓ SMA50 > SMA200 (moving avg aligned)       │
│  ✓ ADX > threshold (trend strength)          │
│  ✓ MACD > signal line (momentum)             │
│  ✓ RSI in range [40-70] (not extreme)        │
│  ✓ Volume > 1.2x average (liquidity)         │
│  ✓ Price between BBands (within range)       │
│                                              │
│ For SHORT Entry (mirror of LONG):            │
│  ✓ Trending down regime (ADX > 25)           │
│  ✓ Price < SMA200 (below MA)                 │
│  ✓ SMA50 < SMA200 (moving avg aligned)       │
│  ... (mirror checks) ...                     │
│                                              │
│ Signal Strength: 0.0 - 1.0 (5-factor)        │
│  = (Indicator Agreement * 40% +              │
│     Regime Strength * 30% +                  │
│     Historical Pattern * 20% +               │
│     Market Favorability * 10%)               │
└────────┬─────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────┐
│ 4. CONFIDENCE SCORING                        │
│                                              │
│ Multi-factor Confidence:                     │
│  • Indicator Agreement:     40%               │
│    (How many signals align?)                 │
│  • Regime Compatibility:    30%               │
│    (Signal fits market regime?)              │
│  • Historical Pattern:      20%               │
│    (Signal history success rate?)            │
│  • Market Favorability:     10%               │
│    (Overall market conditions?)              │
│                                              │
│ Final Confidence: 0.0 - 1.0                  │
│ Decision Threshold: > 0.5 (minimum)          │
└────────┬─────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────┐
│ 5. SAFETY FILTERS (Multi-layer)              │
│                                              │
│ ✓ Overtrading Check:                         │
│   └─ Max 20/day, 4/hour, 15min min           │
│                                              │
│ ✓ Volatility Spike Check:                    │
│   └─ Reject if ATR > 2.0x average            │
│                                              │
│ ✓ Cooldown Check:                            │
│   └─ 30min after loss                        │
│   └─ 2h after whipsaw                        │
│   └─ 1h after 3 consecutive losses           │
│                                              │
│ ✓ Regime Compatibility Check:                │
│   └─ Skip LONG in TRENDING_DOWN              │
│   └─ Skip SHORT in TRENDING_UP               │
│   └─ Skip all in VOLATILE_UNCERTAIN          │
│   └─ Skip all in LOW_LIQUIDITY               │
│                                              │
│ ✓ Data Quality Check:                        │
│   └─ Quality score >= 0.7                    │
│   └─ No missing features                     │
│                                              │
│ Result: Pass/Fail with rejection reason      │
└────────┬─────────────────────────────────────┘
         │
    Pass? │  Fail?
    YES  ▼  NO
         │  │
         │  └────────────────┐
         │                   │
         ▼                   ▼
    ┌────────┐          ┌──────────┐
    │  Signal│          │ NO_TRADE │
    │ (LONG/ │          │ (Reject) │
    │ SHORT) │          │ + Reason │
    └────┬───┘          └────┬─────┘
         │                   │
         └───────┬───────────┘
                 │
                 ▼
┌──────────────────────────────────────────────┐
│ 6. BUILD TRADE INTENT RESPONSE               │
│                                              │
│ • intent_id: UUID (unique identifier)        │
│ • timestamp: When signal generated           │
│ • signal_type: LONG / SHORT / HOLD / NO_TRADE│
│ • signal_strength: 0.0 - 1.0                 │
│ • confidence: 0.0 - 1.0                      │
│ • regime: Market regime classification       │
│ • entry_reasons: Why signal generated        │
│ • rejection_reasons: Why rejected (if any)   │
│ • suggested_prices: Entry, SL, TP            │
│ • max_hold_duration: Risk management hint    │
│ • processing_time_ms: How fast?              │
│ • filters_applied: Which filters ran?        │
│ • filters_passed: All OK?                    │
└────────┬─────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────┐
│ 7. RESPONSE & AUDIT TRAIL                    │
│                                              │
│ ✓ Send TradeIntent to client                 │
│ ✓ Log decision with full reasoning           │
│ ✓ Update state manager (history)             │
│ ✓ Record Prometheus metrics                  │
│ ✓ Complete audit trail                       │
└────────┬─────────────────────────────────────┘
         │
         ▼
┌──────────────────────────────────────────────┐
│           TradeIntent OUT (JSON)             │
│         Send to Phase 4: Risk Service        │
└──────────────────────────────────────────────┘

```

---

## 📊 Signal Decision Tree

```
                         FeatureData IN
                              │
                              ▼
                    ┌─────────────────┐
                    │  Valid Input?   │
                    └────┬────────┬───┘
                    YES  │        │  NO
                         ▼        └──→ NO_TRADE (Validation Error)
                         │
                    ┌────▼──────────────┐
                    │ Classify Regime   │
                    └────┬──────────┬───┘
        ┌───────────────┐ │ ┌──────┴──────────────┐
        │               │ │ │                     │
        ▼               ▼ ▼ ▼                     ▼
   TRENDING_UP   TRENDING_DOWN  RANGING   VOLATILE/LIQUIDITY
        │               │           │           │
        │               │           │       NO_TRADE ✗
        │               │           │  (Reject: Safety)
        │               │           │
        │               │        HOLD ✓
        │               │    (No trend)
        │               │
    ┌───▼────┐      ┌───▼────┐
    │ LONG    │      │ SHORT   │
    │ Entry?  │      │ Entry?  │
    └───┬────┘      └───┬────┘
        │                │
      Check 8           Check 8
      Conditions        Conditions
        │                │
    ┌───▼────────────────▼────┐
    │ Apply Safety Filters     │
    │ • Overtrading            │
    │ • Volatility             │
    │ • Cooldown               │
    │ • Regime Compatibility   │
    └───┬────────────────┬─────┘
        │                │
    PASS│                │FAIL
        ▼                ▼
    LONG/SHORT      NO_TRADE
    Signal ✓        + Reason ✗
```

---

## 📈 Example: Bullish Market Signal Generation

```
Input Features (Bullish Market):
┌────────────────────────────────────────────┐
│ Price: 50,300 BTC/USD                      │
│ SMA50: 50,123  |  SMA200: 49,856            │
│ EMA20: 50,234                               │
│ ADX: 28.5 (Trending)                        │
│ RSI14: 55.2 (Optimal)                       │
│ MACD: +145.5 (Bullish)                      │
│ ATR14: 250.75 (Normal)                      │
│ Volume: 1.25x average (Good)                │
└────────────────────────────────────────────┘

Processing Steps:
1. Validation      ✅ All data valid
2. Regime          ✅ TRENDING_UP (ADX=28.5 > 25)
3. Entry Checks    ✅ 8/8 conditions met
   • Price > SMA200 ✅
   • SMA50 > SMA200 ✅
   • Price > SMA50 ✅
   • ADX > 25 ✅
   • MACD positive ✅
   • RSI in range ✅
   • Volume good ✅
   • Within BBands ✅
4. Signal Strength ✅ 0.78 (5 factors: 1.0)
5. Confidence      ✅ 0.82 (All factors favorable)
6. Safety Filters  ✅ All pass
7. Build Response  ✅ TradeIntent ready

Output Signal:
┌────────────────────────────────────────────┐
│ Signal Type:    LONG ✓                      │
│ Confidence:     82% (High)                  │
│ Regime:         TRENDING_UP                 │
│ Processing:     23ms (Fast)                 │
│ Filters Passed: YES ✓                       │
│                                             │
│ Entry Reasons:                              │
│ • Price above SMA50 & SMA200                │
│ • ADX > 25 (Trending)                       │
│ • MACD bullish                              │
│ • RSI in optimal range                      │
│ • Volume above average                      │
│                                             │
│ Suggested Entry: 50,300                     │
│ Stop Loss: 49,980 (-520 pips)               │
│ Take Profit: 51,300 (+1,000 pips)           │
│ Risk/Reward: 1 : 1.92 (Good)                │
│ Max Hold: 4 hours                           │
└────────────────────────────────────────────┘
```

---

## 🚀 Endpoints Summary

```
GET  /health               → {"status": "healthy"}
GET  /healthz              → {"ok": true}
GET  /api/v1/signal/status → {"status": "healthy", "version": "..."}
POST /api/v1/signal/generate → TradeIntent (signal response)

GET  /docs                 → Interactive Swagger UI
GET  /redoc                → ReDoc Documentation
GET  /openapi.json         → OpenAPI Schema
GET  /metrics              → Prometheus Metrics
```

---

## 📊 Metrics Tracked

```
Prometheus Metrics:

strategy_signals_generated_total
  └─ Labels: signal_type, symbol
  └─ Counts: LONG, SHORT, HOLD, NO_TRADE

strategy_signal_processing_seconds
  └─ Histogram: Processing time distribution
  └─ Labels: symbol

strategy_filter_rejections_total
  └─ Labels: filter_type, symbol
  └─ Types: overtrading, volatility, cooldown, regime, quality
```

---

## ✨ Key Characteristics

| Aspect | Detail |
|--------|--------|
| **Speed** | <50ms per signal |
| **Deterministic** | Same input = Same output |
| **Safe** | 5 layers of safety filters |
| **Auditable** | Full decision reasoning logged |
| **Scalable** | Handles multiple symbols |
| **Observable** | Prometheus + Structured logging |
| **Confidence** | 0.0-1.0 with multiple factors |
| **Regime-Aware** | Adapts to market conditions |

---

