"""
Training orchestration engine.

Orchestrates complete training pipeline:
- Data loading
- Feature engineering
- Model training
- Walk-forward validation
- Metrics calculation
- Registry submission
"""

from typing import Dict, List, Optional, Tuple
from datetime import datetime
import numpy as np
import pandas as pd
import logging

from ai_training.data_loader import TimeSafeSplitter, StrategyDatasetView, WindowGenerator
from ai_training.features import FeatureConfig, FeatureTransformer, FeatureVersioning
from ai_training.training.trainer import BaseTrainer
from ai_training.validation import WalkForwardValidator, FinancialMetrics, ValidationGates
from ai_training.validation.metrics import MetricsCalculator
from ai_training.registry import ModelRegistry, ApprovalStatus
from ai_training.models.base import ModelArtifact

logger = logging.getLogger(__name__)


class TrainingOrchestrator:
    """Orchestrates end-to-end model training and validation.
    
    Pipeline:
    1. Load and prepare data
    2. Create walk-forward windows
    3. Feature engineering
    4. Train model on each fold
    5. Calculate metrics
    6. Validate against gates
    7. Register in model registry
    """
    
    def __init__(
        self,
        feature_config: FeatureConfig,
        validation_gates: Optional[ValidationGates] = None,
        registry_dir: str = "model_registry",
        random_seed: int = 42,
        verbose: bool = True
    ):
        """Initialize orchestrator.
        
        Args:
            feature_config: Feature pipeline config
            validation_gates: Validation gate thresholds
            registry_dir: Directory for model registry
            random_seed: Random seed for reproducibility
            verbose: Print progress
        """
        self.feature_config = feature_config
        self.validation_gates = validation_gates or ValidationGates()
        self.registry = ModelRegistry(registry_dir)
        self.random_seed = random_seed
        self.verbose = verbose
        
        self.feature_versioning = FeatureVersioning()
    
    def train_model(
        self,
        data: pd.DataFrame,
        strategy: str,
        symbol: str,
        task: str,
        model_type: str,
        timestamp_col: str = 'timestamp',
        target_col: str = 'trade_outcome',
        train_fraction: float = 0.7,
        use_walk_forward: bool = True
    ) -> Dict:
        """Train a model end-to-end.
        
        Args:
            data: Full dataset
            strategy: Strategy name
            symbol: Symbol name
            task: Task name
            model_type: Type of model to train
            timestamp_col: Timestamp column name
            target_col: Target column name
            train_fraction: Fraction for training (if not using walk-forward)
            use_walk_forward: Whether to use walk-forward validation
        
        Returns:
            Dict with results: model_id, status, metrics, gates, registry_path
        """
        self.log("Starting model training pipeline...")
        
        # 1. Prepare dataset view
        view = StrategyDatasetView(data, strategy, symbol, timestamp_col)
        self.log(f"Loaded {view.n_samples} samples for {strategy}/{symbol}")
        
        # 2. Create splits
        if use_walk_forward:
            validator = WalkForwardValidator()
            folds = validator.create_folds(view.data, timestamp_col)
            self.log(f"Created {len(folds)} walk-forward folds")
        else:
            train_data, test_data = TimeSafeSplitter.temporal_split(
                view.data,
                train_fraction=train_fraction,
                timestamp_column=timestamp_col
            )
            folds = [(train_data, test_data)]
            self.log("Created single train/test split")
        
        # 3. Compute dataset fingerprint
        data_fp = FeatureVersioning.compute_data_fingerprint(data)
        self.log(f"Dataset fingerprint: {data_fp[:8]}...", 2)
        
        # 4. Train and validate across folds
        fold_results = []
        all_predictions = []
        all_actuals = []
        
        for fold_idx, (train_fold, test_fold) in enumerate(folds):
            self.log(f"Training fold {fold_idx + 1}/{len(folds)}...", 1)
            
            # Extract features and targets
            X_train = train_fold[[c for c in train_fold.columns if c != target_col]]
            y_train = train_fold[target_col].values
            
            X_test = test_fold[[c for c in test_fold.columns if c != target_col]]
            y_test = test_fold[target_col].values
            
            # Remove NaN labels
            valid_train = ~np.isnan(y_train)
            X_train = X_train [valid_train]
            y_train = y_train[valid_train]
            
            valid_test = ~np.isnan(y_test)
            X_test = X_test[valid_test]
            y_test = y_test[valid_test]
            
            if len(y_train) == 0 or len(y_test) == 0:
                self.log(f"  Skipping fold (insufficient valid data)", 2)
                continue
            
            # Train model
            trainer = BaseTrainer(
                model_type=model_type,
                feature_config=self.feature_config,
                random_seed=self.random_seed + fold_idx,
                verbose=False
            )
            trainer.train(X_train, y_train, X_test, y_test)
            
            # Predict on test set
            predictions = trainer.predict(X_test)
            all_predictions.append(predictions)
            all_actuals.append(y_test)
            
            fold_results.append({
                'fold': fold_idx,
                'train_size': len(y_train),
                'test_size': len(y_test),
                'trainer': trainer,
            })
        
        if not fold_results:
            self.log("No valid folds! Training failed.", 0)
            return {
                'status': 'failed',
                'reason': 'No valid folds',
                'model_id': None,
            }
        
        # 5. Aggregate metrics
        all_predictions = np.concatenate(all_predictions)
        all_actuals = np.concatenate(all_actuals)
        
        metrics = self._calculate_metrics(all_actuals, all_predictions, model_type)
        self.log(f"Aggregate metrics calculated", 2)
        
        # 6. Check validation gates
        gates_passed, gate_results = self.validation_gates.validate(metrics)
        gate_summary = self.validation_gates.summarize_failures(gate_results)
        self.log(f"Gate validation: {gate_summary}", 1)
        
        # 7. Use first fold's trainer for artifact generation
        main_trainer = fold_results[0]['trainer']
        artifact = main_trainer.generate_artifact(
            strategy=strategy,
            symbol=symbol,
            task=task,
            dataset_fingerprint=data_fp
        )
        
        # Update metadata with aggregated metrics
        artifact.metadata.performance_metrics = metrics.to_dict()
        artifact.metadata.training_samples = sum(f['train_size'] for f in fold_results)
        artifact.metadata.validation_samples = sum(f['test_size'] for f in fold_results)
        
        # 8. Register model
        approval = self.registry.register_model(
            model_id=artifact.metadata.model_id,
            artifact=artifact,
            gate_results=gate_results,
            all_gates_passed=gates_passed,
            notes=f"Trained on {len(folds)} folds. {gate_summary}"
        )
        
        self.log(f"Model registered: {artifact.metadata.model_id}", 1)
        
        return {
            'status': 'success',
            'model_id': artifact.metadata.model_id,
            'metrics': metrics.to_dict(),
            'gates_passed': gates_passed,
            'gate_results': gate_results,
            'deployment_ready': gates_passed,
            'approval_status': approval.status.value,
        }
    
    def _calculate_metrics(
        self,
        y_true: np.ndarray,
        y_pred: np.ndarray,
        model_type: str
    ) -> FinancialMetrics:
        """Calculate financial metrics.
        
        Args:
            y_true: True labels
            y_pred: Predictions
            model_type: Type of model (for appropriate metrics)
        
        Returns:
            FinancialMetrics object
        """
        calculator = MetricsCalculator()
        
        if model_type in ['trade_outcome', 'regime']:
            # Classification
            precision = calculator.precision_score(y_true, y_pred)
            recall = calculator.recall_score(y_true, y_pred)
            accuracy = calculator.accuracy_score(y_true, y_pred)
            fpr = calculator.false_positive_rate(y_true, y_pred)
            
            # For classification, use prediction as simple return proxy
            returns = (y_pred - 0.5) * 2  # Scaled to roughly [-1, 1]
            sharpe = calculator.sharpe_ratio(returns)
            max_dd = calculator.max_drawdown(returns)
            pf = calculator.profit_factor(returns)
            wr = calculator.win_rate(returns)
            auc = 0.5  # Placeholder
        
        else:
            # Regression
            returns = y_pred
            sharpe = calculator.sharpe_ratio(returns)
            max_dd = calculator.max_drawdown(returns)
            pf = calculator.profit_factor(returns)
            wr = calculator.win_rate(returns)
            
            # Approximate classification metrics
            threshold = np.median(y_true)
            y_pred_binary = (y_pred > threshold).astype(int)
            y_true_binary = (y_true > threshold).astype(int)
            
            precision = calculator.precision_score(y_true_binary, y_pred_binary)
            recall = calculator.recall_score(y_true_binary, y_pred_binary)
            accuracy = calculator.accuracy_score(y_true_binary, y_pred_binary)
            fpr = calculator.false_positive_rate(y_true_binary, y_pred_binary)
            auc = 0.5
        
        return FinancialMetrics(
            sharpe_ratio=sharpe,
            max_drawdown=max_dd,
            profit_factor=pf,
            win_rate=wr,
            precision=precision,
            recall=recall,
            auc_score=auc,
            accuracy=accuracy,
            false_positive_rate=fpr
        )
    
    def log(self, message: str, indent: int = 0) -> None:
        """Log message with indentation."""
        if self.verbose:
            prefix = "  " * indent
            print(f"{prefix}{message}")
        logger.info(message)
