"""
Small Flask web app: pick a US state, get the crops ranked by predicted revenue per acre.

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
<title>Crop Revenue Advisor</title>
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
  <h1>Crop Revenue Advisor</h1>
  <p>Which crop earns the most per acre? Predicted from 2000-2025 USDA NASS yield and price records.</p>
</header>
<main>
  <div class="card">
    <div class="grid">
      <div><label for="state">State</label><select id="state"></select></div>
      <div><label for="year">Year (optional)</label><input id="year" type="number" step="1" placeholder="latest year in data"></div>
      <div><label for="acres">Harvested acres (optional)</label><input id="acres" type="number" step="any" placeholder="typical for each crop"></div>
    </div>
    <button id="go">Recommend crops</button>
    <div id="error" class="error"></div>
  </div>

  <div class="card" id="results" hidden>
    <h2 id="headline" style="margin-top:0"></h2>
    <table>
      <thead><tr><th>#</th><th>Crop</th><th class="num">Predicted revenue ($/acre)</th><th class="num">Recent average ($/acre)</th></tr></thead>
      <tbody id="rows"></tbody>
    </table>
    <p class="note">Revenue = yield x price received. It is NOT profit: seed, fuel, labour and other costs are not in the data.
    Potatoes look best almost everywhere because they are a high-value crop that also costs far more to grow.</p>
  </div>

  <p class="note" id="metrics"></p>
</main>
<script>
const $ = id => document.getElementById(id);

async function init() {
  const data = await (await fetch("/api/states")).json();
  const select = $("state");
  Object.entries(data.states).forEach(([code, name]) => {
    const opt = document.createElement("option");
    opt.value = code; opt.textContent = name + " (" + code + ")";
    select.appendChild(opt);
  });
  if (data.states["IA"]) select.value = "IA";
  const m = data.metrics;
  $("metrics").textContent = "Model quality on a held-out test set: R\\u00b2 = " + m.test_r2.toFixed(3) +
    ", typical error (MAE) = $" + Math.round(m.test_mae) + " per acre. Always-predict-the-average baseline error (RMSE) = $" +
    Math.round(m.baseline_test_rmse) + " per acre vs $" + Math.round(m.test_rmse) + " for the model.";
}

async function recommend() {
  $("error").textContent = "";
  const params = new URLSearchParams({ state: $("state").value, year: $("year").value, acres: $("acres").value });
  const res = await fetch("/api/recommend?" + params);
  const data = await res.json();
  if (!res.ok) { $("error").textContent = data.error; return; }
  $("headline").textContent = "Highest predicted revenue in " + data.state_name + ": " + data.results[0].crop;
  const body = $("rows");
  body.replaceChildren();
  data.results.forEach((r, i) => {
    const tr = document.createElement("tr");
    if (i === 0) tr.className = "best";
    const cells = [r.rank, r.crop, r.predicted_revenue_usd_per_acre.toLocaleString(), r.recent_avg_revenue_usd_per_acre.toLocaleString()];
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


@app.route("/api/states")
def states():
    _, ref = core.load()
    return jsonify(states=core.list_states(), metrics=ref["metrics"], last_year=ref["last_year"])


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
    state = request.args.get("state", "")
    try:
        results = core.rank_crops(state, year=read_number("year"), acres=read_number("acres"))
    except ValueError as error:  # bad input is rejected with a clear message, not a crash
        return jsonify(error=str(error)), 400
    name = core.list_states()[state.strip().upper()]
    return jsonify(state=state.upper(), state_name=name, results=results)


if __name__ == "__main__":
    app.run(port=5000)