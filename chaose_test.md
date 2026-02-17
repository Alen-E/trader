
> **Role**: You are a senior reliability engineer building chaos testing for a mission-critical AI crypto trading platform handling real capital.

---

## 🎯 OBJECTIVE

Implement a **Chaos Test Runner** that injects controlled failures into a microservices-based trading system and verifies that **capital safety invariants are never violated**.

The chaos system must be:

* Deterministic
* Non-intrusive to production logic
* Test-environment only
* Fully observable
* Recoverable after failure

---

## 🏗️ SYSTEM CONTEXT

Existing services (already implemented):

* health_service (Phase 0)
* data_service (Phase 1)
* feature_service (Phase 2)
* strategy_service (Phase 3)
* risk_service (Phase 4)
* backtest_service (Phase 5)
* execution_service (Phase 6)
* portfolio_service (Phase 7)

Architecture:

* Docker-based microservices
* FastAPI
* Event-driven (HTTP + message events)
* Deterministic execution
* Risk-first enforcement
* No direct model-to-exchange access

---

## 📁 CREATE THIS MODULE

```
chaos/
├── runner.py                # Main chaos orchestrator
├── config.py                # Chaos configuration
├── scenarios/
│   ├── base.py              # ChaosScenario interface
│   ├── market_data.py       # Candle gaps, spikes
│   ├── strategy.py          # Strategy failures
│   ├── risk.py              # Risk service failures
│   ├── execution.py         # Partial fills, rejections
│   ├── infra.py             # Redis/Kafka outages
├── injectors/
│   ├── http_faults.py       # Delay, drop, corrupt HTTP
│   ├── data_faults.py       # Candle corruption
│   ├── time_faults.py       # Clock drift
├── invariants/
│   ├── capital.py           # Balance conservation
│   ├── risk.py              # Risk never bypassed
│   ├── idempotency.py       # No duplicate execution
│   ├── determinism.py       # Same input → same output
├── reports/
│   └── reporter.py          # JSON + console report
└── utils/
    └── logger.py
```

---

## 🔧 CORE REQUIREMENTS

### 1. ChaosScenario Interface

Create an abstract base class:

```python
class ChaosScenario(ABC):
    name: str
    description: str

    def inject(self) -> None:
        """Introduce failure"""

    def observe(self) -> dict:
        """Collect system metrics"""

    def validate_invariants(self) -> list[str]:
        """Return violated invariants"""

    def recover(self) -> None:
        """Restore system to safe state"""
```

---

### 2. Chaos Runner

Implement `ChaosRunner` that:

* Loads scenarios from config
* Runs them sequentially (not parallel)
* Enforces cooldown between scenarios
* Collects metrics and invariant violations
* Produces a final report

```python
runner.run()
```

---

### 3. Required Chaos Scenarios

Implement at least:

#### Market Data

* Candle gap injection
* Flash crash (±50%)
* Duplicate timestamps

#### Strategy

* Strategy crash
* Conflicting signals

#### Risk

* Risk service unavailable
* Risk misconfiguration (zero limits)

#### Execution

* Partial fills
* Duplicate fill events

#### Infrastructure

* Redis down
* Kafka delay
* Service restart mid-trade

---

### 4. Invariants (Must Never Break)

Implement invariant checks:

* Capital conservation
* No trade without risk approval
* No duplicate execution
* No negative balances
* Deterministic outputs
* Fail-safe behavior (HOLD on error)

If ANY invariant fails:

* Mark scenario as FAILED
* Log CRITICAL error
* Stop remaining chaos runs

---

### 5. Observability

Add:

* Structured logging
* Execution time measurement
* Pre/post state snapshots
* JSON report per scenario

Example report:

```json
{
  "scenario": "risk_service_down",
  "status": "PASSED",
  "trades_executed": 0,
  "violations": [],
  "recovery_time_ms": 120
}
```

---

### 6. Safety Constraints (VERY IMPORTANT)

* NEVER modify production code
* All chaos injection must use:

  * Environment flags
  * Mock adapters
  * Dependency inversion
* Chaos must be disabled by default
* Explicit `CHAOS_MODE=true` required

---

### 7. CLI Interface

Provide CLI:

```bash
python chaos/runner.py --scenario risk_service_down
python chaos/runner.py --all
```

Options:

* `--dry-run`
* `--fail-fast`
* `--report=json`

---

### 8. Code Quality

* Python 3.11+
* Type hints everywhere
* Google-style docstrings
* PEP8 compliance
* No global state
* Deterministic randomness (seeded)

---

## 🧠 DESIGN PRINCIPLES

* Chaos reveals weakness, never hides it
* Risk is always upstream of execution
* Errors → HOLD → STOP
* Capital safety > uptime
* Recovery must be provable

---

## ✅ EXPECTED RESULT

After implementation:

* Chaos tests can safely break the system
* No capital loss possible
* Risk invariants never violated
* System always recovers to a safe state
* Reports are audit-ready

---

**Now implement this Chaos Test Runner in production-grade Python code.**

