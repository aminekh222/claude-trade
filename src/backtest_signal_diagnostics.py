from historical_data import fetch_historical_klines
from indicators import add_indicators
from signals import generate_signals
from backtesting import run_backtest


for symbol in ("BTCUSDT", "ETHUSDT"):

    df = fetch_historical_klines(
        symbol=symbol,
        interval="1h",
        days=30
    )

    data = add_indicators(df.copy()).reset_index(drop=True)

    valid = data[
        ["close", "rsi", "ema_200", "macd",
         "macd_signal", "volume_ratio"]
    ].notna().all(axis=1)

    signaled = generate_signals(data.loc[valid].copy())

    result = run_backtest(df)

    print(f"\n========== {symbol} SIGNAL ANALYSIS ==========")

    for number, trade in enumerate(result["trades"], start=1):

        entry_idx = data.index[
            data["open_time"] == trade["entry_time"]
        ][0]

        exit_idx = data.index[
            data["open_time"] == trade["exit_time"]
        ][0]

        entry_signal = signaled.loc[entry_idx - 1]
        exit_signal = signaled.loc[exit_idx - 1]

        print(f"\n--- Trade #{number} ---")

        print("BUY signal candle:")
        print("Close:", entry_signal["close"])
        print("RSI:", round(entry_signal["rsi"], 2))
        print("EMA200:", round(entry_signal["ema_200"], 2))
        print("MACD:", round(entry_signal["macd"], 4))
        print("MACD Signal:", round(entry_signal["macd_signal"], 4))
        print("Volume Ratio:", round(entry_signal["volume_ratio"], 2))

        print("\nSELL signal candle:")
        print("Close:", exit_signal["close"])
        print("RSI:", round(exit_signal["rsi"], 2))
        print("EMA200:", round(exit_signal["ema_200"], 2))
        print("MACD:", round(exit_signal["macd"], 4))
        print("MACD Signal:", round(exit_signal["macd_signal"], 4))
        print("Volume Ratio:", round(exit_signal["volume_ratio"], 2))

        print("\nNet PnL:", round(trade["realized_pnl"], 4), "USDT")
