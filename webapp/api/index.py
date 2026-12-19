"""
Small Flask web app: pick a country, get the crops ranked by predicted yield and revenue.

Run on my laptop:   python webapp/api/index.py      then open http://127.0.0.1:5000
On Vercel:          the project's Root Directory is set to "webapp" (see README)
"""

import sys
from pathlib import Path

from flask import Flask, jsonify, request

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # so "import core" finds webapp/core.py
import core  # noqa: E402

app = Flask(__name__)

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Crop Yield Advisor</title>
<style>
  :root { --green:#2f6b3a; --light:#eef5ec; --ink:#1d2a1f; --muted:#5b6b5e; }
  * { box-sizing:border-box; }
  body { font-family: system-ui, Segoe UI, Roboto, sans-serif; margin:0; color:var(--ink); background:#fafcf9; }
  header { background:var(--green); color:#fff; padding:22px 20px; }
  header h1 { margin:0 0 4px; font-size:1.5rem; }
  header p { margin:0; opacity:.9; }
  main { max-width:860px; margin:0 auto; padding:20px; }
  .card { background:#fff; border:1px solid #dbe6d8; border-radius:10px; padding:18px; margin-bottom:18px; }
  .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; }
  label { display:block; font-size:.85rem; color:var(--muted); margin-bottom:4px; }
  select, input { width:100%; padding:8px; border:1px solid #c5d3c1; border-radius:6px; font-size:1rem; }
  button { margin-top:14px; background:var(--green); color:#fff; border:0; padding:10px 18px; border-radius:6px; font-size:1rem; cursor:pointer; }
  button:hover { background:#25552d; }
  table { width:100%; border-collapse:collapse; margin-top:10px; }
  th, td { text-align:left; padding:8px; border-bottom:1px solid #e5eee2; }
  th { font-size:.8rem; text-transform:uppercase; color:var(--muted); }
  td.num, th.num { text-align:right; }
  tr.best td { background:var(--light); font-weight:600; }
  .note { font-size:.85rem; color:var(--muted); }
  .error { color:#a12; margin-top:10px; }
</style>
</head>
<body>
<header>
  <h1>Crop Yield Advisor</h1>
  <p>Which crop should I plant? Predicted from 1990-2013 yield records with a scikit-learn Pipeline.</p>
</header>
<main>
  <div class="card">
    <div class="grid">
      <div><label for="country">Country</label><select id="country"></select></div>
      <div><label for="rain">Rainfall (mm / year)</label><input id="rain" type="number" step="any"></div>
      <div><label for="temp">Temperature (&deg;C)</label><input id="temp" type="number" step="any"></div>
      <div><label for="pest">Pesticides (tonnes)</label><input id="pest" type="number" step="any"></div>
    </div>
    <p class="note">The boxes start with this country's typical recent values (average of its last 5 years in the data). Change them to try a what-if.</p>
    <button id="go">Recommend crops</button>
    <div id="error" class="error"></div>
  </div>

  <div class="card" id="results" hidden>
    <h2 id="headline" style="margin-top:0"></h2>
    <table>
      <thead><tr><th>#</th><th>Crop</th><th class="num">Yield (t/ha)</th><th class="num">Price ($/t)</th><th class="num">Revenue ($/ha)</th></tr></thead>
      <tbody id="rows"></tbody>
    </table>
    <p class="note" id="priceNote"></p>
  </div>

  <p class="note" id="metrics"></p>
</main>
<script>
let COUNTRIES = {};
const $ = id => document.getElementById(id);

function fillDefaults() {
  const c = COUNTRIES[$("country").value];
  $("rain").value = c.rain.toFixed(0);
  $("temp").value = c.temp.toFixed(1);
  $("pest").value = c.pesticides.toFixed(0);
}

async function init() {
  const data = await (await fetch("/api/countries")).json();
  COUNTRIES = data.countries;
  const select = $("country");
  Object.keys(COUNTRIES).sort().forEach(name => {
    const opt = document.createElement("option");
    opt.value = name; opt.textContent = name;
    select.appendChild(opt);
  });
  if (COUNTRIES["Pakistan"]) select.value = "Pakistan";
  fillDefaults();
  select.addEventListener("change", fillDefaults);
  $("priceNote").textContent = data.prices_note + " Revenue = predicted yield x assumed price; it ignores costs.";
  const m = data.metrics;
  $("metrics").textContent = "Model quality on a held-out test set: R\\u00b2 = " + m.test_r2.toFixed(3) +
    ", typical error (RMSE) = " + (m.test_rmse_hg_ha / 10000).toFixed(2) + " t/ha. Always-predict-the-average baseline error = " +
    (m.baseline_test_rmse_hg_ha / 10000).toFixed(2) + " t/ha.";
}

async function recommend() {
  $("error").textContent = "";
  const params = new URLSearchParams({
    country: $("country").value, rain: $("rain").value, temp: $("temp").value, pesticides: $("pest").value
  });
  const res = await fetch("/api/recommend?" + params);
  const data = await res.json();
  if (!res.ok) { $("error").textContent = data.error; return; }
  $("headline").textContent = "Best estimated revenue in " + data.country + ": " + data.results[0].crop;
  const body = $("rows");
  body.replaceChildren();
  data.results.forEach((r, i) => {
    const tr = document.createElement("tr");
    if (i === 0) tr.className = "best";
    const cells = [r.rank_by_revenue, r.crop, r.yield_t_ha.toFixed(2), r.price_usd_per_tonne, r.revenue_usd_per_ha.toLocaleString()];
    cells.forEach((value, j) => {
      const td = document.createElement("td");
      if (j >= 2) td.className = "num";
      td.textContent = value;
      tr.appendChild(td);
    });
    body.appendChild(tr);
  });
  $("results").hidden = false;
}

$("go").addEventListener("click", recommend);
init().catch(e => { $("error").textContent = "Could not load data: " + e; });
</script>
</body>
</html>
"""


@app.route("/")
def home():
    return PAGE


@app.route("/api/countries")
def countries():
    _, ref = core.load()
    return jsonify(countries=ref["countries"], metrics=ref["metrics"], prices_note=ref["prices_note"])


def read_number(name):
    """read an optional number from the query string; empty means 'use the default'"""
    raw = request.args.get(name, "").strip()
    if raw == "":
        return None
    try:
        return float(raw)
    except ValueError:
        raise ValueError(f"'{name}' must be a number.")


@app.route("/api/recommend")
def recommend():
    country = request.args.get("country", "")
    try:
        results = core.rank_crops(
            country,
            rain=read_number("rain"),
            temp=read_number("temp"),
            pesticides=read_number("pesticides"),
        )
    except ValueError as error:  # bad input is rejected with a clear message, not a crash
        return jsonify(error=str(error)), 400
    return jsonify(country=country, results=results)


if __name__ == "__main__":
    app.run(port=5000)
