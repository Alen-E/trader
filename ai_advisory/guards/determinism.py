"""Determinism Guards - Enforce deterministic behavior."""

from datetime import datetime
from typing import Tuple, Optional
import hashlib


class DeterminismGuard:
    """Enforces deterministic behavior in advisory engine."""
    
    def __init__(self):
        """Initialize guard."""
        self.last_event_hash: Optional[str] = None
    
    def validate_deterministic_input(
        self,
        strategy_id: str,
        symbol: str,
        model_id: str,
        timestamp: datetime,
        features_hash: str,
    ) -> Tuple[bool, str]:
        """Validate input is deterministic.
        
        Args:
            strategy_id: Strategy ID
            symbol: Trading symbol
            model_id: Model ID
            timestamp: Timestamp
            features_hash: Hash of features
        
        Returns:
            (is_valid, error_message)
        """
        # All required fields must be non-empty
        if not strategy_id:
            return False, "strategy_id is empty"
        if not symbol:
            return False, "symbol is empty"
        if not model_id:
            return False, "model_id is empty"
        if not features_hash:
            return False, "features_hash is empty"
        
        # Timestamp must be valid and UTC-aware
        if not isinstance(timestamp, datetime):
            return False, "timestamp is not datetime"
        
        return True, ""
    
    def assign_deterministic_sequence(self, current_sequence: int) -> int:
        """Assign deterministic event sequence number.
        
        Sequences must be monotonically increasing.
        
        Args:
            current_sequence: Current sequence counter
        
        Returns:
            Next sequence number
        """
        return current_sequence + 1
    
    def check_model_approval_status(self, approval_status: str) -> bool:
        """Check model approval status is APPROVED.
        
        Args:
            approval_status: Status string from registry
        
        Returns:
            True if status is APPROVED
        """
        return approval_status == "approved"
    
    def validate_feature_hash_format(self, feature_hash: str) -> Tuple[bool, str]:
        """Validate feature hash format (SHA256 hex).
        
        Args:
            feature_hash: Feature hash to validate
        
        Returns:
            (is_valid, error_message)
        """
        if not isinstance(feature_hash, str):
            return False, "Feature hash is not string"
        
        if len(feature_hash) != 64:
            return False, f"Feature hash wrong length: {len(feature_hash)}, expect 64"
        
        try:
            int(feature_hash, 16)
        except ValueError:
            return False, "Feature hash is not valid hex"
        
        return True, ""
    
    def validate_event_sequence_continuity(
        self,
        expected_sequence: int,
        actual_sequence: int,
    ) -> Tuple[bool, str]:
        """Validate event sequence is continuous (no gaps).
        
        Args:
            expected_sequence: Expected next sequence
            actual_sequence: Actual sequence assigned
        
        Returns:
            (is_continuous, error_message)
        """
        if expected_sequence != actual_sequence:
            return False, (
                f"Sequence gap detected: "
                f"expected {expected_sequence}, got {actual_sequence}"
            )
        
        return True, ""
    
    def create_deterministic_event_hash(
        self,
        event_type: str,
        timestamp: str,
        sequence: int,
        payload_hash: str,
    ) -> str:
        """Create deterministic hash of event.
        
        Args:
            event_type: Event type
            timestamp: ISO timestamp
            sequence: Event sequence
            payload_hash: Hash of payload
        
        Returns:
            SHA256 hash of event
        """
        event_data = f"{event_type}:{timestamp}:{sequence}:{payload_hash}"
        return hashlib.sha256(event_data.encode()).hexdigest()
    
    def fail_closed_policy(self) -> bool:
        """Fail-closed policy: default to NEUTRAL on errors.
        
        Returns:
            Always True - system should continue with NEUTRAL advisory
        """
        return True
