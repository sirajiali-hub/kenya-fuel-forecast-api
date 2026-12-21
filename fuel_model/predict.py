"""Forecasting: the next EPRA cycle, the three month path and the likely range."""
import numpy as np
import pandas as pd

from .config import FEATURES, FUELS
from .data import build_features, load_fuel_data, load_town_prices, nairobi_prices
from .train import train


def forecast_path(fuel, f, origin, months=3, fm=None):
    """Predicted % change for each cycle from `origin`. World price changes after the last known month are set to zero."""
    o = pd.Timestamp(origin)
    fm = fm or train(fuel, f, o)
    _, inp = build_features(fuel, f)
    known = inp.loc[:o - pd.DateOffset(months=1)].dropna()
    out = []
    for h in range(1, months + 1):
        m = o + pd.DateOffset(months=h - 1)
        x = pd.DataFrame({FEATURES[0]: [known.get(m - pd.DateOffset(months=1), 0.0)],
                          FEATURES[1]: [known.get(m - pd.DateOffset(months=2), 0.0)]})
        raw = fm.model.predict(x)[0]
        out.append({"cycle": m, "model_change_%": raw, "hold_threshold_%": fm.threshold,
                    "change_%": 0.0 if abs(raw) < fm.threshold else raw,
                    "input_1m_ago_%": x.iloc[0, 0], "input_2m_ago_%": x.iloc[0, 1]})
    return out


def error_ranges(fuel, f, last_month):
    """10th and 90th percentile of past misses one, two and three months ahead, from every start month since 2015."""
    rows = []
    for o in pd.date_range("2015-01-01", last_month, freq="MS"):
        base = fuel[f].get(o - pd.DateOffset(months=1))
        if pd.isna(base):
            continue
        level = 1.0
        for h, step in enumerate(forecast_path(fuel, f, o), 1):
            level *= 1 + step["change_%"] / 100
            actual = fuel[f].get(step["cycle"])
            if step["cycle"] > pd.Timestamp(last_month) or pd.isna(actual):
                continue
            rows.append({"h": h, "err": (actual / base - level) * 100})
    return pd.DataFrame(rows).groupby("h")["err"].quantile([0.1, 0.9]).unstack()


def next_cycle_forecast(data_dir=None, with_ranges=True):
    """Forecast of Nairobi pump prices for the next EPRA cycle and the two after it."""
    kw = {"data_dir": data_dir} if data_dir else {}
    fuel = load_fuel_data(**kw)
    nbi = nairobi_prices(load_town_prices(**kw))
    last_cycle = nbi.index.max()
    target = last_cycle + pd.DateOffset(months=1)
    last_known = fuel.dropna(subset=["diesel"]).index.max()
    rows = []
    for f in FUELS:
        ranges = error_ranges(fuel, f, last_known) if with_ranges else None
        start = price = float(nbi.loc[last_cycle, f])
        for h, step in enumerate(forecast_path(fuel, f, target), 1):
            price *= 1 + step["change_%"] / 100
            lo = price + ranges.loc[h, 0.1] / 100 * start if with_ranges else np.nan
            hi = price + ranges.loc[h, 0.9] / 100 * start if with_ranges else np.nan
            rows.append({"fuel": f, "cycle": step["cycle"].strftime("%Y-%m"), "months_ahead": h,
                         "last_price": start, "model_change_%": round(step["model_change_%"], 2),
                         "hold_threshold_%": step["hold_threshold_%"], "forecast": round(price, 2),
                         "low": round(lo, 2), "high": round(hi, 2)})
    return pd.DataFrame(rows)
