import sys

sys.path.insert(0, "src")

from paper_trading import PaperTradingEngine
from storage import SQLiteStorage


def test_buy_is_saved_automatically(tmp_path):
    storage = SQLiteStorage(tmp_path / "buy.db")

    engine = PaperTradingEngine(storage=storage)
    engine.process_signal("BTCUSDT", "BUY", 50000)

    restored = PaperTradingEngine(storage=storage)

    assert restored.cash == engine.cash
    assert "BTCUSDT" in restored.positions


def test_sell_is_saved_automatically(tmp_path):
    storage = SQLiteStorage(tmp_path / "sell.db")

    engine = PaperTradingEngine(storage=storage)
    engine.process_signal("BTCUSDT", "BUY", 50000)
    engine.process_signal("BTCUSDT", "SELL", 55000)

    restored = PaperTradingEngine(storage=storage)

    assert restored.cash == engine.cash
    assert restored.positions == {}
    assert len(restored.trades) == 1


def test_new_engine_restores_previous_account(tmp_path):
    storage = SQLiteStorage(tmp_path / "restore.db")

    first = PaperTradingEngine(storage=storage)
    first.process_signal("ETHUSDT", "BUY", 2000)

    second = PaperTradingEngine(storage=storage)

    assert second.initial_balance == 1000
    assert second.cash == first.cash
    assert "ETHUSDT" in second.positions
