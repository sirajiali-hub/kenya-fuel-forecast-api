"""Logging database: keeps every published forecast and every request.

The database address comes from the DATABASE_URL setting (Render > Environment).
It is a secret: it never goes in the code or on GitHub.
Without DATABASE_URL the service still works; it just does not log.
"""
import os
from datetime import datetime, timezone

from sqlalchemy import (Column, DateTime, Float, Integer, MetaData, String, Table, UniqueConstraint,
                        create_engine, func, insert, select)

metadata = MetaData()

forecasts = Table(
    "forecasts", metadata,
    Column("id", Integer, primary_key=True),
    Column("logged_at", DateTime(timezone=True), nullable=False),
    Column("data_fingerprint", String(12), nullable=False),
    Column("last_data_month", String(7), nullable=False),
    Column("fuel", String(10), nullable=False),
    Column("cycle", String(7), nullable=False),
    Column("months_ahead", Integer, nullable=False),
    Column("last_price", Float, nullable=False),
    Column("model_change_pct", Float, nullable=False),
    Column("hold_threshold_pct", Float, nullable=False),
    Column("forecast", Float, nullable=False),
    Column("low", Float, nullable=False),
    Column("high", Float, nullable=False),
    Column("decision", String(5), nullable=False),
    # The same data can only publish one forecast per fuel and cycle, however often the service restarts
    UniqueConstraint("data_fingerprint", "fuel", "cycle", "months_ahead", name="one_forecast_per_data_version"),
)

requests_log = Table(
    "requests", metadata,
    Column("id", Integer, primary_key=True),
    Column("at", DateTime(timezone=True), nullable=False),
    Column("method", String(8), nullable=False),
    Column("path", String(200), nullable=False),
    Column("query", String(200), nullable=False),
    Column("status", Integer, nullable=False),
    Column("duration_ms", Float, nullable=False),
)

_engine = None


def engine():
    """Connect once, only if DATABASE_URL is set."""
    global _engine
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        return None
    if _engine is None:
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        if url.startswith("postgresql://"):
            url = url.replace("postgresql://", "postgresql+psycopg://", 1)
        _engine = create_engine(url, pool_pre_ping=True, pool_size=2, max_overflow=2)
        metadata.create_all(_engine)
    return _engine


def reset():
    """Forget the connection (used by the tests)."""
    global _engine
    if _engine is not None:
        _engine.dispose()
    _engine = None


def log_forecasts(response):
    """Save the published forecast. Rows already saved for this data version are skipped."""
    eng = engine()
    if eng is None:
        return 0
    now = datetime.now(timezone.utc)
    added = 0
    with eng.begin() as conn:
        for r in response.forecasts:
            exists = conn.execute(select(forecasts.c.id).where(
                forecasts.c.data_fingerprint == response.data_fingerprint, forecasts.c.fuel == r.fuel,
                forecasts.c.cycle == r.cycle, forecasts.c.months_ahead == r.months_ahead)).first()
            if exists:
                continue
            conn.execute(insert(forecasts).values(
                logged_at=now, data_fingerprint=response.data_fingerprint, last_data_month=response.last_data_month,
                fuel=r.fuel, cycle=r.cycle, months_ahead=r.months_ahead, last_price=r.last_price,
                model_change_pct=r.model_change_pct, hold_threshold_pct=r.hold_threshold_pct,
                forecast=r.forecast, low=r.low, high=r.high, decision=r.decision))
            added += 1
    return added


def log_request(method, path, query, status, duration_ms):
    """One row per call. No IP address or other personal data is stored."""
    eng = engine()
    if eng is None:
        return
    with eng.begin() as conn:
        conn.execute(insert(requests_log).values(
            at=datetime.now(timezone.utc), method=method, path=path[:200], query=query[:200],
            status=status, duration_ms=round(duration_ms, 1)))


def history(fuel=None, limit=50):
    """Published forecasts, newest first."""
    eng = engine()
    if eng is None:
        return None
    q = select(forecasts).order_by(forecasts.c.logged_at.desc(), forecasts.c.fuel, forecasts.c.months_ahead).limit(limit)
    if fuel:
        q = q.where(forecasts.c.fuel == fuel)
    with eng.connect() as conn:
        return [dict(r._mapping) for r in conn.execute(q)]


def usage():
    """How many calls each address has had."""
    eng = engine()
    if eng is None:
        return None
    q = select(requests_log.c.path, func.count().label("calls")).group_by(requests_log.c.path).order_by(func.count().desc())
    with eng.connect() as conn:
        rows = [dict(r._mapping) for r in conn.execute(q)]
        first = conn.execute(select(func.min(requests_log.c.at))).scalar()
    return {"since": first.isoformat() if first else None, "calls_by_path": rows}
