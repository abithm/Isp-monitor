from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import sqlite3
import subprocess

from fastapi import FastAPI, Query
from fastapi.responses import HTMLResponse

app = FastAPI(title="MYOP ISP Monitor")
SPEEDTEST = r"C:\Tools\Ookla\speedtest.exe"
DB_PATH = Path(__file__).with_name("myop_history.db")
TIMEZONE = ZoneInfo("Asia/Kolkata")


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS speed_tests (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                wifi TEXT NOT NULL,
                isp TEXT,
                download_mbps REAL,
                upload_mbps REAL,
                ping_ms REAL,
                jitter_ms REAL,
                packet_loss REAL
            )
        """)
        conn.commit()


def save_test(record):
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("""
            INSERT INTO speed_tests
            (timestamp, wifi, isp, download_mbps, upload_mbps,
             ping_ms, jitter_ms, packet_loss)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            record["timestamp"], record["wifi"], record["isp"],
            record["download_mbps"], record["upload_mbps"],
            record["ping_ms"], record["jitter_ms"], record["packet_loss"]
        ))
        conn.commit()


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def home():
    return {
        "system": "MYOP ISP Monitor",
        "status": "running",
        "dashboard": "/dashboard",
        "history_api": "/history"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/test")
def test():
    try:
        result = subprocess.run(
            [SPEEDTEST, "--accept-license", "--accept-gdpr", "--format=json"],
            capture_output=True, text=True, timeout=180
        )
        if result.returncode != 0:
            return {"status": "failed", "error": result.stderr}

        data = json.loads(result.stdout)
        record = {
            "status": "success",
            "wifi": "MYOP",
            "timestamp": datetime.now(TIMEZONE).isoformat(),
            "isp": data.get("isp"),
            "download_mbps": round(data["download"]["bandwidth"] * 8 / 1_000_000, 2),
            "upload_mbps": round(data["upload"]["bandwidth"] * 8 / 1_000_000, 2),
            "ping_ms": data["ping"]["latency"],
            "jitter_ms": data["ping"]["jitter"],
            "packet_loss": data.get("packetLoss")
        }
        # Keep the existing API response and persist each successful test.
        save_test(record)
        return record
    except Exception as exc:
        return {"status": "failed", "error": str(exc)}


@app.get("/history")
def history(days: int = Query(default=30, ge=1, le=3650)):
    with sqlite3.connect(DB_PATH) as conn:
        conn.row_factory = sqlite3.Row
        rows = conn.execute("""
            SELECT id, timestamp, wifi, isp, download_mbps, upload_mbps,
                   ping_ms, jitter_ms, packet_loss
            FROM speed_tests
            WHERE timestamp >= datetime('now', ?)
            ORDER BY timestamp ASC
        """, (f"-{days} days",)).fetchall()
    return {"days": days, "count": len(rows), "results": [dict(row) for row in rows]}


DASHBOARD_HTML = r"""
<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>MYOP | Internet Performance</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
<style>
:root{color-scheme:light;--navy:#142b49;--muted:#718096;--line:#e7edf3}
*{box-sizing:border-box}body{margin:0;background:#f4f7fb;color:#1e293b;font-family:Arial,Helvetica,sans-serif}
main{max-width:1120px;margin:0 auto;padding:30px 22px 48px}
header{display:flex;justify-content:space-between;align-items:center;gap:16px;margin-bottom:25px}
.brand{color:var(--navy);font-size:25px;font-weight:800;letter-spacing:2px}
.sub{color:var(--muted);font-size:11px;letter-spacing:1.4px;margin-top:5px}
.toolbar{display:flex;align-items:center;gap:10px}
select,button{border:1px solid #d8e1eb;background:white;border-radius:7px;padding:10px 12px;color:#334155}
button{background:var(--navy);color:white;border-color:var(--navy);cursor:pointer}
.section-title{font-size:15px;color:var(--navy);margin:26px 0 13px}
.cards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.card,.panel{background:white;border:1px solid var(--line);border-radius:10px}
.card{padding:18px}.label{color:var(--muted);font-size:10px;letter-spacing:1px;font-weight:bold}
.value{font-size:28px;font-weight:750;color:var(--navy);margin-top:10px}.unit{color:var(--muted);font-size:11px;margin-top:3px}
.panel{padding:18px;min-width:0}.chart-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.chart-wrap{height:270px;position:relative}.panel h3{margin:0 0 16px;color:var(--navy);font-size:13px}
.history{width:100%;border-collapse:collapse;font-size:12px}
.history th,.history td{text-align:left;padding:12px 10px;border-bottom:1px solid var(--line);white-space:nowrap}
.history th{color:var(--muted);font-size:10px;letter-spacing:.5px}
.table-wrap{overflow-x:auto}.empty{color:var(--muted);font-size:13px;padding:22px 0}
footer{color:#94a3b8;font-size:11px;text-align:center;margin-top:25px}
@media(max-width:760px){.cards{grid-template-columns:repeat(2,minmax(0,1fr))}.chart-grid{grid-template-columns:1fr}header{align-items:flex-start;flex-direction:column}}
@media(max-width:420px){main{padding:20px 12px}.value{font-size:24px}}
</style>
</head>
<body><main>
<header>
<div><div class="brand">MYOP</div><div class="sub">INTERNET PERFORMANCE DASHBOARD</div></div>
<div class="toolbar">
<select id="range" aria-label="History range">
<option value="7">Last 7 days</option><option value="30" selected>Last 30 days</option>
<option value="90">Last 90 days</option><option value="365">Last year</option>
</select><button id="refresh">Refresh</button>
</div>
</header>
<div style="display:flex;justify-content:space-between;align-items:center;gap:12px">
<h2 class="section-title" style="margin-top:0">Latest performance</h2>
<span id="last-updated" style="font-size:11px;color:#718096">Loading…</span>
</div>
<section class="cards">
<article class="card"><div class="label">DOWNLOAD</div><div class="value" id="download">—</div><div class="unit">Mbps</div></article>
<article class="card"><div class="label">UPLOAD</div><div class="value" id="upload">—</div><div class="unit">Mbps</div></article>
<article class="card"><div class="label">LATENCY</div><div class="value" id="ping">—</div><div class="unit">ms</div></article>
<article class="card"><div class="label">PACKET LOSS</div><div class="value" id="loss">—</div><div class="unit" id="isp">ISP —</div></article>
</section>
<h2 class="section-title">Performance trends</h2>
<section class="chart-grid">
<article class="panel"><h3>Download and upload (Mbps)</h3><div class="chart-wrap"><canvas id="speedChart"></canvas></div></article>
<article class="panel"><h3>Latency (ms)</h3><div class="chart-wrap"><canvas id="latencyChart"></canvas></div></article>
<article class="panel"><h3>Packet loss (%)</h3><div class="chart-wrap"><canvas id="lossChart"></canvas></div></article>
<article class="panel"><h3>Jitter (ms)</h3><div class="chart-wrap"><canvas id="jitterChart"></canvas></div></article>
</section>
<h2 class="section-title">Test history</h2>
<section class="panel table-wrap">
<table class="history"><thead><tr><th>DATE / TIME</th><th>ISP</th><th>DOWNLOAD</th><th>UPLOAD</th><th>PING</th><th>JITTER</th><th>LOSS</th></tr></thead>
<tbody id="history-body"><tr><td colspan="7" class="empty">Loading history…</td></tr></tbody></table>
<div id="empty" class="empty" hidden>No saved tests in this period. Run a speed test to start building history.</div>
</section>
<footer>MYOP Network Monitoring · Python · FastAPI · Ookla Speedtest</footer>
</main>
<script>
let charts={};
const el=id=>document.getElementById(id);
const fmt=(v,d=2)=>v===null||v===undefined?'—':Number(v).toFixed(d);
const dateLabel=value=>{const d=new Date(value);return isNaN(d)?value:d.toLocaleString('en-IN',{day:'2-digit',month:'short',hour:'2-digit',minute:'2-digit'});};
function drawChart(id,labels,datasets,title){
 if(charts[id])charts[id].destroy();
 charts[id]=new Chart(el(id),{type:'line',data:{labels,datasets:datasets.map(ds=>({...ds,tension:.3,pointRadius:3,borderWidth:2,fill:false}))},
 options:{responsive:true,maintainAspectRatio:false,interaction:{mode:'index',intersect:false},
 plugins:{legend:{labels:{usePointStyle:true,boxWidth:7,font:{size:10}}}},
 scales:{x:{ticks:{maxTicksLimit:7,font:{size:9}},grid:{display:false}},y:{beginAtZero:true,title:{display:true,text:title},ticks:{font:{size:9}}}}}});
}
async function load(){
 el('refresh').disabled=true;
 try{
  const response=await fetch('/history?days='+el('range').value,{cache:'no-store'});
  if(!response.ok)throw new Error('History API returned '+response.status);
  const payload=await response.json(),rows=payload.results||[],latest=rows.length?rows[rows.length-1]:null;
  el('download').textContent=latest?fmt(latest.download_mbps):'—';
  el('upload').textContent=latest?fmt(latest.upload_mbps):'—';
  el('ping').textContent=latest?fmt(latest.ping_ms):'—';
  el('loss').textContent=latest&&latest.packet_loss!==null?fmt(latest.packet_loss)+'%':'—';
  el('isp').textContent=latest?'ISP '+(latest.isp||'Unknown'):'No test data yet';
  el('last-updated').textContent=latest?'Latest test: '+dateLabel(latest.timestamp):'No saved tests';
  const labels=rows.map(r=>dateLabel(r.timestamp));
  drawChart('speedChart',labels,[{label:'Download',data:rows.map(r=>r.download_mbps),borderColor:'#2867b2'},{label:'Upload',data:rows.map(r=>r.upload_mbps),borderColor:'#1595a3'}],'Mbps');
  drawChart('latencyChart',labels,[{label:'Ping',data:rows.map(r=>r.ping_ms),borderColor:'#8b5cf6'}],'ms');
  drawChart('lossChart',labels,[{label:'Packet loss',data:rows.map(r=>r.packet_loss),borderColor:'#ea8a25'}],'%');
  drawChart('jitterChart',labels,[{label:'Jitter',data:rows.map(r=>r.jitter_ms),borderColor:'#0f9b78'}],'ms');
  el('history-body').innerHTML=rows.slice().reverse().map(r=>'<tr><td>'+dateLabel(r.timestamp)+'</td><td>'+(r.isp||'—')+'</td><td>'+fmt(r.download_mbps)+' Mbps</td><td>'+fmt(r.upload_mbps)+' Mbps</td><td>'+fmt(r.ping_ms)+' ms</td><td>'+fmt(r.jitter_ms)+' ms</td><td>'+(r.packet_loss==null?'—':fmt(r.packet_loss)+'%')+'</td></tr>').join('');
  el('empty').hidden=rows.length!==0;
  if(!rows.length)el('history-body').innerHTML='';
 }catch(err){el('last-updated').textContent='Could not load history';el('history-body').innerHTML='<tr><td colspan="7" class="empty">Dashboard error: '+err.message+'</td></tr>';}
 finally{el('refresh').disabled=false;}
}
el('refresh').addEventListener('click',load);
el('range').addEventListener('change',load);
load();
</script>
</body></html>
"""


@app.get("/dashboard", response_class=HTMLResponse)
def dashboard():
    return HTMLResponse(DASHBOARD_HTML)
