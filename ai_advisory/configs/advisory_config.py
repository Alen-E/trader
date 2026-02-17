"""AI Advisory configuration."""

from dataclasses import dataclass


@dataclass
class AdvisoryConfig:
    """Configuration for AI Advisory Engine."""
    
    # Registry
    model_registry_dir: str = "model_registry"
    
    # Inference
    min_confidence_threshold: float = 0.6
    timeout_seconds: float = 5.0
    
    # Position sizing
    min_position_multiplier: float = 0.5
    max_position_multiplier: float = 1.0
    
    # Guards
    enforce_feature_hash: bool = True
    fail_closed_on_error: bool = True
    
    def to_dict(self) -> dict:
        """Convert to dictionary."""
        return {
            'model_registry_dir': self.model_registry_dir,
            'min_confidence_threshold': self.min_confidence_threshold,
            'timeout_seconds': self.timeout_seconds,
            'min_position_multiplier': self.min_position_multiplier,
            'max_position_multiplier': self.max_position_multiplier,
            'enforce_feature_hash': self.enforce_feature_hash,
            'fail_closed_on_error': self.fail_closed_on_error,
        }
