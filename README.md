# Crop Yield Advisor - scikit-learn ML Pipeline

---

## 👨‍💻 Made by PySquad

- Mian Abdullah Tariq
- Zeeshan Mursleen
- Muhammad Dayan

*BS Artificial Intelligence — Group Project 2*


**Question:** *Which crop should a farmer plant to get the best yield and the best estimated earning?*

I use 1990-2013 records of crop yields (101 countries, 10 crops) to train a model that predicts the
**yield** of a crop in a country from the country, the crop, the year, rainfall, pesticide use and
temperature. For a chosen country the app predicts the yield of every crop that country grows and
ranks the crops by predicted yield and by estimated revenue per hectare.

> Only the **yield** comes from machine learning. The crop **prices** in `data/crop_prices.csv` are
> assumed placeholder values (the dataset has no prices), so "revenue" is an estimate, and it ignores costs.

## 1. Problem and data

| | |
|---|---|
| Task | **Regression** (the target is a number) |
| Target | `hg/ha_yield` = hectograms per hectare (10,000 hg/ha = 1 tonne/ha) |
| Features | numeric: `Year`, `average_rain_fall_mm_per_year`, `pesticides_tonnes`, `avg_temp` <br> categorical: `Area` (country), `Item` (crop) |
| File | `data/yield_df.csv` - 28,242 rows; **2,310 exact duplicates removed -> 25,932 rows** |
| Target shape | right-skewed (mean 76,978 vs median 39,530 hg/ha) |
| Crop balance | Potatoes 15.3% ... Yams 3.0%, Plantains 2.1% (so the split is stratified by crop) |
| Source | Public "Crop Yield Prediction Dataset" (copy from the GitHub repo `gnatnib/crop_yield_prediction`; also on Kaggle). Check the original page for the licence. |

Why duplicates are removed **before** the split: an identical row in both train and test would let the
model "see the answer", giving a score that is too good.# Crop Revenue Pipeline (scikit-learn)

Predicts the **revenue per acre** (yield x price) a US state can expect from each crop, then ranks
crops so a farmer can see which one is expected to earn the most.

- **Data source:** USDA NASS Quick Stats API (free API key), 2000-2025, state level
- **Task:** regression, target = `revenue_usd_per_acre`
- **Model:** one scikit-learn `Pipeline` (preprocessing + model), tuned with cross-validated grid search
- **Web app:** Flask, deployed on Vercel

## 1. Problem and data

| Item | Value |
|---|---|
| Crops | barley, corn, oats, peanuts, potatoes, rice, sorghum, soybeans, wheat (cotton was skipped: no usable matching price/area series) |
| Rows | 5,716 (47 states, 2000-2025) |
| Target | `revenue_usd_per_acre` = yield per acre x price received (unit-free, so crops are comparable) |
| Features | `year`, `acres_harvested` (numeric); `state_alpha`, `crop` (categorical) |
| Split | 80% train (4,572 rows) / 20% test (1,144 rows), `random_state=42`, stratified by crop |
| Baseline | always predict the training mean: test RMSE 1,205 USD/acre |

The data is collected by `src/fetch_data.py` from the API and saved to `data/crop_revenue.csv`.
All later steps read only that CSV.

## 2. Pipeline

```
raw columns
  -> ColumnTransformer
       numeric:     SimpleImputer(median)        -> StandardScaler
       categorical: SimpleImputer(most_frequent) -> OneHotEncoder(handle_unknown="ignore")
  -> model (Ridge or RandomForestRegressor, chosen by the search)
  
```

Everything is inside one `Pipeline`, so in every cross-validation fold the imputers, scaler and
encoder are fitted on the training part of that fold only (no data leakage).

## 3. Hyperparameter search

`GridSearchCV`, 5-fold `KFold(shuffle=True, random_state=42)`, scoring `neg_root_mean_squared_error`.
The grid swaps the `model` step:

| Model | Parameters | Combinations |
|---|---|---|
| Ridge | `model__alpha` in {0.1, 1, 10} | 3 |
| RandomForestRegressor | `model__n_estimators` in {100, 300} x `model__min_samples_leaf` in {1, 3} | 4 |

7 combinations x 5 folds = **35 fits**, plus 1 final refit on the whole training set.

Best: RandomForest, `n_estimators=100`, `min_samples_leaf=1`.

## 4. Results

| Metric | Value |
|---|---|
| Baseline test RMSE | 1,204.89 |
| Best cross-validated RMSE | 230.65 |
| **Test RMSE** (touched once) | **242.09** |
| Test MAE | 98.77 |
| Test R-squared | 0.9596 |
| CV-to-test gap | +11.43 (small, so no sign of overfitting to the validation folds) |

Feature importance: crop 77.0%, year 12.3%, state 7.8%, acres 2.8%.

Extra check (`extras/check_future_years.py`): trained on 2000-2018, tested on 2019-2025:
RMSE 551 vs baseline 1,474, R-squared 0.857. A random split is optimistic; later years are harder.

Plots and tables are in `reports/` (`metrics.json`, `cv_results.csv`, `figures/`).

**What the results mean:** R-squared 0.9596 means the model explains about 96% of the variation in revenue per acre on the test rows. It does not mean 96% of predictions are exactly correct.

## 5. Run it yourself (fresh clone)

```powershell
git clone https://github.com/zeeshanmursleen0-code/crop-yield-pipeline.git
cd crop-yield-pipeline
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Get a free key at https://quickstats.nass.usda.gov/api and put it in a file named `.env`
(never commit this file; `.env.example` shows the format):

```
NASS_API_KEY=your_key_here
```
Use incognito mode or vpn if this link  https://quickstats.nass.usda.gov/api says: forbiden 403

Then:

```powershell
python src/fetch_data.py        # API -> data/crop_revenue.csv
python src/explore_data.py      # quick checks and a chart
python src/train.py             # split, search, test once, save models/crop_revenue_pipeline.joblib
python src/predict.py           # load the saved pipeline and predict
python src/recommend.py --state IA
python src/export_webapp.py     # copy model + reference data into webapp/
python webapp/api/index.py      # open http://127.0.0.1:5000
```

The repository already contains the dataset and the trained model, so `predict.py`,
`recommend.py` and the web app also work without an API key.

## 6. Web app (Vercel) app

1. Push the repository to GitHub.
2. On vercel.com choose **Add New > Project** and import the repository.
3. Set **Root Directory** to `webapp` and the framework to **Other**.
4. Deploy. `webapp/vercel.json` routes all requests to `api/index.py`, and `webapp/model/` is bundled.

## 7. Limitations

- Revenue is not profit: costs (seed, fuel, labour, land) are not in the data. Potatoes rank first in many states because they are high-value and also much more expensive to grow.
- The data is US state-level, not Pakistan.
- A random split is optimistic for time-ordered data (see the future-years check above); tree models cannot extrapolate beyond the years they saw.
- Rice has the fewest rows (156), so its predictions are the least reliable.
- The best Random Forest setting (`min_samples_leaf=1`) sits at the edge of the grid; a wider grid could be tried.

## 8. Project layout

```
data/        crop_revenue.csv (collected from the API)
src/         fetch_data, explore_data, train, predict, recommend, export_webapp
models/      saved Pipeline (joblib)
reports/     metrics, CV results, figures
webapp/      Flask app for Vercel (api/index.py, core.py, model/)
extras/      check_future_years.py
```

## 2. The pipeline (one object)

```
Pipeline
 |- preprocess : ColumnTransformer
 |     |- num : SimpleImputer(median) -> StandardScaler     on Year, rainfall, pesticides, temperature
 |     |- cat : SimpleImputer(most_frequent) -> OneHotEncoder(handle_unknown="ignore")   on Area, Item
 |- model      : Ridge  OR  RandomForestRegressor   (chosen by the search)
```

Everything is fitted **inside** the Pipeline, so during cross-validation the imputer, scaler and encoder
are re-fitted on the training folds only. Nothing is learned from the validation fold or the test set (no leakage).

## 3. Hyperparameter search (cross-validated)

* `GridSearchCV`, **5-fold** `KFold(shuffle=True, random_state=42)`, scoring `neg_root_mean_squared_error`
* Search space (a list of two grids; `model__` routes a parameter to the pipeline step called `model`):
  * `Ridge`: `model__alpha` in {0.1, 1, 10} -> 3 combinations
  * `RandomForestRegressor`: `model__n_estimators` in {50, 100} x `model__min_samples_leaf` in {1, 3} -> 4 combinations
* 7 combinations x 5 folds = **35 fits** (+1 final refit of the best on all training rows)
* Only the **training set** is used in the search.

## 4. Results

Test  set = 20% of the rows (5,187), split off first (`random_state=42`, `stratify` = crop) and evaluated **once**.

| | RMSE (hg/ha) | RMSE (t/ha) | MAE (hg/ha) | R2 |
|---|---:|---:|---:|---:|
| Baseline (always predict the mean) | 84,722 | 8.47 | 64,025 | 0.000 |
| **Best pipeline: RandomForest (100 trees, min_samples_leaf=1)** | **9,616** | **0.96** | **3,776** | **0.987** |

* Best CV RMSE 10,519 (std 495) vs test RMSE 9,616: close, so no sign of over-fitting to the validation folds.
  (The final model is refit on 100% of the training rows, which is a little more data than each CV fold.)
* Ridge (linear) reached only about 42,600 CV RMSE, so the non-linear forest is clearly better.
* What the forest relies on: crop 60%, country 20%, pesticides 8%, rainfall 4.5%, temperature 4.4%, year 3.4%.
* Plots: `reports/figures/actual_vs_predicted.png`, `reports/figures/residuals.png`.
  Full search table: `reports/cv_results.csv`. All numbers: `reports/metrics.json`.

## 5. How to run (fresh terminal)

```bash
git clone <this repo>
cd crop-yield-pipeline
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python src/train.py                # ~1-3 min: trains, searches, tests once, saves everything
python src/predict.py              # reloads the saved model with joblib and predicts one new row
python src/recommend.py --country Pakistan      # ranks the crops for a country
python webapp/api/index.py         # web app on http://127.0.0.1:5000
```

Reproducibility: every random step uses `random_state=42` (split, CV folds, forest), so re-running gives the same numbers.
`requirements.txt` lists the libraries; a saved joblib model only loads safely with the **same scikit-learn version** that saved it,
which is why `train.py` records the versions in `reports/metrics.json` and pins `webapp/requirements.txt` automatically.

## 6. Files

| File | Purpose |
|---|---|
| `src/train.py` | the whole ML workflow (load, split, baseline, Pipeline, search, test once, save) |
| `src/predict.py` | reload `models/crop_yield_pipeline.joblib` and predict one new row |
| `src/recommend.py` | rank crops for a country (command line) |
| `src/export_webapp.py` | called by `train.py`: copies the model + reference data into `webapp/model/` |
| `webapp/core.py` | recommendation logic shared by the command line and the web app |
| `webapp/api/index.py` | Flask web app (page + JSON API) |
| `webapp/vercel.json`, `webapp/requirements.txt` | Vercel deployment settings |
| `extras/check_future_years.py` | optional robustness check (see limitations) |
| `data/yield_df.csv`, `data/crop_prices.csv` | data (prices are assumptions) |
| `models/`, `reports/` | saved Pipeline, metrics, plots |

## 7. Limitations (honest list)

* **Prices are assumed**, not measured. Revenue = yield x assumed price and ignores costs, so it is an estimate only.
* **Random split is optimistic for forecasting.** The same country-and-crop series appears in train and test (different years).
  `extras/check_future_years.py` trains on 1990-2008 and tests on 2009-2013: R2 = 0.956, RMSE = 19,826 hg/ha
  (still far better than the 95,905 baseline, but about twice the random-split error).
* The model mostly learns "how productive is this crop in this country" (80% of importance); rainfall and temperature matter less.
* Tree models cannot extrapolate beyond the years seen (1990-2013).
* The dataset has quirks (for example a country's pesticide series that falls in a straight line, and temperature that varies by row within a country-year).
* The best settings sit at the edge of the grid (most trees, smallest leaf), so a bigger grid might improve the score slightly.

## 8. Deploy the web app on  Vercel

1. Push this repo to GitHub (the model files are about 28 MB each, under GitHub's 100 MB limit).
2. On vercel.com -> *Add New Project* -> import the repo.
3. Set **Root Directory** to `webapp`, leave the framework as *Other*, and deploy.
4. Open the `*.vercel.app` link and test a country.

**Live demo:** https://crop-revenue-advisor-delta.vercel.app

