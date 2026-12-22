"""Database logging, tested on a temporary SQLite file instead of Neon."""
import pytest
from fastapi.testclient import TestClient

from api import db
from api.main import app


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    db.reset()
    with TestClient(app) as c:
        yield c
    db.reset()


def test_forecast_is_saved_once(client):
    first = client.get("/history").json()["count"]
    assert first == 9
    # a restart with the same data must not add duplicates
    from api.main import STATE
    assert db.log_forecasts(STATE["response"]) == 0
    assert client.get("/history").json()["count"] == 9


def test_requests_are_logged(client):
    client.get("/forecast/diesel")
    client.get("/forecast/diesel")
    calls = {r["path"]: r["calls"] for r in client.get("/usage").json()["calls_by_path"]}
    assert calls["/forecast/diesel"] == 2


def test_history_by_fuel(client):
    rows = client.get("/history", params={"fuel": "kerosene"}).json()["forecasts"]
    assert {r["fuel"] for r in rows} == {"kerosene"} and len(rows) == 3


def test_service_works_without_database(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    db.reset()
    with TestClient(app) as c:
        assert c.get("/forecast").status_code == 200
        assert c.get("/history").status_code == 503


def test_fingerprint_ignores_windows_line_endings(tmp_path):
    from fuel_model.data import data_fingerprint
    (tmp_path / "fred").mkdir()
    (tmp_path / "fuel_data.csv").write_bytes(b"a,b\n1,2\n")
    unix = data_fingerprint(tmp_path)
    (tmp_path / "fuel_data.csv").write_bytes(b"a,b\r\n1,2\r\n")
    assert data_fingerprint(tmp_path) == unix
