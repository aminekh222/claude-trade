
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pandas as pd

import risk_backtesting as rb


def make_test_data():
    """Create deterministic candles for risk guard integration tests."""

    rows = []
    start = pd.Timestamp("2026-01-05 00:00:00", tz="UTC")

    for i in range(212):
        timestamp = start + pd.Timedelta(hours=i)

        rows.append({
            "open_time": timestamp,
            "open": 100.0,
            "high": 101.0,
            "low": 99.0,
            "close": 100.0,
            "volume": 1000.0,
            "atr": 1.0,
            "rsi": 55.0,
            "ema_200": 90.0,
            "macd": 2.0,
            "macd_signal": 1.0,
            "volume_ratio": 1.5,
        })

    return pd.DataFrame(rows)


def prepare_backtest(monkeypatch, gap_open):
    """Simulate a gap loss followed by another BUY signal."""

    def fake_add_indicators(data):
        return data.copy()

    def fake_generate_signals(data):
        signals = pd.Series(
            "HOLD",
            index=data.index,
            name="signal",
        )

        signals.loc[200] = "BUY"
        signals.loc[201] = "BUY"
        signals.loc[202] = "BUY"

        return signals.to_frame()

    monkeypatch.setattr(rb, "add_indicators", fake_add_indicators)
    monkeypatch.setattr(rb, "generate_signals", fake_generate_signals)

    data = make_test_data()

    # First BUY enters at row 201.
    data.loc[201, ["high", "low", "close"]] = [
        101.0,
        99.0,
        100.0,
    ]

    # Row 202 gaps below the stop and closes the position.
    data.loc[202, ["open", "high", "low", "close"]] = [
        gap_open,
        gap_open + 1,
        gap_open - 1,
        gap_open,
    ]

    # Row 203 gives the next BUY signal an opportunity to enter.
    data.loc[203, ["open", "high", "low", "close"]] = [
        gap_open,
        gap_open + 1,
        gap_open - 1,
        gap_open,
    ]

    return data


def test_daily_loss_guard_blocks_new_entry(monkeypatch):
    data = prepare_backtest(monkeypatch, gap_open=80.0)

    result = rb.run_risk_managed_backtest(
        data,
        daily_loss_pct=0.015,
        weekly_loss_pct=0.50,
    )

    assert result["entries_opened"] == 1
    assert result["entries_blocked_daily"] == 1
    assert result["entries_blocked_weekly"] == 0
    assert result["trades"][0]["exit_reason"] == "STOP_GAP"


def test_weekly_loss_guard_blocks_new_entry(monkeypatch):
    data = prepare_backtest(monkeypatch, gap_open=60.0)

    result = rb.run_risk_managed_backtest(
        data,
        daily_loss_pct=0.50,
        weekly_loss_pct=0.03,
    )

    assert result["entries_opened"] == 1
    assert result["entries_blocked_daily"] == 0
    assert result["entries_blocked_weekly"] == 1
    assert result["trades"][0]["exit_reason"] == "STOP_GAP"
