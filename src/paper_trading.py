import math


ALLOWED_SYMBOLS = {"BTCUSDT", "ETHUSDT"}


class PaperTradingEngine:
    """Spot-only paper trading engine. Never places real orders."""

    def __init__(
        self,
        initial_balance=1000.0,
        fee_rate=0.001,
        allocation_pct=0.10,
        storage=None,
    ):
        if not math.isfinite(initial_balance) or initial_balance <= 0:
            raise ValueError("Initial balance must be positive.")

        if not 0 <= fee_rate < 1:
            raise ValueError("Fee rate must be between 0 and 1.")

        if not 0 < allocation_pct <= 1:
            raise ValueError("Allocation must be greater than 0 and at most 1.")

        self.initial_balance = float(initial_balance)
        self.cash = float(initial_balance)
        self.fee_rate = float(fee_rate)
        self.allocation_pct = float(allocation_pct)

        self.positions = {}
        self.trades = []
        self.last_prices = {}

        self.storage = storage

        if self.storage is not None:
            loaded = self.storage.load_engine(self)

            if not loaded:
                self._persist()

    def _persist(self):
        if self.storage is not None:
            self.storage.save_engine(self)

    def process_signal(self, symbol, signal, price, timestamp=None):
        symbol = symbol.upper().strip()
        signal = signal.upper().strip()

        if symbol not in ALLOWED_SYMBOLS:
            raise ValueError("Unsupported symbol.")

        if signal not in {"BUY", "SELL", "HOLD"}:
            raise ValueError("Signal must be BUY, SELL, or HOLD.")

        if not math.isfinite(price) or price <= 0:
            raise ValueError("Price must be a positive finite number.")

        price = float(price)
        self.last_prices[symbol] = price

        if signal == "HOLD":
            self._persist()
            return {"status": "HOLD", "symbol": symbol}

        if signal == "BUY":
            if symbol in self.positions:
                self._persist()
                return {"status": "POSITION_ALREADY_OPEN", "symbol": symbol}

            budget = self.cash * self.allocation_pct

            quantity = budget / (price * (1 + self.fee_rate))
            notional = quantity * price
            fee = notional * self.fee_rate
            total_cost = notional + fee

            if quantity <= 0 or total_cost > self.cash:
                self._persist()
                return {"status": "INSUFFICIENT_CASH", "symbol": symbol}

            self.cash -= total_cost

            self.positions[symbol] = {
                "quantity": quantity,
                "entry_price": price,
                "entry_fee": fee,
                "entry_cost": total_cost,
                "entry_time": timestamp,
            }

            self._persist()

            return {
                "status": "BOUGHT",
                "symbol": symbol,
                "price": price,
                "quantity": quantity,
                "fee": fee,
                "total_cost": total_cost,
            }

        if signal == "SELL":
            position = self.positions.get(symbol)

            if position is None:
                self._persist()
                return {"status": "NO_OPEN_POSITION", "symbol": symbol}

            quantity = position["quantity"]
            gross_proceeds = quantity * price
            exit_fee = gross_proceeds * self.fee_rate
            net_proceeds = gross_proceeds - exit_fee

            realized_pnl = net_proceeds - position["entry_cost"]

            self.cash += net_proceeds

            trade = {
                "symbol": symbol,
                "entry_time": position["entry_time"],
                "exit_time": timestamp,
                "entry_price": position["entry_price"],
                "exit_price": price,
                "quantity": quantity,
                "entry_fee": position["entry_fee"],
                "exit_fee": exit_fee,
                "realized_pnl": realized_pnl,
            }

            self.trades.append(trade)
            del self.positions[symbol]

            self._persist()

            return {
                "status": "SOLD",
                "symbol": symbol,
                "price": price,
                "realized_pnl": realized_pnl,
                "exit_fee": exit_fee,
            }

    def get_portfolio(self):
        positions_value = sum(
            position["quantity"] * self.last_prices.get(
                symbol, position["entry_price"]
            )
            for symbol, position in self.positions.items()
        )

        equity = self.cash + positions_value

        realized_pnl = sum(
            trade["realized_pnl"] for trade in self.trades
        )

        return {
            "initial_balance": self.initial_balance,
            "cash": self.cash,
            "positions_value": positions_value,
            "equity": equity,
            "unrealized_pnl": equity - self.initial_balance - realized_pnl,
            "realized_pnl": realized_pnl,
            "open_positions": len(self.positions),
            "closed_trades": len(self.trades),
        }
