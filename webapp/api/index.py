"""
Web app for the crop revenue pipeline (Flask).

Page 1 asks for a group registration number, page 2 is the dashboard: crop recommender,
dataset and split, cross-validation folds, search results and scores.

Run on my laptop:   python webapp/api/index.py      then open http://127.0.0.1:5000
On Vercel:          the project's Root Directory is set to "webapp" (see README)

Data for the dashboard comes from webapp/model/report.json (written by src/export_webapp.py),
drawn illustrations from webapp/public/art/ and, optionally, real photos from webapp/public/photos/.
"""

import sys
from pathlib import Path

from flask import Flask, jsonify, request, send_from_directory

WEBAPP = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WEBAPP))  # so "import core" finds webapp/core.py
import core  # noqa: E402

PUBLIC = WEBAPP / "public"
PHOTO_DIR = PUBLIC / "photos"   # optional real photos (crop name .jpg, hero.jpg, banner.jpg)
ART_DIR = PUBLIC / "art"        # drawn illustrations, always present
app = Flask(__name__, static_folder=None)

PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Crop Revenue Advisor</title>
<style>
:root{--orange:#f26b21;--orange2:#d9560f;--green:#2f6b3a;--dark:#1f4a28;--ink:#1c2a1f;--cream:#fbf8ef;--muted:#6b6b55;--line:#e6dfc6;--gold:#e8c872}
*{box-sizing:border-box}
body{margin:0;font-family:"Segoe UI",system-ui,Arial,sans-serif;color:var(--ink);background:var(--cream)}
.serif{font-family:Georgia,"Times New Roman",serif}
nav.top{position:absolute;z-index:5;top:0;left:0;right:0;height:72px;display:flex;align-items:center;justify-content:space-between;padding:0 48px}
nav.solid{position:relative;background:#fff;border-bottom:1px solid var(--line)}
.logo{display:flex;align-items:center;gap:10px;font-weight:700;letter-spacing:.04em;font-size:15px;color:var(--dark)}
.logo .mark{width:36px;height:36px;border-radius:50%;background:var(--green);display:grid;place-items:center}
.links{display:flex;gap:28px;font-size:13px;color:#333}
.links a{color:inherit;text-decoration:none}.links a.on{color:var(--orange);font-weight:600}
.btn{display:inline-block;background:var(--orange);color:#fff;border:0;border-radius:4px;padding:11px 22px;font-size:13px;font-weight:600;cursor:pointer;text-decoration:none}
.btn.sm{padding:8px 16px;font-size:12px}
.btn.ghost{background:transparent;border:1.5px solid #fff}
.chipuser{display:flex;align-items:center;gap:8px;font-size:12px;background:#f3efe0;border-radius:20px;padding:6px 12px}
.chipuser b{color:var(--dark)}
.dot{width:8px;height:8px;border-radius:50%;background:#3dbb4e}
.hero{position:relative;height:640px;overflow:hidden;background:#cfe8f5}
.hero svg.scene{position:absolute;inset:0;width:100%;height:100%}
.hcard{position:absolute;z-index:4;left:7%;top:130px;width:470px;background:#fff;padding:34px 36px 30px;box-shadow:0 14px 40px rgba(0,0,0,.18)}
.eyebrow{font-size:11px;text-transform:uppercase;letter-spacing:.14em;color:var(--orange);font-weight:700;margin-bottom:10px}
.hcard h1{font-family:Georgia,serif;font-size:40px;line-height:1.1;margin:0 0 12px;color:#161616}
.hcard p{font-size:13px;color:#555;line-height:1.55;margin:0 0 18px}
.hcard label{display:block;font-size:11px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin-bottom:6px;font-weight:600}
.hcard input{width:100%;padding:12px 14px;border:1.5px solid #cdbf8f;border-radius:4px;font-size:15px;background:#fffdf5;letter-spacing:.04em}
.hcard .row{display:flex;gap:10px;align-items:center;margin-top:14px}
.members{margin-top:16px;border-top:1px solid var(--line);padding-top:12px;font-size:11px;color:var(--muted)}
.members .m{display:inline-block;margin:6px 6px 0 0;padding:5px 10px;border-radius:14px;background:#f3f8e6;border:1px solid #d7e6bf;color:var(--dark);font-weight:600;font-size:12px}
.stats{display:flex;justify-content:center;gap:0;background:var(--dark);color:#fff}
.stats div{flex:1;max-width:260px;text-align:center;padding:26px 10px;border-right:1px solid rgba(255,255,255,.12)}
.stats div:last-child{border:0}
.stats b{display:block;font-family:Georgia,serif;font-size:32px;color:var(--gold)}
.stats span{font-size:12px;letter-spacing:.08em;text-transform:uppercase;opacity:.85}
.section{max-width:1120px;margin:0 auto;padding:46px 28px}
.section h2{font-family:Georgia,serif;font-size:28px;margin:0 0 8px}
.lead{color:#555;font-size:14px;line-height:1.6;max-width:720px;margin:0 0 24px}
.feat{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.fc{background:#fff;border:1px solid var(--line);border-radius:8px;padding:22px}
.fc .ico{width:46px;height:46px;border-radius:50%;background:#fff1e6;display:grid;place-items:center;margin-bottom:12px}
.fc h3{margin:0 0 6px;font-family:Georgia,serif;font-size:18px}
.fc p{margin:0;font-size:13px;color:#555;line-height:1.55}
footer{background:#18331d;color:#cfe0c8;text-align:center;padding:22px;font-size:12px}
.ic{display:block}.ic svg{width:100%;height:100%;display:block}
/* dashboard */
.dhero{position:relative;height:190px;overflow:hidden;background:linear-gradient(#a8dcf2,#e6f4df)}
.dhero svg{position:absolute;inset:0;width:100%;height:100%}
.dhero .t{position:relative;z-index:2;max-width:1120px;margin:0 auto;padding:34px 28px 0;color:#fff;text-shadow:0 2px 8px rgba(0,0,0,.4)}
.dhero h1{font-family:Georgia,serif;font-size:34px;margin:0 0 4px}
.dhero p{margin:0;font-size:14px}
.wrap{max-width:1120px;margin:-26px auto 0;padding:0 28px 40px;position:relative;z-index:3}
.card{background:#fff;border:1px solid var(--line);border-radius:10px;padding:20px;box-shadow:0 3px 12px rgba(60,50,20,.07);margin-bottom:20px}
.card h3{font-family:Georgia,serif;font-size:20px;margin:0 0 4px}
.card .sub{font-size:12px;color:var(--muted);margin-bottom:14px}
.sec-title{display:flex;align-items:center;gap:10px;margin:26px 0 12px;font-family:Georgia,serif;font-size:22px}
.sec-title i{display:block;width:34px;height:4px;background:var(--orange);border-radius:2px}
.two{display:grid;grid-template-columns:330px 1fr;gap:20px}
.eq{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.field label{display:block;font-size:11px;color:var(--muted);margin:0 0 4px;text-transform:uppercase;letter-spacing:.06em}
.field select,.field input{width:100%;padding:9px;border:1px solid #cdbf8f;border-radius:5px;font-size:14px;background:#fffdf5;margin-bottom:12px}
.best{display:flex;align-items:center;gap:14px;background:linear-gradient(135deg,#f3f8e6,#fff3cf);border:2px solid var(--gold);border-radius:10px;padding:12px 14px;margin-bottom:12px}
#bestIcon .ic{width:68px;height:68px;background:#fff;border-radius:50%;padding:9px;border:2px solid var(--gold);flex:none}
.best .l{font-size:10px;text-transform:uppercase;letter-spacing:.1em;color:var(--muted)}
.best .n{font-family:Georgia,serif;font-size:26px;color:var(--dark);font-weight:700}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{text-align:left;padding:8px;border-bottom:1px solid #eee5c5;vertical-align:middle}
th{font-size:10px;text-transform:uppercase;color:var(--muted);letter-spacing:.07em}
td.n,th.n{text-align:right}
.cw{display:flex;align-items:center;gap:10px}.cw .ic{width:30px;height:30px}
tr.b td{background:#f6fae8;font-weight:600}
.kpis{display:grid;grid-template-columns:repeat(5,1fr);gap:14px}
.kpi{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px;border-top:4px solid var(--orange)}
.kpi b{display:block;font-family:Georgia,serif;font-size:28px;color:var(--dark)}
.kpi span{font-size:11px;color:var(--muted);text-transform:uppercase;letter-spacing:.06em}
.kpi small{display:block;margin-top:4px;font-size:11px;color:#777}
.splitbar{display:flex;height:34px;border-radius:6px;overflow:hidden;margin:6px 0 8px;font-size:12px;color:#fff;font-weight:600}
.splitbar div{display:grid;place-items:center}
.fold{display:flex;align-items:center;gap:10px;margin-bottom:7px;font-size:12px}
.fold .lab{width:52px;color:var(--muted)}
.fold .bar{flex:1;display:flex;height:22px;border-radius:4px;overflow:hidden;border:1px solid #d9d2b3}
.fold .bar div{flex:1}
.fit{background:#7fae6a}.val{background:var(--orange)}
.legend{display:flex;gap:16px;font-size:11px;color:var(--muted);margin-top:8px}
.legend i{display:inline-block;width:12px;height:12px;border-radius:2px;margin-right:5px;vertical-align:-2px}
.facts{font-size:12px;width:100%}.facts td{padding:5px 6px}.facts td:first-child{color:var(--muted);width:42%}
.flow{display:flex;align-items:stretch;gap:10px;flex-wrap:wrap}
.step{flex:1;min-width:150px;background:#f7f3e4;border:1px solid var(--line);border-radius:8px;padding:12px;font-size:12px;line-height:1.5}
.step b{display:block;font-family:Georgia,serif;font-size:14px;color:var(--dark);margin-bottom:4px}
.arrow{align-self:center;color:var(--orange);font-size:20px}
.fi{display:flex;align-items:center;gap:10px;margin-bottom:9px;font-size:12px}
.fi .nm{width:60px}.fi .tr{flex:1;background:#efe9d2;border-radius:4px;height:16px}
.fi .fl{height:16px;border-radius:4px;background:linear-gradient(90deg,var(--green),#7fae6a)}
.fi .v{width:44px;text-align:right;font-weight:600}
.warn{display:grid;grid-template-columns:repeat(3,1fr);gap:14px}
.warn div{background:#fff8ec;border-left:4px solid var(--orange);padding:12px 14px;font-size:12px;line-height:1.5;border-radius:4px}
.warn b{display:block;margin-bottom:3px;color:#8a4a10}
.th{width:34px;height:34px;border-radius:50%;background-size:cover;background-position:center;flex:none;background-color:#d9d2b3}
.tile{display:grid;place-items:center;color:#fff;font-weight:700;font-size:13px}
#bestThumb{width:84px;height:84px;border-radius:10px;background-size:cover;background-position:center;flex:none;border:3px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.2);display:grid;place-items:center;color:#fff;font-size:30px;font-weight:700}
.hide{display:none!important}
.err{color:#b3261e;font-size:12px;min-height:16px;margin-top:8px}
.credit{font-size:11px;opacity:.75;margin-top:6px}

.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(255,255,255,.0),rgba(0,0,0,.08))}
.hcard{z-index:4}
.dhero::after{content:"";position:absolute;inset:0;background:linear-gradient(rgba(0,0,0,.15),rgba(0,0,0,.45))}
.dhero .t{z-index:2}
.stats{background:var(--dark)}
.gt{position:relative;border-radius:8px;background-size:cover;background-position:center;height:150px;overflow:hidden}
.gt.c{height:96px;border-radius:6px}
.gc{position:absolute;left:0;right:0;bottom:0;padding:22px 10px 8px;background:linear-gradient(transparent,rgba(0,0,0,.72));color:#fff;font-size:12px;line-height:1.3}
.gc b{display:block;font-size:14px;font-family:Georgia,serif}.gt.c .gc b{font-size:12px}.gt.c .gc{padding:14px 6px 5px}
.gal{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.gal .gt{height:130px}
.galc{display:grid;grid-template-columns:repeat(9,1fr);gap:8px}

.hero{background:url('/photos/hero.jpg') center/cover no-repeat,url('/art/hero.svg') center bottom/cover no-repeat #cfe8f5}
.hero::after{content:"";position:absolute;inset:0;background:linear-gradient(90deg,rgba(255,255,255,0),rgba(0,0,0,.10))}
.dhero{background:url('/photos/banner.jpg') center 60%/cover no-repeat,url('/art/banner.svg') center bottom/cover no-repeat #a8dcf2;height:210px}
.dhero::after{content:"";position:absolute;inset:0;background:linear-gradient(rgba(0,0,0,.15),rgba(0,0,0,.5))}
.hide{display:none!important}
.err{color:#b3261e;font-size:12px;min-height:16px;margin-top:8px}
.credit{font-size:11px;opacity:.75;margin-top:6px}
.th{width:34px;height:34px;border-radius:50%;background-size:cover;background-position:center;flex:none;background-color:#d9d2b3;display:grid;place-items:center;color:#fff;font-weight:700;font-size:13px}
#bestThumb{width:84px;height:84px;border-radius:10px;background-size:cover;background-position:center;flex:none;border:3px solid #fff;box-shadow:0 2px 8px rgba(0,0,0,.2);display:grid;place-items:center;color:#fff;font-size:30px;font-weight:700}
.gt{position:relative;border-radius:8px;background-size:cover;background-position:center;height:150px;overflow:hidden}
.gt.c{height:96px;border-radius:6px}
.gc{position:absolute;left:0;right:0;bottom:0;padding:22px 10px 8px;background:linear-gradient(transparent,rgba(0,0,0,.72));color:#fff;font-size:12px;line-height:1.3}
.gc b{display:block;font-size:14px;font-family:Georgia,serif}.gt.c .gc b{font-size:12px}.gt.c .gc{padding:14px 6px 5px}
.gal{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.gal .gt{height:130px}
.galc{display:grid;grid-template-columns:repeat(9,1fr);gap:8px}
.sbtn{background:none;border:0;color:inherit;cursor:pointer;font:inherit}
.msg{color:#b3261e;font-size:12px;margin:8px 0 0;min-height:16px}
tr.b td .tag{font-size:10px;background:var(--green);color:#fff;border-radius:10px;padding:2px 7px;margin-left:6px}
html,body{overflow-x:hidden}
.card{overflow-x:auto}
.step{min-width:120px}
@media (max-width:760px){.wrap{padding:0 12px 30px}.kpi b{font-size:22px}.gal{grid-template-columns:repeat(2,1fr)}.flow .arrow{display:none}.dhero .t{padding:26px 16px 0}.dhero h1{font-size:26px}.best{flex-wrap:wrap}.hcard{position:relative;left:auto;top:90px;width:auto;margin:0 14px}.hero{height:720px}.kpis{grid-template-columns:repeat(2,1fr)}.two,.eq,.warn,.feat{grid-template-columns:1fr}.galc{grid-template-columns:repeat(3,1fr)}.links{display:none}}


/* ---- Neumorphism, crop theme ---- */
:root{--base:#e4e9d9;--sh-d:#b7bfa6;--sh-l:#fbfff0;--green:#4a7c3a;--dark:#2f4a28;--ink:#34452f;--muted:#6f7c63;--orange:#d98a1f;--gold:#d9a23a;--line:#d3dac3;--cream:#e4e9d9}
body{background:var(--base);color:var(--ink)}
.raise{box-shadow:9px 9px 18px var(--sh-d),-9px -9px 18px var(--sh-l)}
nav.solid{background:var(--base);border:0;box-shadow:0 8px 16px -8px var(--sh-d)}
.logo{color:var(--dark)}
.logo .mark{background:var(--green);box-shadow:4px 4px 8px var(--sh-d),-4px -4px 8px var(--sh-l)}
.links a.on{color:var(--green)}
.chipuser{background:var(--base);box-shadow:inset 3px 3px 6px var(--sh-d),inset -3px -3px 6px var(--sh-l);border-radius:20px}
.btn{background:var(--base);color:var(--dark);border-radius:30px;padding:12px 26px;font-weight:700;box-shadow:6px 6px 12px var(--sh-d),-6px -6px 12px var(--sh-l);transition:box-shadow .15s}
.btn:hover{color:var(--green)}
.btn:active{box-shadow:inset 4px 4px 8px var(--sh-d),inset -4px -4px 8px var(--sh-l)}
.btn.sm{padding:8px 18px}
.hero{height:620px;margin:16px 22px 0;border-radius:36px;box-shadow:10px 10px 22px var(--sh-d),-10px -10px 22px var(--sh-l)}
.hero::after{border-radius:36px}
.hcard{background:var(--base);border-radius:30px;box-shadow:12px 12px 26px rgba(40,60,30,.35),-6px -6px 16px rgba(255,255,240,.55);top:120px}
.hcard h1{color:var(--dark)}
.hcard p{color:#56654a}
.hcard input{border:0;border-radius:16px;background:var(--base);box-shadow:inset 5px 5px 10px var(--sh-d),inset -5px -5px 10px var(--sh-l);padding:14px 16px}
.hcard input:focus{outline:2px solid #4a7c3a55}
.members{border-top:0;padding-top:6px}
.members .m{background:var(--base);border:0;border-radius:18px;padding:7px 13px;color:var(--dark);box-shadow:4px 4px 8px var(--sh-d),-4px -4px 8px var(--sh-l)}
.members .m:active{box-shadow:inset 3px 3px 6px var(--sh-d),inset -3px -3px 6px var(--sh-l)}
.eyebrow{color:var(--green)}
.stats{background:none;gap:18px;padding:30px 28px 6px;color:var(--ink);max-width:1176px;margin:0 auto}
.stats div{max-width:none;border:0;background:var(--base);border-radius:24px;padding:20px 10px;box-shadow:8px 8px 16px var(--sh-d),-8px -8px 16px var(--sh-l)}
.stats b{color:var(--green)}
.section h2{color:var(--dark)}
.lead{color:#5b6a4f}
.fc{background:var(--base);border:0;border-radius:26px;box-shadow:8px 8px 16px var(--sh-d),-8px -8px 16px var(--sh-l);padding:26px}
.fc .ico{background:var(--base);box-shadow:inset 3px 3px 6px var(--sh-d),inset -3px -3px 6px var(--sh-l)}
.fc h3{color:var(--dark)}
footer{background:none;color:var(--muted);padding:30px 22px 34px}
.dhero{margin:16px 22px 0;border-radius:34px;box-shadow:10px 10px 22px var(--sh-d),-10px -10px 22px var(--sh-l)}
.dhero::after{border-radius:34px}
.wrap{margin-top:26px}
.card{background:var(--base);border:0;border-radius:28px;padding:24px;box-shadow:9px 9px 18px var(--sh-d),-9px -9px 18px var(--sh-l)}
.card h3{color:var(--dark)}
.sec-title{color:var(--dark);margin:34px 0 16px}
.sec-title i{width:42px;height:42px;border-radius:50%;background:var(--base) url("data:image/svg+xml;utf8,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 48 48'><path d='M24 46V14' stroke='%234a7c3a' stroke-width='3' fill='none'/><g fill='%23d9a23a'><ellipse cx='19' cy='16' rx='3.5' ry='6' transform='rotate(-25 19 16)'/><ellipse cx='29' cy='16' rx='3.5' ry='6' transform='rotate(25 29 16)'/><ellipse cx='19' cy='27' rx='3.5' ry='6' transform='rotate(-25 19 27)'/><ellipse cx='29' cy='27' rx='3.5' ry='6' transform='rotate(25 29 27)'/><ellipse cx='24' cy='9' rx='3.2' ry='6'/></g></svg>") center/26px no-repeat;box-shadow:5px 5px 10px var(--sh-d),-5px -5px 10px var(--sh-l)}
.field select,.field input{border:0;border-radius:14px;background:var(--base);box-shadow:inset 4px 4px 8px var(--sh-d),inset -4px -4px 8px var(--sh-l);padding:12px 14px;color:var(--ink)}
.best{background:var(--base);border:0;border-radius:22px;box-shadow:inset 6px 6px 12px var(--sh-d),inset -6px -6px 12px var(--sh-l);padding:16px 18px}
#bestIcon .ic{background:var(--base);border:0;box-shadow:5px 5px 10px var(--sh-d),-5px -5px 10px var(--sh-l)}
#bestThumb{border:0;border-radius:20px;box-shadow:5px 5px 10px var(--sh-d),-5px -5px 10px var(--sh-l)}
.best .n{color:var(--dark)}
th,td{border-bottom:1px solid #cfd7bd}
tr.b td{background:rgba(74,124,58,.12)}
tr.b td:first-child{border-radius:12px 0 0 12px}tr.b td:last-child{border-radius:0 12px 12px 0}
tr.b td .tag{background:var(--green)}
.kpi{background:var(--base);border:0;border-top:0;border-radius:24px;padding:20px 16px;box-shadow:8px 8px 16px var(--sh-d),-8px -8px 16px var(--sh-l);position:relative}
.kpi::before{content:"";position:absolute;left:16px;top:0;width:34px;height:5px;border-radius:0 0 6px 6px;background:var(--gold)}
.kpi b{color:var(--green)}
.splitbar{height:38px;border-radius:19px;box-shadow:inset 4px 4px 8px var(--sh-d),inset -4px -4px 8px var(--sh-l);padding:4px;gap:4px;background:var(--base)}
.splitbar div{border-radius:15px}
.fold .bar{border:0;border-radius:11px;background:var(--base);padding:3px;gap:3px;box-shadow:inset 3px 3px 6px var(--sh-d),inset -3px -3px 6px var(--sh-l)}
.fold .bar div{border-radius:8px}
.fit{background:#7fae6a}.val{background:var(--gold)}
.step{background:var(--base);border:0;border-radius:20px;box-shadow:5px 5px 10px var(--sh-d),-5px -5px 10px var(--sh-l);padding:16px}
.step b{color:var(--dark)}
.arrow{color:var(--gold)}
.fi .tr{background:var(--base);height:18px;border-radius:9px;box-shadow:inset 3px 3px 6px var(--sh-d),inset -3px -3px 6px var(--sh-l)}
.fi .fl{height:12px;margin:3px;border-radius:6px;background:linear-gradient(90deg,var(--green),#9cc27f)}
.warn div{background:var(--base);border:0;border-radius:20px;box-shadow:inset 5px 5px 10px var(--sh-d),inset -5px -5px 10px var(--sh-l);padding:16px 18px}
.warn b{color:#8a5a12}
.gt{border-radius:22px;box-shadow:7px 7px 14px var(--sh-d),-7px -7px 14px var(--sh-l)}
.gt.c{border-radius:18px;box-shadow:5px 5px 10px var(--sh-d),-5px -5px 10px var(--sh-l)}
.gc{background:linear-gradient(rgba(228,233,217,0),rgba(228,233,217,.96) 40%);color:var(--dark);font-weight:600}
.th{box-shadow:3px 3px 6px var(--sh-d),-3px -3px 6px var(--sh-l);background-color:#f1ecd6}
.err,.msg{color:#a8431b}

/* ---- grey base (as in the layout sample) + bigger crop pictures ---- */
:root{--base:#e0e5ec;--sh-d:#a3b1c6;--sh-l:#ffffff;--ink:#44506a;--dark:#3a4560;--muted:#6b7794;--line:#cdd5e0;--cream:#e0e5ec}
th,td{border-bottom:1px solid #cdd5e0}
.lead{color:#5d6985}.hcard p{color:#5d6985}
.hcard h1,.section h2,.card h3,.fc h3,.step b,.sec-title,.best .n{color:#3a4560}
.gc{background:linear-gradient(rgba(224,229,236,0),rgba(224,229,236,.97) 42%);color:#3a4560}
.gt,.gt.c,.th{background-color:#e0e5ec!important}
.gt{height:150px}.gal .gt{height:150px}
.galc .gt.c{height:118px}
.gt.c .gc b{font-size:13px}
tr.b td{background:rgba(74,124,58,.14)}
.warn b{color:#8a5a12}
.med{width:58px;height:58px;border-radius:50%;flex:none;background-color:#e0e5ec!important;box-shadow:5px 5px 10px #a3b1c6,-5px -5px 10px #fff;border:3px solid #e0e5ec}
.med.big{width:78px;height:78px;margin-bottom:14px}
.medrow{position:absolute;right:34px;bottom:16px;z-index:3;display:flex;gap:10px}
.dhero .medrow .med{width:50px;height:50px;border-width:2px}
.fc{position:relative}
@media (max-width:900px){.medrow{display:none}}

/* ---- dashboard in the neumorphism sample layout ---- */
#dash nav.solid{padding:14px 34px;height:auto;background:var(--base);box-shadow:none}
#dash .logo .mark{width:56px;height:56px;box-shadow:6px 6px 12px var(--sh-d),-6px -6px 12px var(--sh-l)}
#dash .ttl b{display:block;font-size:22px;letter-spacing:0;color:#3a4560;font-family:system-ui,"Segoe UI",sans-serif}
#dash .ttl small{display:block;font-size:12px;font-weight:400;color:var(--muted);letter-spacing:0}
#dash .links{gap:14px}
#dash .links a{padding:11px 24px;border-radius:30px;background:var(--base);box-shadow:6px 6px 12px var(--sh-d),-6px -6px 12px var(--sh-l);font-weight:600;color:#3a4560}
#dash .links a.on{box-shadow:inset 4px 4px 8px var(--sh-d),inset -4px -4px 8px var(--sh-l);color:#3a4560}
#dash .wrap{margin-top:8px}
.kpis{grid-template-columns:repeat(4,1fr);gap:24px;margin-bottom:26px}
.kpi.dial{display:flex;flex-direction:column;align-items:center;text-align:center;padding:26px 14px 20px;border-radius:30px}
.kpi.dial::before{display:none}
.ring{width:112px;height:112px;border-radius:50%;display:grid;place-items:center;margin-bottom:14px;box-shadow:inset 7px 7px 14px var(--sh-d),inset -7px -7px 14px var(--sh-l)}
.ring b{font-size:30px;color:#3a4560;font-family:system-ui,"Segoe UI",sans-serif}
.kpi.dial span{font-size:11px;letter-spacing:.1em}
.kpi.dial small{margin-top:3px}
.top2{display:grid;grid-template-columns:1fr 1.1fr;gap:26px;margin-bottom:10px}
.pnl{margin:0;padding:28px}
.lbl{font-size:12px;letter-spacing:.09em;text-transform:uppercase;font-weight:700;color:var(--muted);margin-bottom:14px}
.bestbox{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:2px 0 14px;padding:20px 22px;border-radius:20px;box-shadow:inset 7px 7px 14px var(--sh-d),inset -7px -7px 14px var(--sh-l)}
.bestbox .n{font-size:38px;font-weight:700;color:#3a4560;font-family:system-ui,"Segoe UI",sans-serif;line-height:1.1}
.bestbox .mn{font-size:14px;color:var(--muted);margin-top:4px}
#bestThumb{width:76px;height:76px;border-radius:50%;background-color:#e0e5ec!important}
.ru{display:flex;gap:16px;margin-bottom:14px}
.rub{flex:1;padding:14px 16px;border-radius:18px;font-size:13px;box-shadow:6px 6px 12px var(--sh-d),-6px -6px 12px var(--sh-l)}
.rub span{display:block;color:var(--muted)}.rub b{display:block;font-size:20px;color:#3a4560;margin-top:2px}
.yr{display:flex;gap:14px}.yr .field{flex:1}
.top2 .btn{margin-top:4px}
.pills{display:flex;gap:10px;flex-wrap:wrap}
.pills span{flex:1;min-width:110px;text-align:center;padding:12px 8px;border-radius:30px;font-size:12px;font-weight:600;color:#3a4560;box-shadow:inset 4px 4px 8px var(--sh-d),inset -4px -4px 8px var(--sh-l)}
.pills span.end{box-shadow:5px 5px 10px var(--sh-d),-5px -5px 10px var(--sh-l);color:var(--green)}
.eq1{display:grid;grid-template-columns:1fr;gap:20px}
@media (max-width:900px){.top2{grid-template-columns:1fr}.kpis{grid-template-columns:repeat(2,1fr)}#dash nav.solid{flex-wrap:wrap;gap:10px;padding:12px 14px}#dash .links{flex-wrap:wrap}}
.cm{display:flex;gap:12px;flex-wrap:wrap}.cm .med{width:56px;height:56px}

/* ---- liquid glass + neumorphism mix ---- */
:root{--glassbg:linear-gradient(150deg,rgba(255,255,255,.72),rgba(255,255,255,.26) 48%,rgba(255,255,255,.5));
--glassfx:inset 0 1.5px 1px rgba(255,255,255,.95),inset 0 -2px 8px rgba(255,255,255,.4),inset 0 0 0 1px rgba(255,255,255,.5),9px 9px 20px rgba(163,177,198,.6),-9px -9px 20px rgba(255,255,255,.85)}
body{background-color:#e0e5ec;background-image:radial-gradient(circle at 8% 6%,rgba(120,175,95,.42),transparent 30%),radial-gradient(circle at 92% 14%,rgba(240,190,90,.42),transparent 28%),radial-gradient(circle at 75% 88%,rgba(110,160,230,.38),transparent 34%),radial-gradient(circle at 12% 78%,rgba(150,205,140,.34),transparent 30%);background-attachment:fixed}
body::before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;opacity:.6;background:url('/art/wheat.svg') 4% 30%/250px no-repeat,url('/art/corn.svg') 96% 58%/300px no-repeat,url('/art/potatoes.svg') 10% 94%/210px no-repeat,url('/art/soybeans.svg') 90% 6%/230px no-repeat}
.card,.kpi,.fc,.hcard,.stats div,.step,.rub{background:var(--glassbg)!important;-webkit-backdrop-filter:blur(20px) saturate(1.7);backdrop-filter:blur(20px) saturate(1.7);box-shadow:var(--glassfx)!important}
.hcard{background:linear-gradient(150deg,rgba(255,255,255,.82),rgba(255,255,255,.55))!important}
.gt,.gt.c{background-color:rgba(255,255,255,.34)!important;-webkit-backdrop-filter:blur(20px) saturate(1.7);backdrop-filter:blur(20px) saturate(1.7);box-shadow:var(--glassfx)!important}
.gc{background:linear-gradient(rgba(255,255,255,0),rgba(236,240,246,.82) 45%)}
.th,.med,#bestThumb{background-color:rgba(255,255,255,.55)!important}
.med,#bestThumb{box-shadow:inset 0 1.5px 1px #fff,inset 0 0 0 1px rgba(255,255,255,.6),5px 5px 10px rgba(163,177,198,.6),-5px -5px 10px rgba(255,255,255,.85)}
.btn,#dash .links a,.members .m,.chipuser,.pills span.end{background:var(--glassbg)!important;-webkit-backdrop-filter:blur(14px);backdrop-filter:blur(14px);box-shadow:inset 0 1.5px 1px rgba(255,255,255,.95),inset 0 0 0 1px rgba(255,255,255,.5),5px 5px 11px rgba(163,177,198,.6),-5px -5px 11px rgba(255,255,255,.85)!important}
.btn:active,#dash .links a.on{box-shadow:inset 4px 4px 9px rgba(163,177,198,.8),inset -4px -4px 9px #fff!important;background:#e0e5ec!important}
.chipuser{box-shadow:inset 3px 3px 6px rgba(163,177,198,.7),inset -3px -3px 6px #fff!important;background:#e0e5ec!important}
#dash nav.solid{position:sticky!important;top:0;z-index:20;background:rgba(224,229,236,.62);-webkit-backdrop-filter:blur(22px) saturate(1.6);backdrop-filter:blur(22px) saturate(1.6);box-shadow:inset 0 -1px 0 rgba(255,255,255,.8),0 8px 22px -10px rgba(163,177,198,.9)}
.hero{box-shadow:inset 0 0 0 2px rgba(255,255,255,.55),10px 10px 22px rgba(163,177,198,.7),-10px -10px 22px #fff}
.sec-title i{background-color:rgba(255,255,255,.6);box-shadow:inset 0 1.5px 1px #fff,5px 5px 10px rgba(163,177,198,.6),-5px -5px 10px rgba(255,255,255,.85)}
.logo .mark{box-shadow:inset 0 2px 2px rgba(255,255,255,.55),5px 5px 11px rgba(163,177,198,.7),-5px -5px 11px #fff}
.ring{background:linear-gradient(145deg,rgba(255,255,255,.35),rgba(255,255,255,.05))}
tr.b td{background:rgba(74,124,58,.16)}
</style>
</head>
<body>

<div id="landing">
<section class="hero" style="height:640px">
<nav class="top" style="background:linear-gradient(rgba(0,0,0,.4),transparent)"><div class="logo"><span class="mark"><svg width="24" height="24" viewBox="0 0 48 48"><path d="M24 46V14" stroke="#fff" stroke-width="3" fill="none"/><g fill="#fff"><ellipse cx="19" cy="16" rx="3.5" ry="6" transform="rotate(-25 19 16)"/><ellipse cx="29" cy="16" rx="3.5" ry="6" transform="rotate(25 29 16)"/><ellipse cx="19" cy="27" rx="3.5" ry="6" transform="rotate(-25 19 27)"/><ellipse cx="29" cy="27" rx="3.5" ry="6" transform="rotate(25 29 27)"/><ellipse cx="24" cy="8" rx="3.5" ry="6"/></g></svg></span>CROP REVENUE ADVISOR</div><div class="links"><a style="color:#fff">About</a><a style="color:#fff">Data</a><a style="color:#fff">Model</a><a style="color:#fff">Team</a></div><a class="btn sm" id="topgo">Group sign-in</a></nav>
<div class="hcard"><div class="eyebrow">Project 2 &middot; scikit-learn ML pipeline</div><h1>Which crop earns the most per acre?</h1>
<p>Predictions built from 25 years of USDA crop yield and price records. Enter your registration number to open the dashboard.</p>
<label for="reg">Registration number</label><input id="reg" placeholder="e.g. 2025-AI-201" autocomplete="off">
<div class="row"><a class="btn" id="go">Continue to dashboard &rarr;</a><span style="font-size:11px;color:var(--muted)">Group members only</span></div><div class="err" id="err"></div>
<div class="members">Registered group members (click to fill)<br><span class="m sbtn">2025-AI-201</span> <span class="m sbtn">2025-AI-217</span> <span class="m sbtn">2025-AI-219</span></div></div></section>
<div class="stats"><div><b id="s_rows">5,716</b><span>Records</span></div><div><b id="s_crops">9</b><span>Crops</span></div><div><b id="s_states">47</b><span>States</span></div><div><b id="s_years">2000&ndash;2025</b><span>Years of data</span></div></div>
<div class="section" style="padding-bottom:10px"><div class="eyebrow">Crops covered</div><h2>Nine crops, one question</h2><p class="lead" style="margin-bottom:16px">Each state is ranked on the crops it actually grows.</p><div class="galc" id="cg1"></div></div>
<div class="section"><div class="eyebrow">What is inside</div><h2>From a government API to a live crop advisor</h2><p class="lead">The data is collected from the USDA NASS Quick Stats API, cleaned, and used to train one scikit-learn Pipeline. The dashboard shows both the recommendations and the evidence behind them.</p>
<div class="feat"><div class="fc"><div class="med big" data-crop="Corn"></div><h3>Real API data</h3><p>Yield, area and price records for nine crops in 47 states, saved to a CSV and checked for gaps and duplicates.</p></div>
<div class="fc"><div class="med big" data-crop="Wheat"></div><h3>Honest evaluation</h3><p>Split first, 5-fold cross-validated search, and a test set touched exactly once. Scores are reported against a baseline.</p></div>
<div class="fc"><div class="med big" data-crop="Potatoes"></div><h3>Ranked by revenue</h3><p>Pick a state and see crops ranked by predicted revenue per acre, with the limits of the model stated openly.</p></div></div></div>
<footer>Group 2025-AI-201 &middot; 2025-AI-217 &middot; 2025-AI-219 &nbsp;|&nbsp; Data: USDA NASS Quick Stats<div class="credit">Crop and farm illustrations drawn for this project.</div></footer></div>

<div id="dash" class="hide">
<nav class="top solid" style="position:relative"><div class="logo"><span class="mark"><svg width="24" height="24" viewBox="0 0 48 48"><path d="M24 46V14" stroke="#fff" stroke-width="3" fill="none"/><g fill="#fff"><ellipse cx="19" cy="16" rx="3.5" ry="6" transform="rotate(-25 19 16)"/><ellipse cx="29" cy="16" rx="3.5" ry="6" transform="rotate(25 29 16)"/><ellipse cx="19" cy="27" rx="3.5" ry="6" transform="rotate(-25 19 27)"/><ellipse cx="29" cy="27" rx="3.5" ry="6" transform="rotate(25 29 27)"/><ellipse cx="24" cy="8" rx="3.5" ry="6"/></g></svg></span><span class="ttl"><b>Crop Revenue Advisor</b><small>Crop revenue control panel</small></span></div><div class="links"><a class="on" href="#top">Dashboard</a><a href="#sec-rec">Recommender</a><a href="#sec-data">Data &amp; folds</a><a href="#sec-model">Model report</a></div><div style="display:flex;gap:12px;align-items:center"><span class="chipuser"><span class="dot"></span>Signed in &middot; <b id="who"></b></span><a class="btn sm" id="out">Sign out</a></div></nav>
<div class="wrap" id="top">
<div class="kpis" id="kpis"></div>

<div class="top2" id="sec-rec">
<div class="card pnl"><div class="lbl" id="bestLabel">Best crop</div>
<div class="field"><label for="state">State</label><select id="state"></select></div>
<div class="bestbox"><div><div class="n" id="bestName"></div><div class="mn" id="bestMoney"></div></div><div id="bestThumb"></div></div>
<div class="ru"><div class="rub" id="ru2"></div><div class="rub" id="ru3"></div></div>
<div class="yr"><div class="field"><label for="year">Year</label><input id="year" type="number" step="1" placeholder="latest"></div><div class="field"><label for="acres">Acres</label><input id="acres" type="number" step="any" placeholder="typical"></div></div>
<a class="btn" id="rec" style="width:100%;text-align:center">Run recommender</a><div class="msg" id="recmsg"></div></div>
<div class="card pnl"><div class="lbl">What drives the prediction</div><div id="imp"></div>
<div class="lbl" style="margin-top:22px">Pipeline</div>
<div class="pills"><span>Impute</span><span>Scale + encode</span><span>Random forest</span><span class="end">Revenue</span></div>
<p class="sub" style="margin:16px 0 0">Share of the forest's decisions. Crop explains most of the prediction.</p><div class="lbl" style="margin-top:22px">Crops in the model</div><div class="cm"><div class="med" data-crop="Corn" title="Corn"></div><div class="med" data-crop="Soybeans" title="Soybeans"></div><div class="med" data-crop="Wheat" title="Wheat"></div><div class="med" data-crop="Rice" title="Rice"></div><div class="med" data-crop="Potatoes" title="Potatoes"></div><div class="med" data-crop="Peanuts" title="Peanuts"></div><div class="med" data-crop="Sorghum" title="Sorghum"></div><div class="med" data-crop="Barley" title="Barley"></div><div class="med" data-crop="Oats" title="Oats"></div></div></div>
</div>



<div class="sec-title"><i></i>Crops covered</div>
<div class="card"><h3>Nine crops in the dataset</h3><div class="sub">Average revenue per acre across all states and years</div><div class="gal" id="cg2"></div></div>

<div class="sec-title"><i></i>Crops ranked for the chosen state</div>
<div class="card"><table><thead><tr><th>#</th><th>Crop</th><th class="n">Predicted ($/acre)</th><th class="n">Recent avg ($/acre)</th></tr></thead><tbody id="rows"></tbody></table>
<p style="font-size:11px;color:var(--muted);margin:10px 0 0">Revenue = yield &times; price. It is not profit: costs are not in the data.</p></div>

<div class="sec-title" id="sec-data"><i></i>Dataset, split and cross-validation folds</div>
<div class="eq">
<div class="card"><h3>Dataset and train / test split</h3><div class="sub">The split is made first, before any preprocessing</div><div class="splitbar" id="splitbar"></div><table class="facts" id="facts"></table></div>
<div class="card"><h3>5-fold cross-validation</h3><div class="sub">Inside the training set only</div><div id="folds"></div>
<div class="legend"><span><i class="fit"></i><span id="fitlab"></span></span><span><i class="val"></i><span id="vallab"></span></span></div><table class="facts" style="margin-top:10px" id="cvfacts"></table></div>
</div>

<div class="sec-title" id="sec-model"><i></i>Pipeline and hyperparameter search</div>
<div class="card">
<div class="flow">
<div class="step"><b>1. Raw columns</b>year, acres, state, crop</div><div class="arrow">&rarr;</div>
<div class="step"><b>2. ColumnTransformer</b>Numbers: median imputer, scaler<br>Categories: most-frequent imputer, one-hot</div><div class="arrow">&rarr;</div>
<div class="step"><b>3. Model step</b>Ridge or RandomForestRegressor, chosen by the search</div><div class="arrow">&rarr;</div>
<div class="step"><b>4. GridSearchCV</b><span id="gsline"></span></div></div>
<p class="sub" style="margin:16px 0 6px">Every combination tried (cross-validated RMSE, lower is better)</p>
<table><thead><tr><th>Rank</th><th>Model</th><th>Settings</th><th class="n">CV RMSE</th><th class="n">&plusmn; across folds</th><th class="n">Train RMSE</th></tr></thead><tbody id="searchrows"></tbody></table></div>

<div class="sec-title"><i></i>Scores</div>
<div class="eq1">
<div class="card"><h3>Held-out results</h3><div class="sub">RMSE and MAE in dollars per acre</div>
<table><thead><tr><th>Run</th><th class="n">RMSE</th><th class="n">MAE</th><th class="n">R&sup2;</th></tr></thead><tbody id="scorerows"></tbody></table><p id="scorenote" style="font-size:11px;color:var(--muted);margin:10px 0 0"></p></div>

</div>

<div class="sec-title"><i></i>Limits to keep in mind</div>
<div class="warn"><div><b>Revenue is not profit</b>Seed, fuel and labour costs are not in the data.</div><div><b>US data only</b>State-level records from the USDA, not Pakistan.</div><div><b>Crop dominates</b>The crop explains most of the prediction, so corn leads in most states.</div></div>
</div>
<footer>Group 2025-AI-201 &middot; 2025-AI-217 &middot; 2025-AI-219 &nbsp;|&nbsp; Data: USDA NASS Quick Stats<div class="credit">Crop and farm illustrations drawn for this project.</div></footer></div>

<script>

const MEMBERS = ["2025-AI-201", "2025-AI-217", "2025-AI-219"];
const COLORS = {CORN:"#c9a227", SOYBEANS:"#5f9a35", WHEAT:"#c99a3a", RICE:"#7aa04a", POTATOES:"#a8834a", PEANUTS:"#a8834a", SORGHUM:"#b5532f", BARLEY:"#a8963a", OATS:"#b5a24a"};
const ORDER = ["CORN","SOYBEANS","WHEAT","RICE","POTATOES","PEANUTS","SORGHUM","BARLEY","OATS"];
const $ = id => document.getElementById(id);
const pretty = s => s.charAt(0) + s.slice(1).toLowerCase();
const fmt = n => Math.round(n).toLocaleString();
const money = n => "$" + fmt(n);

function el(tag, cls, text) {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text !== undefined) e.textContent = text;
  return e;
}
function setPhoto(node, crop, iconSize) {   // real photo (if the file exists) on top, drawn illustration underneath
  const c = crop.toLowerCase();
  node.style.backgroundColor = "#f1ecd6";
  node.style.backgroundImage = "url('/photos/" + c + ".jpg'), url('/art/" + c + ".svg')";
  node.style.backgroundRepeat = "no-repeat, no-repeat";
  node.style.backgroundPosition = "center, center 42%";
  node.style.backgroundSize = "cover, auto " + (iconSize || 62) + "%";
}
function thumb(crop) { const d = el("div", "th"); setPhoto(d, crop, 78); d.style.backgroundPosition = "center, center"; return d; }
function factRows(table, rows) {
  table.replaceChildren();
  rows.forEach(([a, b]) => { const tr = el("tr"); tr.append(el("td", "", a), el("td", "", b)); table.appendChild(tr); });
}
function gallery(id, compact, report) {
  const g = $(id); g.replaceChildren();
  const avg = {}; report.crops.forEach(c => avg[c.crop] = c.avg_revenue);
  ORDER.forEach(crop => {
    const t = el("div", "gt" + (compact ? " c" : "")); setPhoto(t, crop);
    const cap = el("div", "gc"); cap.appendChild(el("b", "", pretty(crop)));
    if (!compact && avg[crop] !== undefined) cap.appendChild(el("span", "", "avg " + money(avg[crop]) + " per acre"));
    t.appendChild(cap); g.appendChild(t);
  });
}

function buildReport(r) {
  const d = r.dataset, c = r.cv, sc = r.scores, s = r.search;
  $("s_rows").textContent = fmt(d.rows); $("s_crops").textContent = d.crops; $("s_states").textContent = d.states;
  $("s_years").textContent = d.year_min + "\u2013" + d.year_max;
  gallery("cg1", true, r); gallery("cg2", false, r);

  const kpis = $("kpis"); kpis.replaceChildren();
  [[sc.test.r2.toFixed(2), "R\u00b2 score", "Baseline is about 0"],
   [fmt(sc.test.rmse), "Test RMSE ($/acre)", "Baseline " + money(sc.baseline.test_rmse)],
   [fmt(c.best_cv_rmse), "CV RMSE", "Training-fold " + fmt(c.best_train_rmse)],
   [String(c.n_folds), "CV folds", s.n_candidates + " settings tried"]].forEach(([v, a, x]) => {
    const k = el("div", "kpi dial"); const ring = el("div", "ring"); ring.appendChild(el("b", "", v));
    k.append(ring, el("span", "", a), el("small", "", x)); kpis.appendChild(k);
  });

  const bar = $("splitbar"); bar.replaceChildren();
  const tr = el("div", "", "Training " + fmt(d.rows_train) + " rows (" + Math.round((1 - d.test_size) * 100) + "%)"); tr.style.cssText = "width:" + (100 * d.rows_train / d.rows) + "%;background:var(--green)";
  const te = el("div", "", "Test " + fmt(d.rows_test)); te.style.cssText = "width:" + (100 * d.rows_test / d.rows) + "%;background:var(--orange)";
  bar.append(tr, te);
  factRows($("facts"), [["Source", d.source], ["Target", d.target + " (yield \u00d7 price)"], ["Features", "year, acres_harvested, state, crop"],
    ["Split", "stratified by crop, random_state = " + d.seed], ["Test set", "touched once, at the very end"],
    ["Missing / duplicates", d.duplicates_or_missing_removed + " removed"]]);

  const folds = $("folds"); folds.replaceChildren();
  for (let f = 0; f < c.n_folds; f++) {
    const row = el("div", "fold"); row.appendChild(el("span", "lab", "Fold " + (f + 1)));
    const b = el("div", "bar"); for (let k = 0; k < c.n_folds; k++) b.appendChild(el("div", k === f ? "val" : "fit"));
    row.appendChild(b); folds.appendChild(row);
  }
  $("fitlab").textContent = "Fit (about " + fmt(c.fit_rows) + " rows)"; $("vallab").textContent = "Validate (about " + fmt(c.validate_rows) + " rows)";
  factRows($("cvfacts"), [["Mean CV RMSE", c.best_cv_rmse.toFixed(2)], ["Training-fold RMSE", c.best_train_rmse.toFixed(2)], ["CV-to-test gap", "+" + c.gap.toFixed(2) + " (small)"]]);

  $("gsline").textContent = s.n_candidates + " combinations \u00d7 " + c.n_folds + " folds = " + s.total_fits + " fits + 1 refit";
  const body = $("searchrows"); body.replaceChildren();
  s.table.forEach(row => {
    const t = el("tr", row.rank === 1 ? "b" : ""); const name = el("td", "", row.model);
    if (row.rank === 1) name.appendChild(el("span", "tag", "winner"));
    const num = (v, cls) => el("td", cls, v);
    t.append(num(row.rank), name, num(row.params), num(row.cv_rmse.toFixed(2), "n"), num(row.cv_std.toFixed(2), "n"), num(row.train_rmse.toFixed(2), "n"));
    body.appendChild(t);
  });

  const rowsEl = $("scorerows"); rowsEl.replaceChildren();
  const add = (label, rmse, mae, r2, best) => {
    const t = el("tr", best ? "b" : ""); t.append(el("td", "", label), el("td", "n", fmt(rmse)), el("td", "n", mae === null ? "\u2013" : fmt(mae)), el("td", "n", r2 === null ? "\u2248 0" : r2.toFixed(3))); rowsEl.appendChild(t);
  };
  add("Baseline (training mean), test", sc.baseline.test_rmse, null, null, false);
  add("Random forest, test set", sc.test.rmse, sc.test.mae, sc.test.r2, true);
  if (r.future_years) {
    const f = r.future_years;
    add("Later years (train " + f.train_years + ", test " + f.test_years + ")", f.model_rmse, f.model_mae, f.model_r2, false);
    $("scorenote").textContent = "Later-years baseline RMSE is " + fmt(f.baseline_rmse) + ". A random split is optimistic, so both are shown.";
  }
  const imp = $("imp"); imp.replaceChildren();
  const names = {crop: "Crop", year: "Year", state_alpha: "State", acres_harvested: "Acres"};
  Object.entries(r.importance).sort((a, b) => b[1] - a[1]).forEach(([k, v]) => {
    const row = el("div", "fi"); const track = el("span", "tr"); const fill = el("div", "fl"); fill.style.width = (v * 100) + "%"; track.appendChild(fill);
    row.append(el("span", "nm", names[k] || k), track, el("span", "v", (v * 100).toFixed(1) + "%")); imp.appendChild(row);
  });
}

async function loadStates() {
  const data = await (await fetch("/api/states")).json();
  const sel = $("state"); sel.replaceChildren();
  Object.entries(data.states).forEach(([code, name]) => { const o = el("option", "", name + " (" + code + ")"); o.value = code; sel.appendChild(o); });
  if (data.states["IA"]) sel.value = "IA";
}
async function recommend() {
  $("recmsg").textContent = "";
  const params = new URLSearchParams({state: $("state").value, year: $("year").value, acres: $("acres").value});
  const res = await fetch("/api/recommend?" + params); const data = await res.json();
  if (!res.ok) { $("recmsg").textContent = data.error; return; }
  const top = data.results[0];
  setPhoto($("bestThumb"), top.crop, 80); $("bestThumb").style.backgroundPosition = "center, center";
  $("bestLabel").textContent = "Best crop \u00b7 " + data.state_name;
  $("bestName").textContent = pretty(top.crop);
  $("bestMoney").textContent = money(top.predicted_revenue_usd_per_acre) + " per acre predicted";
  [["ru2", 1], ["ru3", 2]].forEach(([id, i]) => {
    const n = $(id); n.replaceChildren(); const r = data.results[i];
    if (r) { n.append(el("span", "", pretty(r.crop)), el("b", "", fmt(r.predicted_revenue_usd_per_acre))); } else { n.append(el("span", "", "No other crop"), el("b", "", "\u2013")); }
  });
  const body = $("rows"); body.replaceChildren();
  data.results.forEach((r, i) => {
    const t = el("tr", i === 0 ? "b" : ""); const cell = el("td"); const w = el("div", "cw"); w.append(thumb(r.crop), document.createTextNode(pretty(r.crop))); cell.appendChild(w);
    t.append(el("td", "", r.rank), cell, el("td", "n", fmt(r.predicted_revenue_usd_per_acre)), el("td", "n", fmt(r.recent_avg_revenue_usd_per_acre)));
    body.appendChild(t);
  });
}

function showDash(member) {
  $("who").textContent = member;
  $("landing").classList.add("hide"); $("dash").classList.remove("hide"); window.scrollTo(0, 0);
}
function enter() {
  const v = $("reg").value.trim().toUpperCase();
  if (!MEMBERS.includes(v)) { $("err").textContent = "Registration number not recognised. Use one of the three group numbers."; return; }
  try { sessionStorage.setItem("member", v); } catch (e) {}
  showDash(v);
}
function leave() {
  try { sessionStorage.removeItem("member"); } catch (e) {}
  $("dash").classList.add("hide"); $("landing").classList.remove("hide"); $("reg").value = ""; $("err").textContent = ""; window.scrollTo(0, 0);
}

async function init() {
  $("go").addEventListener("click", enter); $("topgo").addEventListener("click", () => $("reg").focus());
  $("reg").addEventListener("keydown", e => { if (e.key === "Enter") enter(); });
  $("out").addEventListener("click", leave); $("rec").addEventListener("click", recommend);
  document.querySelectorAll(".members .m").forEach(m => m.addEventListener("click", () => { $("reg").value = m.textContent; }));
  const report = await (await fetch("/api/report")).json();
  buildReport(report);
  await loadStates(); await recommend();
  let saved = null; try { saved = sessionStorage.getItem("member"); } catch (e) {}
  if (saved && MEMBERS.includes(saved)) showDash(saved);
}
init().catch(e => { $("err").textContent = "Could not load data: " + e; });


document.querySelectorAll("[data-crop]").forEach(function(n){setPhoto(n,n.getAttribute("data-crop"),70);});
</script>
</body>
</html>
"""


@app.route("/")
def home():
    return PAGE


@app.route("/photos/<path:name>")
def photos(name):
    return send_from_directory(PHOTO_DIR, name, max_age=86400)


@app.route("/art/<path:name>")
def art(name):
    return send_from_directory(ART_DIR, name, max_age=86400)


@app.route("/api/states")
def states():
    _, ref = core.load()
    return jsonify(states=core.list_states(), metrics=ref["metrics"], last_year=ref["last_year"])


@app.route("/api/report")
def report():
    return jsonify(core.report())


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
