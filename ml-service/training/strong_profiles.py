"""Third measure for the 500 profiles: is the chance of admission above 0.75?

Run from ml-service/:  python training/strong_profiles.py

The limit of 0.75 is the one used by Bitar and Al-Mousa (IEEE SoutheastCon 2020). It was
fixed before any model was run. The students, the split and the five folds are those of
train.py. Models are chosen by cross-validated accuracy, never by the test result.
"""

import json
import sys
import warnings
from pathlib import Path

import numpy as np
from sklearn.ensemble import RandomForestClassifier, StackingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score, roc_auc_score
from sklearn.model_selection import GridSearchCV, RepeatedStratifiedKFold, StratifiedKFold, cross_val_score, train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT), str(ROOT / "training")]
from app.features import FEATURES  # noqa: E402
from train import SEED, load  # noqa: E402

LIMIT = 0.75


def main():
    warnings.filterwarnings("ignore")
    df, _ = load()
    x, y = df[FEATURES].to_numpy(float), (df["chance"] > LIMIT).astype(int).to_numpy()
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.2, random_state=SEED)
    folds = StratifiedKFold(5, shuffle=True, random_state=SEED)
    stack = StackingClassifier([("svm", make_pipeline(StandardScaler(), SVC(random_state=SEED))),
                                ("rf", RandomForestClassifier(200, max_depth=6, random_state=SEED)),
                                ("nb", GaussianNB())], LogisticRegression())
    models = {
        "Logistic Regression": (LogisticRegression(max_iter=2000), {"C": [0.01, 0.1, 1, 10]}),
        "Logistic Regression (L1)": (LogisticRegression(solver="liblinear", l1_ratio=1), {"C": [0.01, 0.1, 1, 10]}),
        "SVM": (SVC(random_state=SEED), {"kernel": ["linear", "rbf"], "C": [0.1, 1, 10]}),
        "Random Forest": (RandomForestClassifier(200, random_state=SEED), {"max_depth": [3, 6, None], "min_samples_leaf": [1, 5]}),
        "KNN": (KNeighborsClassifier(), {"n_neighbors": [5, 9, 15, 25]}),
        "Decision Tree": (DecisionTreeClassifier(random_state=SEED), {"max_depth": [2, 3, 4, 5], "min_samples_leaf": [5, 10, 20]}),
        "Naive Bayes": (GaussianNB(), {"var_smoothing": [1e-9]}),
        "ANN": (MLPClassifier((16,), max_iter=2000, random_state=SEED), {"alpha": [0.01, 1, 10]}),
        "Stacking": (stack, {"final_estimator__C": [0.1, 1]}),
    }
    repeat = RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=SEED)
    results = []
    for name, (estimator, grid) in models.items():
        pipe = make_pipeline(StandardScaler(), estimator)
        step = pipe.steps[-1][0]
        search = GridSearchCV(pipe, {f"{step}__{k}": v for k, v in grid.items()}, cv=folds, scoring="accuracy", n_jobs=-1)
        best = search.fit(x_train, y_train).best_estimator_
        p = best.predict(x_test)
        s = best.predict_proba(x_test)[:, 1] if hasattr(best, "predict_proba") else best.decision_function(x_test)
        # Test accuracy on 100 students moves with the split, so all 500 are also scored in 50 other splits.
        runs = 1 if name == "Stacking" else 10
        cv = repeat if runs == 10 else folds
        again = cross_val_score(best, x, y, cv=cv, scoring="accuracy", n_jobs=-1)
        results.append({"name": name, "params": {k.split("__", 1)[1]: v for k, v in search.best_params_.items()},
                        "cv_accuracy": float(search.best_score_), "accuracy": float(accuracy_score(y_test, p)),
                        "f1": float(f1_score(y_test, p)), "auc": float(roc_auc_score(y_test, s)),
                        "confusion": confusion_matrix(y_test, p).tolist(), "repeated_accuracy": float(again.mean())})
        print({k: round(v, 3) if isinstance(v, float) else v for k, v in results[-1].items()}, flush=True)
    results.sort(key=lambda r: -r["cv_accuracy"])
    out = {"limit": LIMIT, "strong_train": int(y_train.sum()), "strong_test": int(y_test.sum()), "test": len(y_test),
           "majority_accuracy": float(max(y_test.mean(), 1 - y_test.mean())), "models": results}
    (ROOT / "reports" / "strong_profiles.json").write_text(json.dumps(out, indent=2), encoding="utf-8")
    print("best by cross-validation:", results[0]["name"], "| always the common class:", out["majority_accuracy"], out["strong_test"])


if __name__ == "__main__":
    main()
