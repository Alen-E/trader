
 **ROLE**
You are a **Senior Quant Engineer + Data Engineer + senior backend engineer** building a deterministic, event-driven AI dataset

Implement a production-grade event persistence layer for an event-driven trading system.

MODULE LOCATION
services/
  ai_dataset/
    schema/
      base.py
      market_features.py
      position_features.py
      risk_features.py
      execution_features.py
      reward_schema.py
      labels.py
      dataset_row.py
      version.py

Requirements:
- Persist all domain events (market data, indicator snapshots, strategy signals, orders, executions)
- Use append-only storage
- Events must be replayable deterministically
- Support time-based and symbol-based queries
- Schema must be versioned
- Include migration strategy
Implement:
- EventStore interface
- SQL schema (Postgres, use host: localhost, database-name:czarTrade, password:TELnet@123#)
- Repository layer
- Unit tests for replay consistency

- run and test it. then


