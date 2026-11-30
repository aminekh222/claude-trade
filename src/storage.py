import sqlite3
from contextlib import closing
from pathlib import Path
from datetime import datetime, timezone


class SQLiteStorage:
    """Persist paper trading account, positions, trades and equity history."""

    def __init__(self, db_path="data/paper_trading.db"):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def initialize(self):
        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute("""
                    CREATE TABLE IF NOT EXISTS account (
                        id INTEGER PRIMARY KEY CHECK (id = 1),
                        initial_balance REAL NOT NULL,
                        cash REAL NOT NULL,
                        fee_rate REAL NOT NULL,
                        allocation_pct REAL NOT NULL
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS positions (
                        symbol TEXT PRIMARY KEY,
                        quantity REAL NOT NULL,
                        entry_price REAL NOT NULL,
                        entry_fee REAL NOT NULL,
                        entry_cost REAL NOT NULL,
                        entry_time TEXT,
                        last_price REAL
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS trades (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        symbol TEXT NOT NULL,
                        entry_time TEXT,
                        exit_time TEXT,
                        entry_price REAL NOT NULL,
                        exit_price REAL NOT NULL,
                        quantity REAL NOT NULL,
                        entry_fee REAL NOT NULL,
                        exit_fee REAL NOT NULL,
                        realized_pnl REAL NOT NULL
                    )
                """)

                conn.execute("""
                    CREATE TABLE IF NOT EXISTS equity_history (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        timestamp TEXT NOT NULL,
                        equity REAL NOT NULL,
                        cash REAL NOT NULL,
                        positions_value REAL NOT NULL,
                        unrealized_pnl REAL NOT NULL,
                        realized_pnl REAL NOT NULL
                    )
                """)

    @staticmethod
    def _timestamp(value):
        if value is None:
            return None
        if hasattr(value, "isoformat"):
            return value.isoformat()
        return str(value)

    def save_engine(self, engine):
        """Save engine state and an equity snapshot atomically."""

        with closing(sqlite3.connect(self.db_path)) as conn:
            with conn:
                conn.execute("""
                    INSERT OR REPLACE INTO account
                    (id, initial_balance, cash, fee_rate, allocation_pct)
                    VALUES (1, ?, ?, ?, ?)
                """, (
                    engine.initial_balance,
                    engine.cash,
                    engine.fee_rate,
                    engine.allocation_pct,
                ))

                conn.execute("DELETE FROM positions")

                for symbol, position in engine.positions.items():
                    conn.execute("""
                        INSERT INTO positions (
                            symbol, quantity, entry_price, entry_fee,
                            entry_cost, entry_time, last_price
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        symbol,
                        position["quantity"],
                        position["entry_price"],
                        position["entry_fee"],
                        position["entry_cost"],
                        self._timestamp(position.get("entry_time")),
                        engine.last_prices.get(symbol),
                    ))

                conn.execute("DELETE FROM trades")

                for trade in engine.trades:
                    conn.execute("""
                        INSERT INTO trades (
                            symbol, entry_time, exit_time,
                            entry_price, exit_price, quantity,
                            entry_fee, exit_fee, realized_pnl
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        trade["symbol"],
                        self._timestamp(trade.get("entry_time")),
                        self._timestamp(trade.get("exit_time")),
                        trade["entry_price"],
                        trade["exit_price"],
                        trade["quantity"],
                        trade["entry_fee"],
                        trade["exit_fee"],
                        trade["realized_pnl"],
                    ))

                portfolio = engine.get_portfolio()

                conn.execute("""
                    INSERT INTO equity_history (
                        timestamp, equity, cash, positions_value,
                        unrealized_pnl, realized_pnl
                    ) VALUES (?, ?, ?, ?, ?, ?)
                """, (
                    datetime.now(timezone.utc).isoformat(),
                    portfolio["equity"],
                    portfolio["cash"],
                    portfolio["positions_value"],
                    portfolio["unrealized_pnl"],
                    portfolio["realized_pnl"],
                ))

    def load_engine(self, engine):
        """Restore saved state into an existing paper trading engine."""

        with closing(sqlite3.connect(self.db_path)) as conn:
            account = conn.execute("""
                SELECT initial_balance, cash, fee_rate, allocation_pct
                FROM account WHERE id = 1
            """).fetchone()

            if account is None:
                return False

            engine.initial_balance = account[0]
            engine.cash = account[1]
            engine.fee_rate = account[2]
            engine.allocation_pct = account[3]

            position_rows = conn.execute("""
                SELECT symbol, quantity, entry_price, entry_fee,
                       entry_cost, entry_time, last_price
                FROM positions
            """).fetchall()

            engine.positions = {}
            engine.last_prices = {}

            for row in position_rows:
                symbol = row[0]

                engine.positions[symbol] = {
                    "quantity": row[1],
                    "entry_price": row[2],
                    "entry_fee": row[3],
                    "entry_cost": row[4],
                    "entry_time": row[5],
                }

                if row[6] is not None:
                    engine.last_prices[symbol] = row[6]

            trade_rows = conn.execute("""
                SELECT symbol, entry_time, exit_time,
                       entry_price, exit_price, quantity,
                       entry_fee, exit_fee, realized_pnl
                FROM trades ORDER BY id
            """).fetchall()

            engine.trades = [
                {
                    "symbol": row[0],
                    "entry_time": row[1],
                    "exit_time": row[2],
                    "entry_price": row[3],
                    "exit_price": row[4],
                    "quantity": row[5],
                    "entry_fee": row[6],
                    "exit_fee": row[7],
                    "realized_pnl": row[8],
                }
                for row in trade_rows
            ]

        return True

    def load_trades(self):
        """Return all closed trades in chronological order."""

        with closing(sqlite3.connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT symbol, entry_time, exit_time,
                       entry_price, exit_price, quantity,
                       entry_fee, exit_fee, realized_pnl
                FROM trades ORDER BY id
            """).fetchall()

        keys = [
            "symbol", "entry_time", "exit_time",
            "entry_price", "exit_price", "quantity",
            "entry_fee", "exit_fee", "realized_pnl",
        ]

        return [dict(zip(keys, row)) for row in rows]

    def load_equity_curve(self):
        """Return historical portfolio equity values in save order."""

        with closing(sqlite3.connect(self.db_path)) as conn:
            rows = conn.execute("""
                SELECT equity
                FROM equity_history
                ORDER BY id
            """).fetchall()

        return [row[0] for row in rows]
