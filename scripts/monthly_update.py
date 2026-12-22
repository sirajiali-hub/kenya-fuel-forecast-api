"""Monthly retraining with safety checks. GitHub Actions runs this on the 15th of every month.

1. Downloads new data (scripts/update_data.py).
2. Checks the new data (fuel_model/checks.py). Bad data stops everything, nothing is saved.
3. If the data fingerprint did not change, there is nothing new: stop quietly.
4. Scores the model on the new data and compares with the last approved run in data/model_registry.json.
   The 2015 to 2024 backtest must not get worse by more than 0.10 points: history should not change,
   so a jump there means something broke.
5. Records the new run in the registry and saves the forecast. The workflow then commits,
   and Render rebuilds the service with the new forecast.

Run from the project folder: python scripts/monthly_update.py
Add --no-download to use the data already in the folder (for example after updating EPRA prices by hand).
Exit codes: 0 = updated or nothing new, 1 = stopped by a check.
"""
import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import pandas as pd  # noqa: E402

from fuel_model.checks import check_fuel_table  # noqa: E402
from fuel_model.config import DATA_DIR, FUELS  # noqa: E402
from fuel_model.data import data_fingerprint, load_fuel_data  # noqa: E402
from fuel_model.evaluate import score  # noqa: E402
from fuel_model.predict import next_cycle_forecast  # noqa: E402

REGISTRY = DATA_DIR / "model_registry.json"


def latest_dates():
    """The newest date in each source. New data means at least one of these moved forward."""
    towns = pd.read_csv(DATA_DIR / "epra_pump_prices_all_towns.csv", usecols=["from_date"])
    out = {"epra_cycle_start": towns["from_date"].max(),
           "fuel_table_month": pd.read_csv(DATA_DIR / "fuel_data.csv", usecols=[0]).iloc[:, 0].max()}
    for f in sorted((DATA_DIR / "fred").glob("*.csv")):
        out[f"fred_{f.stem}"] = pd.read_csv(f, usecols=[0]).iloc[:, 0].max()
    return out
TOLERANCE = 0.10


def main(download=True):
    registry = json.loads(REGISTRY.read_text()) if REGISTRY.exists() else {"runs": []}
    old_table = pd.read_csv(DATA_DIR / "fuel_data.csv", index_col=0, parse_dates=True)
    old_dates = latest_dates()

    if download:
        subprocess.run([sys.executable, str(ROOT / "scripts" / "update_data.py")], check=True)

    new_table = pd.read_csv(DATA_DIR / "fuel_data.csv", index_col=0, parse_dates=True)
    problems = check_fuel_table(old_table, new_table)
    if problems:
        print("DATA CHECKS FAILED, nothing saved:")
        for p in problems:
            print(" -", p)
        subprocess.run(["git", "checkout", "--", "data"], cwd=ROOT)
        return 1

    moved = {k: v for k, v in latest_dates().items() if str(v) > str(old_dates.get(k, ""))}
    if not moved and registry["runs"]:
        print("No new data in any source, nothing to do")
        subprocess.run(["git", "checkout", "--", "data"], cwd=ROOT)
        return 0
    print("New data:", ", ".join(f"{k} now {v}" for k, v in moved.items()) or "first run")
    new_print = data_fingerprint()

    fuel = load_fuel_data()
    last = fuel.dropna(subset=["diesel"]).index.max().strftime("%Y-%m")
    scores = {f: {"backtest": score(fuel, f, 2015, "2024-12"), "sealed": score(fuel, f, 2025, last)} for f in FUELS}
    previous = registry["runs"][-1] if registry["runs"] else None
    if previous:
        worse = [f"{f}: backtest miss {previous['scores'][f]['backtest']['model_miss_pct']} to {scores[f]['backtest']['model_miss_pct']}"
                 for f in FUELS
                 if scores[f]["backtest"]["model_miss_pct"] > previous["scores"][f]["backtest"]["model_miss_pct"] + TOLERANCE]
        if worse:
            print("MODEL CHECK FAILED, the 2015 to 2024 backtest got worse, nothing saved:")
            for w in worse:
                print(" -", w)
            subprocess.run(["git", "checkout", "--", "data"], cwd=ROOT)
            return 1

    forecast = next_cycle_forecast()
    nxt = forecast[forecast["months_ahead"] == 1]
    run = {
        "approved_at": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "data_fingerprint": new_print,
        "last_data_month": last,
        "target_cycle": nxt["cycle"].iloc[0],
        "scores": scores,
        "beats_no_change_on_sealed_test": {f: bool(scores[f]["sealed"]["model_miss_pct"] < scores[f]["sealed"]["naive_miss_pct"]) for f in FUELS},
        "next_cycle": {r["fuel"]: {"forecast": r["forecast"], "low": r["low"], "high": r["high"],
                                   "hold_threshold_pct": r["hold_threshold_%"]} for r in nxt.to_dict("records")},
    }
    registry["runs"].append(run)
    REGISTRY.write_text(json.dumps(registry, indent=1, default=float))

    # Add the next cycle forecast to the ledger that Stage 8 scores against EPRA
    ledger_file = DATA_DIR / "published_forecasts.csv"
    ledger = pd.read_csv(ledger_file, dtype={"cycle": str}) if ledger_file.exists() else pd.DataFrame()
    new_rows = pd.DataFrame([{"made_on": run["approved_at"][:10], "source": "monthly update", "data_fingerprint": new_print,
                              "cycle": r["cycle"], "fuel": r["fuel"], "last_price": r["last_price"],
                              "model_change_pct": r["model_change_%"], "hold_threshold_pct": r["hold_threshold_%"],
                              "forecast": r["forecast"], "low": r["low"], "high": r["high"]} for r in nxt.to_dict("records")])
    pd.concat([ledger, new_rows]).to_csv(ledger_file, index=False)
    print(f"Approved run for {run['target_cycle']} (data {new_print}):")
    for f in FUELS:
        print(f"  {f}: forecast {run['next_cycle'][f]['forecast']}, sealed miss {scores[f]['sealed']['model_miss_pct']}"
              f" vs no change {scores[f]['sealed']['naive_miss_pct']}")
    return 0


if __name__ == "__main__":
    # --no-download: score and register the data already in the folder (first run, or after a manual update)
    sys.exit(main(download="--no-download" not in sys.argv))
