"""The trained model, its SHAP values and the API."""

import os

import numpy as np
import pytest

os.environ.setdefault("ML_API_KEY", "test-key")
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app, predictor  # noqa: E402
from app.shapley import exact_shap  # noqa: E402

client = TestClient(app)
KEY = {"X-API-Key": os.environ["ML_API_KEY"]}
STRONG = {"gre": 335, "toefl": 116, "university_rating": 5, "sop": 4.5, "lor": 4.5, "cgpa": 9.6, "research": 1}
WEAK = {"gre": 298, "toefl": 98, "university_rating": 2, "sop": 2, "lor": 2, "cgpa": 7.4, "research": 0}


def post(path, body, headers=KEY):
    return client.post(path, json=body, headers=headers)


def test_stronger_profile_scores_higher():
    strong, weak = post("/predict", STRONG).json(), post("/predict", WEAK).json()
    assert strong["chance"] > 0.85 > 0.65 > weak["chance"]
    assert strong["low"] <= strong["chance"] <= strong["high"] <= 1


def test_factors_add_up_to_the_estimate():
    r = post("/predict", WEAK).json()
    assert r["base"] + sum(f["contribution"] for f in r["factors"]) == pytest.approx(r["chance"], abs=1e-9)


def test_matches_the_shap_library():
    shap = pytest.importorskip("shap")
    x = np.array([list(STRONG.values()), list(WEAK.values())], dtype=float)
    masker = shap.maskers.Independent(predictor.background, max_samples=len(predictor.background))
    expected = shap.explainers.Exact(predictor.model.predict, masker)(x).values
    ours = np.array([exact_shap(predictor.model.predict, row, predictor.background)[1] for row in x])
    assert np.allclose(ours, expected, atol=1e-6)


def test_unusual_values_carry_a_warning():
    assert post("/predict", {**WEAK, "gre": 265}).json()["warnings"]
    assert not post("/predict", STRONG).json()["warnings"]


@pytest.mark.parametrize("change", [{"gre": 400}, {"cgpa": 11}, {"sop": 3.3}, {"research": 2}, {"toefl": None}])
def test_bad_input_is_refused(change):
    assert post("/predict", {**STRONG, **change}).status_code == 422


def test_key_is_required():
    assert post("/predict", STRONG, headers={}).status_code == 401
    assert client.get("/models").status_code == 401


def test_all_seven_models_are_reported():
    names = {m["name"] for m in client.get("/models", headers=KEY).json()["models"]}
    assert names == {"Linear Regression", "Decision Tree", "Random Forest", "KNN", "SVM", "LASSO", "ANN"}
