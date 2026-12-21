"""Train the three fuel models for the next EPRA cycle and record the run in MLflow.

Run from the project folder: python scripts/train_and_log.py
Then see every run: python -m mlflow ui --backend-store-uri sqlite:///mlflow.db
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from fuel_model.tracking import train_and_log  # noqa: E402

if __name__ == "__main__":
    print(train_and_log().to_string(index=False))
