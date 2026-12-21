"""Training: the two-lag linear model and the hold rule."""
from dataclasses import dataclass

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression

from .config import FEATURES, THRESHOLDS, TRAIN_START
from .data import build_features


@dataclass
class FuelModel:
    fuel: str
    model: LinearRegression
    threshold: float      # predicted moves smaller than this are shown as no change
    trained_to: pd.Timestamp


def best_threshold(model, recent):
    """Hold line with the smallest average miss on recent months."""
    pred = model.predict(recent[FEATURES])
    misses = [np.abs(recent["chg"] - np.where(np.abs(pred) < t, 0, pred)).mean() for t in THRESHOLDS]
    return THRESHOLDS[int(np.argmin(misses))]


def train(fuel, f, origin):
    """Train on every month before `origin`, the way a real forecast made then would be."""
    o = pd.Timestamp(origin)
    X, _ = build_features(fuel, f)
    data = X.loc[TRAIN_START:o - pd.DateOffset(months=1)].dropna(subset=FEATURES + ["chg"])
    model = LinearRegression().fit(data[FEATURES], data["chg"])
    t = best_threshold(model, data.loc[str(o.year - 3):])
    return FuelModel(f, model, t, data.index.max())


def save(fm, path):
    joblib.dump(fm, path)


def load(path):
    return joblib.load(path)
