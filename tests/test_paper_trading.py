import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from paper_trading import PaperTradingEngine


def test_initial_balance():
    engine = PaperTradingEngine()
    portfolio = engine.get_portfolio()

    assert portfolio["cash"] == 1000.0
    assert portfolio["equity"] == 1000.0
    assert portfolio["open_positions"] == 0


def test_buy_with_fee():
    engine = PaperTradingEngine()

    result = engine.process_signal("BTCUSDT", "BUY", 50000)

    assert result["status"] == "BOUGHT"
    assert result["fee"] == pytest.approx(0.0999001)
    assert engine.cash == pytest.approx(900.0)
    assert "BTCUSDT" in engine.positions


def test_duplicate_buy_is_rejected():
    engine = PaperTradingEngine()

    engine.process_signal("BTCUSDT", "BUY", 50000)
    result = engine.process_signal("BTCUSDT", "BUY", 51000)

    assert result["status"] == "POSITION_ALREADY_OPEN"
    assert len(engine.positions) == 1


def test_sell_calculates_realized_pnl():
    engine = PaperTradingEngine()

    engine.process_signal("BTCUSDT", "BUY", 50000)
    result = engine.process_signal("BTCUSDT", "SELL", 55000)

    assert result["status"] == "SOLD"
    assert result["realized_pnl"] > 0
    assert "BTCUSDT" not in engine.positions
    assert len(engine.trades) == 1


def test_sell_without_position_is_rejected():
    engine = PaperTradingEngine()

    result = engine.process_signal("BTCUSDT", "SELL", 50000)

    assert result["status"] == "NO_OPEN_POSITION"


def test_hold_does_not_change_cash():
    engine = PaperTradingEngine()

    result = engine.process_signal("BTCUSDT", "HOLD", 50000)

    assert result["status"] == "HOLD"
    assert engine.cash == 1000.0


def test_invalid_price_is_rejected():
    engine = PaperTradingEngine()

    with pytest.raises(ValueError):
        engine.process_signal("BTCUSDT", "BUY", -100)


def test_portfolio_tracks_unrealized_pnl():
    engine = PaperTradingEngine()

    engine.process_signal("BTCUSDT", "BUY", 50000)
    engine.last_prices["BTCUSDT"] = 55000

    portfolio = engine.get_portfolio()

    assert portfolio["open_positions"] == 1
    assert portfolio["unrealized_pnl"] > 0
    assert portfolio["equity"] > portfolio["initial_balance"]


def test_invalid_symbol_is_rejected():
    engine = PaperTradingEngine()

    with pytest.raises(ValueError):
        engine.process_signal("BNBUSDT", "BUY", 500)


def test_invalid_signal_is_rejected():
    engine = PaperTradingEngine()

    with pytest.raises(ValueError):
        engine.process_signal("BTCUSDT", "SHORT", 50000)
