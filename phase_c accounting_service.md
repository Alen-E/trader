Implement a Trading Allocation subsystem.

Rules:
- User wallet balance != trading balance
- Allocations are explicit
- Trading losses cannot exceed allocation

Implement:
- TradingAccount model
- AllocateFunds command
- ReleaseFunds command
- Allocation events
- Enforcement in risk engine

Events:
- TradingFundsAllocatedEvent
- TradingFundsReleasedEvent
