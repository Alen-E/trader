"""
Event Store Integration with AI Trading System Example.
Shows how to integrate event persistence into trading workflows.
"""

import asyncio
from datetime import datetime, timedelta
from uuid import uuid4
from typing import Dict, List, Any

from event_store import (
    DomainEvent,
    EventType,
    EventQuery,
    EventStore,
)
from event_store_repository import PostgresEventStore


class TradingEventCapture:
    """Captures trading events into the event store."""
    
    def __init__(self, store: EventStore):
        self.store = store
    
    async def capture_market_tick(
        self,
        symbol: str,
        price: float,
        volume: int,
        bid: float,
        ask: float,
        timestamp: datetime = None,
    ) -> DomainEvent:
        """Capture market data tick event."""
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        event = DomainEvent(
            event_id=uuid4(),
            event_type=EventType.MARKET_DATA,
            aggregate_id=symbol,
            timestamp=timestamp,
            data={
                "price": price,
                "volume": volume,
                "bid": bid,
                "ask": ask,
            },
            metadata={
                "source": "market_feed",
                "captured_at": datetime.utcnow().isoformat(),
            }
        )
        
        await self.store.append_event(event)
        return event
    
    async def capture_indicator_snapshot(
        self,
        symbol: str,
        indicators: Dict[str, float],
        timestamp: datetime = None,
    ) -> DomainEvent:
        """Capture indicator calculation snapshot."""
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        event = DomainEvent(
            event_id=uuid4(),
            event_type=EventType.INDICATOR_SNAPSHOT,
            aggregate_id=symbol,
            timestamp=timestamp,
            data=indicators,
            metadata={
                "computed_at": datetime.utcnow().isoformat(),
            }
        )
        
        await self.store.append_event(event)
        return event
    
    async def capture_strategy_signal(
        self,
        symbol: str,
        signal_type: str,
        confidence: float,
        reasoning: Dict[str, Any],
        timestamp: datetime = None,
    ) -> DomainEvent:
        """Capture strategy-generated signal."""
        if timestamp is None:
            timestamp = datetime.utcnow()
        
        event = DomainEvent(
            event_id=uuid4(),
            event_type=EventType.STRATEGY_SIGNAL,
            aggregate_id=symbol,
            timestamp=timestamp,
            data={
                "signal": signal_type,
                "confidence": confidence,
                "reasoning": reasoning,
            },
            metadata={
                "strategy": "mean_reversion_v1",
                "signal_id": str(uuid4()),
            }
        )
        
        await self.store.append_event(event)
        return event
    
    async def capture_order_created(
        self,
        order_id: str,
        symbol: str,
        quantity: int,
        price: float,
        side: str,
        order_type: str,
    ) -> DomainEvent:
        """Capture order creation event."""
        event = DomainEvent(
            event_id=uuid4(),
            event_type=EventType.ORDER_CREATED,
            aggregate_id=order_id,
            timestamp=datetime.utcnow(),
            data={
                "symbol": symbol,
                "quantity": quantity,
                "price": price,
                "side": side,
                "order_type": order_type,
                "status": "created",
            },
            metadata={
                "exchange": "simulated",
            }
        )
        
        await self.store.append_event(event)
        return event
    
    async def capture_order_fill(
        self,
        order_id: str,
        filled_quantity: int,
        filled_price: float,
        fill_id: str,
        is_partial: bool,
    ) -> DomainEvent:
        """Capture order fill event."""
        event = DomainEvent(
            event_id=uuid4(),
            event_type=EventType.ORDER_FILLED,
            aggregate_id=order_id,
            timestamp=datetime.utcnow(),
            data={
                "filled_quantity": filled_quantity,
                "filled_price": filled_price,
                "fill_id": fill_id,
                "status": "partially_filled" if is_partial else "filled",
            },
            metadata={
                "exchange": "simulated",
            }
        )
        
        await self.store.append_event(event)
        return event
    
    async def capture_execution(
        self,
        order_id: str,
        symbol: str,
        quantity: int,
        price: float,
        pnl: float,
    ) -> DomainEvent:
        """Capture execution event."""
        event = DomainEvent(
            event_id=uuid4(),
            event_type=EventType.EXECUTION,
            aggregate_id=order_id,
            timestamp=datetime.utcnow(),
            data={
                "symbol": symbol,
                "quantity": quantity,
                "price": price,
                "pnl": pnl,
            },
            metadata={
                "execution_id": str(uuid4()),
            }
        )
        
        await self.store.append_event(event)
        return event


class TradingEventRecovery:
    """Recovers trading state from event store."""
    
    def __init__(self, store: EventStore):
        self.store = store
    
    async def get_symbol_history(
        self,
        symbol: str,
        start_time: datetime = None,
        end_time: datetime = None,
    ) -> Dict[str, Any]:
        """Get complete trading history for a symbol."""
        query = EventQuery(
            aggregate_id=symbol,
            start_time=start_time,
            end_time=end_time,
            limit=100000,
        )
        
        events = await self.store.get_events(query)
        
        return {
            "symbol": symbol,
            "event_count": len(events),
            "start_time": events[0].timestamp if events else None,
            "end_time": events[-1].timestamp if events else None,
            "events": events,
        }
    
    async def reconstruct_order_state(self, order_id: str) -> Dict[str, Any]:
        """Reconstruct complete order state from events."""
        events = await self.store.replay_events(order_id)
        
        state = {
            "order_id": order_id,
            "symbol": None,
            "quantity": 0,
            "filled": 0,
            "remaining": 0,
            "price": 0,
            "side": None,
            "order_type": None,
            "status": "unknown",
            "fills": [],
            "pnl": 0,
            "created_at": None,
            "completed_at": None,
        }
        
        for event in events:
            if event.event_type == EventType.ORDER_CREATED:
                state.update(event.data)
                state["created_at"] = event.timestamp
                state["remaining"] = event.data["quantity"]
            
            elif event.event_type == EventType.ORDER_FILLED:
                filled_qty = event.data.get("filled_quantity", 0)
                state["filled"] += filled_qty
                state["remaining"] -= filled_qty
                state["status"] = event.data.get("status")
                state["fills"].append({
                    "timestamp": event.timestamp,
                    "quantity": filled_qty,
                    "price": event.data.get("filled_price"),
                })
            
            elif event.event_type == EventType.EXECUTION:
                state["pnl"] = event.data.get("pnl", 0)
                state["completed_at"] = event.timestamp
        
        return state
    
    async def get_recent_signals(self, limit: int = 1000) -> List[DomainEvent]:
        """Get recent strategy signals."""
        return await self.store.get_events_by_type(
            EventType.STRATEGY_SIGNAL,
            limit=limit,
        )
    
    async def get_symbol_market_data(
        self,
        symbol: str,
        lookback_minutes: int = 60,
    ) -> List[DomainEvent]:
        """Get recent market data for symbol."""
        start_time = datetime.utcnow() - timedelta(minutes=lookback_minutes)
        
        query = EventQuery(
            aggregate_id=symbol,
            event_type=EventType.MARKET_DATA,
            start_time=start_time,
            limit=10000,
        )
        
        return await self.store.get_events(query)


class TradingAnalytics:
    """Analytical queries over event store."""
    
    def __init__(self, store: EventStore):
        self.store = store
    
    async def get_system_event_summary(self) -> Dict[str, int]:
        """Get system-wide event counts by type."""
        summary = {}
        
        for event_type in EventType:
            count = len(
                await self.store.get_events_by_type(event_type, limit=1)
            )
            summary[event_type.value] = count
        
        return summary
    
    async def get_symbol_event_counts(self, symbols: List[str]) -> Dict[str, int]:
        """Get event counts for each symbol."""
        counts = {}
        
        for symbol in symbols:
            count = await self.store.get_event_count(symbol)
            counts[symbol] = count
        
        return counts
    
    async def get_signals_by_confidence(
        self,
        min_confidence: float = 0.7,
    ) -> List[DomainEvent]:
        """Get signals above confidence threshold."""
        recent_signals = await self.store.get_events_by_type(
            EventType.STRATEGY_SIGNAL,
            limit=10000,
        )
        
        return [
            s for s in recent_signals
            if s.data.get("confidence", 0) >= min_confidence
        ]


# EXAMPLE USAGE

async def example_trading_workflow():
    """Example trading workflow using event store."""
    
    # Initialize event store
    store = PostgresEventStore(
        host="localhost",
        port=5432,
        user="postgres",
        password="postgres",
        database="event_store",
    )
    
    try:
        await store.connect()
        
        # Create helper objects
        event_capture = TradingEventCapture(store)
        event_recovery = TradingEventRecovery(store)
        analytics = TradingAnalytics(store)
        
        # 1. Capture market data
        print("Capturing market data...")
        await event_capture.capture_market_tick(
            symbol="AAPL",
            price=150.50,
            volume=1000000,
            bid=150.40,
            ask=150.60,
        )
        
        # 2. Capture indicator snapshot
        print("Capturing indicator snapshot...")
        await event_capture.capture_indicator_snapshot(
            symbol="AAPL",
            indicators={
                "rsi": 65.0,
                "macd": 0.45,
                "bollinger_upper": 155.0,
                "bollinger_lower": 145.0,
            },
        )
        
        # 3. Generate and capture signal
        print("Capturing strategy signal...")
        await event_capture.capture_strategy_signal(
            symbol="AAPL",
            signal_type="BUY",
            confidence=0.85,
            reasoning={
                "rsi_oversold": False,
                "price_above_ma": True,
                "trend": "uptrend",
            },
        )
        
        # 4. Create order
        print("Capturing order creation...")
        await event_capture.capture_order_created(
            order_id="ORD-001",
            symbol="AAPL",
            quantity=100,
            price=150.50,
            side="BUY",
            order_type="LIMIT",
        )
        
        # 5. Partial fill
        print("Capturing partial fill...")
        await event_capture.capture_order_fill(
            order_id="ORD-001",
            filled_quantity=50,
            filled_price=150.45,
            fill_id="FILL-001",
            is_partial=True,
        )
        
        # 6. Complete fill
        print("Capturing complete fill...")
        await event_capture.capture_order_fill(
            order_id="ORD-001",
            filled_quantity=50,
            filled_price=150.48,
            fill_id="FILL-002",
            is_partial=False,
        )
        
        # 7. Execution
        print("Capturing execution...")
        await event_capture.capture_execution(
            order_id="ORD-001",
            symbol="AAPL",
            quantity=100,
            price=150.465,
            pnl=46.50,  # Profit
        )
        
        # 8. Recovery - reconstruct order state
        print("\nRecovering order state...")
        order_state = await event_recovery.reconstruct_order_state("ORD-001")
        print(f"Order State: {order_state}")
        
        # 9. Get symbol history
        print("\nGetting symbol history...")
        symbol_history = await event_recovery.get_symbol_history("AAPL")
        print(f"Symbol History: {symbol_history['event_count']} events")
        
        # 10. Analytics
        print("\nRunning analytics...")
        summary = await analytics.get_system_event_summary()
        print(f"Event Summary: {summary}")
        
        # 11. Check health
        print("\nHealth check...")
        healthy = await store.health_check()
        print(f"Store healthy: {healthy}")
        
    finally:
        await store.close()


if __name__ == "__main__":
    print("Event Store Integration Example")
    print("=" * 50)
    print("\nNote: Requires PostgreSQL running locally")
    print("Uncomment the line below to run the example:\n")
    print("asyncio.run(example_trading_workflow())")
    
    # Uncomment to run:
    # asyncio.run(example_trading_workflow())
