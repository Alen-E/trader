"""Feature validators - Validate features match model expectations."""

from typing import Tuple, Optional
from .snapshot_builder import FeatureSnapshot


class FeatureValidator:
    """Validates feature snapshots against model requirements."""
    
    def __init__(self):
        """Initialize validator."""
        pass
    
    def validate_snapshot(self, snapshot: FeatureSnapshot) -> Tuple[bool, str]:
        """Validate feature snapshot completeness and quality.
        
        Args:
            snapshot: Feature snapshot to validate
        
        Returns:
            (is_valid, error_message)
        """
        # Check completeness
        is_valid, error = snapshot.validate()
        if not is_valid:
            return False, f"Snapshot invalid: {error}"
        
        # Check for reasonable price range
        if snapshot.close_price <= 0:
            return False, f"Invalid close price: {snapshot.close_price}"
        
        if snapshot.volume < 0:
            return False, f"Invalid volume: {snapshot.volume}"
        
        # Check technical indicators are within bounds
        if snapshot.rsi_14 < 0 or snapshot.rsi_14 > 100:
            return False, f"RSI out of bounds: {snapshot.rsi_14}"
        
        # Check moving averages ordering
        if snapshot.sma_9 == 0 or snapshot.sma_50 == 0:
            return False, "Missing SMA values"
        
        # All checks passed
        return True, ""
    
    def validate_feature_hash(
        self,
        snapshot: FeatureSnapshot,
        expected_hash: str
    ) -> Tuple[bool, str]:
        """Validate feature snapshot hash matches model's expected hash.
        
        Args:
            snapshot: Feature snapshot
            expected_hash: Expected feature hash from model registry
        
        Returns:
            (matches, error_message)
        """
        actual_hash = snapshot.get_feature_hash()
        
        if actual_hash != expected_hash:
            return False, (
                f"Feature hash mismatch. "
                f"Expected: {expected_hash[:16]}..., "
                f"Got: {actual_hash[:16]}..."
            )
        
        return True, ""
    
    def validate_data_quality(self, snapshot: FeatureSnapshot) -> Tuple[bool, str]:
        """Validate data quality metrics.
        
        Args:
            snapshot: Feature snapshot
        
        Returns:
            (is_good_quality, error_message)
        """
        if snapshot.data_completeness < 0.7:
            return False, f"Data completeness too low: {snapshot.data_completeness}"
        
        if snapshot.missing_indicators > 5:
            return False, f"Too many missing indicators: {snapshot.missing_indicators}"
        
        return True, ""
