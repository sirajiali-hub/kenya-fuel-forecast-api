"""Checks for the web API. TestClient calls the API in memory, no server needed."""
import pytest
from fastapi.testclient import TestClient

from api.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:   # 'with' runs the startup step that computes the forecast
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200 and r.json() == {"status": "ok", "forecast_loaded": True}


def test_forecast_has_nine_rows(client):
    body = client.get("/forecast").json()
    assert len(body["forecasts"]) == 9
    assert all(f["low"] <= f["forecast"] <= f["high"] for f in body["forecasts"])


def test_next_cycle_only(client):
    body = client.get("/forecast", params={"months_ahead": 1}).json()
    assert sorted(f["fuel"] for f in body["forecasts"]) == ["diesel", "kerosene", "petrol"]


def test_one_fuel(client):
    body = client.get("/forecast/diesel").json()
    assert {f["fuel"] for f in body["forecasts"]} == {"diesel"}


def test_bad_fuel_is_rejected(client):
    assert client.get("/forecast/jetfuel").status_code == 422


def test_bad_months_ahead_is_rejected(client):
    assert client.get("/forecast", params={"months_ahead": 5}).status_code == 422


def test_decision_matches_the_price(client):
    """A 'hold' must leave the price unchanged, a 'cut' must lower it."""
    for f in client.get("/forecast", params={"months_ahead": 1}).json()["forecasts"]:
        if f["decision"] == "hold":
            assert f["forecast"] == f["last_price"]
        elif f["decision"] == "cut":
            assert f["forecast"] < f["last_price"]


def test_model_info_reports_the_approved_run(client):
    info = client.get("/model-info").json()
    run = info["last_approved_run"]
    assert run is not None and set(run["beats_no_change_on_sealed_test"]) == {"diesel", "petrol", "kerosene"}
