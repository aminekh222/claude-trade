import numpy as np
import pandas as pd
import pytest

from src.indicators import add_indicators, validate_ohlcv


def sample_data(size=250):
    close = pd.Series(
        100 + np.arange(size) * 0.2 + np.sin(np.arange(size) / 5)
    )

    return pd.DataFrame({
        "open": close - 0.1,
        "high": close + 1.0,
        "low": close - 1.0,
        "close": close,
        "volume": np.full(size, 100.0),
    })


def test_all_indicators_are_created():
    result = add_indicators(sample_data())

    expected = [
        "rsi", "ema_200", "macd",
        "macd_signal", "macd_histogram",
        "atr", "volume_sma", "volume_ratio"
    ]

    for column in expected:
        assert column in result.columns


def test_rsi_is_between_zero_and_one_hundred():
    result = add_indicators(sample_data())
    valid = result["rsi"].dropna()

    assert not valid.empty
    assert valid.between(0, 100).all()


def test_rsi_for_constant_prices_is_fifty():
    df = sample_data()
    df["close"] = 100.0

    result = add_indicators(df)

    assert result["rsi"].dropna().eq(50).all()


def test_ema_matches_pandas_calculation():
    df = sample_data()
    result = add_indicators(df, ema_period=20)

    expected = df["close"].ewm(
        span=20, adjust=False, min_periods=20
    ).mean()

    pd.testing.assert_series_equal(
        result["ema_20"], expected, check_names=False
    )


def test_macd_histogram_is_difference():
    result = add_indicators(sample_data())

    expected = result["macd"] - result["macd_signal"]

    pd.testing.assert_series_equal(
        result["macd_histogram"], expected,
        check_names=False
    )


def test_atr_is_positive():
    result = add_indicators(sample_data())

    assert (result["atr"].dropna() > 0).all()


def test_volume_average():
    result = add_indicators(sample_data())

    assert result["volume_sma"].dropna().eq(100).all()
    assert result["volume_ratio"].dropna().eq(1).all()


def test_missing_column_is_rejected():
    df = sample_data().drop(columns=["volume"])

    with pytest.raises(ValueError, match="Missing columns"):
        validate_ohlcv(df)


def test_negative_volume_is_rejected():
    df = sample_data()
    df.loc[0, "volume"] = -1

    with pytest.raises(ValueError, match="Volume cannot be negative"):
        validate_ohlcv(df)


def test_invalid_macd_periods_are_rejected():
    with pytest.raises(ValueError, match="MACD fast period"):
        add_indicators(sample_data(), macd_fast=30, macd_slow=20)
