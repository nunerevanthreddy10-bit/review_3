"""Train and compare the seven models. Run from ml-service/:  python training/train.py

Steps: clean the data, hold back a 20% test set, study feature selection, tune each
model with grid search on the training set only, then measure all of them once on the
test set. The model used by the app is the one with the lowest cross-validated RMSE,
so the test set plays no part in choosing it.
"""

import json
import os
import sys
from itertools import combinations, product
from pathlib import Path

os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "2")

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import Lasso, LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score, root_mean_squared_error
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GridSearchCV, KFold, cross_val_predict, cross_val_score, train_test_split
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVR
from sklearn.tree import DecisionTreeRegressor

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from app.features import CSV_COLUMNS, FEATURES, LABELS  # noqa: E402
from app.network import DenseNetwork  # noqa: E402
from app.shapley import exact_shap  # noqa: E402

SEED = 42
FOLDS = KFold(n_splits=5, shuffle=True, random_state=SEED)


def load():
    df = pd.read_csv(ROOT / "data" / "Admission_Predict_Ver1.1.csv")
    df.columns = df.columns.str.strip()
    df = df.rename(columns=CSV_COLUMNS)[FEATURES + ["chance"]]
    report = {"rows": len(df), "missing": int(df.isna().sum().sum()), "duplicates": int(df.duplicated().sum())}
    df = df.dropna().drop_duplicates()
    limits = {"gre": (260, 340), "toefl": (0, 120), "university_rating": (1, 5), "sop": (1, 5), "lor": (1, 5),
              "cgpa": (0, 10), "research": (0, 1), "chance": (0, 1)}
    valid = np.logical_and.reduce([df[c].between(*lim) for c, lim in limits.items()])
    report["out_of_range"] = int((~valid).sum())
    return df[valid].reset_index(drop=True), report


def scores(y, p):
    return {"mae": float(mean_absolute_error(y, p)), "rmse": float(root_mean_squared_error(y, p)),
            "r2": float(r2_score(y, p))}


def feature_study(x, y):
    """Best subset selection for linear regression, plus decision tree importance."""
    best = []
    for size in range(1, len(FEATURES) + 1):
        trials = []
        for subset in combinations(range(len(FEATURES)), size):
            mse = -cross_val_score(LinearRegression(), x[:, subset], y, cv=FOLDS,
                                   scoring="neg_root_mean_squared_error").mean()
            trials.append((mse, subset))
        rmse, subset = min(trials)
        best.append({"size": size, "features": [FEATURES[i] for i in subset], "cv_rmse": float(rmse)})
    tree = DecisionTreeRegressor(max_depth=5, random_state=SEED).fit(x, y)
    return {"best_subsets": best, "tree_importance": dict(zip(FEATURES, map(float, tree.feature_importances_)))}


CLASSIC = {
    "Linear Regression": (LinearRegression(), {"linearregression__fit_intercept": [True, False]}),
    "Decision Tree": (DecisionTreeRegressor(random_state=SEED), {
        "decisiontreeregressor__max_depth": [3, 4, 5, 6, 8, None],
        "decisiontreeregressor__min_samples_leaf": [1, 5, 10, 20]}),
    "Random Forest": (RandomForestRegressor(random_state=SEED), {
        "randomforestregressor__n_estimators": [200, 400],
        "randomforestregressor__max_depth": [None, 6, 10],
        "randomforestregressor__min_samples_leaf": [1, 3, 5],
        "randomforestregressor__max_features": [1.0, 0.5]}),
    "KNN": (KNeighborsRegressor(), {
        "kneighborsregressor__n_neighbors": [3, 5, 7, 9, 12, 15, 20, 25, 30],
        "kneighborsregressor__weights": ["uniform", "distance"]}),
    "SVM": (SVR(), {
        "svr__kernel": ["rbf", "linear"], "svr__C": [0.01, 0.1, 1, 10],
        "svr__gamma": ["scale", 0.01, 0.1], "svr__epsilon": [0.01, 0.05, 0.1]}),
    "LASSO": (Lasso(max_iter=50000), {"lasso__alpha": [0.0001, 0.0005, 0.001, 0.005, 0.01, 0.05, 0.1]}),
}


def train_network(x, y, units, l2, seed):
    import keras

    keras.utils.set_random_seed(seed)
    scaler = StandardScaler().fit(x)
    model = keras.Sequential([keras.Input((x.shape[1],))])
    for n in units:
        model.add(keras.layers.Dense(n, activation="relu", kernel_regularizer=keras.regularizers.L2(l2)))
    model.add(keras.layers.Dense(1))
    model.compile(optimizer=keras.optimizers.Adam(0.005), loss="mse")
    # Early stopping watches 15% of the rows it was given, never the fold being scored.
    fit_x, stop_x, fit_y, stop_y = train_test_split(scaler.transform(x), y, test_size=0.15, random_state=seed)
    stop = keras.callbacks.EarlyStopping(patience=25, restore_best_weights=True)
    history = model.fit(fit_x, fit_y, validation_data=(stop_x, stop_y), epochs=400, batch_size=32,
                        verbose=0, callbacks=[stop])
    return model, DenseNetwork.from_keras(model, scaler), history.history


def main():
    df, cleaning = load()
    x, y = df[FEATURES].to_numpy(float), df["chance"].to_numpy(float)
    x_train, x_test, y_train, y_test = train_test_split(x, y, test_size=0.2, random_state=SEED)
    print(f"{len(df)} students: {len(x_train)} for training, {len(x_test)} for testing")

    study = feature_study(x_train, y_train)
    results, fitted, oof = [], {}, {}

    for name, (estimator, grid) in CLASSIC.items():
        search = GridSearchCV(make_pipeline(StandardScaler(), estimator), grid, cv=FOLDS,
                              scoring="neg_root_mean_squared_error", n_jobs=-1).fit(x_train, y_train)
        model = search.best_estimator_
        fitted[name] = model
        oof[name] = cross_val_predict(model, x_train, y_train, cv=FOLDS)
        params = {k.split("__")[1]: v for k, v in search.best_params_.items()}
        results.append({"name": name, "params": params, "cv": scores(y_train, oof[name]),
                        "test": scores(y_test, model.predict(x_test))})
        print(f"{name:18} CV RMSE {results[-1]['cv']['rmse']:.4f}  test R2 {results[-1]['test']['r2']:.3f}")

    trials = []
    for units, l2 in product([(16,), (32, 16), (64, 32)], [0.0, 0.001]):
        pred = np.zeros_like(y_train)
        for fit, held in FOLDS.split(x_train):
            pred[held] = train_network(x_train[fit], y_train[fit], units, l2, SEED)[1].predict(x_train[held])
        trials.append((scores(y_train, pred)["rmse"], units, l2, pred))
    _, units, l2, oof["ANN"] = min(trials, key=lambda t: t[0])
    keras_model, network, history = train_network(x_train, y_train, units, l2, SEED)
    fitted["ANN"] = network
    results.append({"name": "ANN", "params": {"hidden_layers": list(units), "l2": l2, "activation": "relu"},
                    "cv": scores(y_train, oof["ANN"]), "test": scores(y_test, network.predict(x_test))})
    print(f"{'ANN':18} CV RMSE {results[-1]['cv']['rmse']:.4f}  test R2 {results[-1]['test']['r2']:.3f}")

    results.sort(key=lambda r: r["cv"]["rmse"])
    winner = results[0]["name"]
    files = {n: n.lower().replace(" ", "_") + ".joblib" for n in fitted}
    for n, m in fitted.items():
        joblib.dump(m, ROOT / "models" / files[n])
    keras_model.save(ROOT / "models" / "ann.keras")

    background = x_train[np.random.default_rng(SEED).choice(len(x_train), 100, replace=False)]
    np.save(ROOT / "models" / "shap_background.npy", background)
    explained = np.array([exact_shap(fitted[winner].predict, row, background)[1] for row in x_test])
    importance = [{"feature": f, "label": LABELS[f], "mean_abs_shap": float(v)}
                  for f, v in zip(FEATURES, np.abs(explained).mean(axis=0))]
    importance.sort(key=lambda i: -i["mean_abs_shap"])

    summary = {
        "data": {**cleaning, "used": len(df), "train": len(x_train), "test": len(x_test),
                 "ranges": {f: [float(df[f].min()), float(df[f].max())] for f in FEATURES},
                 "mean_chance": float(df["chance"].mean())},
        "feature_selection": study,
        "models": results,
        "selected": {"name": winner, "file": files[winner], "rule": "lowest cross-validated RMSE",
                     # 80% of out-of-fold errors were smaller than this
                     "typical_error": float(np.quantile(np.abs(y_train - oof[winner]), 0.8))},
        "importance": importance,
    }
    reports = ROOT / "reports"
    (reports / "summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    pd.DataFrame([{"model": r["name"], **{f"cv_{k}": v for k, v in r["cv"].items()},
                   **{f"test_{k}": v for k, v in r["test"].items()}, "best_parameters": json.dumps(r["params"])}
                  for r in results]).to_csv(reports / "model_comparison.csv", index=False)
    np.savez(reports / "plot_data.npz", x_test=x_test, y_test=y_test, shap=explained,
             pred=fitted[winner].predict(x_test), loss=history["loss"], val_loss=history["val_loss"])
    from plots import draw_all

    draw_all(df, summary, reports)
    print("Selected:", winner)


if __name__ == "__main__":
    main()
