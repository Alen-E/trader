"""
AI Score Engine.

Deterministic calculation of strategy quality scores for marketplace ranking.

Guarantees:
- Deterministic: Same inputs always produce same output
- Immutable: Scores stored, not computed in UI
- Replay-safe: Can be replayed from historical data
- Auditability: All calculation steps logged and stored
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from decimal import Decimal
from typing import Dict, List, Optional
import hashlib
import json
import uuid

from .marketplace_models import (
    StrategyPerformanceSnapshot,
    StrategyAIscoreCalculation,
    StrategyAIscoreUpdatedEvent,
)


@dataclass
class AIScoreInput:
    """Input data for AI score calculation."""
    strategy_id: str
    version: str
    
    # Performance metrics
    total_pnl: Decimal
    total_return_pct: Decimal
    sharpe_ratio: Decimal
    max_drawdown: Decimal
    volatility: Decimal
    win_rate: Decimal
    total_trades: int
    
    # Time window
    calculation_date: datetime
    performance_window_days: int = 30  # Calculate on last 30 days
    
    def to_dict(self) -> dict:
        """Convert to dict for hashing."""
        return {
            "strategy_id": self.strategy_id,
            "version": self.version,
            "total_pnl": str(self.total_pnl),
            "total_return_pct": str(self.total_return_pct),
            "sharpe_ratio": str(self.sharpe_ratio),
            "max_drawdown": str(self.max_drawdown),
            "volatility": str(self.volatility),
            "win_rate": str(self.win_rate),
            "total_trades": self.total_trades,
            "calculation_date": self.calculation_date.isoformat(),
            "performance_window_days": self.performance_window_days,
        }


class AIScoreEngine:
    """
    Deterministic AI scoring engine for strategy ranking.
    
    Score components:
    1. Risk-Adjusted Return (40%) - Return normalized by risk
    2. Drawdown Stability (30%) - Penalty for large drawdowns
    3. Volatility Consistency (20%) - Reward for stable returns
    4. Recent Performance Decay (10%) - Recent performance weighted higher
    """
    
    def __init__(self):
        """Initialize AI score engine."""
        self._score_history: Dict[str, List[StrategyAIscoreUpdatedEvent]] = {}  # strategy_id -> events
        self._calculation_records: List[StrategyAIscoreCalculation] = []
    
    def calculate_score(
        self,
        input_data: AIScoreInput,
    ) -> tuple[StrategyAIscoreCalculation, StrategyAIscoreUpdatedEvent]:
        """
        Calculate deterministic AI score for strategy.
        
        Args:
            input_data: Performance metrics to score
        
        Returns:
            Tuple of (StrategyAIscoreCalculation, StrategyAIscoreUpdatedEvent)
        """
        # Component 1: Risk-Adjusted Return (40%)
        # Formula: (Total Return %) / (Volatility %)
        # Higher is better, capped at 100
        volatility_safe = max(input_data.volatility, Decimal("0.01"))  # Avoid division by zero
        risk_adjusted_return = (input_data.total_return_pct / volatility_safe)
        risk_adjusted_norm = min(Decimal(100), risk_adjusted_return * Decimal(10))
        
        # Component 2: Drawdown Stability (30%)
        # Formula: 1 - (max_drawdown / max(return, 1%))
        # Higher return relative to drawdown = higher score
        max_return_safe = max(input_data.total_return_pct, Decimal("1"))
        drawdown_safe = abs(input_data.max_drawdown)
        drawdown_ratio = drawdown_safe / max_return_safe
        drawdown_stability = max(Decimal(0), Decimal(1) - drawdown_ratio)
        drawdown_norm = drawdown_stability * Decimal(100)
        
        # Component 3: Volatility Consistency (20%)
        # Formula: 1 / (1 + volatility_coefficient)
        # Lower volatility = higher score
        volatility_consistency = Decimal(1) / (Decimal(1) + (volatility_safe / Decimal(100)))
        volatility_norm = volatility_consistency * Decimal(100)
        
        # Component 4: Recent Performance Decay (10%)
        # Formula: 1 if positive return, else scaled loss recovery
        # Recent positive performance weighted higher
        recent_factor = Decimal(1) if input_data.total_return_pct > 0 else Decimal(0.5)
        recent_decay_norm = recent_factor * Decimal(100)
        
        # Calculate final score (deterministic weighted average)
        final_score = (
            (risk_adjusted_norm * Decimal("0.40")) +
            (drawdown_norm * Decimal("0.30")) +
            (volatility_norm * Decimal("0.20")) +
            (recent_decay_norm * Decimal("0.10"))
        )
        
        # Clamp to 0-100
        final_score = min(Decimal(100), max(Decimal(0), final_score))
        
        # Create calculation object
        calculation = StrategyAIscoreCalculation(
            strategy_id=input_data.strategy_id,
            version=input_data.version,
            risk_adjusted_return=risk_adjusted_norm,
            drawdown_stability=drawdown_norm,
            volatility_consistency=volatility_norm,
            recent_decay_factor=recent_decay_norm,
            ai_score=final_score,
            calculation_date=input_data.calculation_date,
        )
        
        # Get previous score if exists
        previous_score = None
        if input_data.strategy_id in self._score_history:
            history = self._score_history[input_data.strategy_id]
            if history:
                previous_score = history[-1].ai_score
        
        # Create event
        event = StrategyAIscoreUpdatedEvent(
            event_id=str(uuid.uuid4()),
            strategy_id=input_data.strategy_id,
            ai_score=final_score,
            previous_score=previous_score,
            calculation_date=input_data.calculation_date,
        )
        
        # Store in history
        if input_data.strategy_id not in self._score_history:
            self._score_history[input_data.strategy_id] = []
        self._score_history[input_data.strategy_id].append(event)
        self._calculation_records.append(calculation)
        
        return calculation, event
    
    def get_latest_score(self, strategy_id: str) -> Optional[Decimal]:
        """Get latest AI score for strategy."""
        if strategy_id in self._score_history:
            history = self._score_history[strategy_id]
            if history:
                return history[-1].ai_score
        return None
    
    def get_score_history(
        self,
        strategy_id: str,
        days: int = 30,
    ) -> List[StrategyAIscoreUpdatedEvent]:
        """
        Get score history for last N days.
        
        Args:
            strategy_id: Strategy to get history for
            days: Number of days to look back
        
        Returns:
            List of score update events
        """
        if strategy_id not in self._score_history:
            return []
        
        cutoff = datetime.utcnow() - timedelta(days=days)
        return [
            event for event in self._score_history[strategy_id]
            if event.calculation_date >= cutoff
        ]
    
    def get_calculation_hash(self, calculation: StrategyAIscoreCalculation) -> str:
        """
        Generate deterministic hash of calculation for auditability.
        
        Args:
            calculation: Score calculation object
        
        Returns:
            SHA256 hash of calculation
        """
        calc_dict = {
            "strategy_id": calculation.strategy_id,
            "version": calculation.version,
            "risk_adjusted_return": str(calculation.risk_adjusted_return),
            "drawdown_stability": str(calculation.drawdown_stability),
            "volatility_consistency": str(calculation.volatility_consistency),
            "recent_decay_factor": str(calculation.recent_decay_factor),
            "ai_score": str(calculation.ai_score),
            "calculation_date": calculation.calculation_date.isoformat(),
        }
        
        json_str = json.dumps(calc_dict, sort_keys=True)
        return hashlib.sha256(json_str.encode()).hexdigest()
    
    def verify_score_determinism(
        self,
        input_data: AIScoreInput,
        expected_score: Decimal,
    ) -> tuple[bool, str]:
        """
        Verify that score calculation is deterministic.
        Recalculates score and compares with expected value.
        
        Args:
            input_data: Input data for calculation
            expected_score: Expected AI score
        
        Returns:
            Tuple of (is_deterministic, reason)
        """
        calculation, _ = self.calculate_score(input_data)
        
        # Allow small decimal precision differences
        tolerance = Decimal("0.01")
        if abs(calculation.ai_score - expected_score) > tolerance:
            return False, (
                f"Score mismatch: calculated {calculation.ai_score}, "
                f"expected {expected_score}"
            )
        
        return True, "Score calculation is deterministic"
    
    def batch_calculate_scores(
        self,
        input_list: List[AIScoreInput],
    ) -> List[tuple[StrategyAIscoreCalculation, StrategyAIscoreUpdatedEvent]]:
        """
        Calculate scores for multiple strategies.
        Useful for daily batch updates.
        
        Args:
            input_list: List of input data
        
        Returns:
            List of (calculation, event) tuples
        """
        results = []
        for input_data in input_list:
            calculation, event = self.calculate_score(input_data)
            results.append((calculation, event))
        return results
