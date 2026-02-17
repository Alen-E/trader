"""Deterministic slippage model for exchange execution simulation.

Slippage is applied based on trade side:
- BUY: Price increases (worse for buyer)
- SELL: Price decreases (worse for seller)

This is deterministic and repeatable for backtesting.
"""

from decimal import Decimal, ROUND_HALF_UP
from typing import Tuple


class SlippageModel:
    """Deterministic slippage calculation.
    
    Slippage represents the negative price impact of execution.
    Larger orders have worse slippage in real markets, but this model
    uses a fixed rate for determinism (suitable for backtesting).
    """
    
    @staticmethod
    def apply(price: Decimal, slippage_bps: Decimal, side: str) -> Decimal:
        """Apply deterministic slippage to a price.
        
        Args:
            price: Market price (Decimal).
            slippage_bps: Slippage in basis points (5 = 0.05%).
            side: "BUY" or "SELL".
            
        Returns:
            Execution price after slippage (Decimal).
            
        Raises:
            ValueError: If price is negative or slippage_bps is invalid.
        """
        if price < 0:
            raise ValueError(f"Price must be non-negative: {price}")
        if slippage_bps < 0:
            raise ValueError(f"Slippage must be non-negative: {slippage_bps}")
        if side not in ("BUY", "SELL"):
            raise ValueError(f"Side must be BUY or SELL: {side}")
        
        # Convert basis points to decimal factor
        # 5 bps = 0.0005 = 5/10000
        factor = slippage_bps / Decimal("10000")
        
        # BUY: multiply price up (worse for buyer)
        # SELL: multiply price down (worse for seller)
        if side == "BUY":
            execution_price = price * (1 + factor)
        else:  # SELL
            execution_price = price * (1 - factor)
        
        # Round to standard 8 decimals for crypto
        return execution_price.quantize(Decimal("0.00000001"), ROUND_HALF_UP)
    
    @staticmethod
    def calculate_slippage_amount(original_price: Decimal, 
                                  execution_price: Decimal,
                                  side: str) -> Decimal:
        """Calculate absolute slippage amount.
        
        Args:
            original_price: Market price (Decimal).
            execution_price: Execution price after slippage (Decimal).
            side: "BUY" or "SELL".
            
        Returns:
            Absolute slippage amount (positive value, Decimal).
        """
        if side == "BUY":
            # For buys, execution_price > original_price
            slippage = execution_price - original_price
        else:  # SELL
            # For sells, execution_price < original_price
            slippage = original_price - execution_price
        
        return abs(slippage).quantize(Decimal("0.00000001"), ROUND_HALF_UP)
    
    @staticmethod
    def calculate_slippage_bps(original_price: Decimal,
                              execution_price: Decimal) -> Decimal:
        """Calculate slippage as basis points.
        
        Args:
            original_price: Market price (Decimal).
            execution_price: Execution price (Decimal).
            
        Returns:
            Slippage in basis points (Decimal).
        """
        if original_price <= 0:
            return Decimal("0")
        
        slippage_pct = abs(execution_price - original_price) / original_price
        slippage_bps = slippage_pct * Decimal("10000")
        
        return slippage_bps.quantize(Decimal("0.01"), ROUND_HALF_UP)
