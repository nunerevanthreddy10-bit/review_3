"""Second study: real admit and reject decisions reported by applicants on Edulix.

Run from ml-service/:  python training/real_decisions.py

The records were collected by Swaminathan et al. (UC San Diego, 2015) and are public at
github.com/joemanley201/universityRecommendationSystem. That repository has no licence and
its rows hold user names, so the file is downloaded when needed and never shipped with this
project. User names are only used to keep one student's applications together.

The website does not use these models. Results go to reports/real_decisions.json.
"""

import hashlib
import json
import sys
import urllib.request
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, GroupKFold, GroupShuffleSplit
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler, TargetEncoder
from sklearn.svm import LinearSVC
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
FILE = ROOT / "data" / "edulix_applications.csv"
URL = ("https://raw.githubusercontent.com/joemanley201/universityRecommendationSystem/"
       "a53569e876d7b4ba332b7e165c22cfd586b495d0/scraper/univJSON/allUsersFinal.csv")
SHA256 = "2dbc88c76bcda244ea292824ff7ff72ac6ac69f9647f609c1a141b53029b82c4"
SEED = 42
PROFILE = ["gre_verbal", "gre_quant", "gre_writing", "toefl", "grade", "research", "publication", "work_months",
           "intern_months"]
LABELS = {"gre_verbal": "GRE verbal", "gre_quant": "GRE quantitative", "gre_writing": "GRE writing", "toefl": "TOEFL",
          "grade": "Undergraduate grade", "research": "Research experience", "publication": "Publication",
          "work_months": "Work experience", "intern_months": "Internships", "university": "University applied to"}


def load():
    if not FILE.exists():
        urllib.request.urlretrieve(URL, FILE)
    if hashlib.sha256(FILE.read_bytes()).hexdigest() != SHA256:
        raise SystemExit("The downloaded file is not the one used in the paper.")
    raw = pd.read_csv(FILE, low_memory=False)
    steps = [("Downloaded", raw)]
    df = raw.drop_duplicates(["userProfileLink", "univName"])
    steps.append(("Without repeated applications", df))
    df = df[df.program == "MS"].copy()
    steps.append(("Master's applications", df))
    num = lambda c: pd.to_numeric(df[c], errors="coerce")
    scale = num("cgpaScale")
    share = num("cgpa") / scale
    out = pd.DataFrame({
        "student": df.userProfileLink, "university": df.univName, "admit": df.admit.astype(int), "scale": scale,
        "gre_verbal": num("greV"), "gre_quant": num("greQ"), "gre_writing": num("greA"), "toefl": num("toeflScore"),
        "grade": share, "research": (num("researchExp") > 0).astype(int),
        "publication": ((num("journalPubs") > 0) | (num("confPubs") > 0)).astype(int),
        "work_months": num("industryExp"), "intern_months": num("internExp")})
    # Keep the current GRE scale (130 to 170). The older 200 to 800 scores are a different test.
    out = out[out.gre_verbal.between(130, 170) & out.gre_quant.between(130, 170) & out.gre_writing.between(0.5, 6)]
    steps.append(("Valid scores on the current GRE scale", out))
    out = out[out.toefl.between(60, 120) & out.scale.isin([10, 100]) & out.grade.between(0.4, 1)].dropna()
    steps.append(("Valid TOEFL score and grade", out))
    count = [{"step": s, "applications": len(t),
              "students": int(t["student" if "student" in t else "userProfileLink"].nunique())} for s, t in steps]
    return out.reset_index(drop=True), count


def models():
    grid = {
        "Logistic Regression (L1)": (LogisticRegression(solver="liblinear", l1_ratio=1),
                                     {"C": [0.003, 0.01, 0.03, 0.1, 1]}),
        "Logistic Regression": (LogisticRegression(C=1e6, max_iter=2000), {"fit_intercept": [True]}),
        "SVM (linear)": (LinearSVC(dual=False), {"C": [0.001, 0.01, 0.1, 1]}),
        "Random Forest": (RandomForestClassifier(200, random_state=SEED),
                          {"max_depth": [8, 12, None], "min_samples_leaf": [5, 20], "max_features": ["sqrt", 0.5]}),
        "KNN": (KNeighborsClassifier(), {"n_neighbors": [15, 50, 100, 200], "weights": ["uniform", "distance"]}),
        "Decision Tree": (DecisionTreeClassifier(random_state=SEED),
                          {"max_depth": [4, 6, 8, 10], "min_samples_leaf": [20, 50, 100]}),
        "ANN": (MLPClassifier(early_stopping=True, max_iter=300, random_state=SEED, learning_rate_init=0.002),
                {"hidden_layer_sizes": [(16,), (32, 16), (64, 32)], "alpha": [0.0001, 0.01]}),
    }
    return grid


def pipeline(estimator, profile=True, university=True):
    parts = [("profile", "passthrough", PROFILE)] if profile else []
    if university:  # replaced by its admission rate among the training applications
        parts.append(("university", TargetEncoder(target_type="binary", random_state=SEED), ["university"]))
    return make_pipeline(ColumnTransformer(parts), StandardScaler(), estimator)


def score(model, x):
    return model.predict_proba(x)[:, 1] if hasattr(model, "predict_proba") else model.decision_function(x)


def within(y, s, uni):
    """Mean AUC inside each university with at least 30 test applications."""
    values = [roc_auc_score(y[uni == u], s[uni == u]) for u in np.unique(uni)
              if (uni == u).sum() >= 30 and 0 < y[uni == u].mean() < 1]
    return float(np.mean(values)), len(values)


def main():
    warnings.filterwarnings("ignore", category=FutureWarning)
    df, steps = load()
    train_i, test_i = next(GroupShuffleSplit(1, test_size=0.2, random_state=SEED).split(df, groups=df.student))
    train, test = df.iloc[train_i].copy(), df.iloc[test_i].copy()
    # A 10-point grade and a percentage are not the same measure, so each is compared with its own scale.
    stats = train.groupby("scale").grade.agg(["mean", "std"])
    original = test.copy()
    for part in (train, test):
        part["grade"] = (part.grade - part.scale.map(stats["mean"])) / part.scale.map(stats["std"])
    y, yt, uni = train.admit.to_numpy(), test.admit.to_numpy(), test.university.to_numpy()
    folds = list(GroupKFold(5, shuffle=True, random_state=SEED).split(train, y, train.student))

    results, fitted = [], {}
    for name, (estimator, grid) in models().items():
        pipe = pipeline(estimator)
        search = GridSearchCV(pipe, {f"{pipe.steps[-1][0]}__{k}": v for k, v in grid.items()}, cv=folds,
                              scoring="roc_auc", n_jobs=-1).fit(train, y)
        best = fitted[name] = search.best_estimator_
        s, p = score(best, test), best.predict(test)
        results.append({"name": name, "params": {k.split("__")[1]: v for k, v in search.best_params_.items()},
                        "cv_auc": float(search.best_score_), "test_auc": float(roc_auc_score(yt, s)),
                        "accuracy": float(accuracy_score(yt, p)), "f1": float(f1_score(yt, p)),
                        "within_auc": within(yt, s, uni)[0]})
        print({k: round(v, 3) if isinstance(v, float) else v for k, v in results[-1].items()}, flush=True)
    results.sort(key=lambda r: -r["cv_auc"])
    best = results[0]["name"]
    model = fitted[best]
    base = float(max(yt.mean(), 1 - yt.mean()))

    # Interval of the test AUC. Whole students are resampled, because their applications belong together.
    rng, ids = np.random.default_rng(SEED), test.student.to_numpy()
    rows = [np.flatnonzero(ids == u) for u in np.unique(ids)]
    draws = [np.concatenate([rows[i] for i in rng.integers(0, len(rows), len(rows))]) for _ in range(1000)]
    all_scores = {n: score(m, test) for n, m in fitted.items()}
    boot = {n: np.array([roc_auc_score(yt[d], s[d]) for d in draws]) for n, s in all_scores.items()}
    interval = lambda v: [float(q) for q in np.percentile(v, [2.5, 97.5])]
    for r in results:
        r["interval"] = interval(boot[r["name"]])
        if r["name"] != best:
            r["gain_of_best"] = interval(boot[best] - boot[r["name"]])

    # What does each part of the application add?
    ablation = {}
    for label, use in {"University only": (False, True), "Profile only": (True, False), "Both": (True, True)}.items():
        m = pipeline(LogisticRegression(C=1e6, max_iter=2000), *use).fit(train, y)
        ablation[label] = {"auc": float(roc_auc_score(yt, score(m, test))), "accuracy": float(accuracy_score(yt, m.predict(test)))}

    # Drop in test AUC when one input is shuffled, average of 20 shuffles
    reference, drops = roc_auc_score(yt, score(model, test)), []
    for c in PROFILE + ["university"]:
        change = []
        for _ in range(20):
            shuffled = test.copy()
            shuffled[c] = rng.permutation(shuffled[c].to_numpy())
            change.append(reference - roc_auc_score(yt, score(model, shuffled)))
        drops.append({"feature": c, "label": LABELS[c], "auc_drop": float(np.mean(change))})
    drops.sort(key=lambda d: -d["auc_drop"])

    # Does the model of the first study (500 students) rank these real decisions correctly?
    ten = original[original.scale == 10]
    student = np.column_stack([ten.gre_verbal + ten.gre_quant, ten.toefl, np.full(len(ten), 3.0), np.full(len(ten), 3.5),
                               np.full(len(ten), 3.5), 10 * ten.grade, ten.research])
    lasso = joblib.load(ROOT / "models" / "lasso.joblib").predict(student)
    yl, ul = ten.admit.to_numpy(), ten.university.to_numpy()
    mask = test.scale.to_numpy() == 10
    order = np.array_split(np.argsort(lasso), 5)  # five equal groups, weakest profiles first
    groups = [{"estimate": float(lasso[g].mean()), "admitted": float(yl[g].mean())} for g in order]
    transfer = {"groups": groups, "applications": len(ten), "auc": float(roc_auc_score(yl, lasso)), "within_auc": within(yl, lasso, ul)[0],
                "mean_estimate": float(lasso.mean()), "admission_rate": float(yl.mean()),
                "new_model_auc": float(roc_auc_score(yl, all_scores[best][mask])),
                "new_model_within_auc": within(yl, all_scores[best][mask], ul)[0]}

    prob = score(model, test)
    calibration = [{"from": lo / 5, "applications": int(k.sum()), "predicted": float(prob[k].mean()), "admitted": float(yt[k].mean())}
                   for lo in range(5) if (k := (prob >= lo / 5) & (prob < lo / 5 + 0.2 + 1e-9 * (lo == 4))).sum()] \
        if hasattr(model, "predict_proba") else []
    rates = df.groupby("university").admit.agg(["size", "mean"]).query("size >= 200")["mean"].sort_values()
    summary = {
        "steps": steps, "students": int(df.student.nunique()), "applications": len(df), "universities": int(df.university.nunique()),
        "admission_rate": float(df.admit.mean()), "train": len(train), "test": len(test),
        "train_students": int(train.student.nunique()), "test_students": int(test.student.nunique()),
        "median": {c: float(df[c].median()) for c in ("gre_verbal", "gre_quant", "toefl")},
        "research_share": float(df.drop_duplicates("student").research.mean()),
        "rates": {k: float(v) for k, v in rates.items()}, "majority_accuracy": base, "models": results, "selected": best,
        "within_universities": within(yt, prob, uni)[1], "ablation": ablation, "auc_drop": drops,
        "calibration": calibration, "first_model": transfer,
    }
    (ROOT / "reports" / "real_decisions.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in summary if k not in ("models", "rates")}, indent=1))
    for r in results:
        print(r["name"], r["params"], r["interval"], r.get("gain_of_best"))


if __name__ == "__main__":
    main()
