import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from paper_trading import PaperTradingEngine
from storage import SQLiteStorage


def test_save_and_restore_engine(tmp_path):
    db_path = tmp_path / "test_trading.db"
    storage = SQLiteStorage(db_path)

    original = PaperTradingEngine(initial_balance=1000)

    original.process_signal("BTCUSDT", "BUY", 50000, "2026-11-07")
    original.process_signal("BTCUSDT", "SELL", 55000, "2026-11-07")
    original.process_signal("ETHUSDT", "BUY", 2000, "2026-11-07")

    storage.save_engine(original)

    restored = PaperTradingEngine()
    loaded = storage.load_engine(restored)

    assert loaded is True
    assert restored.cash == original.cash
    assert restored.initial_balance == original.initial_balance
    assert restored.positions == original.positions
    assert restored.trades == original.trades
    assert restored.fee_rate == original.fee_rate


def test_load_returns_false_when_no_account_exists(tmp_path):
    storage = SQLiteStorage(tmp_path / "empty.db")
    engine = PaperTradingEngine()

    assert storage.load_engine(engine) is False


def test_database_tables_are_created(tmp_path):
    db_path = tmp_path / "tables.db"
    SQLiteStorage(db_path)

    import sqlite3

    with sqlite3.connect(db_path) as conn:
        tables = {
            row[0]
            for row in conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            )
        }

    assert {"account", "positions", "trades"}.issubset(tables)
