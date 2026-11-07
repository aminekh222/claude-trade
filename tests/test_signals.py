import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from signals import generate_signals


def make_data(**overrides):
    data = {
        "close": 110.0,
        "rsi": 60.0,
        "ema_200": 100.0,
        "macd": 2.0,
        "macd_signal": 1.0,
        "volume_ratio": 1.5,
    }
    data.update(overrides)
    return pd.DataFrame([data])


def test_buy_signal():
    result = generate_signals(make_data())
    assert result.iloc[0]["signal"] == "BUY"


def test_sell_signal():
    df = make_data(
        close=90.0,
        rsi=40.0,
        ema_200=100.0,
        macd=-2.0,
        macd_signal=-1.0,
        volume_ratio=1.5,
    )
    result = generate_signals(df)
    assert result.iloc[0]["signal"] == "SELL"


def test_hold_when_conditions_are_not_fully_met():
    df = make_data(volume_ratio=0.5)
    result = generate_signals(df)
    assert result.iloc[0]["signal"] == "HOLD"


def test_empty_dataframe_is_rejected():
    with pytest.raises(ValueError, match="empty"):
        generate_signals(pd.DataFrame())


def test_missing_column_is_rejected():
    df = make_data().drop(columns=["rsi"])
    with pytest.raises(ValueError, match="Missing required columns"):
        generate_signals(df)


def test_nan_value_is_rejected():
    df = make_data(rsi=float("nan"))
    with pytest.raises(ValueError, match="missing or invalid"):
        generate_signals(df)


def test_infinite_value_is_rejected():
    df = make_data(macd=float("inf"))
    with pytest.raises(ValueError, match="infinite"):
        generate_signals(df)


def test_non_numeric_value_is_rejected():
    df = make_data(close="invalid")
    with pytest.raises(ValueError, match="missing or invalid"):
        generate_signals(df)
