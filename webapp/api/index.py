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
  :root { --green:#2f6b3a; --dark:#1f4a28; --soil:#6b4a2b; --wheat:#e8c872; --cream:#fbf6e6; --ink:#2a2a1f; --muted:#6b6b55; }
  * { box-sizing:border-box; }
  body { font-family: Georgia, "Segoe UI", serif; margin:0; color:var(--ink); background:var(--cream); }
  .hero { position:relative; height:260px; overflow:hidden; background:linear-gradient(#8fd0f0, #d9f0e0 70%); }
  .hero svg.scene { position:absolute; inset:0; width:100%; height:100%; }
  .hero .text { position:relative; z-index:2; max-width:900px; margin:0 auto; padding:34px 20px 0; color:#fff; text-shadow:0 2px 6px rgba(0,0,0,.45); }
  .hero h1 { margin:0 0 6px; font-size:2.1rem; }
  .hero p { margin:0; font-size:1.05rem; }
  main { max-width:900px; margin:-30px auto 0; padding:0 20px 30px; position:relative; z-index:3; }
  .card { background:#fff; border:1px solid #e2d9b8; border-radius:12px; padding:18px; margin-bottom:18px; box-shadow:0 3px 10px rgba(80,60,20,.10); }
  .grid { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:12px; }
  label { display:block; font-size:.85rem; color:var(--muted); margin-bottom:4px; font-family:system-ui,sans-serif; }
  select, input { width:100%; padding:9px; border:1px solid #cdbf8f; border-radius:6px; font-size:1rem; background:#fffdf5; }
  button { margin-top:14px; background:var(--green); color:#fff; border:0; padding:11px 20px; border-radius:8px; font-size:1rem; cursor:pointer; }
  button:hover { background:var(--dark); }
  .strip { display:flex; flex-wrap:wrap; gap:10px; justify-content:center; margin-top:14px; }
  .chip { text-align:center; font-size:.72rem; color:var(--muted); width:62px; font-family:system-ui,sans-serif; }
  .chip .ic { width:46px; height:46px; margin:0 auto 2px; background:var(--cream); border-radius:50%; padding:4px; }
  .ic { display:block; }
  .ic svg { width:100%; height:100%; display:block; }
  .best-card { display:flex; align-items:center; gap:16px; background:linear-gradient(135deg,#f3f8e6,#fff7d6); border:2px solid var(--wheat); border-radius:12px; padding:14px; margin-bottom:14px; }
  .best-card .ic { width:84px; height:84px; flex:none; background:#fff; border-radius:50%; padding:10px; border:2px solid var(--wheat); }
  .best-card .label { font-size:.8rem; text-transform:uppercase; letter-spacing:.08em; color:var(--muted); font-family:system-ui,sans-serif; }
  .best-card .name { font-size:1.6rem; color:var(--dark); font-weight:bold; }
  .best-card .money { font-size:1.05rem; }
  table { width:100%; border-collapse:collapse; font-family:system-ui,sans-serif; }
  th, td { text-align:left; padding:8px; border-bottom:1px solid #eee5c5; vertical-align:middle; }
  th { font-size:.75rem; text-transform:uppercase; color:var(--muted); }
  td.num, th.num { text-align:right; }
  .cropwrap { display:flex; align-items:center; gap:10px; }
  .cropwrap .ic { width:34px; height:34px; flex:none; }
  tr.best td { background:#f6fae8; font-weight:600; }
  .note { font-size:.85rem; color:var(--muted); font-family:system-ui,sans-serif; }
  .error { color:#a12; margin-top:10px; font-family:system-ui,sans-serif; }
  footer { text-align:center; padding:0 20px 30px; }
</style>
</head>
<body>
<div class="hero">
  <svg class="scene" viewBox="0 0 900 260" preserveAspectRatio="xMidYMax slice" aria-hidden="true">
    <circle cx="790" cy="62" r="34" fill="#ffe27a"/>
    <circle cx="790" cy="62" r="46" fill="#ffe27a" opacity=".3"/>
    <ellipse cx="170" cy="60" rx="46" ry="13" fill="#fff" opacity=".85"/><ellipse cx="205" cy="52" rx="30" ry="12" fill="#fff" opacity=".85"/>
    <ellipse cx="520" cy="88" rx="40" ry="11" fill="#fff" opacity=".8"/><ellipse cx="548" cy="80" rx="26" ry="10" fill="#fff" opacity=".8"/>
    <path d="M0 175 Q150 120 320 165 T640 150 T900 160 V260 H0Z" fill="#9fcf7a"/>
    <path d="M0 200 Q200 160 400 195 T900 185 V260 H0Z" fill="#6fb04f"/>
    <path d="M0 232 Q250 205 500 228 T900 222 V260 H0Z" fill="#4a8f3a"/>
    <g stroke="#3a7a2e" stroke-width="3" opacity=".55">
      <path d="M0 245 Q250 222 500 242 T900 238"/><path d="M0 254 Q250 236 500 252 T900 250"/>
    </g>
    <g transform="translate(70,150)"><rect x="0" y="22" width="46" height="34" fill="#b5483a"/><path d="M-6 24 L23 0 L52 24Z" fill="#7a2f26"/><rect x="17" y="36" width="12" height="20" fill="#f4e6c8"/></g>
    <g transform="translate(125,168)"><rect x="0" y="0" width="16" height="44" fill="#d8d2bf"/><ellipse cx="8" cy="0" rx="8" ry="6" fill="#bdb7a1"/></g>
  </svg>
  <div class="text">
    <h1>Crop Revenue Advisor</h1>
    <p>Which crop earns the most per acre? Predicted from 25 years of USDA NASS yield and price records.</p>
  </div>
</div>
<main>
  <div class="card">
    <div class="grid">
      <div><label for="state">State</label><select id="state"></select></div>
      <div><label for="year">Year (optional)</label><input id="year" type="number" step="1" placeholder="latest year in data"></div>
      <div><label for="acres">Harvested acres (optional)</label><input id="acres" type="number" step="any" placeholder="typical for each crop"></div>
    </div>
    <button id="go">Recommend crops</button>
    <div id="error" class="error"></div>
    <div class="strip" id="strip"></div>
  </div>

  <div class="card" id="results" hidden>
    <div class="best-card">
      <span class="ic" id="bestIcon"></span>
      <div>
        <div class="label" id="bestLabel"></div>
        <div class="name" id="bestName"></div>
        <div class="money" id="bestMoney"></div>
      </div>
    </div>
    <table>
      <thead><tr><th>#</th><th>Crop</th><th class="num">Predicted revenue ($/acre)</th><th class="num">Recent average ($/acre)</th></tr></thead>
      <tbody id="rows"></tbody>
    </table>
    <p class="note">Revenue = yield x price received. It is NOT profit: seed, fuel, labour and other costs are not in the data.
    Potatoes look best almost everywhere because they are a high-value crop that also costs far more to grow.</p>
  </div>
</main>
<footer><p class="note" id="metrics"></p></footer>
<script>
const SVG = (inner) => '<svg viewBox="0 0 48 48" xmlns="http://www.w3.org/2000/svg">' + inner + '</svg>';
const ICONS = {
  CORN: SVG('<path d="M24 44 C10 40 8 24 14 14 C18 20 20 30 24 44Z" fill="#5a9a3c"/><path d="M24 44 C38 40 40 24 34 14 C30 20 28 30 24 44Z" fill="#6fb04f"/><ellipse cx="24" cy="22" rx="8" ry="16" fill="#f2c230"/><g fill="#d9a21b"><circle cx="21" cy="12" r="1.6"/><circle cx="27" cy="12" r="1.6"/><circle cx="21" cy="18" r="1.6"/><circle cx="27" cy="18" r="1.6"/><circle cx="24" cy="15" r="1.6"/><circle cx="21" cy="24" r="1.6"/><circle cx="27" cy="24" r="1.6"/><circle cx="24" cy="21" r="1.6"/><circle cx="21" cy="30" r="1.6"/><circle cx="27" cy="30" r="1.6"/><circle cx="24" cy="27" r="1.6"/></g>'),
  WHEAT: SVG('<path d="M24 46 V14" stroke="#9c8a3a" stroke-width="2" fill="none"/><g fill="#e3b94a" stroke="#b8902a" stroke-width=".8"><ellipse cx="19" cy="14" rx="3" ry="5" transform="rotate(-25 19 14)"/><ellipse cx="29" cy="14" rx="3" ry="5" transform="rotate(25 29 14)"/><ellipse cx="19" cy="22" rx="3" ry="5" transform="rotate(-25 19 22)"/><ellipse cx="29" cy="22" rx="3" ry="5" transform="rotate(25 29 22)"/><ellipse cx="19" cy="30" rx="3" ry="5" transform="rotate(-25 19 30)"/><ellipse cx="29" cy="30" rx="3" ry="5" transform="rotate(25 29 30)"/><ellipse cx="24" cy="8" rx="3" ry="5"/></g><path d="M24 4 V0 M19 10 L15 3 M29 10 L33 3" stroke="#b8902a" stroke-width="1"/>'),
  BARLEY: SVG('<path d="M24 46 V14" stroke="#8d9a4a" stroke-width="2"/><g fill="#d6c46a" stroke="#a8963a" stroke-width=".8"><ellipse cx="21" cy="15" rx="2.6" ry="4.5"/><ellipse cx="27" cy="15" rx="2.6" ry="4.5"/><ellipse cx="21" cy="23" rx="2.6" ry="4.5"/><ellipse cx="27" cy="23" rx="2.6" ry="4.5"/><ellipse cx="21" cy="31" rx="2.6" ry="4.5"/><ellipse cx="27" cy="31" rx="2.6" ry="4.5"/></g><g stroke="#a8963a" stroke-width="1" fill="none"><path d="M21 11 Q12 6 8 16"/><path d="M27 11 Q36 6 40 16"/><path d="M21 19 Q11 16 8 28"/><path d="M27 19 Q37 16 40 28"/><path d="M24 11 Q24 4 24 2"/></g>'),
  OATS: SVG('<path d="M24 46 Q24 20 24 12" stroke="#8aa04a" stroke-width="2" fill="none"/><g stroke="#8aa04a" stroke-width="1.2" fill="none"><path d="M24 14 Q12 12 10 24"/><path d="M24 14 Q36 12 38 24"/><path d="M24 14 Q20 10 17 8"/><path d="M24 14 Q28 10 31 8"/></g><g fill="#e6d68a" stroke="#b5a24a" stroke-width=".8"><ellipse cx="10" cy="27" rx="2.4" ry="4"/><ellipse cx="38" cy="27" rx="2.4" ry="4"/><ellipse cx="16" cy="11" rx="2.4" ry="4" transform="rotate(30 16 11)"/><ellipse cx="32" cy="11" rx="2.4" ry="4" transform="rotate(-30 32 11)"/><ellipse cx="24" cy="6" rx="2.4" ry="4"/></g>'),
  RICE: SVG('<path d="M10 46 Q14 14 36 10" stroke="#6a9a3a" stroke-width="2.4" fill="none"/><g fill="#f0dc8a" stroke="#b9a443" stroke-width=".8"><ellipse cx="30" cy="12" rx="2.3" ry="4" transform="rotate(60 30 12)"/><ellipse cx="34" cy="17" rx="2.3" ry="4" transform="rotate(20 34 17)"/><ellipse cx="28" cy="19" rx="2.3" ry="4" transform="rotate(25 28 19)"/><ellipse cx="32" cy="24" rx="2.3" ry="4" transform="rotate(10 32 24)"/><ellipse cx="26" cy="26" rx="2.3" ry="4" transform="rotate(15 26 26)"/><ellipse cx="38" cy="12" rx="2.3" ry="4" transform="rotate(80 38 12)"/></g><path d="M12 46 Q18 36 14 28" stroke="#78ad45" stroke-width="2" fill="none"/>'),
  SORGHUM: SVG('<path d="M24 46 V26" stroke="#7a8c3a" stroke-width="2.4"/><path d="M24 40 Q14 36 8 28" stroke="#6fa043" stroke-width="3" fill="none"/><ellipse cx="24" cy="16" rx="10" ry="13" fill="#b5532f"/><g fill="#8e3a1e"><circle cx="20" cy="9" r="2"/><circle cx="27" cy="10" r="2"/><circle cx="17" cy="16" r="2"/><circle cx="24" cy="16" r="2"/><circle cx="31" cy="17" r="2"/><circle cx="20" cy="23" r="2"/><circle cx="27" cy="23" r="2"/></g>'),
  SOYBEANS: SVG('<path d="M6 34 Q24 14 42 30 Q30 42 6 34Z" fill="#7ab648" stroke="#4f8a2a" stroke-width="1.5"/><g fill="#5f9a35"><circle cx="15" cy="30" r="5"/><circle cx="24" cy="28" r="5"/><circle cx="33" cy="30" r="5"/></g><path d="M40 28 Q44 22 42 14" stroke="#4f8a2a" stroke-width="2" fill="none"/><path d="M42 14 Q36 8 30 12 Q34 18 42 14Z" fill="#8cc457"/>'),
  PEANUTS: SVG('<g fill="#d9b97a" stroke="#a8834a" stroke-width="1.4"><path d="M8 30 Q6 22 14 20 Q20 18 22 24 Q24 18 30 20 Q38 22 36 30 Q34 38 26 36 Q22 34 22 30 Q22 34 18 36 Q10 38 8 30Z" transform="rotate(-22 22 28)"/></g><g stroke="#a8834a" stroke-width=".9" fill="none" opacity=".8"><path d="M11 26 l3 2 m0 4 l3 2 m5 -8 l3 2 m4 4 l3 2"/></g><g fill="#c99a5a" stroke="#a8834a" stroke-width="1"><ellipse cx="34" cy="38" rx="6" ry="3.6" transform="rotate(25 34 38)"/></g>'),
  POTATOES: SVG('<path d="M8 28 Q6 14 22 12 Q40 10 42 26 Q44 40 28 40 Q10 42 8 28Z" fill="#c8964f" stroke="#8c6532" stroke-width="1.6"/><g fill="#8c6532"><ellipse cx="18" cy="22" rx="1.8" ry="1.2"/><ellipse cx="30" cy="20" rx="1.8" ry="1.2"/><ellipse cx="26" cy="30" rx="1.8" ry="1.2"/><ellipse cx="16" cy="32" rx="1.6" ry="1"/><ellipse cx="35" cy="31" rx="1.6" ry="1"/></g>'),
  DEFAULT: SVG('<path d="M24 46 V18" stroke="#5a9a3c" stroke-width="3"/><path d="M24 30 Q10 28 8 14 Q22 14 24 30Z" fill="#6fb04f"/><path d="M24 24 Q38 22 40 8 Q26 8 24 24Z" fill="#5a9a3c"/>')
};
const ORDER = ["CORN","SOYBEANS","WHEAT","RICE","POTATOES","PEANUTS","SORGHUM","BARLEY","OATS"];

const $ = id => document.getElementById(id);
const pretty = name => name.charAt(0) + name.slice(1).toLowerCase();
const money = n => "$" + Math.round(n).toLocaleString();

function icon(crop) {
  const span = document.createElement("span");
  span.className = "ic";
  span.innerHTML = ICONS[crop] || ICONS.DEFAULT;   // ICONS are fixed drawings written above, never user input
  return span;
}

function buildStrip() {
  const strip = $("strip");
  ORDER.forEach(crop => {
    const chip = document.createElement("div");
    chip.className = "chip";
    chip.appendChild(icon(crop));
    chip.appendChild(document.createTextNode(pretty(crop)));
    strip.appendChild(chip);
  });
}

async function init() {
  buildStrip();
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

  const top = data.results[0];
  $("bestIcon").replaceChildren(...icon(top.crop).childNodes);
  $("bestLabel").textContent = "Best predicted earner in " + data.state_name;
  $("bestName").textContent = pretty(top.crop);
  $("bestMoney").textContent = money(top.predicted_revenue_usd_per_acre) + " per acre predicted (recent average " +
    money(top.recent_avg_revenue_usd_per_acre) + ")";

  const body = $("rows");
  body.replaceChildren();
  data.results.forEach((r, i) => {
    const tr = document.createElement("tr");
    if (i === 0) tr.className = "best";
    const rank = document.createElement("td"); rank.textContent = r.rank;
    const cropCell = document.createElement("td");
    const wrap = document.createElement("div"); wrap.className = "cropwrap";
    wrap.appendChild(icon(r.crop));
    wrap.appendChild(document.createTextNode(pretty(r.crop)));
    cropCell.appendChild(wrap);
    const pred = document.createElement("td"); pred.className = "num"; pred.textContent = r.predicted_revenue_usd_per_acre.toLocaleString();
    const avg = document.createElement("td"); avg.className = "num"; avg.textContent = r.recent_avg_revenue_usd_per_acre.toLocaleString();
    tr.append(rank, cropCell, pred, avg);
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