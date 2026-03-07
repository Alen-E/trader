"""Model Registry Manager - handles lifecycle operations."""

import logging
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timezone
from dataclasses import dataclass
import json
import hashlib
from uuid import uuid4

logger = logging.getLogger(__name__)


@dataclass
class ModelMetadata:
    """Complete model metadata."""
    model_id: str
    strategy_name: str
    version: int
    model_type: str
    training_date: datetime
    training_metrics: Dict
    backtest_metrics: Dict
    hyperparameters: Dict
    feature_names: List[str]
    quality_score: float
    deployed: bool
    status: str
    live_performance: Optional[Dict] = None
    drift_detected: bool = False


class ModelRegistry:
    """Central model registry manager.
    
    Manages:
    - Model registration and versioning
    - Deployment coordination
    - Rollback support
    - Model comparison
    - Drift detection
    """
    
    def __init__(self):
        """Initialize registry."""
        self.models: Dict[str, ModelMetadata] = {}
        self.deployment_history: List[Dict] = []
        self.drift_alerts: List[Dict] = []
        logger.info("ModelRegistry initialized")
    
    async def register_model(
        self,
        strategy_name: str,
        model_type: str,
        training_metrics: Dict,
        backtest_metrics: Dict,
        hyperparameters: Dict,
        feature_names: List[str],
        artifact_path: str,
        gate_results: Dict,
        quality_score: float,
        description: str = ""
    ) -> str:
        """Register a new model version.
        
        Args:
            strategy_name: Strategy name
            model_type: Type of model
            training_metrics: Metrics from training
            backtest_metrics: Metrics from backtesting
            hyperparameters: Model hyperparameters
            feature_names: Names of features used
            artifact_path: Path to model artifact
            gate_results: Results of validation gates
            quality_score: Overall quality score 0-1
            description: Model description
            
        Returns:
            Model ID
        """
        try:
            # Generate model ID and version
            model_id = str(uuid4())
            version = len([m for m in self.models.values() 
                          if m.strategy_name == strategy_name]) + 1
            
            # Create metadata
            metadata = ModelMetadata(
                model_id=model_id,
                strategy_name=strategy_name,
                version=version,
                model_type=model_type,
                training_date=datetime.now(timezone.utc),
                training_metrics=training_metrics,
                backtest_metrics=backtest_metrics,
                hyperparameters=hyperparameters,
                feature_names=feature_names,
                quality_score=quality_score,
                deployed=False,
                status="trained"
            )
            
            # Store model
            self.models[model_id] = metadata
            
            logger.info(
                f"Registered model {model_id}: {strategy_name} v{version} "
                f"quality_score={quality_score:.3f}"
            )
            
            return model_id
        
        except Exception as e:
            logger.error(f"Error registering model: {e}")
            raise
    
    async def approve_model(
        self,
        model_id: str,
        approver_id: str,
        approval_notes: str = ""
    ) -> bool:
        """Approve a model for deployment.
        
        Args:
            model_id: Model ID
            approver_id: User ID of approver
            approval_notes: Approval notes
            
        Returns:
            True if approved
        """
        try:
            if model_id not in self.models:
                logger.error(f"Model {model_id} not found")
                return False
            
            model = self.models[model_id]
            
            # Check quality gates
            if not await self._check_quality_gates(model):
                logger.error(f"Model {model_id} failed quality gates")
                return False
            
            # Update status
            model.status = "approved"
            
            logger.info(f"Model {model_id} approved by {approver_id}")
            return True
        
        except Exception as e:
            logger.error(f"Error approving model: {e}")
            return False
    
    async def deploy_model(
        self,
        model_id: str,
        deployed_by: str
    ) -> bool:
        """Deploy a model to live trading.
        
        Args:
            model_id: Model ID
            deployed_by: User ID deploying
            
        Returns:
            True if deployed successfully
        """
        try:
            if model_id not in self.models:
                logger.error(f"Model {model_id} not found")
                return False
            
            model = self.models[model_id]
            
            # Check approval status
            if model.status != "approved":
                logger.error(f"Model {model_id} not approved for deployment")
                return False
            
            # Check if already deployed
            if model.deployed:
                logger.warning(f"Model {model_id} already deployed")
                return True
            
            # Get previous deployed model (for rollback capability)
            previous = await self._get_current_deployment(model.strategy_name)
            
            # Deploy model
            model.deployed = True
            model.status = "deployed"
            
            # Log deployment
            self.deployment_history.append({
                "model_id": model_id,
                "action": "deploy",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "deployed_by": deployed_by,
                "previous_model_id": previous,
                "success": True
            })
            
            logger.info(f"Deployed model {model_id}")
            return True
        
        except Exception as e:
            logger.error(f"Error deploying model: {e}")
            return False
    
    async def rollback_model(
        self,
        strategy_name: str,
        deployed_by: str,
        reason: str = ""
    ) -> bool:
        """Rollback to previous model version.
        
        Args:
            strategy_name: Strategy name
            deployed_by: User ID
            reason: Reason for rollback
            
        Returns:
            True if rollback successful
        """
        try:
            # Get current and previous models
            current = await self._get_current_deployment(strategy_name)
            previous = await self._get_previous_deployment(strategy_name)
            
            if not previous:
                logger.error(f"No previous model to rollback to for {strategy_name}")
                return False
            
            # Disable current model
            if current in self.models:
                self.models[current].deployed = False
                self.models[current].status = "superseded"
            
            # Enable previous model
            previous_model = self.models[previous]
            previous_model.deployed = True
            previous_model.status = "deployed"
            
            # Log rollback
            self.deployment_history.append({
                "model_id": previous,
                "action": "rollback",
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "deployed_by": deployed_by,
                "previous_model_id": current,
                "reason": reason,
                "success": True
            })
            
            logger.info(f"Rolled back {strategy_name} to {previous}")
            return True
        
        except Exception as e:
            logger.error(f"Error rolling back model: {e}")
            return False
    
    async def compare_models(
        self,
        model_a_id: str,
        model_b_id: str
    ) -> Dict:
        """Compare two model versions.
        
        Args:
            model_a_id: First model ID
            model_b_id: Second model ID
            
        Returns:
            Comparison results
        """
        try:
            if model_a_id not in self.models or model_b_id not in self.models:
                logger.error("One or both models not found")
                return {}
            
            model_a = self.models[model_a_id]
            model_b = self.models[model_b_id]
            
            # Compare metrics
            metrics_comparison = {}
            
            for key in model_a.backtest_metrics:
                if key in model_b.backtest_metrics:
                    val_a = model_a.backtest_metrics[key]
                    val_b = model_b.backtest_metrics[key]
                    
                    if isinstance(val_a, (int, float)) and isinstance(val_b, (int, float)):
                        improvement = val_b - val_a
                        improvement_pct = (improvement / abs(val_a)) * 100 if val_a != 0 else 0
                        
                        metrics_comparison[key] = {
                            "model_a": val_a,
                            "model_b": val_b,
                            "improvement": improvement,
                            "improvement_pct": improvement_pct
                        }
            
            # Generate recommendation
            recommendation = await self._generate_recommendation(
                model_a,
                model_b,
                metrics_comparison
            )
            
            return {
                "model_a": {
                    "id": model_a_id,
                    "version": model_a.version,
                    "quality_score": model_a.quality_score
                },
                "model_b": {
                    "id": model_b_id,
                    "version": model_b.version,
                    "quality_score": model_b.quality_score
                },
                "metrics": metrics_comparison,
                "recommendation": recommendation
            }
        
        except Exception as e:
            logger.error(f"Error comparing models: {e}")
            return {}
    
    async def detect_drift(
        self,
        model_id: str,
        live_metrics: Dict,
        threshold: float = 0.15
    ) -> Tuple[bool, float]:
        """Detect performance drift in live trading.
        
        Args:
            model_id: Model ID
            live_metrics: Metrics from live trading
            threshold: Drift threshold (0-1)
            
        Returns:
            (drift_detected, drift_score)
        """
        try:
            if model_id not in self.models:
                logger.error(f"Model {model_id} not found")
                return False, 0.0
            
            model = self.models[model_id]
            
            # Compare backtest vs live metrics
            drift_score = 0.0
            deviations = {}
            
            key_metrics = ["sharpe_ratio", "max_drawdown", "win_rate", "total_return"]
            
            for metric in key_metrics:
                backtest_val = model.backtest_metrics.get(metric)
                live_val = live_metrics.get(metric)
                
                if backtest_val is not None and live_val is not None:
                    # Calculate relative deviation
                    if backtest_val != 0:
                        deviation = abs(live_val - backtest_val) / abs(backtest_val)
                    else:
                        deviation = abs(live_val)
                    
                    deviations[metric] = deviation
                    drift_score += deviation
            
            # Normalize drift score
            if key_metrics:
                drift_score /= len(key_metrics)
            
            drift_detected = drift_score > threshold
            
            if drift_detected:
                model.drift_detected = True
                
                # Log drift alert
                drift_alert = {
                    "model_id": model_id,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                    "drift_score": drift_score,
                    "deviations": deviations,
                    "action_taken": "alert_sent"
                }
                self.drift_alerts.append(drift_alert)
                
                logger.warning(
                    f"Drift detected in model {model_id}: "
                    f"score={drift_score:.3f}"
                )
            
            return drift_detected, drift_score
        
        except Exception as e:
            logger.error(f"Error detecting drift: {e}")
            return False, 0.0
    
    async def _check_quality_gates(self, model: ModelMetadata) -> bool:
        """Check quality gates for model.
        
        Args:
            model: Model metadata
            
        Returns:
            True if all gates passed
        """
        metrics = model.backtest_metrics
        
        # Define gates
        gates = {
            "accuracy_gate": lambda: model.quality_score > 0.70,
            "sharpe_gate": lambda: metrics.get("sharpe_ratio", 0) > 0.5,
            "drawdown_gate": lambda: metrics.get("max_drawdown", -1.0) > -0.30,
            "stability_gate": lambda: metrics.get("win_rate", 0) > 0.45
        }
        
        # Check all gates
        all_passed = True
        for gate_name, gate_check in gates.items():
            passed = gate_check()
            all_passed = all_passed and passed
            logger.info(f"Gate {gate_name}: {'PASS' if passed else 'FAIL'}")
        
        return all_passed
    
    async def _get_current_deployment(
        self,
        strategy_name: str
    ) -> Optional[str]:
        """Get currently deployed model for strategy.
        
        Args:
            strategy_name: Strategy name
            
        Returns:
            Model ID or None
        """
        for model_id, model in self.models.items():
            if model.strategy_name == strategy_name and model.deployed:
                return model_id
        return None
    
    async def _get_previous_deployment(
        self,
        strategy_name: str
    ) -> Optional[str]:
        """Get previous deployed model for strategy.
        
        Args:
            strategy_name: Strategy name
            
        Returns:
            Model ID or None
        """
        candidates = [
            (m.model_id, m.version)
            for m_id, m in self.models.items()
            if m.strategy_name == strategy_name and m.status in ["deployed", "superseded"]
        ]
        
        if len(candidates) >= 2:
            candidates.sort(key=lambda x: x[1], reverse=True)
            return candidates[1][0]  # Second highest version
        
        return None
    
    async def _generate_recommendation(
        self,
        model_a: ModelMetadata,
        model_b: ModelMetadata,
        metrics_comparison: Dict
    ) -> Dict:
        """Generate recommendation for model comparison.
        
        Args:
            model_a: Baseline model
            model_b: New model
            metrics_comparison: Comparison results
            
        Returns:
            Recommendation dict
        """
        # Count improvements
        improvements = 0
        total_metrics = 0
        
        for metric, comparison in metrics_comparison.items():
            if "improvement_pct" in comparison:
                total_metrics += 1
                if comparison["improvement"] > 0:
                    improvements += 1
        
        improvement_pct = (improvements / total_metrics * 100) if total_metrics > 0 else 0
        
        # Quality score comparison
        quality_improved = model_b.quality_score > model_a.quality_score
        
        if improvement_pct > 50 and quality_improved:
            return {
                "recommendation": "deploy_model_b",
                "reason": f"Model B shows {improvement_pct:.0f}% metric improvements"
            }
        elif improvement_pct < 20:
            return {
                "recommendation": "keep_model_a",
                "reason": f"Model A is performing better ({improvement_pct:.0f}% less improvement)"
            }
        else:
            return {
                "recommendation": "equivalent",
                "reason": "Models show similar performance"
            }
    
    async def get_model(self, model_id: str) -> Optional[ModelMetadata]:
        """Get model metadata.
        
        Args:
            model_id: Model ID
            
        Returns:
            ModelMetadata or None
        """
        return self.models.get(model_id)
    
    async def get_deployed_model(self, strategy_name: str) -> Optional[ModelMetadata]:
        """Get currently deployed model for strategy.
        
        Args:
            strategy_name: Strategy name
            
        Returns:
            ModelMetadata or None
        """
        for model in self.models.values():
            if model.strategy_name == strategy_name and model.deployed:
                return model
        return None
    
    async def list_models(
        self,
        strategy_name: Optional[str] = None,
        status: Optional[str] = None
    ) -> List[ModelMetadata]:
        """List models with optional filtering.
        
        Args:
            strategy_name: Strategy name filter
            status: Status filter
            
        Returns:
            List of ModelMetadata
        """
        models = list(self.models.values())
        
        if strategy_name:
            models = [m for m in models if m.strategy_name == strategy_name]
        
        if status:
            models = [m for m in models if m.status == status]
        
        return models
