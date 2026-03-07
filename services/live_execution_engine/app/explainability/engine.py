"""Explainability Layer - Phase 9 Part 7

Provides:
- Feature importance tracking
- Signal reasoning/explanation
- Model confidence scoring
- Prediction interpretability
"""

import logging
from typing import Dict, List, Optional
from dataclasses import dataclass
from datetime import datetime
from uuid import uuid4

logger = logging.getLogger(__name__)


@dataclass
class FeatureLevelExplanation:
    """Explanation at feature level."""
    feature_name: str
    feature_value: float
    contribution: float  # How much this feature contributed to prediction
    impact: str  # positive, negative, neutral
    percentile: float  # Where value sits in distribution


@dataclass
class StrategyExplanation:
    """Full explanation for a trading decision."""
    prediction_id: str
    timestamp: datetime
    symbol: str
    
    # Prediction
    prediction: str  # BUY, SELL, HOLD
    confidence: float  # 0-1
    signal_strength: float
    
    # Contributing factors
    contributing_features: List[FeatureLevelExplanation]
    
    # Text explanation
    reasoning: str  # Natural language explanation
    
    # Market context
    market_regime: str
    volatility: float
    
    # Model metadata
    model_id: str
    model_version: int


class ExplainabilityEngine:
    """Generate explanations for AI trading decisions."""
    
    def __init__(self):
        """Initialize engine."""
        self.explanations: List[StrategyExplanation] = []
        self.feature_importance_history: Dict[str, List[Dict]] = {}
        logger.info("ExplainabilityEngine initialized")
    
    async def explain_prediction(
        self,
        model_id: str,
        model_version: int,
        symbol: str,
        prediction: str,
        confidence: float,
        signal_strength: float,
        features: Dict[str, float],
        feature_importance: Dict[str, float],
        market_regime: str,
        volatility: float,
        feature_stats: Optional[Dict[str, Dict]] = None
    ) -> StrategyExplanation:
        """Generate explanation for a prediction.
        
        Args:
            model_id: Model ID
            model_version: Model version
            symbol: Trading symbol
            prediction: Predicted action (BUY, SELL, HOLD)
            confidence: Confidence 0-1
            signal_strength: Signal strength
            features: Feature values
            feature_importance: Feature importance scores
            market_regime: Current market regime
            volatility: Market volatility
            feature_stats: Statistical info about features
            
        Returns:
            StrategyExplanation with full reasoning
        """
        try:
            # Generate feature-level explanations
            feature_explanations = []
            
            for feature_name, importance in feature_importance.items():
                if feature_name in features:
                    value = features[feature_name]
                    
                    # Determine impact direction
                    if prediction == "BUY" and importance > 0.05:
                        impact = "positive" if value > 0 else "negative"
                    elif prediction == "SELL" and importance > 0.05:
                        impact = "positive" if value < 0 else "negative"
                    else:
                        impact = "neutral"
                    
                    # Calculate percentile if stats available
                    percentile = 0.5  # default
                    if feature_stats and feature_name in feature_stats:
                        stats = feature_stats[feature_name]
                        mean = stats.get("mean", 0)
                        std = stats.get("std", 1)
                        # Simple percentile approximation
                        z_score = (value - mean) / (std + 1e-10)
                        percentile = 1.0 / (1.0 + 2.71828 ** (-z_score))  # Sigmoid
                    
                    explanation = FeatureLevelExplanation(
                        feature_name=feature_name,
                        feature_value=value,
                        contribution=importance,
                        impact=impact,
                        percentile=percentile
                    )
                    feature_explanations.append(explanation)
            
            # Sort by contribution
            feature_explanations.sort(
                key=lambda x: x.contribution,
                reverse=True
            )
            
            # Generate natural language reasoning
            reasoning = await self._generate_reasoning(
                prediction,
                confidence,
                feature_explanations,
                market_regime,
                volatility
            )
            
            # Create explanation
            explanation = StrategyExplanation(
                prediction_id=str(uuid4()),
                timestamp=datetime.utcnow(),
                symbol=symbol,
                prediction=prediction,
                confidence=confidence,
                signal_strength=signal_strength,
                contributing_features=feature_explanations[:5],  # Top 5 features
                reasoning=reasoning,
                market_regime=market_regime,
                volatility=volatility,
                model_id=model_id,
                model_version=model_version
            )
            
            # Store explanation
            self.explanations.append(explanation)
            
            # Track feature importance history
            if model_id not in self.feature_importance_history:
                self.feature_importance_history[model_id] = []
            
            self.feature_importance_history[model_id].append({
                "timestamp": datetime.utcnow().isoformat(),
                "importances": feature_importance
            })
            
            logger.info(
                f"Generated explanation for {symbol}: "
                f"{prediction} (confidence={confidence:.2%})"
            )
            
            return explanation
        
        except Exception as e:
            logger.error(f"Error generating explanation: {e}")
            raise
    
    async def _generate_reasoning(
        self,
        prediction: str,
        confidence: float,
        features: List[FeatureLevelExplanation],
        market_regime: str,
        volatility: float
    ) -> str:
        """Generate natural language reasoning.
        
        Args:
            prediction: Predicted action
            confidence: Confidence level
            features: Contributing features
            market_regime: Market regime
            volatility: Volatility level
            
        Returns:
            Natural language explanation
        """
        try:
            # Build reasoning text
            parts = []
            
            # Prediction statement
            confidence_text = "high" if confidence > 0.75 else "moderate" if confidence > 0.5 else "low"
            parts.append(
                f"The model generated a {confidence_text} confidence {prediction} signal "
                f"({confidence:.0%})."
            )
            
            # Top features
            if features:
                top_features = features[:3]
                feature_text = ", ".join([
                    f"{f.feature_name} ({f.impact})"
                    for f in top_features
                ])
                parts.append(f"Key contributing factors: {feature_text}.")
            
            # Market context
            volatility_text = "high" if volatility > 0.02 else "normal" if volatility > 0.01 else "low"
            parts.append(
                f"Market regime is {market_regime} with {volatility_text} volatility."
            )
            
            # Risk assessment
            if prediction == "BUY":
                parts.append("Go long with position sizing appropriate to market conditions.")
            elif prediction == "SELL":
                parts.append("Reduce exposure or establish short positions cautiously.")
            else:
                parts.append("Hold current positions and await clearer signals.")
            
            reasoning = " ".join(parts)
            return reasoning
        
        except Exception as e:
            logger.error(f"Error generating reasoning: {e}")
            return "Unable to generate explanation at this time."
    
    async def get_prediction_explanation(
        self,
        prediction_id: str
    ) -> Optional[Dict]:
        """Get explanation for a prediction.
        
        Args:
            prediction_id: Prediction ID
            
        Returns:
            Explanation dict or None
        """
        for exp in self.explanations:
            if exp.prediction_id == prediction_id:
                return {
                    "prediction_id": exp.prediction_id,
                    "timestamp": exp.timestamp.isoformat(),
                    "symbol": exp.symbol,
                    "prediction": exp.prediction,
                    "confidence": exp.confidence,
                    "signal_strength": exp.signal_strength,
                    "contributing_features": [
                        {
                            "feature_name": f.feature_name,
                            "feature_value": f.feature_value,
                            "contribution": f.contribution,
                            "impact": f.impact,
                            "percentile": f.percentile
                        }
                        for f in exp.contributing_features
                    ],
                    "reasoning": exp.reasoning,
                    "market_regime": exp.market_regime,
                    "volatility": exp.volatility,
                    "model_id": exp.model_id,
                    "model_version": exp.model_version
                }
        return None
    
    async def get_recent_explanations(
        self,
        symbol: Optional[str] = None,
        limit: int = 10
    ) -> List[Dict]:
        """Get recent explanations.
        
        Args:
            symbol: Filter by symbol
            limit: Maximum results
            
        Returns:
            List of explanations
        """
        filtered = self.explanations
        
        if symbol:
            filtered = [e for e in filtered if e.symbol == symbol]
        
        # Sort by timestamp descending
        filtered.sort(key=lambda x: x.timestamp, reverse=True)
        
        # Limit results
        filtered = filtered[:limit]
        
        return [
            {
                "prediction_id": e.prediction_id,
                "timestamp": e.timestamp.isoformat(),
                "symbol": e.symbol,
                "prediction": e.prediction,
                "confidence": e.confidence,
                "reasoning": e.reasoning
            }
            for e in filtered
        ]
    
    async def get_feature_importance_trend(
        self,
        model_id: str,
        limit: int = 30
    ) -> Optional[Dict]:
        """Get feature importance trend for model.
        
        Args:
            model_id: Model ID
            limit: Number of snapshots
            
        Returns:
            Feature importance trend dict or None
        """
        if model_id not in self.feature_importance_history:
            return None
        
        history = self.feature_importance_history[model_id]
        
        # Get recent snapshots
        recent = history[-limit:]
        
        # Aggregate feature importance changes
        all_features = set()
        for snapshot in recent:
            all_features.update(snapshot["importances"].keys())
        
        feature_trends = {}
        for feature in all_features:
            values = [
                snapshot["importances"].get(feature, 0)
                for snapshot in recent
            ]
            
            feature_trends[feature] = {
                "values": values,
                "current": values[-1] if values else 0,
                "average": sum(values) / len(values) if values else 0,
                "trend": "increasing" if values[-1] > values[0] else "decreasing"
            }
        
        return {
            "model_id": model_id,
            "snapshots": len(recent),
            "feature_trends": feature_trends
        }
    
    async def explain_feature_importance(
        self,
        model_id: str,
        feature_name: str,
        importance_score: float
    ) -> Dict:
        """Explain importance of a feature.
        
        Args:
            model_id: Model ID
            feature_name: Feature name
            importance_score: Importance score
            
        Returns:
            Explanation dict
        """
        importance_text = "critical" if importance_score > 0.15 else \
                         "significant" if importance_score > 0.08 else \
                         "moderate" if importance_score > 0.04 else "minor"
        
        return {
            "feature_name": feature_name,
            "importance_score": importance_score,
            "importance_level": importance_text,
            "interpretation": f"{feature_name} is a {importance_text} contributor to the model's predictions."
        }
    
    async def dashboard_summary(self, model_id: str) -> Optional[Dict]:
        """Generate dashboard summary for explainability.
        
        Args:
            model_id: Model ID
            
        Returns:
            Dashboard summary dict or None
        """
        # Get recent explanations for this model
        model_explanations = [e for e in self.explanations if e.model_id == model_id]
        
        if not model_explanations:
            return None
        
        # Calculate statistics
        predictions = {}
        avg_confidence = 0.0
        
        for exp in model_explanations[-100:]:  # Last 100
            pred = exp.prediction
            predictions[pred] = predictions.get(pred, 0) + 1
            avg_confidence += exp.confidence
        
        avg_confidence /= min(100, len(model_explanations))
        
        # Get top features
        feature_importance_latest = {}
        if model_id in self.feature_importance_history and self.feature_importance_history[model_id]:
            feature_importance_latest = self.feature_importance_history[model_id][-1]["importances"]
        
        return {
            "model_id": model_id,
            "recent_predictions": predictions,
            "average_confidence": avg_confidence,
            "top_features": sorted(
                feature_importance_latest.items(),
                key=lambda x: x[1],
                reverse=True
            )[:5],
            "total_explanations": len(model_explanations)
        }
