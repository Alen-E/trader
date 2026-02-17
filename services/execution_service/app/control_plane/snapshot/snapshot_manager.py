"""Snapshot system for deterministic recovery.

Snapshots capture complete system state at specific points.
Can be:
- Persisted to disk
- Hashed for verification
- Restored to recover after crashes
"""

import hashlib
import json
import logging
from dataclasses import dataclass, asdict
from datetime import datetime
from decimal import Decimal
from typing import Dict, Any, Optional
from uuid import uuid4

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SystemSnapshot:
    """Immutable system snapshot.
    
    Captures complete state at a point in time for recovery.
    """
    
    snapshot_id: str
    sequence_number: int
    timestamp: datetime
    ledger_state: Dict[str, Any]
    positions: Dict[str, Any]
    open_orders: Dict[str, Any]
    balances: Dict[str, Decimal]
    risk_state: Dict[str, Any]
    strategy_state: Dict[str, Any]
    snapshot_hash: str
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert snapshot to dictionary for serialization."""
        # Convert Decimal to string for JSON serialization
        def convert_decimals(obj):
            if isinstance(obj, Decimal):
                return str(obj)
            elif isinstance(obj, dict):
                return {k: convert_decimals(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_decimals(item) for item in obj]
            return obj
        
        data = {
            "snapshot_id": self.snapshot_id,
            "sequence_number": self.sequence_number,
            "timestamp": self.timestamp.isoformat(),
            "ledger_state": convert_decimals(self.ledger_state),
            "positions": convert_decimals(self.positions),
            "open_orders": convert_decimals(self.open_orders),
            "balances": convert_decimals(self.balances),
            "risk_state": convert_decimals(self.risk_state),
            "strategy_state": convert_decimals(self.strategy_state),
            "snapshot_hash": self.snapshot_hash
        }
        return data
    
    def to_json(self) -> str:
        """Convert to canonical JSON for hashing."""
        data = self.to_dict()
        return json.dumps(data, sort_keys=True, separators=(',', ':'))
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'SystemSnapshot':
        """Reconstruct snapshot from dictionary."""
        # Convert string amounts back to Decimal
        def convert_amounts(obj):
            if isinstance(obj, str) and obj.replace('.', '').isdigit():
                return Decimal(obj)
            elif isinstance(obj, dict):
                return {k: convert_amounts(v) for k, v in obj.items()}
            elif isinstance(obj, list):
                return [convert_amounts(item) for item in obj]
            return obj
        
        return cls(
            snapshot_id=data["snapshot_id"],
            sequence_number=data["sequence_number"],
            timestamp=datetime.fromisoformat(data["timestamp"]),
            ledger_state=convert_amounts(data["ledger_state"]),
            positions=convert_amounts(data["positions"]),
            open_orders=convert_amounts(data["open_orders"]),
            balances=convert_amounts(data["balances"]),
            risk_state=convert_amounts(data["risk_state"]),
            strategy_state=convert_amounts(data["strategy_state"]),
            snapshot_hash=data["snapshot_hash"]
        )


class SnapshotHasher:
    """Compute deterministic hashes for snapshots."""
    
    @staticmethod
    def hash_snapshot(snapshot: SystemSnapshot) -> str:
        """Compute SHA256 hash of snapshot.
        
        Hash includes all state except the hash itself.
        """
        # Create hashable representation (exclude snapshot_hash)
        hashable_data = {
            "snapshot_id": snapshot.snapshot_id,
            "sequence_number": snapshot.sequence_number,
            "timestamp": snapshot.timestamp.isoformat(),
            "ledger_state": str(snapshot.ledger_state),
            "positions": str(snapshot.positions),
            "open_orders": str(snapshot.open_orders),
            "balances": str(snapshot.balances),
            "risk_state": str(snapshot.risk_state),
            "strategy_state": str(snapshot.strategy_state)
        }
        
        json_str = json.dumps(hashable_data, sort_keys=True, separators=(',', ':'))
        return hashlib.sha256(json_str.encode()).hexdigest()
    
    @staticmethod
    def verify_snapshot_hash(snapshot: SystemSnapshot) -> bool:
        """Verify snapshot hash is correct.
        
        Returns:
            True if hash matches computed hash
        """
        computed_hash = SnapshotHasher.hash_snapshot(snapshot)
        return computed_hash == snapshot.snapshot_hash


class SnapshotManager:
    """Manages snapshot creation, storage, and restoration."""
    
    def __init__(self, storage_path: str = "/tmp/snapshots"):
        """Initialize snapshot manager.
        
        Args:
            storage_path: Directory for storing snapshots
        """
        self.storage_path = storage_path
        self.snapshots: Dict[str, SystemSnapshot] = {}
        self.latest_snapshot: Optional[SystemSnapshot] = None
    
    def create_snapshot(self,
                       sequence_number: int,
                       ledger_state: Dict[str, Any],
                       positions: Dict[str, Any],
                       open_orders: Dict[str, Any],
                       balances: Dict[str, Decimal],
                       risk_state: Dict[str, Any],
                       strategy_state: Dict[str, Any]) -> SystemSnapshot:
        """Create a new system snapshot.
        
        Args:
            sequence_number: Current sequence number
            ledger_state: Complete ledger state
            positions: Current positions
            open_orders: Open orders
            balances: Asset and cash balances
            risk_state: Risk tracking state
            strategy_state: Strategy internal state
        
        Returns:
            New SystemSnapshot
        """
        snapshot_id = str(uuid4())
        timestamp = datetime.utcnow()
        
        # Create snapshot without hash first
        snapshot_no_hash = SystemSnapshot(
            snapshot_id=snapshot_id,
            sequence_number=sequence_number,
            timestamp=timestamp,
            ledger_state=ledger_state,
            positions=positions,
            open_orders=open_orders,
            balances=balances,
            risk_state=risk_state,
            strategy_state=strategy_state,
            snapshot_hash=""  # Will be computed next
        )
        
        # Compute hash
        computed_hash = SnapshotHasher.hash_snapshot(snapshot_no_hash)
        
        # Create final snapshot with hash
        snapshot = SystemSnapshot(
            snapshot_id=snapshot_id,
            sequence_number=sequence_number,
            timestamp=timestamp,
            ledger_state=ledger_state,
            positions=positions,
            open_orders=open_orders,
            balances=balances,
            risk_state=risk_state,
            strategy_state=strategy_state,
            snapshot_hash=computed_hash
        )
        
        # Verify hash
        if not SnapshotHasher.verify_snapshot_hash(snapshot):
            logger.error("Created snapshot has invalid hash!")
            return None
        
        # Store
        self.snapshots[snapshot_id] = snapshot
        self.latest_snapshot = snapshot
        
        logger.info(f"Created snapshot {snapshot_id} at sequence {sequence_number}")
        return snapshot
    
    def get_latest_snapshot(self) -> Optional[SystemSnapshot]:
        """Get most recent snapshot.
        
        Returns:
            Latest SystemSnapshot or None
        """
        return self.latest_snapshot
    
    def get_snapshot_by_sequence(self, sequence_number: int) -> Optional[SystemSnapshot]:
        """Get snapshot at specific sequence.
        
        Returns:
            SystemSnapshot at or before sequence number
        """
        candidates = [s for s in self.snapshots.values()
                     if s.sequence_number <= sequence_number]
        
        if not candidates:
            return None
        
        return max(candidates, key=lambda s: s.sequence_number)
    
    def restore_from_snapshot(self, snapshot: SystemSnapshot) -> Dict[str, Any]:
        """Restore system state from snapshot.
        
        Args:
            snapshot: SystemSnapshot to restore from
        
        Returns:
            System state dictionary
        """
        # Verify snapshot hash before restoring
        if not SnapshotHasher.verify_snapshot_hash(snapshot):
            logger.critical("Snapshot hash verification failed!")
            raise ValueError("Snapshot hash mismatch - data corruption detected")
        
        logger.info(f"Restoring from snapshot {snapshot.snapshot_id}")
        
        return {
            "sequence_number": snapshot.sequence_number,
            "timestamp": snapshot.timestamp,
            "ledger_state": snapshot.ledger_state,
            "positions": snapshot.positions,
            "open_orders": snapshot.open_orders,
            "balances": snapshot.balances,
            "risk_state": snapshot.risk_state,
            "strategy_state": snapshot.strategy_state
        }
    
    def get_snapshot_stats(self) -> dict:
        """Get snapshot manager statistics."""
        return {
            "total_snapshots": len(self.snapshots),
            "latest_snapshot_id": self.latest_snapshot.snapshot_id if self.latest_snapshot else None,
            "latest_snapshot_sequence": self.latest_snapshot.sequence_number if self.latest_snapshot else None
        }
