# Kenya Fuel Price Forecast API

The Kenya fuel price forecast, rebuilt as a production machine learning service step by step.

Stage 1: the model as a tested Python package. Next stages add model versioning, a FastAPI service, Docker, cloud deployment, logging, monthly retraining and monitoring.

## Run it
```
pip install -r requirements.txt
python -m pytest
python -c "from fuel_model.predict import next_cycle_forecast; print(next_cycle_forecast())"
```

Data: EPRA, FRED, KNBS. Built by Siraj Barre Ali.

## Stage 2: track every training run (MLflow)
```bash
python scripts/train_and_log.py
python -m mlflow ui --backend-store-uri sqlite:///mlflow.db
```
Open http://127.0.0.1:5000 to compare runs: data fingerprint, hold line, backtest and sealed test scores, forecast and saved model.

## Stage 3: the forecast as a web API (FastAPI)
```bash
python -m uvicorn api.main:app --reload
```
Open http://127.0.0.1:8000/docs to try every endpoint. Example: http://127.0.0.1:8000/forecast/diesel?months_ahead=1 returns the next EPRA cycle for diesel in Nairobi as JSON.

## Stage 4: run it in Docker
```bash
docker build -t kenya-fuel-forecast-api .
docker run -d --name fuel-api -p 8080:8080 kenya-fuel-forecast-api
```
Open http://127.0.0.1:8080/docs. Stop it with `docker stop fuel-api`.

## Stage 5: live in the cloud (Render, free tier)
The API runs from the same Dockerfile on Render: https://kenya-fuel-forecast-api.onrender.com

Try it:
* Next EPRA cycle for kerosene in Nairobi: https://kenya-fuel-forecast-api.onrender.com/forecast/kerosene?months_ahead=1
* All fuels, next three cycles: https://kenya-fuel-forecast-api.onrender.com/forecast
* Interactive docs: https://kenya-fuel-forecast-api.onrender.com/docs

The forecast is worked out once while the image is built, so the service starts in seconds. On the free tier it sleeps after 15 idle minutes, so the first visit can take about a minute.

## Stage 6: every forecast and request is logged (Neon Postgres)
The service saves each published forecast with the data fingerprint that produced it, and logs every call with no personal data.
* Published forecasts: /history (add ?fuel=diesel for one fuel)
* Calls per address: /usage

The database address is a secret kept in the DATABASE_URL setting on Render, never in the code.

## Stage 7: monthly retraining with safety checks
On the 15th of every month GitHub Actions downloads new data, checks it, scores the model and records the approved run in data/model_registry.json. Bad data or a worse backtest stops the update and nothing is saved. Render then rebuilds the service with the new forecast. /model-info shows the last approved run, including whether each fuel beats the no change guess.

## Stage 8: the model grades itself every month
Every forecast published for a cycle is kept in data/published_forecasts.csv, starting with the official forecast of 19 December 2026. When EPRA announces a cycle, each forecast is graded against the real Nairobi price and against the no change guess. Each fuel gets a health status over its last six cycles, and an alert opens a GitHub issue. See /scorecard on the live API.
