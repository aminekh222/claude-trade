import math


class RiskManager:
    """Spot trading risk and position sizing rules."""

    def __init__(
        self,
        risk_pct=0.005,
        allocation_pct=0.10,
        daily_loss_pct=0.015,
        weekly_loss_pct=0.03,
        atr_multiplier=2.0,
        reward_risk_ratio=2.0,
        fee_rate=0.001,
    ):
        values = [
            risk_pct,
            allocation_pct,
            daily_loss_pct,
            weekly_loss_pct,
            atr_multiplier,
            reward_risk_ratio,
            fee_rate,
        ]

        if not all(math.isfinite(v) for v in values):
            raise ValueError("All risk parameters must be finite.")

        if not 0 < risk_pct <= 1:
            raise ValueError("Invalid risk percentage.")

        if not 0 < allocation_pct <= 1:
            raise ValueError("Invalid allocation percentage.")

        if not 0 < daily_loss_pct <= 1:
            raise ValueError("Invalid daily loss limit.")

        if not 0 < weekly_loss_pct <= 1:
            raise ValueError("Invalid weekly loss limit.")

        if atr_multiplier <= 0 or reward_risk_ratio <= 0:
            raise ValueError("ATR multiplier and reward ratio must be positive.")

        if not 0 <= fee_rate < 1:
            raise ValueError("Invalid fee rate.")

        self.risk_pct = risk_pct
        self.allocation_pct = allocation_pct
        self.daily_loss_pct = daily_loss_pct
        self.weekly_loss_pct = weekly_loss_pct
        self.atr_multiplier = atr_multiplier
        self.reward_risk_ratio = reward_risk_ratio
        self.fee_rate = fee_rate

    def calculate_position(
        self,
        equity,
        entry_price,
        atr,
    ):
        """Calculate position size from equity risk and ATR stop."""

        values = [equity, entry_price, atr]

        if not all(math.isfinite(v) for v in values):
            raise ValueError("Inputs must be finite.")

        if equity <= 0 or entry_price <= 0 or atr <= 0:
            raise ValueError("Equity, price and ATR must be positive.")

        stop_distance = atr * self.atr_multiplier
        stop_loss = entry_price - stop_distance

        if stop_loss <= 0:
            raise ValueError("Calculated stop loss must be positive.")

        take_profit = (
            entry_price
            + stop_distance * self.reward_risk_ratio
        )

        risk_budget = equity * self.risk_pct

        # Reserve enough risk budget for entry and estimated exit fees.
        risk_per_unit = (
            entry_price * (1 + self.fee_rate)
            - stop_loss * (1 - self.fee_rate)
        )

        if risk_per_unit <= 0:
            raise ValueError("Invalid risk per unit.")

        risk_quantity = risk_budget / risk_per_unit

        allocation_budget = equity * self.allocation_pct

        allocation_quantity = allocation_budget / (
            entry_price * (1 + self.fee_rate)
        )

        quantity = min(risk_quantity, allocation_quantity)

        entry_notional = quantity * entry_price
        entry_fee = entry_notional * self.fee_rate
        total_cost = entry_notional + entry_fee

        estimated_loss = (
            total_cost
            - quantity * stop_loss * (1 - self.fee_rate)
        )

        return {
            "quantity": quantity,
            "entry_price": entry_price,
            "stop_loss": stop_loss,
            "take_profit": take_profit,
            "risk_budget": risk_budget,
            "estimated_loss": estimated_loss,
            "entry_fee": entry_fee,
            "total_cost": total_cost,
            "allocation_pct": total_cost / equity,
        }

    def loss_limit_reached(
        self,
        starting_equity,
        current_equity,
        period="daily",
    ):
        """Check daily or weekly equity loss limits."""

        if not math.isfinite(starting_equity) or not math.isfinite(current_equity):
            raise ValueError("Equity values must be finite.")

        if starting_equity <= 0 or current_equity < 0:
            raise ValueError("Invalid equity values.")

        if period == "daily":
            limit = self.daily_loss_pct
        elif period == "weekly":
            limit = self.weekly_loss_pct
        else:
            raise ValueError("Period must be daily or weekly.")

        loss = max(0.0, starting_equity - current_equity)

        return loss >= starting_equity * limit
