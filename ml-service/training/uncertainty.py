"""How sure are the test results? Run from ml-service/:  python training/uncertainty.py

Resamples the 100 test students 10,000 times and recomputes R² for every saved model.
Writes reports/uncertainty.json. Nothing is trained or selected here.
"""

import json
import sys
from pathlib import Path

import joblib
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def r2(y, p):
    return float(1 - ((y - p) ** 2).sum() / ((y - y.mean()) ** 2).sum())


def main():
    summary = json.loads((ROOT / "reports" / "summary.json").read_text(encoding="utf-8"))
    data = np.load(ROOT / "reports" / "plot_data.npz")
    x, y = data["x_test"], data["y_test"]
    names = [m["name"] for m in summary["models"]]
    pred = {n: np.ravel(joblib.load(ROOT / "models" / (n.lower().replace(" ", "_") + ".joblib")).predict(x)) for n in names}
    samples = np.random.default_rng(42).integers(0, len(y), (10_000, len(y)))
    boot = {n: np.array([r2(y[s], p[s]) for s in samples]) for n, p in pred.items()}
    best = summary["selected"]["name"]
    interval = lambda v: [float(q) for q in np.percentile(v, [2.5, 97.5])]
    error = pred[best] - y
    groups = [("Below 0.6", y < 0.6), ("0.6 to 0.8", (y >= 0.6) & (y < 0.8)), ("0.8 and above", y >= 0.8)]
    result = {
        "r2_interval": {n: interval(boot[n]) for n in names},
        "r2_gain_of_selected": {n: interval(boot[best] - boot[n]) for n in names if n != best},
        "within_range": float((np.abs(error) <= summary["selected"]["typical_error"]).mean()),
        "within_10_points": float((np.abs(error) <= 0.1).mean()),
        "by_actual_chance": [{"group": g, "students": int(m.sum()), "mae": float(np.abs(error[m]).mean()),
                              "bias": float(error[m].mean())} for g, m in groups],
    }
    (ROOT / "reports" / "uncertainty.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
