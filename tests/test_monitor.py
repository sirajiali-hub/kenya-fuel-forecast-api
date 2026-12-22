"""Monitoring: grading and health, on made up EPRA results."""
import pandas as pd

from fuel_model.monitor import grade, health, scorecard


def ledger(rows):
    return pd.DataFrame([{"made_on": "2026-12-19", "source": "official", "data_fingerprint": "", "cycle": c, "fuel": f,
                          "last_price": last, "model_change_pct": 0, "hold_threshold_pct": 0,
                          "forecast": fc, "low": lo, "high": hi} for c, f, last, fc, lo, hi in rows])


def test_grades():
    assert grade("diesel", -1.5, True) == "excellent"
    assert grade("diesel", 3.9, True) == "good"
    assert grade("diesel", 6.0, True) == "acceptable"
    assert grade("diesel", 6.0, False) == "miss"


def test_only_announced_cycles_are_scored():
    led = ledger([("2027-01", "diesel", 224.76, 214.0, 206.43, 225.23), ("2027-02", "diesel", 214.0, 214.0, 205, 223)])
    card = scorecard(led, {("2027-01", "diesel"): 215.0})
    assert len(card) == 1
    r = card.iloc[0]
    assert r["miss"] == -1.0 and r["no_change_miss"] == 9.76 and r["grade"] == "excellent" and r["direction_right"]


def test_health_waits_for_three_cycles():
    led = ledger([("2027-01", "petrol", 223.96, 216.08, 210.18, 223.4)])
    card = scorecard(led, {("2027-01", "petrol"): 217.0})
    assert health(card)["petrol"]["status"] == "waiting"


def test_alert_when_model_loses_to_no_change():
    cycles = ["2027-01", "2027-02", "2027-03"]
    led = ledger([(c, "kerosene", 195.0, 185.0, 180.0, 200.0) for c in cycles])
    card = scorecard(led, {(c, "kerosene"): 195.0 for c in cycles})   # EPRA held every time
    h = health(card)["kerosene"]
    assert h["status"] == "alert" and "no change" in h["reason"]


def test_ok_when_model_beats_no_change():
    cycles = ["2027-01", "2027-02", "2027-03"]
    led = ledger([(c, "diesel", 224.0, 214.0, 206.0, 225.0) for c in cycles])
    card = scorecard(led, {(c, "diesel"): 215.0 for c in cycles})
    assert health(card)["diesel"]["status"] == "ok"


def test_first_published_forecast_is_the_one_that_counts():
    cycles = ["2027-01", "2027-02", "2027-03"]
    first = ledger([(c, "diesel", 224.0, 200.0, 190.0, 210.0) for c in cycles])           # bad early forecasts
    later = ledger([(c, "diesel", 224.0, 215.0, 206.0, 225.0) for c in cycles]).assign(made_on="2026-12-30")
    card = scorecard(pd.concat([first, later]), {(c, "diesel"): 215.0 for c in cycles})
    assert health(card)["diesel"]["status"] == "alert"
