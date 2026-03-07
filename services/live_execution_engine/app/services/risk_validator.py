"""Risk validator service."""

async def validate_order(user_id, symbol, quantity, side, available_balance, risk_limit):
    """Validate order with risk engine."""
    # In production, call risk service
    return True
