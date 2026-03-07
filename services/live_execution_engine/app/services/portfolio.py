"""Portfolio service."""

async def get_portfolio_state(user_id: str):
    """Get portfolio state for user."""
    # In production, call wallet/accounting service
    return {
        "total_value": 100000,
        "available_balance": 10000,
        "position": 0
    }
