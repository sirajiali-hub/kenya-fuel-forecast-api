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

1- Why test before and after? Before checks that the code works. If the code is already broken, downloading and retraining is pointless, and any failure would be confusing: was it the data or the code? After checks that the code still works with the new data. A new month can expose a problem the old data never showed, such as a missing value that breaks a calculation. Only if both pass does anything get saved and go live.
2- Why does a worse 2015 to 2024 backtest mean something broke? The backtest only uses months from 2015 to 2024, and those are history. A new month in 2027 adds nothing to that window, so the score should stay the same every run. If it suddenly gets worse, something changed the past: a download overwrote old prices with wrong ones, a file got corrupted, or a code change altered the model. Treating it as normal would let broken data quietly into the live service.
3- Why record kerosene's weakness? Because it's the truth, and hiding it would make every other number less trustworthy. The registry is the honest record that anyone can check: a recruiter, Zainabu, the CBK economist. Showing "diesel and petrol beat no change, kerosene doesn't yet" proves the testing is real and not cherry-picked. It's also useful: it tells you exactly what to improve next, and Stage 8 will keep watching it every month.