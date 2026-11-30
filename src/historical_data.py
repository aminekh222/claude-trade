import time

import httpx
import pandas as pd


BASE_URL = "https://data-api.binance.vision"

ALLOWED_SYMBOLS = {"BTCUSDT", "ETHUSDT"}

ALLOWED_INTERVALS = {
    "1m", "5m", "15m", "30m",
    "1h", "4h", "1d", "1w"
}

COLUMNS = [
    "open_time", "open", "high", "low", "close",
    "volume", "close_time", "quote_volume", "trades"
]


def fetch_historical_klines(
    symbol: str,
    interval: str = "1h",
    days: int = 30
) -> pd.DataFrame:
    """Fetch historical, fully closed Binance Spot candles."""

    symbol = symbol.upper().strip()

    if symbol not in ALLOWED_SYMBOLS:
        raise ValueError("Only BTCUSDT and ETHUSDT are allowed.")

    if interval not in ALLOWED_INTERVALS:
        raise ValueError("Unsupported interval.")

    if not isinstance(days, int) or isinstance(days, bool) or not 1 <= days <= 365:
        raise ValueError("Days must be an integer between 1 and 365.")

    end_ms = int(time.time() * 1000)
    start_ms = end_ms - days * 24 * 60 * 60 * 1000

    all_rows = []
    next_start = start_ms

    try:
        with httpx.Client(timeout=30.0) as client:
            while next_start < end_ms:
                response = client.get(
                    f"{BASE_URL}/api/v3/klines",
                    params={
                        "symbol": symbol,
                        "interval": interval,
                        "startTime": next_start,
                        "endTime": end_ms,
                        "limit": 1000
                    }
                )

                response.raise_for_status()
                rows = response.json()

                if not rows:
                    break

                all_rows.extend(row[:9] for row in rows)

                last_open_time = int(rows[-1][0])
                next_start = last_open_time + 1

                if len(rows) < 1000:
                    break

    except httpx.HTTPError as exc:
        raise RuntimeError(
            f"Binance historical data error: {exc}"
        ) from exc

    if not all_rows:
        raise RuntimeError("Binance returned no historical candles.")

    df = pd.DataFrame(all_rows, columns=COLUMNS)

    df = df.drop_duplicates(subset=["open_time"])
    df = df.sort_values("open_time").reset_index(drop=True)

    now_ms = int(time.time() * 1000)

    df = df[
        (df["open_time"].astype("int64") >= start_ms)
        & (df["close_time"].astype("int64") < now_ms)
    ].copy()

    if df.empty:
        raise RuntimeError("No fully closed historical candles found.")

    numeric_columns = [
        "open", "high", "low", "close",
        "volume", "quote_volume"
    ]

    for column in numeric_columns:
        df[column] = pd.to_numeric(df[column], errors="raise")

    df["open_time"] = pd.to_datetime(
        df["open_time"], unit="ms", utc=True
    )

    df["close_time"] = pd.to_datetime(
        df["close_time"], unit="ms", utc=True
    )

    df["trades"] = pd.to_numeric(
        df["trades"], errors="raise"
    ).astype("int64")

    df.attrs["symbol"] = symbol
    df.attrs["interval"] = interval

    return df
