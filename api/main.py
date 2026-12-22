"""Web API for the Kenya fuel price forecast.

Run from the project folder:  python -m uvicorn api.main:app --reload
Then open http://127.0.0.1:8000/docs
"""
import json
import logging
import time
from contextlib import asynccontextmanager
from pathlib import Path
from datetime import datetime, timezone
from typing import Literal

import pandas as pd
from fastapi import FastAPI, HTTPException, Query, Request
from starlette.concurrency import run_in_threadpool
from pydantic import BaseModel

from api import db
from fuel_model.config import FUELS
from fuel_model.data import data_fingerprint, load_fuel_data
from fuel_model.predict import next_cycle_forecast

Fuel = Literal["diesel", "petrol", "kerosene"]
STATE = {}
log = logging.getLogger("uvicorn.error")


class ForecastRow(BaseModel):
    fuel: str
    cycle: str
    cycle_window: str
    months_ahead: int
    last_price: float
    model_change_pct: float
    hold_threshold_pct: float
    forecast: float
    low: float
    high: float
    decision: str


class ForecastResponse(BaseModel):
    town: str
    currency: str
    data_fingerprint: str
    last_data_month: str
    computed_at: str
    forecasts: list[ForecastRow]


def cycle_window(cycle):
    """EPRA prices run from the 15th of one month to the 14th of the next."""
    start = pd.Timestamp(cycle + "-15")
    end = start + pd.DateOffset(months=1) - pd.DateOffset(days=1)
    return f"{start:%d %b %Y} to {end:%d %b %Y}"


def compute():
    """Run the model once and keep the answer in memory, so each request is instant."""
    table = next_cycle_forecast()
    rows, prev = [], {}
    for r in table.to_dict("records"):
        before = prev.get(r["fuel"], r["last_price"])
        prev[r["fuel"]] = r["forecast"]
        # Decide from the forecast itself, not the rounded % (diesel's -4.75 vs a 4.75 line is really a hold)
        held = abs(r["forecast"] - before) < 0.005
        rows.append(ForecastRow(
            fuel=r["fuel"], cycle=r["cycle"], cycle_window=cycle_window(r["cycle"]),
            months_ahead=r["months_ahead"], last_price=r["last_price"],
            model_change_pct=r["model_change_%"], hold_threshold_pct=r["hold_threshold_%"],
            forecast=r["forecast"], low=r["low"], high=r["high"],
            decision="hold" if held else ("cut" if r["forecast"] < before else "rise")))
    last = load_fuel_data().dropna(subset=["diesel"]).index.max()
    STATE["response"] = ForecastResponse(
        town="Nairobi", currency="KSh per litre", data_fingerprint=data_fingerprint(),
        last_data_month=last.strftime("%Y-%m"),
        computed_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"), forecasts=rows)


CACHE = Path(__file__).with_name("forecast_cache.json")


def load_or_compute():
    """Use the forecast saved when the Docker image was built; work it out only if no saved copy exists.
    On small free servers this makes start up take a second instead of minutes."""
    if CACHE.exists():
        STATE["response"] = ForecastResponse.model_validate_json(CACHE.read_text())
    else:
        compute()


@asynccontextmanager
async def lifespan(app):
    load_or_compute()
    try:
        added = db.log_forecasts(STATE["response"])
        log.info("Database: %s", "not set, logging off" if db.engine() is None else f"{added} new forecast rows saved")
    except Exception as e:  # the API must work even if the database is down
        log.warning("Database not reachable at start up: %s", e)
    yield


app = FastAPI(
    title="Kenya Fuel Price Forecast API",
    description="Forecasts of EPRA pump prices in Nairobi for the next three cycles, with a likely range. "
                "Built by Siraj Barre Ali. Public data: EPRA, FRED, CBK.",
    version="0.3.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def log_every_request(request: Request, call_next):
    """Time each call and save it to the database. A database problem never breaks the answer."""
    start = time.perf_counter()
    response = await call_next(request)
    ms = (time.perf_counter() - start) * 1000
    try:
        await run_in_threadpool(db.log_request, request.method, request.url.path,
                                request.url.query, response.status_code, ms)
    except Exception as e:
        log.warning("Request not logged: %s", e)
    return response


@app.get("/")
def home():
    """Short description and where to go next."""
    return {"message": "Kenya fuel price forecast API. See /docs for every endpoint.",
            "endpoints": ["/health", "/forecast", "/forecast/{fuel}", "/model-info", "/history", "/usage", "/scorecard"]}


@app.get("/health")
def health():
    """Used by Docker and the cloud to check the service is alive."""
    return {"status": "ok", "forecast_loaded": "response" in STATE}


@app.get("/forecast", response_model=ForecastResponse)
def forecast(months_ahead: int | None = Query(None, ge=1, le=3, description="1 = next cycle only")):
    """All three fuels. Leave months_ahead empty to get the next three cycles."""
    resp = STATE["response"]
    if months_ahead is None:
        return resp
    return resp.model_copy(update={"forecasts": [r for r in resp.forecasts if r.months_ahead == months_ahead]})


@app.get("/forecast/{fuel}", response_model=ForecastResponse)
def forecast_fuel(fuel: Fuel, months_ahead: int | None = Query(None, ge=1, le=3)):
    """One fuel: diesel, petrol or kerosene."""
    rows = [r for r in STATE["response"].forecasts if r.fuel == fuel
            and (months_ahead is None or r.months_ahead == months_ahead)]
    if not rows:
        raise HTTPException(404, f"No forecast for {fuel}")
    return STATE["response"].model_copy(update={"forecasts": rows})


@app.get("/model-info")
def model_info():
    """What produced the forecast: data version, inputs and hold lines."""
    resp = STATE["response"]
    nxt = [r for r in resp.forecasts if r.months_ahead == 1]
    registry = Path(__file__).resolve().parents[1] / "data" / "model_registry.json"
    approved = None
    if registry.exists():
        last = json.loads(registry.read_text())["runs"][-1]
        approved = {"approved_at": last["approved_at"], "data_fingerprint": last["data_fingerprint"],
                    "beats_no_change_on_sealed_test": last["beats_no_change_on_sealed_test"],
                    "sealed_test_miss_pct": {f: {"model": v["sealed"]["model_miss_pct"], "no_change": v["sealed"]["naive_miss_pct"]}
                                             for f, v in last["scores"].items()}}
    return {"last_approved_run": approved,
            "model": "Two lag linear regression on monthly % changes, with a learned hold rule",
            "inputs": {"diesel": "Brent crude in KSh per litre", "petrol": "US Gulf gasoline in KSh per litre",
                       "kerosene": "US Gulf jet fuel in KSh per litre"},
            "hold_threshold_pct": {r.fuel: r.hold_threshold_pct for r in nxt},
            "data_fingerprint": resp.data_fingerprint, "last_data_month": resp.last_data_month,
            "computed_at": resp.computed_at, "fuels": FUELS}


@app.get("/history")
def forecast_history(fuel: Fuel | None = None, limit: int = Query(50, ge=1, le=500)):
    """Every forecast this service has published, newest first. This is the record Stage 8 scores against EPRA."""
    rows = db.history(fuel, limit)
    if rows is None:
        raise HTTPException(503, "History needs the database (DATABASE_URL is not set)")
    return {"count": len(rows), "forecasts": rows}


@app.get("/usage")
def usage():
    """How many times each address has been called."""
    stats = db.usage()
    if stats is None:
        raise HTTPException(503, "Usage needs the database (DATABASE_URL is not set)")
    return stats


@app.get("/scorecard")
def scorecard():
    """Every published forecast that EPRA has since announced, graded, plus each fuel's health."""
    data = Path(__file__).resolve().parents[1] / "data"
    card_file, health_file = data / "scorecard.csv", data / "model_health.json"
    health = json.loads(health_file.read_text()) if health_file.exists() else None
    card = pd.read_csv(card_file) if card_file.exists() and card_file.stat().st_size > 1 else pd.DataFrame()
    if card.empty:
        return {"scored": 0, "note": "EPRA has not yet announced any cycle this service forecast", "forecasts": [], "health": health}
    return {"scored": len(card), "forecasts": json.loads(card.to_json(orient="records")),
            "health": health}
