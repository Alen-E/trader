"""Database schema for Model Registry Service."""

from sqlalchemy import (
    Column, String, Float, Integer, Boolean, DateTime, JSON, ForeignKey, Index
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
from typing import Optional

Base = declarative_base()


class ModelVersion(Base):
    """Model version record."""
    __tablename__ = "model_versions"
    
    # Primary key
    id = Column(String, primary_key=True)
    
    # Model identification
    strategy_name = Column(String, nullable=False, index=True)
    version = Column(Integer, nullable=False)
    model_type = Column(String, nullable=False)  # regime, trade_outcome, return, risk
    
    # Training metadata
    training_date = Column(DateTime, nullable=False, default=datetime.utcnow, index=True)
    training_data_start = Column(DateTime)
    training_data_end = Column(DateTime)
    training_duration_seconds = Column(Float)
    
    # Training metrics (JSON)
    training_metrics = Column(JSON, default={})
    # {
    #   "accuracy": 0.85,
    #   "precision": 0.82,
    #   "recall": 0.88,
    #   "f1_score": 0.85,
    #   "loss": 0.245,
    #   "validation_loss": 0.275
    # }
    
    # Backtest metrics (JSON)
    backtest_metrics = Column(JSON, default={})
    # {
    #   "start_date": "2023-01-01",
    #   "end_date": "2024-01-01",
    #   "total_return": 0.25,
    #   "sharpe_ratio": 1.85,
    #   "sortino_ratio": 2.15,
    #   "max_drawdown": -0.12,
    #   "win_rate": 0.58,
    #   "cagr": 0.23,
    #   "total_trades": 450,
    #   "winning_trades": 260,
    #   "avg_win": 250.50,
    #   "avg_loss": -180.25
    # }
    
    # Model artifacts
    hyperparameters = Column(JSON)
    feature_names = Column(JSON)  # List of feature names used in training
    feature_importance = Column(JSON)  # Feature importance if available
    
    # Model storage
    artifact_path = Column(String)  # Path to saved model file
    artifact_size_bytes = Column(Integer)
    artifact_hash = Column(String, unique=True)  # SHA256 hash for integrity
    
    # Model quality gates
    quality_score = Column(Float)  # 0.0 to 1.0 - overall model quality
    gate_results = Column(JSON, default={})  # Results of validation gates
    # {
    #   "accuracy_gate": true,
    #   "drawdown_gate": true,
    #   "sharpe_gate": true,
    #   "stability_gate": true
    # }
    
    # Deployment status
    deployed = Column(Boolean, default=False, index=True)
    deployed_at = Column(DateTime)
    deployed_by = Column(String)  # User ID or system
    
    # Live performance tracking
    live_performance_metrics = Column(JSON)  # Metrics from actual trading
    # {
    #   "total_return": 0.20,  # Actual live return
    #   "sharpe_ratio": 1.75,  # Actual live sharpe
    #   "trades": 120,
    #   "winning_trades": 68,
    #   "max_drawdown": -0.15
    # }
    
    # Drift detection
    drift_detected = Column(Boolean, default=False)
    drift_score = Column(Float, default=0.0)  # 0-1, higher = more drift
    drift_timestamp = Column(DateTime)
    
    # Status and lifecycle
    status = Column(String, default="active")  # active, deprecated, revoked, archived
    enabled = Column(Boolean, default=True)
    
    # Metadata
    description = Column(String)
    tags = Column(JSON, default=[])
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    indices = relationship("ModelDeploymentLog", back_populates="model_version")
    drift_logs = relationship("DriftLog", back_populates="model_version")
    
    # Indexes
    __table_args__ = (
        Index("ix_strategy_version", "strategy_name", "version"),
        Index("ix_deployed_status", "deployed", "status"),
    )


class ModelDeploymentLog(Base):
    """Log of model deployments and rolls back."""
    __tablename__ = "model_deployment_logs"
    
    id = Column(String, primary_key=True)
    model_id = Column(String, ForeignKey("model_versions.id"), nullable=False)
    
    # Deployment event
    action = Column(String, nullable=False)  # deploy, rollback, disable
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    deployed_by = Column(String)  # User ID
    
    # Details
    reason = Column(String)
    previous_model_id = Column(String)  # For rollbacks
    deployment_metrics = Column(JSON)  # Metrics at time of deployment
    
    # Status
    success = Column(Boolean)
    error_message = Column(String)
    
    # Relationships
    model_version = relationship("ModelVersion", back_populates="indices")


class DriftLog(Base):
    """Log of detected model drift."""
    __tablename__ = "drift_logs"
    
    id = Column(String, primary_key=True)
    model_id = Column(String, ForeignKey("model_versions.id"), nullable=False)
    
    # Drift detection
    detection_timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    drift_score = Column(Float, nullable=False)  # 0-1
    drift_type = Column(String)  # performance, feature_distribution, prediction_distribution
    
    # Performance metrics
    backtest_metrics = Column(JSON)  # Expected performance
    live_metrics = Column(JSON)  # Actual live performance
    deviation = Column(JSON)  # Metric deviations
    # {
    #   "sharpe_deviation": -0.5,  # Expected: 1.85, Actual: 1.35
    #   "return_deviation": -0.08,  # Expected: 25%, Actual: 17%
    #   "drawdown_deviation": 0.08  # Expected: -12%, Actual: -20%
    # }
    
    # Action taken
    alert_sent = Column(Boolean, default=False)
    auto_disabled = Column(Boolean, default=False)
    manual_review = Column(Boolean, default=False)
    
    # Resolution
    resolved = Column(Boolean, default=False)
    resolution_notes = Column(String)
    resolved_at = Column(DateTime)
    
    # Relationships
    model_version = relationship("ModelVersion", back_populates="drift_logs")


class ModelComparison(Base):
    """Comparison between two model versions."""
    __tablename__ = "model_comparisons"
    
    id = Column(String, primary_key=True)
    
    # Models being compared
    model_a_id = Column(String, nullable=False)  # Previous/baseline model
    model_b_id = Column(String, nullable=False)  # New model
    strategy_name = Column(String, nullable=False, index=True)
    
    # Comparison results
    comparison_date = Column(DateTime, default=datetime.utcnow)
    metrics = Column(JSON)
    # {
    #   "accuracy": {"model_a": 0.85, "model_b": 0.88, "improvement": 0.03},
    #   "sharpe_ratio": {"model_a": 1.75, "model_b": 1.95, "improvement": 0.20},
    #   "max_drawdown": {"model_a": -0.12, "model_b": -0.10, "improvement": 0.02},
    #   "win_rate": {"model_a": 0.55, "model_b": 0.58, "improvement": 0.03}
    # }
    
    # Recommendation
    recommendation = Column(String)  # deploy_model_b, keep_model_a, equivalent
    recommendation_reason = Column(String)
    
    # Approval
    approved = Column(Boolean, default=False)
    approved_by = Column(String)
    approved_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)


class FeatureImportance(Base):
    """Feature importance tracking for interpretability."""
    __tablename__ = "feature_importance"
    
    id = Column(String, primary_key=True)
    model_id = Column(String, ForeignKey("model_versions.id"), nullable=False)
    
    # Feature details
    feature_name = Column(String, nullable=False)
    importance_score = Column(Float, nullable=False)  # 0-1
    rank = Column(Integer)
    
    # Feature distribution
    feature_stats = Column(JSON)
    # {
    #   "mean": 0.5,
    #   "std": 0.15,
    #   "min": 0.1,
    #   "max": 0.9,
    #   "percentile_25": 0.35,
    #   "percentile_75": 0.65
    # }
    
    created_at = Column(DateTime, default=datetime.utcnow)


class ExplainabilityRecord(Base):
    """Explainability data for individual predictions."""
    __tablename__ = "explainability_records"
    
    id = Column(String, primary_key=True)
    model_id = Column(String, ForeignKey("model_versions.id"), nullable=False)
    
    # Prediction context
    prediction_timestamp = Column(DateTime, nullable=False, index=True)
    symbol = Column(String, nullable=False)
    
    # Prediction details
    prediction = Column(String)  # The actual prediction (BUY, SELL, HOLD)
    confidence = Column(Float)  # 0-1
    
    # Contributing factors
    contributing_features = Column(JSON)
    # [
    #   {"feature": "rsi", "value": 65.2, "contribution": 0.35},
    #   {"feature": "macd", "value": 0.5, "contribution": 0.30},
    #   {"feature": "sma_ratio", "value": 1.02, "contribution": 0.20}
    # ]
    
    # Model reasoning
    reasoning = Column(String)  # Natural language explanation
    signal_strength = Column(Float)
    
    # Market context
    market_regime = Column(String)
    volatility = Column(Float)
    
    # Outcome tracking
    actual_outcome = Column(String)  # What actually happened (for backtesting)
    profit_loss = Column(Float)  # PnL from prediction
    
    created_at = Column(DateTime, default=datetime.utcnow)


# Index definitions for performance
Index('ix_model_version_deployed', ModelVersion.deployed, ModelVersion.status)
Index('ix_drift_log_model', DriftLog.model_id, DriftLog.detection_timestamp)
Index('ix_deployment_log_model', ModelDeploymentLog.model_id, ModelDeploymentLog.timestamp)
