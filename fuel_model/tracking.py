"""Model versioning with MLflow: every training run records its data, settings, scores, forecast and model."""
import hashlib
import os

import joblib
import mlflow
import pandas as pd

from .config import DATA_DIR, FRED_FILE, FUELS, INPUT, THRESHOLDS, TRAIN_START
from .data import load_fuel_data, load_town_prices, nairobi_prices
from .evaluate import score
from .predict import forecast_path
from .train import train

TRACKING_URI = os.environ.get("MLFLOW_TRACKING_URI", "sqlite:///mlflow.db")
EXPERIMENT = "kenya-fuel-forecast"


def data_fingerprint(data_dir=DATA_DIR):
    """A short code that changes whenever any input file changes, so every run shows exactly which data it used."""
    files = [data_dir / "fuel_data.csv", data_dir / "epra_pump_prices_all_towns.csv"]
    files += [data_dir / "fred" / f"{n}.csv" for n in FRED_FILE.values()] + [data_dir / "fred" / "DCOILBRENTEU.csv"]
    h = hashlib.sha256()
    for p in files:
        if p.exists():
            h.update(p.read_bytes())
    return h.hexdigest()[:12]


def train_and_log(data_dir=DATA_DIR, backtest_end="2024-12", sealed_end=None):
    """Train one model per fuel for the next EPRA cycle and record everything in MLflow."""
    mlflow.set_tracking_uri(TRACKING_URI)
    mlflow.set_experiment(EXPERIMENT)
    fuel = load_fuel_data(data_dir)
    nbi = nairobi_prices(load_town_prices(data_dir))
    target = nbi.index.max() + pd.DateOffset(months=1)
    last_known = fuel.dropna(subset=["diesel"]).index.max()
    sealed_end = sealed_end or last_known.strftime("%Y-%m")
    fingerprint = data_fingerprint(data_dir)
    results = []
    for f in FUELS:
        with mlflow.start_run(run_name=f"{f}-{target:%Y-%m}") as run:
            fm = train(fuel, f, target)
            step = forecast_path(fuel, f, target, months=1, fm=fm)[0]
            last_price = float(nbi.loc[nbi.index.max(), f])
            forecast = round(last_price * (1 + step["change_%"] / 100), 2)
            back = score(fuel, f, 2015, backtest_end)
            sealed = score(fuel, f, 2025, sealed_end)
            mlflow.set_tags({"fuel": f, "target_cycle": target.strftime("%Y-%m"), "data_fingerprint": fingerprint})
            mlflow.log_params({"input": INPUT[f], "train_start": TRAIN_START, "trained_to": fm.trained_to.strftime("%Y-%m"),
                               "hold_threshold_pct": fm.threshold, "thresholds_tested": f"{THRESHOLDS[0]} to {THRESHOLDS[-1]}",
                               "last_data_month": last_known.strftime("%Y-%m"), "data_fingerprint": fingerprint})
            mlflow.log_metrics({"backtest_model_miss_pct": back["model_miss_pct"], "backtest_naive_miss_pct": back["naive_miss_pct"],
                                "sealed_model_miss_pct": sealed["model_miss_pct"], "sealed_naive_miss_pct": sealed["naive_miss_pct"],
                                "model_change_pct": round(step["model_change_%"], 2), "last_price": last_price, "forecast": forecast,
                                "coef_input_1m_ago": float(fm.model.coef_[0]), "coef_input_2m_ago": float(fm.model.coef_[1])})
            os.makedirs("artifacts", exist_ok=True)
            path = f"artifacts/{f}_model.joblib"
            joblib.dump(fm, path)
            mlflow.log_artifact(path, artifact_path="model")
            results.append({"fuel": f, "run_id": run.info.run_id[:8], "hold_line": fm.threshold,
                            "model_change_%": round(step["model_change_%"], 2), "forecast": forecast,
                            "backtest_miss": back["model_miss_pct"], "sealed_miss": sealed["model_miss_pct"],
                            "data": fingerprint})
    return pd.DataFrame(results)
