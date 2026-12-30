"""Loads the selected model once and answers prediction requests."""

import json
from pathlib import Path

import joblib
import numpy as np

from .features import FEATURES, LABELS
from .shapley import exact_shap

ROOT = Path(__file__).resolve().parents[1]


class Predictor:
    def __init__(self, root: Path = ROOT):
        self.summary = json.loads((root / "reports" / "summary.json").read_text(encoding="utf-8"))
        self.model = joblib.load(root / "models" / self.summary["selected"]["file"])
        self.background = np.load(root / "models" / "shap_background.npy")

    def predict(self, values: dict) -> dict:
        x = np.array([float(values[f]) for f in FEATURES])
        base, contributions = exact_shap(self.model.predict, x, self.background)
        raw = float(self.model.predict(x.reshape(1, -1))[0])
        chance = min(max(raw, 0.0), 1.0)
        error = self.summary["selected"]["typical_error"]

        factors = [
            {"feature": f, "label": LABELS[f], "value": float(v), "contribution": float(c)}
            for f, v, c in zip(FEATURES, x, contributions)
        ]
        factors.sort(key=lambda item: -abs(item["contribution"]))

        outside = []
        for f, v in zip(FEATURES, x):
            low, high = self.summary["data"]["ranges"][f]
            if not low <= v <= high:
                outside.append(f"{LABELS[f]} of {v:g} is outside the {low:g} to {high:g} range of the "
                               "students this model learned from, so this estimate is less reliable.")
        return {
            "chance": chance,
            "low": max(chance - error, 0.0),
            "high": min(chance + error, 1.0),
            "base": base,
            "factors": factors,
            "warnings": outside,
            "model": self.summary["selected"]["name"],
        }
