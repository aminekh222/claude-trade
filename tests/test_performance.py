import sys
import math
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest
from performance import calculate_performance


def test_total_pnl():
    trades = [
        {"realized_pnl": 20},
        {"realized_pnl": -5},
        {"realized_pnl": 10},
    ]

    result = calculate_performance(trades, [])

    assert result["total_pnl"] == 25


def test_win_rate():
    trades = [
        {"realized_pnl": 20},
        {"realized_pnl": -5},
        {"realized_pnl": 10},
        {"realized_pnl": -2},
    ]

    result = calculate_performance(trades, [])

    assert result["win_rate"] == 50
    assert result["wins"] == 2
    assert result["losses"] == 2


def test_profit_factor():
    trades = [
        {"realized_pnl": 30},
        {"realized_pnl": -10},
    ]

    result = calculate_performance(trades, [])

    assert result["profit_factor"] == 3


def test_max_drawdown():
    equity = [1000, 1100, 1050, 900, 1000]

    result = calculate_performance([], equity)

    assert result["max_drawdown"] == 200
    assert result["max_drawdown_pct"] == pytest.approx(18.181818, rel=1e-5)


def test_empty_data():
    result = calculate_performance([], [])

    assert result["total_trades"] == 0
    assert result["win_rate"] == 0
    assert result["total_pnl"] == 0
    assert result["max_drawdown"] == 0


def test_invalid_pnl_is_rejected():
    trades = [{"realized_pnl": float("nan")}]

    with pytest.raises(ValueError):
        calculate_performance(trades, [])


def test_invalid_equity_is_rejected():
    with pytest.raises(ValueError):
        calculate_performance([], [1000, -100])
