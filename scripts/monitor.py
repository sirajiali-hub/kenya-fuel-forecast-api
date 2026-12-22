"""Score every published forecast against EPRA and check the model's health.

Writes data/scorecard.csv and data/model_health.json. If any fuel is on alert it also writes
ALERT.md, which the GitHub workflow turns into an issue (GitHub emails you about it).
Run from the project folder: python scripts/monitor.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from fuel_model.config import DATA_DIR  # noqa: E402
from fuel_model.monitor import actual_nairobi, health, load_ledger, load_towns, scorecard  # noqa: E402

card = scorecard(load_ledger(), actual_nairobi(load_towns()))
if card.empty:
    card = card.reindex(columns=list(load_ledger().columns) + ["epra_actual", "miss", "abs_miss", "no_change_miss",
                                                               "inside_range", "direction_right", "grade"])
card.to_csv(DATA_DIR / "scorecard.csv", index=False)
status = health(card)
(DATA_DIR / "model_health.json").write_text(json.dumps(status, indent=1))

print(f"Scored forecasts: {len(card)}")
if len(card):
    print(card[["made_on", "source", "cycle", "fuel", "forecast", "epra_actual", "miss", "no_change_miss", "grade"]].to_string(index=False))
for f, s in status.items():
    print(f"{f}: {s['status']} ({s['reason']})")

alert = ROOT / "ALERT.md"
on_alert = {f: s for f, s in status.items() if s["status"] == "alert"}
if on_alert:
    lines = ["The monthly check found a problem with the fuel forecast:", ""]
    lines += [f"* {f}: {s['reason']} (average miss KSh {s['avg_miss_ksh']} against {s['no_change_avg_miss_ksh']} for no change, "
              f"last {s['scored']} cycles)" for f, s in on_alert.items()]
    lines += ["", "See data/scorecard.csv and /scorecard on the live API."]
    alert.write_text("\n".join(lines))
elif alert.exists():
    alert.unlink()
