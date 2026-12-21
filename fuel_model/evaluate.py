"""Scoring: walk-forward backtest against the no change guess."""
import numpy as np
import pandas as pd

from .config import FEATURES
from .data import build_features
from .train import train


def walk_forward(fuel, f, first_year, last_month):
    """Retrain at the start of each year on earlier data only, then forecast each month of that year."""
    X, _ = build_features(fuel, f)
    out = []
    for year in range(int(first_year), pd.Timestamp(last_month).year + 1):
        fm = train(fuel, f, f"{year}-01-01")
        test = X.loc[str(year)].loc[:last_month].dropna(subset=FEATURES + ["chg"])
        if test.empty:
            continue
        pred = fm.model.predict(test[FEATURES])
        out.append(pd.DataFrame({"actual": test["chg"], "forecast": np.where(np.abs(pred) < fm.threshold, 0, pred)},
                                index=test.index))
    return pd.concat(out)


def score(fuel, f, first_year, last_month):
    """Average miss of the model and of the no change guess, in % of the price."""
    r = walk_forward(fuel, f, first_year, last_month)
    model = (r["actual"] - r["forecast"]).abs().mean()
    naive = r["actual"].abs().mean()
    return {"months": len(r), "model_miss_pct": round(model, 3), "naive_miss_pct": round(naive, 3),
            "better_than_naive_pct": round((1 - model / naive) * 100, 1)}
