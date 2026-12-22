# Stage 8: monitoring

## What changed
| File | Job |
|---|---|
| `data/published_forecasts.csv` | The ledger: every forecast published for a cycle. Starts with the official 19 December forecast; each approved monthly run adds its own |
| `fuel_model/monitor.py` | Scores each forecast once EPRA announces that cycle, and judges each fuel's health |
| `scripts/monitor.py` | Writes `data/scorecard.csv` and `data/model_health.json`, and `ALERT.md` if a fuel is on alert |
| `.github/workflows/monthly_retrain.yml` | Runs the monitor every month and opens a GitHub issue if there is an alert (GitHub emails you) |
| `api/main.py` | New `/scorecard` address with every graded forecast and each fuel's health |
| `tests/test_monitor.py` | Six checks (32 tests in total) |

## How a forecast is graded (KSh per litre, fixed before 14 January)
| Fuel | Excellent | Good | Acceptable | Miss |
|---|---|---|---|---|
| Diesel | within 2 | within 4 | inside its range | outside its range |
| Petrol | within 1 | within 2.5 | inside its range | outside its range |
| Kerosene | within 1.5 | within 4 | inside its range | outside its range |

## Health, per fuel, over the last six announced cycles
* waiting: fewer than three cycles scored
* ok: the model misses less than the no change guess
* watch: the model beats no change by less than 10 percent
* alert: the model misses more than no change, or the last two actual prices fell outside the range

Each cycle counts once, using the first forecast published for it, so a later update can never improve the record after the fact.

## My answers (write them in your own words)
1. Why does health use the first forecast published for each cycle, and not the latest?
2. Why does health wait for three scored cycles before saying ok or alert?
3. Why is "two actual prices in a row outside the range" a warning, even if the average miss still looks fine?
