import pandas as pd

EMA_WINDOWS = [3, 5, 20]

def add_features(candles: list[dict]) -> list[dict]:
    df = pd.DataFrame(candles)

    if "close" not in df.columns:
        raise ValueError("Missing close price")

    # Returns
    df["return"] = df["close"].pct_change()

    # EMAs
    for window in EMA_WINDOWS:
        df[f"ema_{window}"] = df["close"].ewm(
            span=window,
            adjust=False
        ).mean()

    # EMA spreads (trend strength)
    df["ema_spread_3_5"] = df["ema_3"] - df["ema_5"]
    df["ema_spread_5_20"] = df["ema_5"] - df["ema_20"]

    # Remove unstable early rows
    df = df.dropna()

    return df.to_dict(orient="records")


# import pandas as pd

# def add_features(candles: list[dict]) -> list[dict]:
#     df = pd.DataFrame(candles)

#     df["return"] = df["close"].pct_change()
#     df["ema20"] = df["close"].ewm(span=20, adjust=False).mean()

#     df = df.dropna()

#     return df.to_dict(orient="records")
