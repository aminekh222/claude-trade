from historical_data import fetch_historical_klines
from backtesting import run_backtest


for symbol in ("BTCUSDT", "ETHUSDT"):
    df = fetch_historical_klines(
        symbol=symbol,
        interval="1h",
        days=30,
    )

    result = run_backtest(
        df,
        initial_balance=1000,
        fee_rate=0.001,
        allocation_pct=0.10,
    )

    print(f"\n========== {symbol} TRADE DETAILS ==========")

    for number, trade in enumerate(result["trades"], start=1):
        print(f"\nTrade #{number}")
        print("Entry time:", trade["entry_time"])
        print("Exit time:", trade["exit_time"])
        print(f"Entry price: {trade['entry_price']:.4f}")
        print(f"Exit price:  {trade['exit_price']:.4f}")
        print(f"Quantity:    {trade['quantity']:.8f}")
        print(f"Entry fee:   {trade['entry_fee']:.4f}")
        print(f"Exit fee:    {trade['exit_fee']:.4f}")
        print(f"Net PnL:     {trade['realized_pnl']:.4f} USDT")

    print("\nOpen position:", result["open_position"])
