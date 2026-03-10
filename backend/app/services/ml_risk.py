from __future__ import annotations

import numpy as np
from xgboost import XGBRegressor


class FloodRiskCalibrator:
    """Optional XGBoost calibrator for refining deterministic risk scores."""

    def __init__(self) -> None:
        self.model = XGBRegressor(
            n_estimators=120,
            max_depth=4,
            learning_rate=0.08,
            subsample=0.9,
            colsample_bytree=0.9,
            objective="reg:squarederror",
            random_state=42,
        )
        self._trained = False

    def train(self, features: np.ndarray, targets: np.ndarray) -> None:
        self.model.fit(features, targets)
        self._trained = True

    def predict(self, features: np.ndarray) -> np.ndarray:
        if not self._trained:
            raise RuntimeError("Model not trained")
        return np.clip(self.model.predict(features), 0, 100)
