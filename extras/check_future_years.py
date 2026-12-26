"""
check_future_years.py  -  OPTIONAL robustness check (not part of the graded pipeline) .

Question: my main test set is a RANDOM 20% of rows, so the same state+crop appears in both train
and test (different years). Is the score still good when the model must predict LATER years ?

This script trains on 2000-2018 and tests on 2019-2025. It is a separate experiment:
it does not use the saved model, does not use the main test set and was not used to choose
any hyperparameter.

    python extras/check_future_years.py
"""

import json
import sys
from pathlib import Path

import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import train as T  # noqa: E402  (re-use the same cleaning + pipeline code)

df, _ = T.load_data()
past = df[df["year"] <= 2018]
future = df[(df["year"] >= 2019) & df["state_alpha"].isin(past["state_alpha"].unique())]
cols = T.NUMERIC + T.CATEGORICAL

pipe = T.build_pipeline().set_params(model=RandomForestRegressor(n_estimators=100, random_state=T.SEED, n_jobs=-1))
pipe.fit(past[cols], past[T.TARGET])
pred = pipe.predict(future[cols])
base = DummyRegressor().fit(past[cols], past[T.TARGET]).predict(future[cols])

rmse = lambda a, b: float(np.sqrt(mean_squared_error(a, b)))
result = {
    "train_years": "2000-2018", "test_years": "2019-2025",
    "rows_train": int(len(past)), "rows_test": int(len(future)),
    "baseline_rmse": rmse(future[T.TARGET], base),
    "model_rmse": rmse(future[T.TARGET], pred),
    "model_mae": float(mean_absolute_error(future[T.TARGET], pred)),
    "model_r2": float(r2_score(future[T.TARGET], pred)),
}
print(f"train years 2000-2018: {len(past)} rows | test years 2019-2025: {len(future)} rows")
print(f"baseline RMSE: {rmse(future[T.TARGET], base):,.0f} USD/acre")
print(f"model    RMSE: {rmse(future[T.TARGET], pred):,.0f} USD/acre   "
      f"MAE: {mean_absolute_error(future[T.TARGET], pred):,.0f}   R2: {r2_score(future[T.TARGET], pred):.3f}")
out = Path(__file__).resolve().parent.parent / "reports" / "future_years.json"
out.write_text(json.dumps(result, indent=2))
print(f"saved {out.name} (the dashboard reads it)")
