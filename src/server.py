import re
import httpx
from mcp.server import MCPServer

mcp = MCPServer("Binance Market Data")

BASE_URL = "https://data-api.binance.vision"

ALLOWED_SYMBOLS = {"BTCUSDT", "ETHUSDT"}

ALLOWED_INTERVALS = {
    "1m", "5m", "15m", "30m",
    "1h", "4h", "1d", "1w"
}


def binance_get(endpoint: str, params: dict = None):
    try:
        response = httpx.get(
            f"{BASE_URL}{endpoint}",
            params=params,
            timeout=15.0
        )
        response.raise_for_status()
        return response.json()
    except httpx.HTTPError as exc:
        raise RuntimeError(f"Binance API error: {exc}") from exc


def validate_symbol(symbol: str):
    symbol = symbol.upper().strip()

    if symbol not in ALLOWED_SYMBOLS:
        raise ValueError("Only BTCUSDT and ETHUSDT are allowed.")

    return symbol


@mcp.tool()
def get_binance_price(symbol: str) -> dict:
    """Get the latest public Binance Spot price for BTCUSDT or ETHUSDT."""

    symbol = validate_symbol(symbol)

    return binance_get(
        "/api/v3/ticker/price",
        {"symbol": symbol}
    )


@mcp.tool()
def get_binance_klines(
    symbol: str,
    interval: str = "1h",
    limit: int = 100
) -> list:
    """Get OHLCV candlestick data for technical analysis."""

    symbol = validate_symbol(symbol)

    if interval not in ALLOWED_INTERVALS:
        raise ValueError("Unsupported interval.")

    if not 1 <= limit <= 500:
        raise ValueError("Limit must be between 1 and 500.")

    rows = binance_get(
        "/api/v3/klines",
        {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
    )

    return [
        {
            "open_time": row[0],
            "open": row[1],
            "high": row[2],
            "low": row[3],
            "close": row[4],
            "volume": row[5],
            "close_time": row[6],
            "quote_volume": row[7],
            "trades": row[8]
        }
        for row in rows
    ]


@mcp.tool()
def get_binance_market_info(symbol: str) -> dict:
    """Get public trading status and market filters."""

    symbol = validate_symbol(symbol)

    data = binance_get(
        "/api/v3/exchangeInfo",
        {"symbol": symbol}
    )

    if not data.get("symbols"):
        raise RuntimeError("Symbol information not found.")

    info = data["symbols"][0]

    return {
        "symbol": info["symbol"],
        "status": info["status"],
        "base_asset": info["baseAsset"],
        "quote_asset": info["quoteAsset"],
        "filters": info["filters"]
    }


@mcp.tool()
def get_binance_recent_trades(
    symbol: str,
    limit: int = 20
) -> list:
    """Get the latest public Spot trades for a supported symbol."""

    symbol = validate_symbol(symbol)

    if not 1 <= limit <= 100:
        raise ValueError("Limit must be between 1 and 100.")

    return binance_get(
        "/api/v3/trades",
        {
            "symbol": symbol,
            "limit": limit
        }
    )


if __name__ == "__main__":
    mcp.run()
