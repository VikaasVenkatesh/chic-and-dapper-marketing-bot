"""
Chic & Dapper Marketing Studio: trend dashboard + image-card server.

A single-file Flask app that shows what people are searching for (sarees and
wedding wear, garment care, Collin County life) from Google Trends, refreshed
weekly, renders branded image cards on demand, and shows a competitor watch
(data/competitors.json: what nearby firms post and how much engagement it gets). No API key needed: trends
are free and the cards are drawn with Pillow. (The local pipeline in main.py can
still write posts with Claude if ANTHROPIC_API_KEY is set; the dashboard doesn't.)

    pip install -r requirements.txt
    python dashboard.py            # -> http://127.0.0.1:5050
"""

import os

from flask import Flask, jsonify, render_template_string, request

import config
import ratelimit
import snapshot
import trends as trends_mod

app = Flask(__name__)


# ---------------------------------------------------------------------------
# JSON APIs (read-only). Source data from the shared snapshot layer: live
# SQLite when running locally, the committed snapshot.json when on Vercel.
# ---------------------------------------------------------------------------
@app.get("/api/summary")
def api_summary():
    return jsonify(snapshot.get_data()["summary"])


@app.get("/api/runs")
def api_runs():
    return jsonify(snapshot.get_data()["runs"])


@app.get("/api/patterns")
def api_patterns():
    return jsonify(snapshot.get_data()["patterns"])


@app.get("/api/drafts")
def api_drafts():
    return jsonify(snapshot.get_data()["drafts"])


@app.get("/api/trends")
def api_trends():
    """Weekly-fresh live trends (never stale). Recomputes if cache > 1 week old."""
    if request.args.get("quick"):
        return jsonify(trends_mod.quick_trends())
    return jsonify(trends_mod.live_trends())


@app.get("/api/competitors")
def api_competitors():
    """Competitor watch: committed research snapshot (data/competitors.json)."""
    import json
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "competitors.json")
    try:
        with open(path, encoding="utf-8") as f:
            return jsonify(json.load(f))
    except (OSError, ValueError):
        return jsonify(competitors=[], benchmarks=[], playbook=[])


@app.get("/api/cron/refresh")
def api_cron_refresh():
    """Hit weekly by Vercel Cron to force a fresh trend recompute."""
    data = trends_mod.live_trends(force=True)
    return jsonify(ok=True, refreshed=len(data.get("items", [])),
                   updated_at=data.get("updated_at"))


# Platforms where a single image card is the deliverable.
IMAGE_PLATFORMS = ["instagram", "facebook", "pinterest", "x"]


@app.get("/api/campaigns")
def api_campaigns():
    """Campaigns available for image-card generation."""
    return jsonify(
        campaigns=[c["title"] for c in config.CAMPAIGNS],
        platforms=IMAGE_PLATFORMS,
    )


@app.post("/api/generate_image")
def api_generate_image():
    """Render a branded Chic & Dapper image card (free, no API)."""
    body = request.get_json(force=True, silent=True) or {}
    client_ip = (request.headers.get("X-Forwarded-For", request.remote_addr or "?")
                 .split(",")[0].strip())
    ok, retry_after = ratelimit.check_many([
        (f"img:{client_ip}", *config.RATE_LIMIT_PER_IP),
    ])
    if not ok:
        resp = jsonify(error=f"Rate limit reached. Try again in ~{retry_after}s.")
        resp.headers["Retry-After"] = str(retry_after)
        return resp, 429

    title = body.get("campaign")
    platform = body.get("platform", "instagram")
    campaign = next((c for c in config.CAMPAIGNS if c["title"] == title), None)
    if not campaign:
        return jsonify(error="Unknown campaign."), 400

    import base64
    import imagegen
    png = imagegen.make_campaign_card(campaign, platform, hook=body.get("hook"))
    uri = "data:image/jpeg;base64," + base64.b64encode(png).decode()
    return jsonify(image=uri, campaign=title)


# ---------------------------------------------------------------------------
# Single-page frontend.
# ---------------------------------------------------------------------------
PAGE = """
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>Chic & Dapper Marketing Studio</title>
<style>
  :root { --bg:#0D1824; --card:#1B2A4A; --line:#2d4066; --txt:#FAF9F6;
          --mut:#c9cfdb; --accent:#C9A84C; --accent2:#E2C26E; }
  * { box-sizing:border-box; }
  body { margin:0; font:15px/1.5 -apple-system,Segoe UI,Roboto,sans-serif;
         background:var(--bg); color:var(--txt); }
  header { padding:20px 28px; border-bottom:1px solid var(--line);
           display:flex; align-items:baseline; gap:16px; flex-wrap:wrap; }
  header h1 { font-size:18px; margin:0; }
  header .market { color:var(--mut); font-size:13px; }
  header .refresh { margin-left:auto; color:var(--mut); font-size:12px; }
  .wrap { padding:24px 28px; max-width:1200px; margin:0 auto; }
  .cards { display:grid; grid-template-columns:repeat(4,1fr); gap:14px;
           margin-bottom:24px; }
  .card { background:var(--card); border:1px solid var(--line);
          border-radius:12px; padding:16px 18px; }
  .card .k { color:var(--mut); font-size:12px; text-transform:uppercase;
             letter-spacing:.04em; }
  .card .v { font-size:26px; font-weight:650; margin-top:4px; }
  .panel { background:var(--card); border:1px solid var(--line);
           border-radius:12px; padding:18px 20px; margin-bottom:22px; }
  .panel h2 { font-size:14px; margin:0 0 14px; color:var(--mut);
              text-transform:uppercase; letter-spacing:.04em; }
  .grid2 { display:grid; grid-template-columns:1fr 1fr; gap:22px; }
  canvas { max-height:260px; }
  .summary { white-space:pre-wrap; color:var(--mut); font-size:13px;
             background:var(--bg); border-radius:8px; padding:12px 14px; }
  details { border:1px solid var(--line); border-radius:8px; margin:8px 0;
            background:var(--bg); }
  details summary { cursor:pointer; padding:10px 14px; font-weight:600; }
  details .body { padding:0 14px 14px; }
  details .body b { color:var(--accent); }
  pre.cap { white-space:pre-wrap; background:var(--card); padding:10px 12px;
            border-radius:6px; font:13px/1.5 inherit; }
  .tag { display:inline-block; background:#243658; color:var(--mut);
         border-radius:5px; padding:1px 7px; font-size:12px; margin-right:4px; }
  .listing-h { font-size:15px; margin:18px 0 6px; color:var(--accent2); }
  .sel { background:var(--bg); color:var(--txt); border:1px solid var(--line);
         border-radius:8px; padding:8px 10px; font:14px inherit; }
  .btn { background:var(--accent); color:#0D1824; border:none; border-radius:8px;
         padding:9px 16px; font:700 14px inherit; cursor:pointer; }
  .btn:disabled { opacity:.5; cursor:not-allowed; }
  .gen-card { background:var(--bg); border:1px solid var(--accent);
              border-radius:10px; padding:14px 16px; margin-top:14px; }
  table.comp { width:100%; border-collapse:collapse; font-size:13px; }
  table.comp th { text-align:left; color:var(--mut); font-weight:600; font-size:12px;
                  text-transform:uppercase; letter-spacing:.03em; padding:6px 8px;
                  border-bottom:1px solid var(--line); }
  table.comp td { padding:9px 8px; border-bottom:1px solid var(--line); vertical-align:top; }
  table.comp td.n { text-align:right; white-space:nowrap; font-weight:650; }
  .thr { border-radius:5px; padding:1px 7px; font-size:11px; font-weight:700; }
  .thr.high { background:#7a2a2a; } .thr.medium { background:#7a5a1e; } .thr.low { background:#2f4a3a; }
  .bar { height:8px; background:var(--accent); border-radius:4px; min-width:2px; }
  .play { background:var(--bg); border-left:3px solid var(--accent); border-radius:6px;
          padding:10px 14px; margin:8px 0; }
  .play b { color:var(--accent2); }
  a { color:var(--accent2); }
  @media (max-width:820px){ .cards{grid-template-columns:repeat(2,1fr);}
                            .grid2{grid-template-columns:1fr;} }
</style>
</head>
<body>
<header>
  <h1>👔 Chic &amp; Dapper Marketing Studio</h1>
  <span class="market" id="market"></span>
  <span class="refresh">Google Trends, competitor watch &amp; branded image cards · trends refreshed weekly</span>
</header>
<div class="wrap">
  <div class="cards" id="cards"></div>

  <div class="panel">
    <h2>📈 Trending searches: sarees, wedding wear, garment care, Collin County <span class="market" id="trendMeta">· Google Trends</span></h2>
    <p class="market" style="margin:-6px 0 12px">Rising = searches growing fastest right now (best post ideas). Top = the most-searched related terms (best keywords and hashtags). Grouped by topic; each topic shows its region (US = nationwide, US-TX = Texas, for McKinney, Frisco and local dry-cleaner searches).</p>
    <div id="trends"></div>
  </div>

  <div class="panel">
    <h2>🔍 Competitor watch: what other firms post and how much motion it gets <span class="market" id="compMeta"></span></h2>
    <div id="comp"></div>
  </div>

  <div class="panel">
    <h2>🖼 Generate a branded image card <span class="market">· for Instagram / Facebook / Pinterest / X</span></h2>
    <div style="display:flex; gap:10px; flex-wrap:wrap; align-items:center;">
      <select id="imgListing" class="sel" style="max-width:340px;"></select>
      <select id="imgPlatform" class="sel"></select>
      <button id="imgBtn" class="btn">Generate image</button>
      <span id="imgStatus" class="market"></span>
    </div>
    <div id="imgResult" style="margin-top:14px;"></div>
  </div>

</div>

<script>
async function load(){
  const [s, tr] = await Promise.all([
    fetch('/api/summary').then(r=>r.json()).catch(()=>({})),
    fetch('/api/trends?quick=1').then(r=>r.json()).catch(()=>({})),
  ]);
  // Warm the live weekly-fresh trends in the background; the next refresh shows them.
  if(!window._trendsWarm){ window._trendsWarm = fetch('/api/trends').catch(()=>null); }

  document.getElementById('market').textContent = s.market || '';
  const all = (tr && tr.items) ? tr.items : [];
  const upd = tr && tr.updated_at ? new Date(tr.updated_at).toLocaleDateString() : '—';
  document.getElementById('cards').innerHTML = [
    ['Topics tracked', new Set(all.map(t=>t.seed_term)).size],
    ['Rising searches', all.filter(t=>t.kind==='rising').length],
    ['Top searches', all.filter(t=>t.kind==='top').length],
    ['Trends updated', upd],
  ].map(([k,v])=>`<div class="card"><div class="k">${k}</div>
                   <div class="v">${v}</div></div>`).join('');

  // trends (live, weekly-fresh)
  const tbox = document.getElementById('trends');
  const items = (tr && tr.items) ? tr.items : [];
  const meta = document.getElementById('trendMeta');
  if(meta && tr){
    const when = tr.updated_at ? new Date(tr.updated_at).toLocaleDateString() : '—';
    meta.textContent = `· Google Trends · updated ${when}` +
      (tr.age_days!=null?` (${tr.age_days}d ago)`:'') +
      (tr.stale?' · refreshing…':'') + (tr.source==='fallback'?' · fallback':'');
  }
  if(tbox){
    const fmt = v => v>=5000 ? 'Breakout' : (v>=100 ? '+'+v+'%' : v);
    const seeds = [...new Set(items.map(t=>t.seed_term))];
    const chips = (list,color) => list.length ? list.map(t=>`<span class="tag">${esc(t.query)}`
        + (t.value?` <b style="color:${color}">${fmt(t.value)}</b>`:'') + `</span>`).join(' ')
      : '<span class="market">none this period</span>';
    tbox.innerHTML = seeds.length ? seeds.map(sd => {
      const r = items.filter(t=>t.seed_term===sd && t.kind==='rising').slice(0,8);
      const tp = items.filter(t=>t.seed_term===sd && t.kind==='top').slice(0,8);
      const g = (items.find(t=>t.seed_term===sd)||{}).geo || '';
      return `<div style="margin-bottom:14px"><div class="listing-h">${esc(sd)} <span class="market">· ${esc(g)}</span></div>
        <div class="grid2"><div><span class="market">🔥 Rising</span><br>${chips(r,'#f59e0b')}</div>
        <div><span class="market">⭐ Top</span><br>${chips(tp,'#e8735f')}</div></div></div>`;
    }).join('') : '<span class="market">No data yet. Run the pipeline or refresh trends.</span>';
  }

}
async function loadComp(){
  const d = await fetch('/api/competitors').then(r=>r.json()).catch(()=>({}));
  const box = document.getElementById('comp'); if(!box) return;
  const n = v => v==null ? '—' : (v>=1000 ? (v/1000).toFixed(v>=10000?0:1)+'K' : v);
  const link = (u,t) => u ? `<a href="${esc(u)}" target="_blank" rel="noopener">${t}</a>` : t;
  document.getElementById('compMeta').textContent = d.updated_at ? `· public Instagram/Facebook data · checked ${d.updated_at}` : '';
  const comps = d.competitors||[], bm = d.benchmarks||[], pb = d.playbook||[];
  const maxL = Math.max(1, ...bm.map(b=>b.likes||0));
  box.innerHTML = `
    <div class="listing-h" style="margin-top:0">Local competitors</div>
    <table class="comp"><tr><th>Firm</th><th>Threat</th><th style="text-align:right">Followers</th>
      <th style="text-align:right">Posts</th><th>What they're doing</th><th>Motion</th></tr>
    ${comps.map(c=>`<tr><td><b>${link(c.url, esc(c.name))}</b><br><span class="market">${c.handle?'@'+esc(c.handle)+' · ':''}${esc(c.area)}</span><br><span class="market">${esc(c.pace)}</span></td>
      <td><span class="thr ${esc(c.threat)}">${esc(c.threat)}</span></td>
      <td class="n">${n(c.followers)}</td><td class="n">${n(c.posts)}</td>
      <td>${esc(c.doing)}</td><td>${link(c.proof_url, esc(c.motion))}</td></tr>`).join('')}
    </table>
    <div class="listing-h">What actually gets motion in this niche <span class="market">· likes / comments on real posts</span></div>
    <table class="comp"><tr><th>Post</th><th style="width:28%">Likes</th><th style="text-align:right">Comments</th><th>Why it worked</th></tr>
    ${bm.map(b=>`<tr><td>${link(b.url, esc(b.what))}<br><span class="market">@${esc(b.account)} · ${esc(b.kind)} · ${esc(b.date)}</span></td>
      <td><div style="display:flex;align-items:center;gap:8px"><div class="bar" style="width:${Math.max(1,Math.round(100*(b.likes||0)/maxL))}%"></div><b>${n(b.likes)}</b></div></td>
      <td class="n">${n(b.comments)}</td><td>${esc(b.why)}</td></tr>`).join('')}
    </table>
    <div class="listing-h">What we can do: the Chic &amp; Dapper playbook</div>
    ${pb.map((p,i)=>`<div class="play"><b>${i+1}. ${esc(p.move)}</b> <span class="tag">${esc(p.evidence)}</span><br>${esc(p.why)}</div>`).join('')}
    <p class="market" style="margin-top:10px">${esc(d.method||'')}</p>`;
}
function esc(s){ return String(s??'').replace(/[&<>"]/g,
  c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c])); }

async function initImg(){
  const cfg = await fetch('/api/campaigns').then(r=>r.json());
  const lSel = document.getElementById('imgListing');
  const pSel = document.getElementById('imgPlatform');
  const btn = document.getElementById('imgBtn');
  const status = document.getElementById('imgStatus');
  lSel.innerHTML = (cfg.campaigns||[]).map(c=>`<option>${esc(c)}</option>`).join('');
  pSel.innerHTML = cfg.platforms.map(p=>`<option>${esc(p)}</option>`).join('');
  btn.onclick = async () => {
    btn.disabled = true; status.textContent = 'Rendering…';
    try {
      const res = await fetch('/api/generate_image', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body: JSON.stringify({ campaign:lSel.value, platform:pSel.value })
      }).then(r=>r.json());
      if(res.error){ status.textContent = '⚠ '+res.error; }
      else {
        status.textContent = 'Done · ' + esc(res.campaign);
        document.getElementById('imgResult').innerHTML =
          `<img src="${res.image}" alt="card" style="max-width:420px;border:1px solid var(--line);border-radius:10px;"/>
           <div class="market" style="margin-top:6px;">Right-click → Save image.</div>`;
      }
    } catch(e){ status.textContent = '⚠ '+e; }
    btn.disabled = false;
  };
}

initImg();
loadComp();
load();
setInterval(load, 60000);
</script>
</body>
</html>
"""


@app.get("/")
def index():
    return render_template_string(PAGE)


if __name__ == "__main__":
    # Default to 5050 — macOS AirPlay Receiver squats on 5000. Override with PORT.
    port = int(os.getenv("PORT", "5050"))
    print(f"Dashboard -> http://127.0.0.1:{port}  (Ctrl+C to stop)")
    app.run(host="127.0.0.1", port=port, debug=False)
