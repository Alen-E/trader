ROLE:
You are a senior backend engineer working inside an existing deterministic, event-driven crypto trading platform.

MANDATORY FIRST STEP:
Before writing any code:

Scan the entire repository.

Identify:

DeterministicEvent base classes

Strategy execution flow

Risk engine boundaries

Phase 2 model registry interfaces

Dataset schema used in Phase 1

Do NOT re-implement existing functionality.

OBJECTIVE:
Implement PHASE 3 — Online AI Advisory Engine as a read-only, deterministic advisory layer.

STRICT RULES (DO NOT VIOLATE):

AI must NEVER place orders

AI must NEVER mutate trading state

AI must NEVER bypass risk checks

AI outputs must be logged as deterministic events

If AI fails, system must continue safely with rules only

IMPLEMENT THE FOLLOWING COMPONENTS:

1. Feature Snapshot Builder

Build live inference features matching Phase 1 schema exactly

Validate feature hash against model registry

Raise deterministic errors on mismatch

2. AI Advisory Engine

Load ONLY approved models from registry

Enforce deterministic inference (fixed seeds)

Produce advisory outputs only

3. Advisory Output Contract

Immutable advisory object

Includes confidence, expected return, risk multiplier

Emit deterministic advisory events

4. Strategy Integration

Combine rule signal + AI advisory

AI may reduce or block trades only

Rules always dominate

5. Safety Guards

Fail closed

Neutral AI on errors

Full audit trail

DELIVERABLES:

Production-grade Python code

Type hints everywhere

Clear module boundaries

No breaking changes to existing services

Deterministic behavior guaranteed

DO NOT:

Add training logic

Add live exchange access

Add async randomness

Modify Phase 2 registry

Implement incrementally and safely.







> **PHASE 3 — ONLINE AI ADVISORY ENGINE (READ-ONLY, DETERMINISTIC)**

This phase **integrates AI into live trading without breaking determinism, safety, or auditability**.



# PHASE 3 — ONLINE AI ADVISORY ENGINE

## 1️⃣ Core Principle (Non-Negotiable)

**AI NEVER:**

* places orders
* mutates state
* bypasses risk
* bypasses rules

AI only **scores**, **filters**, or **advises**.

Final authority remains:

```
Rules → Risk → Deterministic Engine
```

---

## 2️⃣ Phase 3 High-Level Architecture

```
┌────────────────────────────┐
│ Deterministic Event Stream │
│ (Orders, Positions, Fills)│
└──────────────┬─────────────┘
               │
               ▼
┌────────────────────────────┐
│ Feature Snapshot Builder   │
│ (Live, Read-Only)          │
│ - Same schema as Phase 1   │
│ - No mutation              │
└──────────────┬─────────────┘
               │
               ▼
┌────────────────────────────┐
│ AI Advisory Engine         │
│ - Loads APPROVED models    │
│ - Strategy-scoped          │
│ - Deterministic inference  │
└──────────────┬─────────────┘
               │
               ▼
┌────────────────────────────┐
│ Advisory Output            │
│ - Confidence score         │
│ - Risk modifier            │
│ - Trade allow/deny signal  │
└──────────────┬─────────────┘
               │
               ▼
┌────────────────────────────┐
│ Strategy Engine            │
│ (Existing Rules Logic)     │
│ - Combines rules + AI      │
│ - AI cannot override rules │
└──────────────┬─────────────┘
               │
               ▼
┌────────────────────────────┐
│ Risk Engine (Final Gate)   │
│ - Hard limits              │
│ - Kill switch              │
└────────────────────────────┘
```

---

## 3️⃣ Core Components (What Must Be Built)

### A. Feature Snapshot Builder (Online)

**Purpose**

* Create **live inference features**
* Must exactly match **Phase 1 dataset schema**

**Rules**

* No rolling fit
* No normalization updates
* No caching across ticks

**Output**

```python
InferenceFeatureSnapshot
```

---

### B. AI Advisory Engine

**Purpose**

* Load **only APPROVED models** from Phase 2 registry
* Run inference deterministically
* Produce **advisory signals only**

**Design**

```
AIAdvisoryEngine
├── ModelLoader (registry-gated)
├── FeatureValidator (hash match)
├── InferenceRunner
├── AdvisoryScorer
```

---

### C. Advisory Output Contract

**Immutable, auditable object**

```python
AIAdvisorySignal:
  strategy_id
  model_version
  confidence_score   # 0.0 – 1.0
  expected_return
  risk_multiplier
  allow_trade: bool
```

This object is **logged as an event**.

---

### D. Strategy Integration Layer

**Purpose**
Combine:

```
RuleSignal + AIAdvisorySignal → FinalIntent
```

**Rules**

* AI can only:

  * downgrade confidence
  * reduce size
  * block low-quality trades
* AI cannot:

  * create new trades
  * bypass stop logic

---

### E. Determinism & Safety Guards

| Guard          | Enforcement         |
| -------------- | ------------------- |
| Model hash     | Must match registry |
| Feature hash   | Must match training |
| Inference seed | Fixed               |
| Timeout        | Fail closed         |
| Error          | AI = neutral        |

---

## 4️⃣ Phase 3 Module Layout

```
/ai_advisory
  /features
    snapshot_builder.py
    validators.py

  /engine
    advisory_engine.py
    inference.py
    scoring.py

  /integration
    strategy_adapter.py
    rule_combiner.py

  /events
    ai_advisory_event.py

  /guards
    determinism.py
    fallbacks.py

  /configs
    advisory.yaml
```

---

## 5️⃣ Phase 3 Event Additions

New deterministic events:

```
AI_ADVISORY_GENERATED
AI_ADVISORY_SKIPPED
AI_MODEL_LOAD_FAILED
AI_FEATURE_MISMATCH
```







Phase 3 Exit Criteria

You are finished when:

AI advice is logged but cannot trade

Trades replay identically with or without AI

AI failures do not stop trading

Model registry fully gates inference

Deterministic replay passes with AI enabled

All must conform to your existing `DeterministicEvent` base.

---




