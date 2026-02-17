"""Strategy Integration Layer - Combine rules + AI advisory.

Integrates AI advisory with existing rule-based signals.
AI can only reduce or block trades, never create them.
Rules always dominate.
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Tuple
import logging

from ..engine.advisory_signal import AIAdvisorySignal, AdvisoryAction


logger = logging.getLogger(__name__)


@dataclass
class RuleSignal:
    """Rule-based signal from trading rules."""
    signal_type: str  # "long", "short", "hold"
    strength: float   # 0.0 - 1.0
    reasons: list


@dataclass
class CombinedSignal:
    """Combined rule + AI signal."""
    
    final_signal_type: str  # "long", "short", "hold"
    should_execute: bool
    position_multiplier: float  # Factor to apply to position size
    reasons: list
    rule_signal: RuleSignal
    ai_advisory: AIAdvisorySignal


class RuleCombiner:
    """Combines AIs advisory with rule signals.
    
    Rules:
    - AI can only reduce confidence or block
    - AI cannot create new trades
    - Rules always dominate
    - Position sizing can be modified by AI confidence
    """
    
    def __init__(self):
        """Initialize combiner."""
        pass
    
    def combine_signals(
        self,
        rule_signal: RuleSignal,
        ai_advisory: AIAdvisorySignal,
    ) -> CombinedSignal:
        """Combine rule and AI signals.
        
        Args:
            rule_signal: Signal from rule engine
            ai_advisory: Signal from AI advisory
        
        Returns:
            Combined final signal
        """
        reasons = []
        
        # START: Rules dominate
        final_signal_type = rule_signal.signal_type
        should_execute = rule_signal.signal_type in ["long", "short"]
        position_multiplier = 1.0
        
        reasons.append(f"Rule signal: {rule_signal.signal_type} (strength: {rule_signal.strength:.2f})")
        
        # APPLY AI ADVISORY
        if ai_advisory.is_neutral():
            # Neutral AI: no modification
            reasons.append("AI neutral - no modification")
        
        elif ai_advisory.is_trade_allowed():
            # AI allows but may reduce
            position_multiplier = ai_advisory.risk_multiplier
            reasons.append(
                f"AI allows with {ai_advisory.action.value} "
                f"(confidence: {ai_advisory.confidence_score:.2f})"
            )
        
        else:
            # AI blocks trade
            if should_execute:
                final_signal_type = "hold"
                should_execute = False
                reasons.append(
                    f"AI blocks trade (action: {ai_advisory.action.value}, "
                    f"reason: {ai_advisory.reason})"
                )
        
        # Create combined signal
        combined = CombinedSignal(
            final_signal_type=final_signal_type,
            should_execute=should_execute,
            position_multiplier=position_multiplier,
            reasons=reasons,
            rule_signal=rule_signal,
            ai_advisory=ai_advisory,
        )
        
        # Log
        logger.info(
            f"Combined signal: {final_signal_type} "
            f"(execute={should_execute}, multiplier={position_multiplier:.2f})"
        )
        
        return combined
    
    def apply_position_sizing(
        self,
        base_position_size: float,
        combined_signal: CombinedSignal,
    ) -> float:
        """Apply AI-modified position sizing.
        
        Args:
            base_position_size: Base size from rules
            combined_signal: Combined signal with multiplier
        
        Returns:
            Adjusted position size
        """
        if not combined_signal.should_execute:
            return 0.0
        
        adjusted_size = base_position_size * combined_signal.position_multiplier
        
        logger.info(
            f"Position sizing: {base_position_size} * {combined_signal.position_multiplier:.2f} "
            f"= {adjusted_size}"
        )
        
        return adjusted_size
    
    def should_skip_trade(self, combined_signal: CombinedSignal) -> bool:
        """Check if trade should be skipped.
        
        Args:
            combined_signal: Combined signal
        
        Returns:
            True if trade should be skipped
        """
        return not combined_signal.should_execute


class StrategyAdapter:
    """Adapts existing strategy to include AI advisory.
    
    Bridge between rule engine and AI advisory engine.
    """
    
    def __init__(self, rule_combiner: RuleCombiner):
        """Initialize adapter.
        
        Args:
            rule_combiner: Combiner for merging signals
        """
        self.rule_combiner = rule_combiner
    
    def adapt_strategy_signal(
        self,
        rule_signal: RuleSignal,
        ai_advisory: AIAdvisorySignal,
        base_position_size: float,
    ) -> Tuple[str, float, list]:
        """Adapt strategy signal to include AI advisory.
        
        Args:
            rule_signal: Signal from rule strategy
            ai_advisory: AI advisory signal
            base_position_size: Base position size from rules
        
        Returns:
            (final_signal_type, final_position_size, reasons)
        """
        # Combine signals
        combined = self.rule_combiner.combine_signals(rule_signal, ai_advisory)
        
        # Apply position sizing
        final_size = self.rule_combiner.apply_position_sizing(
            base_position_size, combined
        )
        
        return combined.final_signal_type, final_size, combined.reasons
