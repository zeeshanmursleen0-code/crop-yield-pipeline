"""
check_future_years.py  -  OPTIONAL robustness check (not part of the graded pipeline).

Question: my main test set is a RANDOM 20% of rows, so the same country+crop appears in both
train and test (different years). Is the score still good when the model must predict LATER years?

This script trains on 1990-2008 and tests on 2009-2013. It is a separate experiment:
it does not use the saved model, does not use the main test set and was not used to choose
any hyperparameter.

    python extras/check_future_years.py
"""

import sys
from pathlib import Path

import numpy as np
from sklearn.dummy import DummyRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_squared_error, r2_score

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))
import train as T  # noqa: E402  (re-use the same cleaning + pipeline code)

df, _ = T.load_data()
past = df[df["Year"] <= 2008]
future = df[(df["Year"] >= 2009) & df["Area"].isin(past["Area"].unique())]
cols = T.NUMERIC + T.CATEGORICAL

pipe = T.build_pipeline().set_params(model=RandomForestRegressor(n_estimators=100, random_state=T.SEED, n_jobs=-1))
pipe.fit(past[cols], past[T.TARGET])
pred = pipe.predict(future[cols])
base = DummyRegressor().fit(past[cols], past[T.TARGET]).predict(future[cols])

rmse = lambda a, b: float(np.sqrt(mean_squared_error(a, b)))
print(f"train years 1990-2008: {len(past)} rows | test years 2009-2013: {len(future)} rows")
print(f"baseline RMSE: {rmse(future[T.TARGET], base):,.0f} hg/ha")
print(f"model    RMSE: {rmse(future[T.TARGET], pred):,.0f} hg/ha   R2: {r2_score(future[T.TARGET], pred):.3f}")
