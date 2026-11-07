import numpy as np
import pandas as pd


def generate_signals(df: pd.DataFrame) -> pd.DataFrame:
    """Generate transparent BUY, SELL, or HOLD signals."""

    required = [
        "close",
        "rsi",
        "ema_200",
        "macd",
        "macd_signal",
        "volume_ratio",
    ]

    if df.empty:
        raise ValueError("Input DataFrame is empty.")

    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValueError(f"Missing required columns: {missing}")

    result = df.copy()

    numeric = result[required].apply(
        pd.to_numeric, errors="coerce"
    )

    if numeric.isna().any().any():
        raise ValueError("Indicator data contains missing or invalid values.")

    if not np.isfinite(numeric.to_numpy()).all():
        raise ValueError("Indicator data contains infinite values.")

    result[required] = numeric

    buy = (
        (result["close"] > result["ema_200"])
        & (result["rsi"] >= 50)
        & (result["macd"] > result["macd_signal"])
        & (result["volume_ratio"] >= 1)
    )

    sell = (
        (result["close"] < result["ema_200"])
        & (result["rsi"] < 50)
        & (result["macd"] < result["macd_signal"])
        & (result["volume_ratio"] >= 1)
    )

    result["signal"] = "HOLD"
    result.loc[buy, "signal"] = "BUY"
    result.loc[sell, "signal"] = "SELL"

    result["signal_reason"] = "Conditions not fully met"

    result.loc[buy, "signal_reason"] = (
        "Price above EMA200; RSI >= 50; "
        "MACD above signal; volume confirmed"
    )

    result.loc[sell, "signal_reason"] = (
        "Price below EMA200; RSI < 50; "
        "MACD below signal; volume confirmed"
    )

    return result
