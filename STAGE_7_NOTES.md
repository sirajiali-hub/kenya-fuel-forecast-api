# Stage 7: monthly retraining with safety checks

## What changed
| File | Job |
|---|---|
| `.github/workflows/monthly_retrain.yml` | Runs on the 15th of every month at 09:00 Nairobi time, the morning after EPRA's announcement, or by hand from the Actions tab |
| `scripts/update_data.py` | Downloads new EPRA, FRED and exchange rate data, with retries and the official FRED API when a key is set |
| `fuel_model/checks.py` | Data checks: history must not change, no impossible jumps, no empty latest month |
| `scripts/monthly_update.py` | Runs the update, the checks and the scoring, and records each approved run in `data/model_registry.json` |
| `api/main.py` | `/model-info` now shows the last approved run, including whether each fuel beats the no change guess |
| `tests/test_checks.py` | Five checks on the data checks (26 tests in total) |

## The monthly flow
1. Tests must pass.
2. New data is downloaded. If a source fails, the old copy is kept and a warning is shown.
3. The data checks run. Bad data stops everything and nothing is saved.
4. If no source has a newer date, nothing is saved.
5. The model is scored. If the 2015 to 2024 backtest gets worse by more than 0.10 points, nothing is saved, because history should not change.
6. The run is recorded, tests run again, and the new data is pushed to GitHub. Render rebuilds the service with the new forecast, and Stage 6 logs it.

If EPRA blocks the GitHub server, update on the laptop instead: `python scripts/monthly_update.py`, then commit and push.

## My answers (write them in your own words)
1. Why does the workflow run the tests before downloading anything, and again after?
2. Why is a worse 2015 to 2024 backtest a sign that something broke, rather than a normal result of new data?
3. Kerosene does not beat the no change guess on the sealed test. Why record that in the registry instead of hiding it?
