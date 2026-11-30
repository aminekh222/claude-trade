import sys
from pathlib import Path

import pandas as pd

from historical_data import fetch_historical_klines
from indicators import add_indicators
from signals import generate_signals
from performance import calculate_performance


REQUIRED_COLUMNS = [
    "close",
    "rsi",
    "ema_200",
    "macd",
    "macd_signal",
    "volume_ratio",
]


def run_backtest(
    df: pd.DataFrame,
    initial_balance: float = 1000.0,
    fee_rate: float = 0.001,
    allocation_pct: float = 0.10,
) -> dict:
    """Run a spot-only backtest using next-candle-open execution."""

    if df.empty or len(df) < 210:
        raise ValueError("At least 210 candles are required.")

    if initial_balance <= 0:
        raise ValueError("Initial balance must be positive.")

    if not 0 <= fee_rate < 1:
        raise ValueError("Invalid fee rate.")

    if not 0 < allocation_pct <= 1:
        raise ValueError("Invalid allocation percentage.")

    data = add_indicators(df.copy()).reset_index(drop=True)

    valid = data[REQUIRED_COLUMNS].notna().all(axis=1)
    valid_data = data.loc[valid].copy()

    if valid_data.empty:
        raise ValueError("No valid indicator rows available.")

    signaled = generate_signals(valid_data)
    signal_map = signaled["signal"].to_dict()

    cash = float(initial_balance)
    position = None
    trades = []
    equity_curve = [cash]

    for i in range(len(data) - 1):
        signal = signal_map.get(i, "HOLD")

        # Execute the signal at the NEXT candle's open.
        next_candle = data.iloc[i + 1]
        execution_price = float(next_candle["open"])

        if signal == "BUY" and position is None:
            budget = cash * allocation_pct

            quantity = budget / (
                execution_price * (1 + fee_rate)
            )

            entry_fee = quantity * execution_price * fee_rate
            entry_cost = quantity * execution_price + entry_fee

            if quantity > 0 and entry_cost <= cash:
                cash -= entry_cost

                position = {
                    "entry_price": execution_price,
                    "quantity": quantity,
                    "entry_fee": entry_fee,
                    "entry_cost": entry_cost,
                    "entry_time": next_candle["open_time"],
                }

        elif signal == "SELL" and position is not None:
            quantity = position["quantity"]

            gross_proceeds = quantity * execution_price
            exit_fee = gross_proceeds * fee_rate
            net_proceeds = gross_proceeds - exit_fee

            realized_pnl = net_proceeds - position["entry_cost"]
            cash += net_proceeds

            trades.append({
                "entry_time": position["entry_time"],
                "exit_time": next_candle["open_time"],
                "entry_price": position["entry_price"],
                "exit_price": execution_price,
                "quantity": quantity,
                "entry_fee": position["entry_fee"],
                "exit_fee": exit_fee,
                "realized_pnl": realized_pnl,
            })

            position = None

        # Mark the portfolio to market at the candle close.
        close_price = float(next_candle["close"])

        positions_value = (
            position["quantity"] * close_price
            if position is not None
            else 0.0
        )

        equity_curve.append(cash + positions_value)

    metrics = calculate_performance(trades, equity_curve)

    last_close = float(data.iloc[-1]["close"])

    open_position = None
    if position is not None:
        open_position = {
            "quantity": position["quantity"],
            "entry_price": position["entry_price"],
            "last_price": last_close,
            "unrealized_pnl": (
                position["quantity"] * last_close
                - position["entry_cost"]
            ),
        }

    return {
        "metrics": metrics,
        "trades": trades,
        "cash": cash,
        "open_position": open_position,
        "ending_equity": equity_curve[-1],
        "equity_curve": equity_curve,
        "candles": len(data),
        "valid_signal_candles": len(valid_data),
    }


def print_report(symbol: str, result: dict) -> None:
    metrics = result["metrics"]

    print(f"\n========== BACKTEST: {symbol} ==========")
    print("Candles:", result["candles"])
    print("Valid signal candles:", result["valid_signal_candles"])
    print("Closed trades:", metrics["total_trades"])
    print("Wins:", metrics["wins"])
    print("Losses:", metrics["losses"])
    print(f"Total PnL: {metrics['total_pnl']:.4f} USDT")
    print(f"Win Rate: {metrics['win_rate']:.2f}%")

    if metrics["profit_factor"] == float("inf"):
        print("Profit Factor: Infinite")
    else:
        print(f"Profit Factor: {metrics['profit_factor']:.4f}")

    print(
        f"Maximum Drawdown: "
        f"{metrics['max_drawdown']:.4f} USDT"
    )
    print(
        f"Maximum Drawdown %: "
        f"{metrics['max_drawdown_pct']:.2f}%"
    )

    print(f"Cash: {result['cash']:.4f} USDT")
    print(f"Ending Equity: {result['ending_equity']:.4f} USDT")
    print("Open position:", result["open_position"])
    print("========================================")


if __name__ == "__main__":
    for symbol in ("BTCUSDT", "ETHUSDT"):
        print(f"\nDownloading {symbol} historical data...")

        candles = fetch_historical_klines(
            symbol=symbol,
            interval="1h",
            days=30,
        )

        result = run_backtest(
            candles,
            initial_balance=1000,
            fee_rate=0.001,
            allocation_pct=0.10,
        )

        print_report(symbol, result)
