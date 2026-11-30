import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import pytest
from risk_management import RiskManager


def test_position_respects_allocation_limit():
    manager = RiskManager()

    result = manager.calculate_position(1000, 50000, 500)

    assert result["total_cost"] <= 100 + 1e-9
    assert result["allocation_pct"] <= 0.10 + 1e-12


def test_position_respects_risk_budget():
    manager = RiskManager()

    result = manager.calculate_position(1000, 50000, 500)

    assert result["estimated_loss"] <= result["risk_budget"]


def test_stop_loss_and_take_profit():
    manager = RiskManager()

    result = manager.calculate_position(1000, 50000, 500)

    assert result["stop_loss"] == 49000
    assert result["take_profit"] == 52000


def test_daily_loss_limit():
    manager = RiskManager()

    assert manager.loss_limit_reached(1000, 985, "daily")
    assert not manager.loss_limit_reached(1000, 990, "daily")


def test_weekly_loss_limit():
    manager = RiskManager()

    assert manager.loss_limit_reached(1000, 970, "weekly")
    assert not manager.loss_limit_reached(1000, 980, "weekly")


def test_invalid_atr_rejected():
    manager = RiskManager()

    with pytest.raises(ValueError):
        manager.calculate_position(1000, 50000, 0)


def test_invalid_period_rejected():
    manager = RiskManager()

    with pytest.raises(ValueError):
        manager.loss_limit_reached(1000, 990, "monthly")

