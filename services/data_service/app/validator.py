def validate_candles(df):
    if df.isnull().any().any():
        raise ValueError("NaN detected in candles")

    if not df["open_time"].is_monotonic_increasing:
        raise ValueError("Timestamps not increasing")

    if (df["high"] < df["low"]).any():
        raise ValueError("High < Low detected")

    if ((df["close"] < df["low"]) | (df["close"] > df["high"])).any():
        raise ValueError("Close outside range")

    if (df["volume"] < 0).any():
        raise ValueError("Negative volume detected")
