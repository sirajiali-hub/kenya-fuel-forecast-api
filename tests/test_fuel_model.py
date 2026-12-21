"""Automatic checks. Run with: python -m pytest"""
import pandas as pd
import pytest

from fuel_model.config import FUELS
from fuel_model.data import build_features, load_fuel_data, load_town_prices
from fuel_model.predict import forecast_path, next_cycle_forecast
from fuel_model.train import train


@pytest.fixture(scope="module")
def fuel():
    return load_fuel_data()


def test_data_has_every_input(fuel):
    for col in ["diesel", "petrol", "kerosene", "crude_kes_litre", "petrol_ref_kes_litre", "kerosene_ref_kes_litre"]:
        assert col in fuel.columns


def test_features_use_only_the_past(fuel):
    """The input for a month must come from earlier months, never the same month."""
    X, inp = build_features(fuel, "diesel")
    m = pd.Timestamp("2024-06-01")
    assert X.loc[m, "input_1m_ago"] == pytest.approx(inp.loc[m - pd.DateOffset(months=1)])
    assert X.loc[m, "input_2m_ago"] == pytest.approx(inp.loc[m - pd.DateOffset(months=2)])


def test_training_never_sees_the_forecast_month(fuel):
    fm = train(fuel, "diesel", "2025-01-01")
    assert fm.trained_to < pd.Timestamp("2025-01-01")


def test_hold_rule_gives_no_change_for_small_moves(fuel):
    for step in forecast_path(fuel, "petrol", "2026-06-01"):
        if abs(step["model_change_%"]) < step["hold_threshold_%"]:
            assert step["change_%"] == 0


def test_town_prices_have_nairobi():
    assert "Nairobi" in set(load_town_prices()["town"])


def test_forecast_shape_and_sense():
    fc = next_cycle_forecast(with_ranges=False)
    assert set(fc["fuel"]) == set(FUELS)
    assert len(fc) == 9                                   # 3 fuels x 3 months
    assert fc["forecast"].between(100, 400).all()         # KSh per litre, sensible range


def test_backtest_beats_no_change_for_diesel(fuel):
    """The published result: diesel beats the no change guess in the 2015 to 2024 backtest."""
    from fuel_model.evaluate import score
    s = score(fuel, "diesel", 2015, "2024-12")
    assert s["model_miss_pct"] < s["naive_miss_pct"]


def test_fingerprint_is_stable():
    from fuel_model.tracking import data_fingerprint
    assert data_fingerprint() == data_fingerprint()
    assert len(data_fingerprint()) == 12
