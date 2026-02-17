from pathlib import Path
import pandas as pd

EXPECTED_COLUMNS = [
    "open_time",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "close_time",
    "quote_asset_volume",
    "number_of_trades",
    "taker_buy_base_asset_volume",
    "taker_buy_quote_asset_volume",
    "ignore",
]

DATA_FILE = Path("data/candles.csv")


def load_candles() -> pd.DataFrame:
    if not DATA_FILE.exists():
        raise ValueError("candles.csv not found")

    df = pd.read_csv(DATA_FILE)

    # 1️⃣ Column validation
    if list(df.columns) != EXPECTED_COLUMNS:
        raise ValueError("Invalid OHLC schema")

    # 2️⃣ Type enforcement
    numeric_cols = EXPECTED_COLUMNS.copy()
    numeric_cols.remove("ignore")

    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="raise")

    # 3️⃣ Timestamp sanity
    if not df["open_time"].is_monotonic_increasing:
        raise ValueError("Timestamps not increasing")

    # 4️⃣ OHLC sanity
    if not (
        (df["high"] >= df[["open", "close"]].max(axis=1)).all()
        and (df["low"] <= df[["open", "close"]].min(axis=1)).all()
    ):
        raise ValueError("Invalid OHLC price relationships")

    return df



# import csv
# from pathlib import Path

# DATA_FILE = Path("data/candles.csv")

# REQUIRED_COLUMNS = [
#     "open_time", "open", "high", "low", "close", "volume",
#     "close_time", "quote_asset_volume", "number_of_trades",
#     "taker_buy_base_asset_volume", "taker_buy_quote_asset_volume", "ignore"
# ]

# def load_candles():
#     if not DATA_FILE.exists():
#         raise ValueError("candles.csv not found")

#     candles = []

#     with DATA_FILE.open() as f:
#         reader = csv.DictReader(f)

#         if reader.fieldnames != REQUIRED_COLUMNS:
#             raise ValueError("Invalid OHLC schema")

#         for row in reader:
#             candles.append({
#                 "open_time": int(row["open_time"]),
#                 "open": float(row["open"]),
#                 "high": float(row["high"]),
#                 "low": float(row["low"]),
#                 "close": float(row["close"]),
#                 "volume": float(row["volume"]),
#             })

#     if not candles:
#         return []

#     # ✅ Sort candles by time (CRITICAL)
#     candles.sort(key=lambda x: x["open_time"])

#     # ✅ Validate strictly increasing time
#     for i in range(1, len(candles)):
#         if candles[i]["open_time"] <= candles[i - 1]["open_time"]:
#             raise ValueError("Timestamps not increasing")

#     return candles





# import pandas as pd
# from app.config import settings
# from app.validator import validate_candles

# def load_candles():
#     path = f"data/{settings.DATASET}/{settings.DATA_VERSION}/candles.csv"

#     df = pd.read_csv(
#         path,
#         header=None,
#         names=[
#             "open_time","open","high","low","close",
#             "volume","close_time","quote_volume",
#             "trades","taker_base","taker_quote","ignore"
#         ]
#     )

#     df = df[[
#         "open_time","open","high","low","close",
#         "volume","close_time","trades"
#     ]]

#     validate_candles(df)

#     return df.to_dict(orient="records")
