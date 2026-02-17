"""
Model training engine.

Handles the complete training pipeline for different model types.
"""

from typing import Dict, List, Optional, Tuple, Any
from datetime import datetime, timezone
import numpy as np
import pandas as pd
import hashlib
from dataclasses import dataclass

from ai_training.models.base import BaseModel, ModelArtifact, TrainingMetadata
from ai_training.models.classifiers import RegimeClassifier, TradeOutcomeClassifier
from ai_training.models.regressors import ExpectedReturnRegressor, RiskRegressor
from ai_training.features.pipeline import FeatureTransformer, FeatureConfig
from ai_training.validation.metrics import MetricsCalculator, FinancialMetrics


class BaseTrainer:
    """Base trainer class for model training and evaluation.
    
    Handles:
    - Feature transformation
    - Model training
    - Metrics calculation
    - Artifact generation
    """
    
    def __init__(
        self,
        model_type: str,
        feature_config: FeatureConfig,
        random_seed: int = 42,
        verbose: bool = False
    ):
        """Initialize trainer.
        
        Args:
            model_type: Type of model ('regime', 'trade_outcome', 'return', 'risk')
            feature_config: Feature pipeline configuration
            random_seed: Random seed for reproducibility
            verbose: Print training progress
        """
        self.model_type = model_type
        self.feature_config = feature_config
        self.random_seed = random_seed
        self.verbose = verbose
        
        self.model = None
        self.feature_transformer = None
        self.metrics_ = None
        self.artifact_ = None
    
    def build_model(self) -> BaseModel:
        """Build model based on type.
        
        Returns:
            Model instance
        """
        if self.model_type == 'regime':
            return RegimeClassifier(random_seed=self.random_seed)
        
        elif self.model_type == 'trade_outcome':
            return TradeOutcomeClassifier(random_seed=self.random_seed)
        
        elif self.model_type == 'return':
            return ExpectedReturnRegressor(random_seed=self.random_seed)
        
        elif self.model_type == 'risk':
            return RiskRegressor(random_seed=self.random_seed)
        
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")
    
    def train(
        self,
        X_train: pd.DataFrame,
        y_train: np.ndarray,
        X_val: Optional[pd.DataFrame] = None,
        y_val: Optional[np.ndarray] = None,
        sample_weights: Optional[np.ndarray] = None
    ) -> 'BaseTrainer':
        """Train model.
        
        Args:
            X_train: Training features
            y_train: Training targets
            X_val: Validation features (optional)
            y_val: Validation targets (optional)
            sample_weights: Sample weights for training
        
        Returns:
            self
        """
        # Build and fit feature transformer
        self.feature_transformer = FeatureTransformer(self.feature_config)
        self.feature_transformer.fit(X_train)
        
        # Transform data
        X_train_transformed = self.feature_transformer.transform(X_train)
        
        # Build and train model
        self.model = self.build_model()
        
        if sample_weights is not None:
            self.model.fit(X_train_transformed.values, y_train, sample_weights=sample_weights)
        else:
            self.model.fit(X_train_transformed.values, y_train)
        
        if self.verbose:
            print(f"✓ Trained {self.model_type} model")
        
        # Evaluate on validation set if provided
        if X_val is not None and y_val is not None:
            self._evaluate(X_val, y_val)
        
        return self
    
    def _evaluate(self, X_val: pd.DataFrame, y_val: np.ndarray) -> None:
        """Internal evaluation on validation data."""
        X_val_transformed = self.feature_transformer.transform(X_val)
        predictions = self.model.predict(X_val_transformed.values)
        
        if self.model_type in ['regime', 'trade_outcome']:
            # Classification metrics
            accuracy = np.mean(predictions == y_val)
            if self.verbose:
                print(f"  Validation accuracy: {accuracy:.4f}")
        else:
            # Regression metrics
            mse = np.mean((predictions - y_val) ** 2)
            rmse = np.sqrt(mse)
            if self.verbose:
                print(f"  Validation RMSE: {rmse:.6f}")
    
    def predict(self, X: pd.DataFrame) -> np.ndarray:
        """Make predictions.
        
        Args:
            X: Feature data
        
        Returns:
            Predictions
        """
        if self.model is None:
            raise ValueError("Model not trained")
        
        X_transformed = self.feature_transformer.transform(X)
        return self.model.predict(X_transformed.values)
    
    def generate_artifact(
        self,
        strategy: str,
        symbol: str,
        task: str,
        dataset_fingerprint: str
    ) -> ModelArtifact:
        """Generate deployable artifact.
        
        Args:
            strategy: Strategy name
            symbol: Symbol name
            task: Task name
            dataset_fingerprint: Hash of training data
        
        Returns:
            ModelArtifact object
        """
        # Generate model ID
        timestamp = datetime.now(timezone.utc).strftime('%Y%m%d_%H%M%S')
        model_id = f"{strategy}_{symbol}_{task}_{timestamp}"
        
        # Create metadata
        metadata = TrainingMetadata(
            model_id=model_id,
            model_type=self.model_type,
            strategy=strategy,
            symbol=symbol,
            task=task,
            feature_version=self.feature_transformer.get_feature_hash(),
            training_samples=0,  # Will be filled by trainer
            validation_samples=0,
            trained_at=datetime.now(timezone.utc),
            random_seed=self.random_seed,
            hyperparameters=self._get_hyperparameters(),
            performance_metrics=self.metrics_ or {}
        )
        
        # Create artifact
        artifact = ModelArtifact(
            model=self.model,
            metadata=metadata,
            feature_transformer=self.feature_transformer,
            feature_hash=self.feature_transformer.get_feature_hash(),
            dataset_fingerprint=dataset_fingerprint
        )
        
        self.artifact_ = artifact
        return artifact
    
    def _get_hyperparameters(self) -> Dict[str, Any]:
        """Extract hyperparameters from model."""
        if self.model is None:
            return {}
        
        params = {
            'model_type': self.model_type,
            'random_seed': self.random_seed,
        }
        
        # Add model-specific params if available
        if hasattr(self.model, 'model') and hasattr(self.model.model, 'get_params'):
            try:
                params.update(self.model.model.get_params())
            except:
                pass
        
        return params
