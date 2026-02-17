def decide(features: dict) -> str:
    if (
        features["ema_3"] > features["ema_5"] > features["ema_20"]
        and features["ema_spread_3_5"] > 0
    ):
        return "BUY"

    if (
        features["ema_3"] < features["ema_5"] < features["ema_20"]
        and features["ema_spread_3_5"] < 0
    ):
        return "SELL"

    return "HOLD"
