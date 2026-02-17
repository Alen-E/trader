from app.config import (
    MAX_POSITION_SIZE,
    MAX_LOSS_PER_TRADE
)

def approve_trade(trade):
    if trade.size > MAX_POSITION_SIZE:
        return False, "Position size too large"

    loss_pct = abs(trade.price - trade.stop_loss) / trade.price

    if loss_pct > MAX_LOSS_PER_TRADE:
        return False, "Stop loss too far"

    return True, "Approved"
