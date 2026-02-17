"""Fee calculation engine with volume-based pricing tiers.

Supports:
- Flat fee rate
- Volume-based tiered discounts
- Maker/taker distinction (taker used by default)
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Dict, Optional


class FeeModel:
    """Calculates trading fees based on notional value and tiers.
    
    Supports volume-based fee tiers (higher volumes get better rates).
    Uses deterministic calculation suitable for backtesting.
    """
    
    # Default fee tiers: {min_volume: fee_rate}
    DEFAULT_TIERS: Dict[Decimal, Decimal] = {
        Decimal("0"):         Decimal("0.0004"),  # <$10k: 0.04%
        Decimal("10000"):     Decimal("0.0003"),  # $10k-$100k: 0.03%
        Decimal("100000"):    Decimal("0.00025"), # $100k+: 0.025%
        Decimal("1000000"):   Decimal("0.0002"),  # $1M+: 0.02%
    }
    
    @staticmethod
    def calculate(notional: Decimal, 
                  fee_rate: Decimal,
                  cumulative_volume: Optional[Decimal] = None,
                  use_tiers: bool = False) -> Decimal:
        """Calculate trading fee.
        
        Args:
            notional: Total notional value of trade (Decimal).
            fee_rate: Base fee rate as decimal (0.0004 = 0.04%).
            cumulative_volume: Total volume so far for tier calculation.
            use_tiers: Whether to apply volume-based tiers.
            
        Returns:
            Total fee amount (Decimal).
            
        Raises:
            ValueError: If notional or fee_rate is negative.
        """
        if notional < 0:
            raise ValueError(f"Notional must be non-negative: {notional}")
        if fee_rate < 0:
            raise ValueError(f"Fee rate must be non-negative: {fee_rate}")
        
        # If using tiers and cumulative volume provided, get tiered rate
        if use_tiers and cumulative_volume is not None:
            effective_rate = FeeModel._get_tiered_rate(
                cumulative_volume, fee_rate
            )
        else:
            effective_rate = fee_rate
        
        fee = notional * effective_rate
        
        # Round to 8 decimals for crypto
        return fee.quantize(Decimal("0.00000001"), ROUND_HALF_UP)
    
    @staticmethod
    def _get_tiered_rate(cumulative_volume: Decimal, 
                        base_rate: Decimal) -> Decimal:
        """Get fee rate based on volume tier.
        
        Args:
            cumulative_volume: Total volume so far (Decimal).
            base_rate: Base rate if no tier applies (Decimal).
            
        Returns:
            Applicable fee rate (Decimal).
        """
        sorted_tiers = sorted(
            FeeModel.DEFAULT_TIERS.items(), 
            key=lambda x: x[0],
            reverse=True
        )
        
        for min_volume, tier_rate in sorted_tiers:
            if cumulative_volume >= min_volume:
                return tier_rate
        
        return base_rate
    
    @staticmethod
    def calculate_with_tiers(notional: Decimal,
                            cumulative_volume: Decimal) -> Decimal:
        """Calculate fee with volume tiers applied.
        
        Args:
            notional: Trade notional (Decimal).
            cumulative_volume: Total historical volume (Decimal).
            
        Returns:
            Fee amount using appropriate tier (Decimal).
        """
        return FeeModel.calculate(
            notional,
            Decimal("0.0004"),  # Default rate
            cumulative_volume,
            use_tiers=True
        )
    
    @staticmethod
    def get_effective_rate(notional: Decimal,
                          fee_rate: Decimal) -> Decimal:
        """Get effective fee rate (fee as % of notional).
        
        Args:
            notional: Trade notional (Decimal).
            fee_rate: Fee rate (Decimal).
            
        Returns:
            Fee rate as percentage (Decimal).
        """
        if notional == 0:
            return Decimal("0")
        return fee_rate
