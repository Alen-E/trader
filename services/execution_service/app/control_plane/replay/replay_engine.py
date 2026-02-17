"""Deterministic replay engine for system recovery.

Replays event stream to rebuild system state deterministically.
Used for:
- Restart recovery
- Snapshot validation
- Determinism checking
"""

import logging
from decimal import Decimal
from typing import List, Optional, Tuple
from datetime import datetime
import os

logger = logging.getLogger(__name__)


class ReplayContext:
    """Context that controls replay behavior.
    
    When REPLAY_MODE=true:
    - No external I/O
    - No network calls
    - No randomness
    - Deterministic only
    """
    
    def __init__(self, replay_mode: bool = False):
        """Initialize replay context.
        
        Args:
            replay_mode: If True, no external calls allowed
        """
        self.replay_mode = replay_mode or os.environ.get('REPLAY_MODE', 'false').lower() == 'true'
        self.events_replayed = 0
        self.start_time = datetime.utcnow()
    
    def is_replay_mode(self) -> bool:
        """Check if in replay mode."""
        return self.replay_mode
    
    def can_call_exchange(self) -> bool:
        """Check if exchange calls are allowed.
        
        Returns: False if in replay mode, True otherwise
        """
        return not self.replay_mode
    
    def can_call_network(self) -> bool:
        """Check if network calls are allowed.
        
        Returns: False if in replay mode, True otherwise
        """
        return not self.replay_mode
    
    def log_replay_event(self, event) -> None:
        """Log that an event was replayed."""
        self.events_replayed += 1
        if self.events_replayed % 100 == 0:
            logger.info(f"Replayed {self.events_replayed} events")
    
    def get_stats(self) -> dict:
        """Get replay statistics."""
        elapsed = (datetime.utcnow() - self.start_time).total_seconds()
        return {
            "replay_mode": self.replay_mode,
            "events_replayed": self.events_replayed,
            "elapsed_seconds": elapsed,
            "events_per_second": self.events_replayed / max(elapsed, 0.001)
        }


class DeterminismValidator:
    """Validates that replay produces identical results.
    
    Compares state before and after replay.
    Mismatch triggers CRITICAL alert and halt.
    """
    
    def __init__(self):
        """Initialize validator."""
        self.last_validated_state_hash = None
        self.validation_errors = []
    
    def validate_state_hash(self,
                           expected_hash: str,
                           actual_hash: str) -> Tuple[bool, Optional[str]]:
        """Validate state hash matches expected.
        
        Args:
            expected_hash: Hash of expected state
            actual_hash: Hash of actual state
        
        Returns:
            (is_valid, error_message)
        """
        if expected_hash == actual_hash:
            self.last_validated_state_hash = expected_hash
            return True, None
        else:
            error = f"State hash mismatch: expected {expected_hash}, got {actual_hash}"
            self.validation_errors.append(error)
            logger.critical(error)
            return False, error
    
    def validate_balance_consistency(self,
                                    expected_asset: Decimal,
                                    actual_asset: Decimal,
                                    expected_cash: Decimal,
                                    actual_cash: Decimal) -> Tuple[bool, List[str]]:
        """Validate balances match expected.
        
        Returns:
            (is_valid, error_messages)
        """
        errors = []
        
        if expected_asset != actual_asset:
            errors.append(f"Asset balance mismatch: expected {expected_asset}, got {actual_asset}")
        
        if expected_cash != actual_cash:
            errors.append(f"Cash balance mismatch: expected {expected_cash}, got {actual_cash}")
        
        if errors:
            self.validation_errors.extend(errors)
            for error in errors:
                logger.critical(error)
        
        return len(errors) == 0, errors
    
    def get_validation_errors(self) -> List[str]:
        """Get all validation errors."""
        return self.validation_errors


class ReplayEngine:
    """Deterministic replay engine.
    
    Replays event stream to rebuild state exactly as it was.
    """
    
    def __init__(self):
        """Initialize replay engine."""
        self.replay_context = ReplayContext()
        self.determinism_validator = DeterminismValidator()
        self.replayed_events = []
    
    def replay_events(self, events: List) -> Tuple[bool, dict]:
        """Replay sequence of events deterministically.
        
        Args:
            events: List of DeterministicEvent objects (must be in order)
        
        Returns:
            (success, final_state)
        """
        logger.info(f"Starting replay of {len(events)} events")
        
        state = self._initialize_state()
        
        for event in events:
            try:
                self._replay_single_event(event, state)
                self.replay_context.log_replay_event(event)
                self.replayed_events.append(event)
            except Exception as e:
                logger.critical(f"Error replaying event {event.event_id}: {e}")
                return False, state
        
        logger.info(f"Successfully replayed {len(events)} events")
        return True, state
    
    def _initialize_state(self) -> dict:
        """Initialize empty state for replay."""
        return {
            "ledger_entries": [],
            "open_orders": {},
            "positions": {},
            "balances": {
                "asset": Decimal("0"),
                "cash": Decimal("0")
            },
            "risk_state": {
                "exposure": Decimal("0"),
                "limits": {}
            },
            "strategy_state": {},
            "last_sequence": 0,
            "events_processed": 0
        }
    
    def _replay_single_event(self, event, state: dict) -> None:
        """Replay a single event and update state.
        
        Args:
            event: DeterministicEvent to replay
            state: Current system state (updated in place)
        """
        state["last_sequence"] = event.sequence
        state["events_processed"] += 1
        
        event_type = event.event_type.value
        
        if event_type == "FILL_RECEIVED":
            self._handle_fill_received(event, state)
        elif event_type == "LEDGER_ENTRY_CREATED":
            self._handle_ledger_entry(event, state)
        elif event_type == "BALANCE_UPDATED":
            self._handle_balance_update(event, state)
        elif event_type == "RISK_APPROVED":
            self._handle_risk_approved(event, state)
        elif event_type == "POSITION_OPENED":
            self._handle_position_opened(event, state)
        elif event_type == "POSITION_CLOSED":
            self._handle_position_closed(event, state)
        # Add handlers for other event types as needed
    
    def _handle_fill_received(self, event, state: dict) -> None:
        """Replay FillReceived event."""
        payload = event.payload
        order_id = payload["order_id"]
        fill_id = payload["fill_id"]
        
        # Record fill
        if order_id not in state["open_orders"]:
            state["open_orders"][order_id] = []
        
        state["open_orders"][order_id].append({
            "fill_id": fill_id,
            "quantity": Decimal(payload["quantity"]),
            "price": Decimal(payload["price"]),
            "fee": Decimal(payload["fee"]),
            "sequence": event.sequence
        })
    
    def _handle_ledger_entry(self, event, state: dict) -> None:
        """Replay LedgerEntryCreated event."""
        payload = event.payload
        
        state["ledger_entries"].append({
            "order_id": payload["order_id"],
            "fill_id": payload["fill_id"],
            "type": payload["entry_type"],
            "amount": Decimal(payload["amount"]),
            "sequence": event.sequence
        })
    
    def _handle_balance_update(self, event, state: dict) -> None:
        """Replay BalanceUpdated event."""
        payload = event.payload
        
        state["balances"]["asset"] = Decimal(payload["asset_balance"])
        state["balances"]["cash"] = Decimal(payload["cash_balance"])
    
    def _handle_risk_approved(self, event, state: dict) -> None:
        """Replay RiskApproved event."""
        payload = event.payload
        order_id = payload["order_id"]
        
        if "approved_orders" not in state:
            state["approved_orders"] = set()
        
        state["approved_orders"].add(order_id)
    
    def _handle_position_opened(self, event, state: dict) -> None:
        """Replay PositionOpened event."""
        payload = event.payload
        symbol = payload.get("symbol", "")
        
        state["positions"][symbol] = {
            "quantity": Decimal(payload.get("quantity", 0)),
            "avg_price": Decimal(payload.get("avg_price", 0))
        }
    
    def _handle_position_closed(self, event, state: dict) -> None:
        """Replay PositionClosed event."""
        payload = event.payload
        symbol = payload.get("symbol", "")
        
        if symbol in state["positions"]:
            del state["positions"][symbol]
    
    def get_replay_stats(self) -> dict:
        """Get replay statistics."""
        return {
            "context": self.replay_context.get_stats(),
            "events_replayed": len(self.replayed_events),
            "validation_errors": len(self.determinism_validator.validation_errors)
        }
