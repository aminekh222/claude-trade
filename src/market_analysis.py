import time

import httpx
import pandas as pd

from indicators import add_indicators


BASE_URL = "https://data-api.binance.vision"

ALLOWED_SYMBOLS = {"BTCUSDT", "ETHUSDT"}

ALLOWED_INTERVALS = {
    "1m", "5m", "15m", "30m",
    "1h", "4h", "1d", "1w"
}


def fetch_market_analysis(
    symbol: str,
    interval: str = "1h",
    limit: int = 250
) -> pd.DataFrame:
    """Fetch closed Binance Spot candles and calculate indicators."""

    symbol = symbol.upper().strip()

    if symbol not in ALLOWED_SYMBOLS:
        raise ValueError("Only BTCUSDT and ETHUSDT are allowed.")

    if interval not in ALLOWED_INTERVALS:
        raise ValueError("Unsupported interval.")

    if not isinstance(limit, int) or not 1 <= limit <= 500:
        raise ValueError("Limit must be between 1 and 500.")

    try:
        response = httpx.get(
            f"{BASE_URL}/api/v3/klines",
            params={
                "symbol": symbol,
                "interval": interval,
                "limit": limit
            },
            timeout=20.0
        )
        response.raise_for_status()
        rows = response.json()

    except httpx.HTTPError as exc:
        raise RuntimeError(f"Binance API error: {exc}") from exc

    columns = [
        "open_time", "open", "high", "low", "close",
        "volume", "close_time", "quote_volume", "trades"
    ]

    df = pd.DataFrame([row[:9] for row in rows], columns=columns)

    if df.empty:
        raise RuntimeError("Binance returned no candle data.")

    # Keep only fully closed candles.
    now_ms = int(time.time() * 1000)
    df = df[df["close_time"].astype("int64") < now_ms].copy()

    if df.empty:
        raise RuntimeError("No closed candles available.")

    for column in [
        "open", "high", "low", "close",
        "volume", "quote_volume"
    ]:
        df[column] = pd.to_numeric(df[column], errors="raise")

    df["open_time"] = pd.to_datetime(
        df["open_time"], unit="ms", utc=True
    )

    df["close_time"] = pd.to_datetime(
        df["close_time"], unit="ms", utc=True
    )

    result = add_indicators(df)

    result.attrs["symbol"] = symbol
    result.attrs["interval"] = interval

    return result


if __name__ == "__main__":
    for symbol in ("BTCUSDT", "ETHUSDT"):
        print(f"\n--- {symbol} | 1h ---")

        analysis = fetch_market_analysis(symbol)

        columns = [
            "close", "rsi", "ema_200",
            "macd", "macd_signal",
            "atr", "volume_ratio"
        ]

        print(analysis[columns].tail(3).to_string())

