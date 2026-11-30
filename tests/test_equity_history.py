import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from paper_trading import PaperTradingEngine
from storage import SQLiteStorage


def test_equity_history_records_initial_balance_and_buy(tmp_path):
    storage = SQLiteStorage(tmp_path / "equity.db")
    engine = PaperTradingEngine(storage=storage)

    engine.process_signal("BTCUSDT", "BUY", 50000)

    history = storage.load_equity_curve()

    assert len(history) == 2
    assert history[0] == 1000.0
    assert history[1] < history[0]


def test_equity_history_records_sell(tmp_path):
    storage = SQLiteStorage(tmp_path / "sell_equity.db")
    engine = PaperTradingEngine(storage=storage)

    engine.process_signal("BTCUSDT", "BUY", 50000)
    engine.process_signal("BTCUSDT", "SELL", 55000)

    history = storage.load_equity_curve()

    assert len(history) == 3
    assert history[2] > history[1]


def test_equity_history_survives_engine_restart(tmp_path):
    storage = SQLiteStorage(tmp_path / "restart_equity.db")

    first = PaperTradingEngine(storage=storage)
    first.process_signal("ETHUSDT", "BUY", 2000)

    history_before = storage.load_equity_curve()

    second = PaperTradingEngine(storage=storage)
    history_after = storage.load_equity_curve()

    assert history_after == history_before
    assert len(history_after) == 2
