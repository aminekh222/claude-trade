
import pandas as pd

from historical_data import fetch_historical_klines
from indicators import add_indicators
from signals import generate_signals
from performance import calculate_performance
from risk_management import RiskManager


REQUIRED_COLUMNS = [
    "close",
    "open",
    "high",
    "low",
    "atr",
    "rsi",
    "ema_200",
    "macd",
    "macd_signal",
    "volume_ratio",
]


def run_risk_managed_backtest(
    df,
    initial_balance=1000.0,
    fee_rate=0.001,
    risk_pct=0.005,
    allocation_pct=0.10,
    daily_loss_pct=0.015,
    weekly_loss_pct=0.03,
    atr_multiplier=2.0,
    reward_risk_ratio=2.0,
):
    """Spot backtest with ATR exits and daily/weekly entry guards."""

    if df.empty or len(df) < 210:
        raise ValueError("At least 210 candles are required.")

    if initial_balance <= 0:
        raise ValueError("Initial balance must be positive.")

    data = add_indicators(df.copy()).reset_index(drop=True)

    valid = data[REQUIRED_COLUMNS].notna().all(axis=1)
    valid_data = data.loc[valid].copy()

    if valid_data.empty:
        raise ValueError("No valid indicator rows available.")

    signaled = generate_signals(valid_data)
    signal_map = signaled["signal"].to_dict()

    manager = RiskManager(
        risk_pct=risk_pct,
        allocation_pct=allocation_pct,
        daily_loss_pct=daily_loss_pct,
        weekly_loss_pct=weekly_loss_pct,
        atr_multiplier=atr_multiplier,
        reward_risk_ratio=reward_risk_ratio,
        fee_rate=fee_rate,
    )

    cash = float(initial_balance)
    position = None
    trades = []
    equity_curve = [cash]

    # Entry and risk-management counters
    buy_signals_seen = 0
    entries_opened = 0
    entries_blocked_daily = 0
    entries_blocked_weekly = 0
    entries_blocked_both = 0
    entries_skipped_position_open = 0
    entries_skipped_insufficient_cash = 0

    daily_key = None
    weekly_key = None
    daily_start_equity = cash
    weekly_start_equity = cash

    def get_equity(price):
        value = cash

        if position is not None:
            value += position["quantity"] * price

        return value

    def close_position(price, timestamp, reason):
        nonlocal cash, position

        quantity = position["quantity"]
        gross = quantity * price
        exit_fee = gross * fee_rate
        net = gross - exit_fee

        pnl = net - position["entry_cost"]
        cash += net

        trades.append({
            "entry_time": position["entry_time"],
            "exit_time": timestamp,
            "entry_price": position["entry_price"],
            "exit_price": price,
            "quantity": quantity,
            "entry_fee": position["entry_fee"],
            "exit_fee": exit_fee,
            "realized_pnl": pnl,
            "stop_loss": position["stop_loss"],
            "take_profit": position["take_profit"],
            "exit_reason": reason,
        })

        position = None

    for i in range(len(data) - 1):
        signal = signal_map.get(i, "HOLD")
        signal_candle = data.iloc[i]
        candle = data.iloc[i + 1]

        timestamp = candle["open_time"]
        candle_open = float(candle["open"])
        candle_high = float(candle["high"])
        candle_low = float(candle["low"])
        candle_close = float(candle["close"])

        # Reset daily and weekly reference equity at UTC boundaries.
        current_day = timestamp.date()
        iso = timestamp.isocalendar()
        current_week = (iso.year, iso.week)

        if current_day != daily_key:
            daily_key = current_day
            daily_start_equity = get_equity(candle_open)

        if current_week != weekly_key:
            weekly_key = current_week
            weekly_start_equity = get_equity(candle_open)

        equity_at_open = get_equity(candle_open)

        daily_blocked = manager.loss_limit_reached(
            daily_start_equity,
            equity_at_open,
            "daily",
        )

        weekly_blocked = manager.loss_limit_reached(
            weekly_start_equity,
            equity_at_open,
            "weekly",
        )

        # A SELL signal closes an existing spot position at candle open.
        if signal == "SELL" and position is not None:
            close_position(candle_open, timestamp, "SIGNAL")

        # Track BUY signals and risk-management decisions.
        if signal == "BUY":
            buy_signals_seen += 1

            if position is not None:
                entries_skipped_position_open += 1

            elif daily_blocked and weekly_blocked:
                entries_blocked_both += 1

            elif daily_blocked:
                entries_blocked_daily += 1

            elif weekly_blocked:
                entries_blocked_weekly += 1

            else:
                atr = float(signal_candle["atr"])

                sizing = manager.calculate_position(
                    equity=equity_at_open,
                    entry_price=candle_open,
                    atr=atr,
                )

                quantity = min(
                    sizing["quantity"],
                    cash / (candle_open * (1 + fee_rate)),
                )

                entry_notional = quantity * candle_open
                entry_fee = entry_notional * fee_rate
                entry_cost = entry_notional + entry_fee

                if quantity > 0 and entry_cost <= cash:
                    cash -= entry_cost

                    position = {
                        "entry_price": candle_open,
                        "quantity": quantity,
                        "entry_fee": entry_fee,
                        "entry_cost": entry_cost,
                        "entry_time": timestamp,
                        "stop_loss": sizing["stop_loss"],
                        "take_profit": sizing["take_profit"],
                    }

                    entries_opened += 1

                else:
                    entries_skipped_insufficient_cash += 1

        # Check stop/target against this candle's OHLC.
        # If both are touched, assume the stop is hit first.
        if position is not None:
            stop = position["stop_loss"]
            target = position["take_profit"]

            if candle_open <= stop:
                close_position(candle_open, timestamp, "STOP_GAP")

            elif candle_open >= target:
                close_position(target, timestamp, "TAKE_PROFIT_GAP")

            elif candle_low <= stop and candle_high >= target:
                close_position(stop, timestamp, "STOP_BOTH_TOUCHED")

            elif candle_low <= stop:
                close_position(stop, timestamp, "STOP_LOSS")

            elif candle_high >= target:
                close_position(target, timestamp, "TAKE_PROFIT")

        equity_curve.append(get_equity(candle_close))

    metrics = calculate_performance(trades, equity_curve)

    last_close = float(data.iloc[-1]["close"])

    open_position = None

    if position is not None:
        open_position = {
            "quantity": position["quantity"],
            "entry_price": position["entry_price"],
            "last_price": last_close,
            "stop_loss": position["stop_loss"],
            "take_profit": position["take_profit"],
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

        # Risk-management statistics
        "buy_signals_seen": buy_signals_seen,
        "entries_opened": entries_opened,
        "entries_blocked_daily": entries_blocked_daily,
        "entries_blocked_weekly": entries_blocked_weekly,
        "entries_blocked_both": entries_blocked_both,
        "entries_skipped_position_open": entries_skipped_position_open,
        "entries_skipped_insufficient_cash": entries_skipped_insufficient_cash,
    }


def print_report(symbol, result):
    metrics = result["metrics"]

    print(f"\n========== RISK BACKTEST: {symbol} ==========")

    print("\n--- Market data ---")
    print("Candles:", result["candles"])
    print("Valid signal candles:", result["valid_signal_candles"])

    print("\n--- Performance ---")
    print("Closed trades:", metrics["total_trades"])
    print("Wins:", metrics["wins"])
    print("Losses:", metrics["losses"])
    print(f"Total PnL: {metrics['total_pnl']:.4f} USDT")
    print(f"Win Rate: {metrics['win_rate']:.2f}%")
    print(f"Profit Factor: {metrics['profit_factor']}")
    print(f"Maximum Drawdown: {metrics['max_drawdown']:.4f} USDT")
    print(f"Maximum Drawdown %: {metrics['max_drawdown_pct']:.2f}%")

    print("\n--- Risk management ---")
    print("BUY signals:", result["buy_signals_seen"])
    print("Entries opened:", result["entries_opened"])
    print("Blocked by daily limit:", result["entries_blocked_daily"])
    print("Blocked by weekly limit:", result["entries_blocked_weekly"])
    print("Blocked by both limits:", result["entries_blocked_both"])
    print(
        "Skipped (position open):",
        result["entries_skipped_position_open"],
    )
    print(
        "Skipped (insufficient cash):",
        result["entries_skipped_insufficient_cash"],
    )

    print("\n--- Account ---")
    print(f"Cash: {result['cash']:.4f} USDT")
    print(f"Ending Equity: {result['ending_equity']:.4f} USDT")
    print("Open position:", result["open_position"])

    print("=============================================")


if __name__ == "__main__":
    for symbol in ("BTCUSDT", "ETHUSDT"):
        print(f"\nDownloading {symbol} historical data...")

        candles = fetch_historical_klines(
            symbol=symbol,
            interval="1h",
            days=30,
        )

        result = run_risk_managed_backtest(candles)
        print_report(symbol, result)
