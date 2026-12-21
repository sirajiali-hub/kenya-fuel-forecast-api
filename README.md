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
