from pydantic import BaseModel

class TradeRequest(BaseModel):
    symbol: str
    side: str           # BUY or SELL
    price: float
    size: float
    stop_loss: float
    account_balance: float
