import numpy as np
import pandas as pd


REQUIRED_COLUMNS = ["open", "high", "low", "close", "volume"]


def validate_ohlcv(df: pd.DataFrame) -> None:
    """Validate Binance OHLCV candle data."""
    if not isinstance(df, pd.DataFrame):
        raise TypeError("Input must be a pandas DataFrame.")

    missing = set(REQUIRED_COLUMNS) - set(df.columns)
    if missing:
        raise ValueError(f"Missing columns: {sorted(missing)}")

    if df.empty:
        raise ValueError("OHLCV data cannot be empty.")

    for column in REQUIRED_COLUMNS:
        values = pd.to_numeric(df[column], errors="coerce")
        if values.isna().any() or not np.isfinite(values).all():
            raise ValueError(f"Invalid values in column: {column}")

    if (df[["open", "high", "low", "close"]] <= 0).any().any():
        raise ValueError("OHLC prices must be positive.")

    if (df["volume"] < 0).any():
        raise ValueError("Volume cannot be negative.")

    if (df["high"] < df["low"]).any():
        raise ValueError("High cannot be lower than Low.")


def add_indicators(
    df: pd.DataFrame,
    rsi_period: int = 14,
    ema_period: int = 200,
    macd_fast: int = 12,
    macd_slow: int = 26,
    macd_signal: int = 9,
    atr_period: int = 14,
    volume_period: int = 20,
) -> pd.DataFrame:
    """Return OHLCV data enriched with technical indicators."""
    validate_ohlcv(df)

    periods = [
        rsi_period, ema_period, macd_fast,
        macd_slow, macd_signal, atr_period, volume_period
    ]

    if any(not isinstance(p, int) or p <= 0 for p in periods):
        raise ValueError("All indicator periods must be positive integers.")

    if macd_fast >= macd_slow:
        raise ValueError("MACD fast period must be smaller than slow period.")

    result = df.copy()

    for column in REQUIRED_COLUMNS:
        result[column] = pd.to_numeric(result[column], errors="raise")

    close = result["close"]
    high = result["high"]
    low = result["low"]

    # RSI (Wilder smoothing)
    delta = close.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.ewm(
        alpha=1 / rsi_period,
        min_periods=rsi_period,
        adjust=False
    ).mean()

    avg_loss = loss.ewm(
        alpha=1 / rsi_period,
        min_periods=rsi_period,
        adjust=False
    ).mean()

    rs = avg_gain / avg_loss.replace(0, np.nan)
    result["rsi"] = 100 - (100 / (1 + rs))

    result.loc[(avg_loss == 0) & (avg_gain > 0), "rsi"] = 100
    result.loc[(avg_loss == 0) & (avg_gain == 0), "rsi"] = 50

    # EMA
    result[f"ema_{ema_period}"] = close.ewm(
        span=ema_period,
        adjust=False,
        min_periods=ema_period
    ).mean()

    # MACD
    fast_ema = close.ewm(span=macd_fast, adjust=False).mean()
    slow_ema = close.ewm(span=macd_slow, adjust=False).mean()

    result["macd"] = fast_ema - slow_ema
    result["macd_signal"] = result["macd"].ewm(
        span=macd_signal,
        adjust=False
    ).mean()
    result["macd_histogram"] = result["macd"] - result["macd_signal"]

    # ATR (Wilder smoothing)
    previous_close = close.shift(1)

    true_range = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs(),
        ],
        axis=1
    ).max(axis=1)

    result["atr"] = true_range.ewm(
        alpha=1 / atr_period,
        min_periods=atr_period,
        adjust=False
    ).mean()

    # Volume
    result["volume_sma"] = result["volume"].rolling(
        window=volume_period,
        min_periods=volume_period
    ).mean()

    result["volume_ratio"] = (
        result["volume"] / result["volume_sma"].replace(0, np.nan)
    )

    return result
