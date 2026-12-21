---
title: Kenya Fuel Forecast API
colorFrom: green
colorTo: blue
sdk: docker
app_port: 8080
pinned: false
---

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
