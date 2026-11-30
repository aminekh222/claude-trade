
import numpy as np
import pandas as pd


def generate_signals(
    df: pd.DataFrame,
    max_buy_rsi: float | None = None,
) -> pd.DataFrame:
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

    if max_buy_rsi is not None:
        if (
            not np.isfinite(max_buy_rsi)
            or not 0 <= max_buy_rsi <= 100
        ):
            raise ValueError("max_buy_rsi must be between 0 and 100.")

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

    if max_buy_rsi is not None:
        buy &= result["rsi"] <= max_buy_rsi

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
        "Price above EMA200; RSI within allowed range; "
        "MACD above signal; volume confirmed"
    )

    result.loc[sell, "signal_reason"] = (
        "Price below EMA200; RSI < 50; "
        "MACD below signal; volume confirmed"
    )

    return result
