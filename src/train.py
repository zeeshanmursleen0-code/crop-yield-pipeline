"""
train.py  -  Crop yield prediction with ONE scikit-learn Pipeline

What this script does (the numbers match the steps printed in the terminal):
  1. Load the data and remove duplicate rows
  2. Split into train / test FIRST (random_state + stratify) and never touch test again
  3. Baseline: a model that always predicts the mean yield
  4. Build ONE Pipeline = ColumnTransformer (preprocessing) + model
  5. Cross-validated hyperparameter search (GridSearchCV) on the TRAIN set only
  6. Score the best Pipeline on the held-out TEST set - exactly once
  7. Save the fitted Pipeline with joblib + save metrics and plots

Run from the project folder:
    python src/train.py
"""

import json
import time
from importlib.metadata import version
from pathlib import Path

import joblib
import matplotlib

matplotlib.use("Agg")  # draw plots to files, no window needed
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import GridSearchCV, KFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

# ----------------------------------------------------------------------------
# Settings (one place, so I can explain every number in the viva)
# ----------------------------------------------------------------------------
ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = ROOT / "data" / "yield_df.csv"
MODEL_PATH = ROOT / "models" / "crop_yield_pipeline.joblib"
REPORTS_DIR = ROOT / "reports"

SEED = 42          # same seed for the split, the CV folds and the random forest
TEST_SIZE = 0.20   # 20% of rows are locked away as the test set
N_FOLDS = 5        # 5-fold cross-validation
SCORING = "neg_root_mean_squared_error"  # sklearn maximises scores, so RMSE is negated

TARGET = "hg/ha_yield"  # hectograms per hectare (10,000 hg/ha = 1 tonne/ha)
NUMERIC = ["Year", "average_rain_fall_mm_per_year", "pesticides_tonnes", "avg_temp"]
CATEGORICAL = ["Area", "Item"]  # Area = country, Item = crop

# Test-set usage counter. The viva question is "how many times did you touch it?"
test_set_touches = 0


# ----------------------------------------------------------------------------
# 1. Load + clean
# ----------------------------------------------------------------------------
def load_data():
    raw = pd.read_csv(DATA_PATH, index_col=0)
    rows_raw = len(raw)
    # The file contains exact duplicate rows. If one copy landed in train and the
    # other in test, the model would be "tested" on rows it already saw (leakage),
    # so duplicates are removed BEFORE the split.
    df = raw.drop_duplicates().reset_index(drop=True)
    info = {
        "rows_raw": int(rows_raw),
        "duplicates_removed": int(rows_raw - len(df)),
        "rows_clean": int(len(df)),
    }
    return df, info


# ----------------------------------------------------------------------------
# 2. Split FIRST
# ----------------------------------------------------------------------------
def make_split(df):
    X = df[NUMERIC + CATEGORICAL]
    y = df[TARGET]
    # stratify on the crop so that train and test have the same crop mix.
    # (A regression target is a number, so I stratify on the crop column instead.)
    return train_test_split(X, y, test_size=TEST_SIZE, random_state=SEED, stratify=df["Item"])


# ----------------------------------------------------------------------------
# 4. The Pipeline (preprocessing + model in ONE object)
# ----------------------------------------------------------------------------
def build_pipeline():
    numeric_steps = Pipeline([
        ("impute", SimpleImputer(strategy="median")),  # fill missing numbers with the median
        ("scale", StandardScaler()),                   # mean 0, std 1
    ])
    categorical_steps = Pipeline([
        ("impute", SimpleImputer(strategy="most_frequent")),
        # handle_unknown="ignore": a new country/crop at predict time does not crash
        ("onehot", OneHotEncoder(handle_unknown="ignore")),
    ])
    preprocess = ColumnTransformer([
        ("num", numeric_steps, NUMERIC),
        ("cat", categorical_steps, CATEGORICAL),
    ])
    # The model here is only a placeholder; GridSearchCV swaps it (see param_grid).
    return Pipeline([("preprocess", preprocess), ("model", Ridge())])


# ----------------------------------------------------------------------------
# 5. Cross-validated search
# ----------------------------------------------------------------------------
# "model__alpha" = the parameter "alpha" of the pipeline step named "model".
# The double underscore is how a Pipeline routes a parameter to the right step.
# The grid is a LIST of two dictionaries: each one is a different model with its own settings.
PARAM_GRID = [
    {   # simple linear model, needs the scaler -> shows why scaling lives in the Pipeline
        "model": [Ridge()],
        "model__alpha": [0.1, 1.0, 10.0],
    },
    {   # many decision trees, averaged
        "model": [RandomForestRegressor(random_state=SEED)],
        "model__n_estimators": [50, 100],
        "model__min_samples_leaf": [1, 3],
    },
]


def rmse(y_true, y_pred):
    return float(np.sqrt(mean_squared_error(y_true, y_pred)))


def run_search(pipe, X_train, y_train, cv):
    search = GridSearchCV(
        estimator=pipe,
        param_grid=PARAM_GRID,
        cv=cv,
        scoring=SCORING,
        refit=True,              # after the search, refit the best setting on ALL training rows
        n_jobs=-1,               # use all CPU cores
        return_train_score=True, # lets me compare train vs validation (overfitting check)
        verbose=1,
    )
    search.fit(X_train, y_train)  # only the TRAIN set goes in here
    return search


# ----------------------------------------------------------------------------
# 6. Held-out test evaluation (called ONCE)
# ----------------------------------------------------------------------------
def evaluate_on_test(best_pipeline, baseline_model, X_test, y_test):
    global test_set_touches
    test_set_touches += 1
    y_pred = best_pipeline.predict(X_test)
    y_base = baseline_model.predict(X_test)
    result = {
        "model": {
            "rmse": rmse(y_test, y_pred),
            "mae": float(mean_absolute_error(y_test, y_pred)),
            "r2": float(r2_score(y_test, y_pred)),
        },
        "baseline": {
            "rmse": rmse(y_test, y_base),
            "mae": float(mean_absolute_error(y_test, y_base)),
            "r2": float(r2_score(y_test, y_base)),
        },
    }
    return result, y_pred


# ----------------------------------------------------------------------------
# helpers for reporting
# ----------------------------------------------------------------------------
def original_column(feature_name):
    """'cat__Area_Pakistan' -> 'Area',  'num__Year' -> 'Year'"""
    name = feature_name.split("__", 1)[1]
    for col in NUMERIC + CATEGORICAL:
        if name == col or name.startswith(col + "_"):
            return col
    return name


def importance_by_column(best_pipeline):
    model = best_pipeline.named_steps["model"]
    if not hasattr(model, "feature_importances_"):
        return None  # Ridge has coefficients, not importances
    names = best_pipeline.named_steps["preprocess"].get_feature_names_out()
    totals = {}
    for name, value in zip(names, model.feature_importances_):
        col = original_column(name)
        totals[col] = totals.get(col, 0.0) + float(value)
    return dict(sorted(totals.items(), key=lambda kv: kv[1], reverse=True))


def save_plots(y_test, y_pred):
    figures = REPORTS_DIR / "figures"
    figures.mkdir(parents=True, exist_ok=True)
    actual_t = y_test.to_numpy() / 10000   # hg/ha -> tonnes/ha
    pred_t = y_pred / 10000
    residuals = actual_t - pred_t          # residual = actual - predicted

    plt.figure(figsize=(5.5, 5))
    plt.scatter(actual_t, pred_t, s=6, alpha=0.4)
    top = max(actual_t.max(), pred_t.max())
    plt.plot([0, top], [0, top], color="red", linewidth=1, label="perfect prediction")
    plt.xlabel("Actual yield (tonnes/ha)")
    plt.ylabel("Predicted yield (tonnes/ha)")
    plt.title("Test set: actual vs predicted")
    plt.legend()
    plt.tight_layout()
    plt.savefig(figures / "actual_vs_predicted.png", dpi=130)
    plt.close()

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))
    axes[0].scatter(pred_t, residuals, s=6, alpha=0.4)
    axes[0].axhline(0, color="red", linewidth=1)
    axes[0].set_xlabel("Predicted yield (tonnes/ha)")
    axes[0].set_ylabel("Residual = actual - predicted (t/ha)")
    axes[0].set_title("Residuals vs predicted")
    axes[1].hist(residuals, bins=60)
    axes[1].set_xlabel("Residual (t/ha)")
    axes[1].set_title("Residual distribution")
    plt.tight_layout()
    plt.savefig(figures / "residuals.png", dpi=130)
    plt.close()


def to_python(value):
    """make numpy numbers JSON friendly"""
    if hasattr(value, "item"):
        return value.item()
    return str(value)


def main():
    start = time.time()
    REPORTS_DIR.mkdir(exist_ok=True)
    MODEL_PATH.parent.mkdir(exist_ok=True)

    # 1 ------------------------------------------------------------------
    print("STEP 1: load and clean the data")
    df, info = load_data()
    print(f"  rows in file: {info['rows_raw']}, duplicates removed: {info['duplicates_removed']}, "
          f"rows kept: {info['rows_clean']}")
    print(f"  target: {TARGET} (a number -> REGRESSION). mean={df[TARGET].mean():.0f}, "
          f"median={df[TARGET].median():.0f}, skew={df[TARGET].skew():.2f} (right-skewed)")
    print("  crop mix (share of rows):")
    for crop, share in df["Item"].value_counts(normalize=True).items():
        print(f"    {crop:<22s}{share:6.1%}")

    # 2 ------------------------------------------------------------------
    print("\nSTEP 2: split first (test set is locked away)")
    X_train, X_test, y_train, y_test = make_split(df)
    print(f"  train rows: {len(X_train)}, test rows: {len(X_test)} "
          f"(test_size={TEST_SIZE}, random_state={SEED}, stratify=crop)")

    cv = KFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED)

    # 3 ------------------------------------------------------------------
    print("\nSTEP 3: baseline = always predict the mean yield")
    baseline = DummyRegressor(strategy="mean")
    base_cv_rmse = -cross_val_score(baseline, X_train, y_train, cv=cv, scoring=SCORING).mean()
    print(f"  baseline CV RMSE (train data only): {base_cv_rmse:.0f} hg/ha")
    baseline.fit(X_train, y_train)

    # 4 + 5 --------------------------------------------------------------
    print("\nSTEP 4+5: ONE Pipeline + cross-validated grid search (train data only)")
    pipe = build_pipeline()
    search = run_search(pipe, X_train, y_train, cv)
    n_candidates = len(search.cv_results_["params"])
    total_fits = n_candidates * N_FOLDS
    best_i = search.best_index_
    best_cv_rmse = -search.best_score_
    best_train_rmse = -search.cv_results_["mean_train_score"][best_i]
    best_params = {k: (type(v).__name__ if k == "model" else v) for k, v in search.best_params_.items()}
    print(f"  combinations: {n_candidates} x folds: {N_FOLDS} = {total_fits} fits (+1 final refit)")
    print(f"  best params: {best_params}")
    print(f"  best CV RMSE: {best_cv_rmse:.0f} hg/ha  (train-fold RMSE: {best_train_rmse:.0f})")

    # 6 ------------------------------------------------------------------
    print("\nSTEP 6: held-out test set (used exactly once)")
    best_pipeline = search.best_estimator_
    test, y_pred = evaluate_on_test(best_pipeline, baseline, X_test, y_test)
    m, b = test["model"], test["baseline"]
    print(f"  baseline : RMSE {b['rmse']:.0f}  MAE {b['mae']:.0f}  R2 {b['r2']:.3f}")
    print(f"  best model: RMSE {m['rmse']:.0f}  MAE {m['mae']:.0f}  R2 {m['r2']:.3f}")
    print(f"  CV RMSE {best_cv_rmse:.0f} vs test RMSE {m['rmse']:.0f} -> gap {m['rmse'] - best_cv_rmse:+.0f}")
    print(f"  test set touched {test_set_touches} time(s)")

    # 7 ------------------------------------------------------------------
    print("\nSTEP 7: save the fitted Pipeline with joblib")
    joblib.dump(best_pipeline, MODEL_PATH, compress=3)
    print(f"  saved: {MODEL_PATH.relative_to(ROOT)} ({MODEL_PATH.stat().st_size / 1e6:.1f} MB)")

    save_plots(y_test, y_pred)

    cv_table = pd.DataFrame(search.cv_results_)
    cv_table["model"] = cv_table["param_model"].apply(lambda m_: type(m_).__name__)
    param_cols = [c for c in cv_table.columns if c.startswith("param_") and c != "param_model"]
    cv_table["cv_rmse"] = -cv_table["mean_test_score"]
    cv_table["cv_rmse_std"] = cv_table["std_test_score"]
    cv_table["train_rmse"] = -cv_table["mean_train_score"]
    cv_table = cv_table[["rank_test_score", "model"] + param_cols + ["cv_rmse", "cv_rmse_std", "train_rmse", "mean_fit_time"]]
    cv_table.sort_values("rank_test_score").to_csv(REPORTS_DIR / "cv_results.csv", index=False)

    importance = importance_by_column(best_pipeline)
    metrics = {
        "library_versions": {name: version(name) for name in ("scikit-learn", "pandas", "numpy", "joblib")},
        "seed": SEED,
        "test_size": TEST_SIZE,
        "n_folds": N_FOLDS,
        "scoring": SCORING,
        **info,
        "rows_train": int(len(X_train)),
        "rows_test": int(len(X_test)),
        "baseline": {"name": "DummyRegressor(mean)", "cv_rmse": float(base_cv_rmse),
                     "test_rmse": b["rmse"], "test_mae": b["mae"], "test_r2": b["r2"]},
        "search": {"n_candidates": n_candidates, "total_fits": total_fits,
                   "best_params": best_params, "best_cv_rmse": float(best_cv_rmse),
                   "best_train_rmse": float(best_train_rmse)},
        "test": {"rmse": m["rmse"], "mae": m["mae"], "r2": m["r2"],
                 "rmse_tonnes_per_ha": m["rmse"] / 10000, "times_touched": test_set_touches},
        "cv_vs_test_rmse_gap": float(m["rmse"] - best_cv_rmse),
        "feature_importance_by_column": importance,
    }
    with open(REPORTS_DIR / "metrics.json", "w") as f:
        json.dump(metrics, f, indent=2, default=to_python)
    print("  saved: reports/metrics.json, reports/cv_results.csv, reports/figures/*.png")

    if importance:
        print("\n  what the forest relies on (importance summed per original column):")
        for col, value in importance.items():
            print(f"    {col:<32s}{value:6.1%}")

    # files the little web app needs (country list, last known climate, prices)
    from export_webapp import export_webapp_assets
    export_webapp_assets(df, metrics)

    print(f"\nDone in {time.time() - start:.0f} seconds.")


if __name__ == "__main__":
    main()
