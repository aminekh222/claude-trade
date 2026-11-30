import math


def calculate_performance(trades, equity_curve):
    """Calculate basic performance metrics for paper trading."""

    pnls = []

    for trade in trades:
        pnl = float(trade["realized_pnl"])

        if not math.isfinite(pnl):
            raise ValueError("Trade PnL must be finite.")

        pnls.append(pnl)

    total_trades = len(pnls)
    wins = sum(1 for pnl in pnls if pnl > 0)
    losses = sum(1 for pnl in pnls if pnl < 0)

    total_pnl = sum(pnls)

    win_rate = (
        (wins / total_trades) * 100
        if total_trades else 0.0
    )

    gross_profit = sum(pnl for pnl in pnls if pnl > 0)
    gross_loss = abs(sum(pnl for pnl in pnls if pnl < 0))

    profit_factor = (
        gross_profit / gross_loss
        if gross_loss > 0
        else (math.inf if gross_profit > 0 else 0.0)
    )

    values = [float(value) for value in equity_curve]

    if any(not math.isfinite(value) or value < 0 for value in values):
        raise ValueError("Equity values must be finite and non-negative.")

    peak = 0.0
    max_drawdown = 0.0
    max_drawdown_pct = 0.0

    for value in values:
        peak = max(peak, value)

        if peak > 0:
            drawdown = peak - value
            drawdown_pct = (drawdown / peak) * 100

            max_drawdown = max(max_drawdown, drawdown)
            max_drawdown_pct = max(max_drawdown_pct, drawdown_pct)

    return {
        "total_trades": total_trades,
        "wins": wins,
        "losses": losses,
        "total_pnl": total_pnl,
        "win_rate": win_rate,
        "gross_profit": gross_profit,
        "gross_loss": gross_loss,
        "profit_factor": profit_factor,
        "max_drawdown": max_drawdown,
        "max_drawdown_pct": max_drawdown_pct,
    }
