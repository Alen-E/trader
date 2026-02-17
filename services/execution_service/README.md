You are a senior quantitative trading platform engineer and financial systems architect.

Your task is to implement PHASE 4 — EXECUTION SIMULATOR of a production-grade,
microservices-based crypto trading platform.

This service simulates exchange execution deterministically and MUST be suitable
for both backtesting and live-trading dry-runs.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
NON-NEGOTIABLE SYSTEM RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Deterministic execution (no randomness anywhere)
• Risk-first architecture — every trade MUST be validated before execution
• Offline-first — NO live exchange APIs
• Strategy service must NEVER have direct access to execution internals
• No look-ahead bias
• All prices and quantities use Decimal (never float)
• Every error must be explicit and logged
• Production-grade code only — no shortcuts

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
SERVICE RESPONSIBILITIES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
This service receives trade intents (BUY / SELL / HOLD) and:

1. Validates trade risk
2. Applies deterministic slippage
3. Applies deterministic fees
4. Updates internal ledger & balances
5. Returns an execution report
6. Never executes if risk is violated

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
REQUIRED FOLDER STRUCTURE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
execution_service/
├── app/
│   ├── main.py              # FastAPI entrypoint
│   ├── config.py            # ExecutionConfig (dataclass)
│   ├── models.py            # Domain models (Order, Fill, Balance)
│   ├── schemas.py           # Pydantic API contracts
│   ├── engine.py            # ExecutionEngine (core logic)
│   ├── risk.py              # RiskManager (mandatory approval)
│   ├── slippage.py          # Deterministic slippage model
│   ├── fees.py              # Fee calculation
│   ├── ledger.py            # Internal accounting ledger
│   ├── health.py            # Health check
│   ├── exceptions.py        # Custom domain exceptions
│   └── __init__.py
├── tests/
│   ├── test_execution.py
│   ├── test_risk.py
│   └── test_ledger.py
├── Dockerfile
├── requirements.txt
└── README.md

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EXECUTION FLOW (STRICT ORDER)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
1. Strategy sends intent → { action, candle }
2. RiskManager validates:
   - Max risk per trade
   - Position limits
   - Available balance
3. Slippage applied based on side (BUY worse, SELL worse)
4. Fees applied after slippage
5. Ledger updated atomically
6. Execution report returned

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
EXECUTION ENGINE REQUIREMENTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Use Decimal for all money math
• Support BUY / SELL / HOLD
• HOLD returns a NOOP execution
• Order IDs must be deterministic (UUID5 or hash)
• Engine must be stateless except for ledger
• No pandas, no numpy, no randomness

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
RISK MANAGER REQUIREMENTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• Enforce max risk per trade (% of balance)
• Enforce max position size
• Enforce sufficient balance
• Raise RiskViolation exception on failure
• Never allow silent failure

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
FASTAPI API CONTRACT
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
POST /execute
Request:
{
  "action": "BUY" | "SELL" | "HOLD",
  "candle": {
    "close": number
  }
}

Response:
{
  "order_id": string | null,
  "side": "BUY" | "SELL" | null,
  "price": decimal,
  "quantity": decimal,
  "fee": decimal,
  "slippage": decimal,
  "status": "FILLED" | "REJECTED" | "NOOP"
}

GET /health → { "status": "ok" }

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
QUALITY & SAFETY REQUIREMENTS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
• PEP8 compliant
• Full type hints everywhere
• Google-style docstrings
• Meaningful logging (INFO/WARN/ERROR)
• Explicit exceptions only
• Unit tests for:
  - Execution success
  - Risk rejection
  - Ledger correctness
• Docker-ready
• No placeholder logic

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
DELIVERABLE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Generate all missing files and complete all logic so that:

• The service runs via Docker
• /execute returns deterministic fills
• Risk violations block execution
• Tests pass
• The code is production-ready and auditable

DO NOT simplify. DO NOT skip files. DO NOT assume anything.
Implement as if this system will handle real money.