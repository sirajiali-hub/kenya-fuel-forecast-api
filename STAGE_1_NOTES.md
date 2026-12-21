# Stage 1: from notebooks to a Python package

## What changed
The fuel model used to live in notebooks and one long script. It now lives in a small package:

| File | Job |
|---|---|
| `fuel_model/config.py` | Settings in one place: the three fuels, which world price drives each one, the hold lines to test |
| `fuel_model/data.py` | Loads pump prices and world prices, converts them to KSh per litre, builds the model inputs |
| `fuel_model/train.py` | Trains the two lag model and learns the hold line; saves and loads a trained model |
| `fuel_model/predict.py` | Forecasts the next EPRA cycle and the two after it, with the likely range |
| `tests/test_fuel_model.py` | Six automatic checks that run in seconds |

The package gives exactly the same numbers as `scripts/run_forecast.py` on the same data.

## Why it matters
An API, a Docker container or a monthly retraining job cannot run a notebook. They need code they can import, like `from fuel_model.predict import next_cycle_forecast`. The tests make sure a future change does not quietly break the model, for example by letting it see the month it is forecasting.

1-Why not use the notebooks directly? A notebook is made for a person clicking through cells one at a time. An API or Docker container needs code it can import and run automatically, like from fuel_model.predict import next_cycle_forecast, with no human involved.
2- What does test_training_never_sees_the_forecast_month protect against? It protects against look-ahead, where the model trains on the month it's trying to forecast. If that happened, the backtest would look much better than real life, because in real life you never have that month's answer before forecasting it. The test fails straight away if a future change lets that slip in.
3- Why keep settings in config.py? So every setting lives in one place. If you change a fuel's input or the hold lines tested, you change one line, and every file uses the new value. If the settings were copied inside each function, you could update one copy, forget another, and get different answers from different parts of the code.
