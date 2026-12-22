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

1- Why the first forecast, not the latest? The first forecast is the one made before anyone knew the answer, so it's the real test. Later updates, like the one made after December's data arrived, can only get closer to what EPRA will do. If health used the latest forecast, you could keep updating until the record looked good, which is cheating, even without meaning to. Counting the first one keeps the record honest: it's what a person reading your forecast on 19 December would have relied on.
2- Why wait for three cycles? One or two months can be luck, good or bad. EPRA can make a one-off political decision, like holding prices before a budget, which no model could predict. Judging the model on one miss would mean raising false alarms; judging it on one hit would mean false confidence. Three is the minimum to start seeing a pattern rather than noise, and the 6-cycle window then keeps the judgement based on recent behaviour.
3- Why is "two outside the range in a row" a warning? The range is the model's own statement of how uncertain it is. If reality falls outside it twice in a row, the model is overconfident: its idea of what's possible no longer matches the real world. That often means something has changed, for example a new EPRA policy, a tax change, or the shilling behaving differently. The average miss can still look fine for a while, because older good months hide the new problem. This check catches the change early, before the average catches up.
