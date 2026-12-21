# Stage 2: model versioning with MLflow

## What changed
| File | Job |
|---|---|
| `fuel_model/evaluate.py` | Walk forward backtest: retrains at the start of each year on earlier data only, then scores the model against the no change guess |
| `fuel_model/tracking.py` | Trains the three fuel models and records each run in MLflow: data fingerprint, settings, hold line, scores, forecast and the saved model |
| `scripts/train_and_log.py` | One command to train, score, forecast and record |
| `tests/test_fuel_model.py` | Two new tests (8 in total): diesel must beat the no change guess in the backtest, and the data fingerprint must be stable |

## Why it matters
Every forecast now carries a record of exactly which data and which hold line produced it. When today's forecast differs from the published one, you open MLflow and compare the two runs side by side instead of doing detective work. Stage 7 (monthly retraining) will use these records to switch to a new model only when it scores better.

1- What is the data fingerprint? It's a short code calculated from the contents of all the data files. If even one number in one file changes, the code changes. If two forecasts for the same cycle disagree, check the fingerprint first:
If it's different, the data changed (for example, December's prices were added).
If it's the same, the difference came from a change in the code or settings.
2- Why retrain every year in the backtest? It copies real life. In real life, at the start of 2020 you only had data up to 2019, so the model forecasting 2020 must be trained only on data up to 2019. Training once on all the data would let the model learn from the months it's being tested on. The scores would look better than the model could really do.
3- Why record the no change miss next to the model miss? A miss on its own means nothing. "2.37% average miss" only matters when you know that guessing "no change" misses by 3.05%. The no change guess is the free baseline that anyone can make without a model. If the model doesn't beat it, the model isn't adding value. Kerosene on the sealed test (2.84 against 2.70) shows exactly th
