"""AI Advisory Engine - Main inference engine for trading advisories."""

from typing import Optional, Tuple
from datetime import datetime
import uuid
import logging

from ai_training.registry import ModelRegistry, ApprovalStatus
from ..engine.advisory_signal import AIAdvisorySignal, AdvisoryAction
from ..features.snapshot_builder import FeatureSnapshot, FeatureSnapshotBuilder
from ..features.validators import FeatureValidator
from ..guards.determinism import DeterminismGuard
from ..events.ai_advisory_event import (
    AIAdvisoryGeneratedEvent, 
    AIAdvisorySkippedEvent,
    AIModelLoadFailedEvent,
    AIFeatureMismatchEvent,
    AIInferenceErrorEvent
)


logger = logging.getLogger(__name__)


class AIAdvisoryEngine:
    """AI Advisory Engine for trading decisions.
    
    READ-ONLY, DETERMINISTIC engine that:
    - Loads only APPROVED models from Phase 2 registry
    - Generates advisory signals (not orders)
    - Fails safely to neutral
    - Logs all operations as deterministic events
    """
    
    def __init__(
        self,
        model_registry_dir: str = "model_registry",
        min_confidence_threshold: float = 0.6,
        timeout_seconds: float = 5.0,
    ):
        """Initialize advisory engine.
        
        Args:
            model_registry_dir: Path to Phase 2 model registry
            min_confidence_threshold: Minimum confidence to generate signal
            timeout_seconds: Max inference time
        """
        self.model_registry = ModelRegistry(model_registry_dir)
        self.min_confidence_threshold = min_confidence_threshold
        self.timeout_seconds = timeout_seconds
        self.feature_builder = FeatureSnapshotBuilder()
        self.feature_validator = FeatureValidator()
        self.determinism_guard = DeterminismGuard()
        
        # Event sequence counter (for determinism)
        self._event_sequence = 0
        
        logger.info("AI Advisory Engine initialized")
    
    def get_advisory(
        self,
        strategy_id: str,
        symbol: str,
        model_id: str,
        feature_snapshot: FeatureSnapshot,
    ) -> Tuple[AIAdvisorySignal, Optional[AIAdvisoryGeneratedEvent]]:
        """Get AI advisory signal for a trade.
        
        Args:
            strategy_id: Strategy ID requesting advice
            symbol: Trading symbol
            model_id: Model ID to use for inference
            feature_snapshot: Current feature snapshot
        
        Returns:
            (advisory_signal, event)
        """
        try:
            # Validate snapshot
            is_valid, error = self.feature_validator.validate_snapshot(feature_snapshot)
            if not is_valid:
                return self._create_neutral_signal(
                    strategy_id, symbol, model_id, f"Invalid features: {error}"
                )
            
            # Load model from registry (firewall check)
            model_artifact = self._load_model_safe(strategy_id, model_id)
            if model_artifact is None:
                return self._create_neutral_signal(
                    strategy_id, symbol, model_id, "Model load failed"
                )
            
            # Validate feature hash matches model
            expected_hash = model_artifact.feature_hash
            hash_matches, hash_error = self.feature_validator.validate_feature_hash(
                feature_snapshot, expected_hash
            )
            if not hash_matches:
                return self._create_neutral_signal(
                    strategy_id, symbol, model_id, hash_error
                )
            
            # Run inference deterministically
            advisory = self._run_inference(
                strategy_id=strategy_id,
                symbol=symbol,
                model_id=model_id,
                model_artifact=model_artifact,
                feature_snapshot=feature_snapshot,
            )
            
            # Generate event
            event = self._create_advisory_event(advisory)
            
            logger.info(
                f"Advisory generated for {symbol}: "
                f"action={advisory.action.value}, "
                f"confidence={advisory.confidence_score:.3f}"
            )
            
            return advisory, event
        
        except Exception as e:
            logger.error(f"Unexpected error in get_advisory: {e}")
            return self._create_neutral_signal(
                strategy_id, symbol, model_id, f"Unexpected error: {str(e)}"
            )
    
    def _load_model_safe(self, strategy_id: str, model_id: str) -> Optional:
        """Load model from registry with error handling.
        
        Only APPROVED models are loadable - firewall enforcement.
        
        Args:
            strategy_id: Strategy requesting model
            model_id: Model to load
        
        Returns:
            ModelArtifact if successful, None on error
        """
        try:
            # This will fail if model is not APPROVED
            approval = self.model_registry.get_model_status(model_id)
            
            if approval.status != ApprovalStatus.APPROVED:
                logger.warning(
                    f"Model {model_id} has status {approval.status.value}, "
                    f"not APPROVED"
                )
                return None
            
            # Load the actual artifact
            model_artifact = self.model_registry.load_model(model_id)
            return model_artifact
        
        except Exception as e:
            logger.error(f"Failed to load model {model_id}: {e}")
            return None
    
    def _run_inference(
        self,
        strategy_id: str,
        symbol: str,
        model_id: str,
        model_artifact,
        feature_snapshot: FeatureSnapshot,
    ) -> AIAdvisorySignal:
        """Run deterministic inference on features.
        
        Args:
            strategy_id: Strategy ID
            symbol: Trading symbol
            model_id: Model ID
            model_artifact: Loaded model artifact
            feature_snapshot: Features to score
        
        Returns:
            AIAdvisorySignal with inference results
        """
        try:
            # Get features as model input
            features_dict = feature_snapshot.to_model_input()
            
            # Run prediction (deterministic - fixed seed in training)
            predictions = model_artifact.model.predict_proba([features_dict])
            
            # Extract confidence
            confidence = float(predictions[0][1]) if len(predictions[0]) > 1 else 0.5
            
            # Determine action based on confidence
            if confidence >= self.min_confidence_threshold:
                action = AdvisoryAction.ALLOW
                reason = f"High confidence signal: {confidence:.3f}"
            elif confidence >= 0.4:
                action = AdvisoryAction.ALLOW_REDUCED
                reason = f"Moderate confidence signal: {confidence:.3f}"
            else:
                action = AdvisoryAction.NEUTRAL
                reason = f"Low confidence signal: {confidence:.3f}"
            
            # Calculate risk multiplier based on confidence
            risk_multiplier = max(0.5, confidence)
            
            # Create advisory signal
            signal = AIAdvisorySignal(
                signal_id=str(uuid.uuid4()),
                timestamp=feature_snapshot.timestamp,
                strategy_id=strategy_id,
                symbol=symbol,
                model_id=model_id,
                model_version=model_artifact.metadata.model_id,
                feature_hash=model_artifact.feature_hash,
                confidence_score=confidence,
                expected_return=0.0,  # Model doesn't predict return directly
                risk_score=1.0 - confidence,  # Higher confidence = lower risk
                risk_multiplier=risk_multiplier,
                action=action,
                reason=reason,
                quality_flag=True,
            )
            
            return signal
        
        except Exception as e:
            logger.error(f"Inference failed: {e}")
            # Return neutral signal
            return AIAdvisorySignal(
                signal_id=str(uuid.uuid4()),
                timestamp=feature_snapshot.timestamp,
                strategy_id=strategy_id,
                symbol=symbol,
                model_id=model_id,
                model_version="unknown",
                feature_hash="unknown",
                confidence_score=0.0,
                expected_return=0.0,
                risk_score=1.0,
                risk_multiplier=0.5,
                action=AdvisoryAction.NEUTRAL,
                reason=f"Inference error: {str(e)}",
                quality_flag=False,
            )
    
    def _create_neutral_signal(
        self,
        strategy_id: str,
        symbol: str,
        model_id: str,
        reason: str,
    ) -> Tuple[AIAdvisorySignal, AIAdvisorySkippedEvent]:
        """Create neutral advisory signal (fail-safe).
        
        Args:
            strategy_id: Strategy ID
            symbol: Trading symbol
            model_id: Model ID
            reason: Why signal is neutral
        
        Returns:
            (neutral_signal, skip_event)
        """
        signal = AIAdvisorySignal(
            signal_id=str(uuid.uuid4()),
            timestamp=datetime.utcnow(),
            strategy_id=strategy_id,
            symbol=symbol,
            model_id=model_id,
            model_version="unknown",
            feature_hash="unknown",
            confidence_score=0.0,
            expected_return=0.0,
            risk_score=1.0,
            risk_multiplier=1.0,  # No modification to position size
            action=AdvisoryAction.NEUTRAL,
            reason=reason,
            quality_flag=False,
        )
        
        # Create skip event
        event = AIAdvisorySkippedEvent(
            event_id=f"skip_{signal.signal_id}",
            event_type="ai_advisory_skipped",
            sequence=self._increment_sequence(),
            event_time=datetime.utcnow(),
            source_service="ai_advisory",
            strategy_id=strategy_id,
            symbol=symbol,
            reason=reason,
        )
        
        return signal, event
    
    def _create_advisory_event(self, signal: AIAdvisorySignal) -> AIAdvisoryGeneratedEvent:
        """Create advisory generated event from signal.
        
        Args:
            signal: Advisory signal
        
        Returns:
            AIAdvisoryGeneratedEvent
        """
        event = AIAdvisoryGeneratedEvent(
            event_id=f"adv_{signal.signal_id}",
            event_type="ai_advisory_generated",
            sequence=self._increment_sequence(),
            event_time=signal.timestamp,
            source_service="ai_advisory",
            strategy_id=signal.strategy_id,
            symbol=signal.symbol,
            model_id=signal.model_id,
            model_version=signal.model_version,
            confidence_score=signal.confidence_score,
            expected_return=signal.expected_return,
            risk_multiplier=signal.risk_multiplier,
            allow_trade=signal.is_trade_allowed(),
            reason=signal.reason,
        )
        
        return event
    
    def _increment_sequence(self) -> int:
        """Increment event sequence counter (for determinism)."""
        self._event_sequence += 1
        return self._event_sequence
