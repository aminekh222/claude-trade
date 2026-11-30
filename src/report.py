from performance import calculate_performance
from storage import SQLiteStorage


def generate_report(db_path="data/paper_trading.db"):
    """Generate a performance report from persisted trading data."""

    storage = SQLiteStorage(db_path)

    trades = storage.load_trades()
    equity_curve = storage.load_equity_curve()

    metrics = calculate_performance(trades, equity_curve)

    print("\n========== PAPER TRADING REPORT ==========")

    print(f"Total trades:       {metrics['total_trades']}")
    print(f"Wins:               {metrics['wins']}")
    print(f"Losses:             {metrics['losses']}")
    print(f"Total PnL:          {metrics['total_pnl']:.4f} USDT")
    print(f"Win Rate:           {metrics['win_rate']:.2f}%")
    print(f"Gross Profit:       {metrics['gross_profit']:.4f} USDT")
    print(f"Gross Loss:         {metrics['gross_loss']:.4f} USDT")

    profit_factor = metrics["profit_factor"]

    if profit_factor == float("inf"):
        print("Profit Factor:      Infinite (no losing trades)")
    else:
        print(f"Profit Factor:      {profit_factor:.4f}")

    print(f"Maximum Drawdown:   {metrics['max_drawdown']:.4f} USDT")
    print(f"Maximum Drawdown %: {metrics['max_drawdown_pct']:.2f}%")

    print("==========================================\n")

    return metrics


if __name__ == "__main__":
    generate_report()
