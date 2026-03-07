"""
Determinism Verifier

Ensures Phase 6 simulator produces identical results across runs.
"""

import logging
import hashlib
from typing import List, Dict, Optional, Any
from decimal import Decimal

from .models import SimulatedFill, SimulatorConfig, SimulationResult

logger = logging.getLogger(__name__)


class DeterminismVerifier:
    """
    Verifies determinism of simulator runs.
    
    Two identical runs should produce:
    - Same fills in same order
    - Same event sequence
    - Same final state
    """
    
    def __init__(self):
        self.run_hashes: Dict[str, str] = {}  # run_id -> hash
        self.event_sequences: Dict[str, List[Dict[str, Any]]] = {}  # run_id -> events
    
    def record_run(
        self,
        run_id: str,
        fills: List[SimulatedFill],
        balances: Dict[str, Decimal],
        config: SimulatorConfig,
    ) -> str:
        """
        Record a run's execution and compute determinism hash.
        
        Returns:
            Determinism hash for verification.
        """
        # Create deterministic event sequence
        events = []
        
        for i, fill in enumerate(fills):
            event = {
                "sequence": i,
                "timestamp": fill.timestamp.isoformat(),
                "order_id": fill.order_id,
                "symbol": fill.symbol,
                "side": fill.side,
                "quantity": str(fill.quantity),
                "price": str(fill.price),
                "fee": str(fill.fee),
                "match_status": fill.match_status.value,
            }
            events.append(event)
        
        # Add final balances
        balance_event = {
            "type": "final_balances",
            "values": {k: str(v) for k, v in balances.items()}
        }
        events.append(balance_event)
        
        # Store events
        self.event_sequences[run_id] = events
        
        # Compute hash
        run_hash = self._compute_hash(events, config)
        self.run_hashes[run_id] = run_hash
        
        logger.info(f"Run {run_id} recorded with hash: {run_hash[:16]}...")
        
        return run_hash
    
    def verify_determinism(self, run_ids: List[str]) -> bool:
        """
        Verify that multiple runs produced identical results.
        
        Args:
            run_ids: List of run IDs to compare.
        
        Returns:
            True if all runs are deterministic (same hash).
        """
        if not run_ids:
            return True
        
        # Get first run's hash as reference
        reference_hash = self.run_hashes.get(run_ids[0])
        if reference_hash is None:
            logger.error(f"Run {run_ids[0]} not recorded")
            return False
        
        # Compare all other runs
        for run_id in run_ids[1:]:
            other_hash = self.run_hashes.get(run_id)
            if other_hash is None:
                logger.error(f"Run {run_id} not recorded")
                return False
            
            if other_hash != reference_hash:
                logger.error(
                    f"Determinism violation: {run_ids[0]} != {run_id}\n"
                    f"  {run_ids[0]}: {reference_hash}\n"
                    f"  {run_id}: {other_hash}"
                )
                return False
        
        logger.info(f"✅ Determinism verified: {len(run_ids)} runs identical")
        return True
    
    def compare_runs(self, run_id_1: str, run_id_2: str) -> Dict[str, Any]:
        """
        Detailed comparison of two runs.
        
        Returns:
            Dict with differences, if any.
        """
        events_1 = self.event_sequences.get(run_id_1, [])
        events_2 = self.event_sequences.get(run_id_2, [])
        
        comparison = {
            "run_1": run_id_1,
            "run_2": run_id_2,
            "both_recorded": run_id_1 in self.event_sequences and run_id_2 in self.event_sequences,
            "event_count_1": len(events_1),
            "event_count_2": len(events_2),
            "event_counts_match": len(events_1) == len(events_2),
            "differences": [],
        }
        
        # Compare event-by-event
        for i, (event1, event2) in enumerate(zip(events_1, events_2)):
            if event1 != event2:
                comparison["differences"].append({
                    "event_index": i,
                    "expected": event1,
                    "actual": event2,
                })
        
        return comparison
    
    def _compute_hash(
        self,
        events: List[Dict[str, Any]],
        config: SimulatorConfig
    ) -> str:
        """Compute deterministic hash of events."""
        # Create consistent string representation
        event_strs = [str(sorted(event.items())) for event in events]
        events_str = "|".join(event_strs)
        
        # Include config in hash (same config should produce same hash)
        config_str = (
            f"latency={config.latency_model}|"
            f"fees={config.maker_fee},{config.taker_fee}|"
            f"slippage={config.slippage_basis_points}"
        )
        
        combined = f"{events_str}|CONFIG:{config_str}"
        
        # SHA256 hash
        return hashlib.sha256(combined.encode()).hexdigest()
    
    def get_event_logs(self, run_id: str) -> List[Dict[str, Any]]:
        """Get event log for a run."""
        return self.event_sequences.get(run_id, [])
    
    def export_comparison(
        self,
        run_id_1: str,
        run_id_2: str,
        format: str = "json"
    ) -> str:
        """Export comparison in specified format."""
        comparison = self.compare_runs(run_id_1, run_id_2)
        
        if format == "json":
            import json
            return json.dumps(comparison, indent=2)
        else:
            # Plain text format
            lines = [
                f"Run Comparison: {run_id_1} vs {run_id_2}",
                f"Events in run 1: {comparison['event_count_1']}",
                f"Events in run 2: {comparison['event_count_2']}",
            ]
            
            if comparison["event_counts_match"]:
                lines.append("✅ Event counts match")
            else:
                lines.append("❌ Event count mismatch")
            
            if not comparison["differences"]:
                lines.append("✅ All events identical")
            else:
                lines.append(f"❌ {len(comparison['differences'])} differences found:")
                for diff in comparison["differences"][:5]:  # Show first 5
                    lines.append(f"  Event {diff['event_index']}: {diff}")
            
            return "\n".join(lines)


class DeterminismTest:
    """Helper for writing determinism tests."""
    
    @staticmethod
    def run_multiple_times(
        simulation_func,
        iterations: int = 3
    ) -> List[str]:
        """
        Run a simulation multiple times and verify determinism.
        
        Args:
            simulation_func: Async function that returns (run_id, fills, balances, config)
            iterations: Number of times to run.
        
        Returns:
            List of run IDs.
        """
        import asyncio
        
        verifier = DeterminismVerifier()
        run_ids = []
        
        for i in range(iterations):
            logger.info(f"Running simulation {i+1}/{iterations}...")
            
            # Run simulation
            run_id, fills, balances, config = asyncio.run(simulation_func())
            run_ids.append(run_id)
            
            # Record
            verifier.record_run(run_id, fills, balances, config)
        
        # Verify
        is_deterministic = verifier.verify_determinism(run_ids)
        
        return run_ids, verifier, is_deterministic
    
    @staticmethod
    def assert_determinism(verifier: DeterminismVerifier, run_ids: List[str]) -> None:
        """Assert that runs are deterministic."""
        if not verifier.verify_determinism(run_ids):
            comparison = verifier.compare_runs(run_ids[0], run_ids[1])
            raise AssertionError(
                f"Determinism violation detected:\n"
                f"{verifier.export_comparison(run_ids[0], run_ids[1])}"
            )
