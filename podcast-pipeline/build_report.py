"""Usage: python build_report.py EP_DIR HOLDINGS_JSON [--embed]
EP_DIR contains: episode.json, script.json, quotes.json, narrative.html, sources.html, episode.mp3
Writes EP_DIR/report.html (relative audio src Portfolio_Close_<date>.mp3), report.pdf, and with --embed report_embedded.html.
Token syntax in narrative.html: {{NAME}}, {{W:TICKER}} {{PX:TICKER}} {{PCT:TICKER}} {{VC:TICKER}}."""
import sys, os, re, json, html, base64, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from lib import *
ep = sys.argv[1]; hold = sys.argv[2]; EMBED = "--embed" in sys.argv
E = json.load(open(f"{ep}/episode.json")); S = json.load(open(f"{ep}/script.json"))["segments"]
Q, BM, pos, H = load(ep, hold); C = calc(Q, pos); R = C["R"]; tot = C["tot"]; t0, t1, cash = C["t0"], C["t1"], C["cash"]
N = CFG["names"]; esc = html.escape
def row(r):
    return (f"<tr><td><b>{r['t']}</b></td><td>{N.get(r['t'], r['t'])}</td><td class='r'>${r['px']:,.2f}</td><td class='{cls(r['pct'])} r'>{sg(r['pct'])}</td>"
            f"<td class='{cls(r['d'])} r'>{money(r['d'])}</td><td class='r'>{r['mv']/tot*100:.1f}%</td><td class='{cls(r['vc'])} r'>{r['vc']:+,.0f}%</td></tr>")
HEAD = "<thead><tr><th>Ticker</th><th>Name</th><th class='r'>Close</th><th class='r'>Day</th><th class='r'>Est. $ change</th><th class='r'>Weight</th><th class='r'>vs. cost</th></tr></thead>"
tbl = lambda rs: f"<table>{HEAD}<tbody>{''.join(row(r) for r in rs)}</tbody></table>"
srt = sorted(C["rows"], key=lambda r: r["d"])
ai = [t for t in CFG["ai_cluster"] if t in R]; fin = [t for t in CFG["financials"] if t in R]
aimv = sum(R[t]["mv"] for t in ai); finmv = sum(R[t]["mv"] for t in fin); find = sum(R[t]["d"] for t in fin)
bmrows = ep_rows = ""
for a, b, c in E.get("index_rows", []): bmrows += f"<tr><td>{a}</td><td class='r'>{b}</td><td class='{'neg' if c.startswith('-') else 'pos'} r'>{c}</td></tr>"
for k, n in CFG["benchmarks"]:
    if k in BM: a, b = BM[k]; p = (b / a - 1) * 100; bmrows += f"<tr><td>{n}</td><td class='r'>${b:,.2f}</td><td class='{cls(p)} r'>{sg(p)}</td></tr>"
T = {"TABLE_DETRACTORS": tbl(srt[:10]), "TABLE_CONTRIBUTORS": tbl(srt[::-1][:6]), "TABLE_AI": tbl([R[t] for t in ai]),
     "TABLE_BENCH": f"<table><thead><tr><th>Index / ETF</th><th class='r'>Close</th><th class='r'>Day</th></tr></thead><tbody>{bmrows}</tbody></table>",
     "DAY_PCT": f"{(t1/t0-1)*100:+.1f}%", "DAY_PCT_ABS": f"{abs((t1/t0-1)*100):.1f}%", "DAY_MONEY": money(t1 - t0), "T0_M": f"{t0/1e6:.2f}", "TOT_M": f"{tot/1e6:.2f}",
     "CASH": f"${cash:,.0f}", "CASH_PCT": f"{cash/tot*100:.1f}", "FIN_PCT": f"{finmv/tot*100:.0f}", "FIN_D": money(find), "AI_K": f"{aimv/1000:,.0f}", "AI_PCT": f"{aimv/tot*100:.1f}",
     "UNPRICED": ", ".join(C["unpriced"]) or "none"}
tg = CFG["gap_targets"]; unp = C["unp"]
def gaps(m):
    Tt = tot - unp + unp * m; return {k: tg[k] * Tt - R[k]["mv"] for k in tg if k in R}, Tt
if "VXUS" in R and "AVUV" in R:
    g1, T1 = gaps(1.0); g2, T2 = gaps(1.5); vxa, ava = cash * 2 / 3, cash / 3
    T.update({"VX_VAL": f"{R['VXUS']['mv']:,.0f}", "AV_VAL": f"{R['AVUV']['mv']:,.0f}", "VX_W": f"{R['VXUS']['mv']/T1*100:.1f}", "AV_W": f"{R['AVUV']['mv']/T1*100:.1f}",
      "VX_ADD": f"{vxa:,.0f}", "AV_ADD": f"{ava:,.0f}", "VX_ADD_W": f"{(R['VXUS']['mv']+vxa)/tot*100:.1f}", "AV_ADD_W": f"{(R['AVUV']['mv']+ava)/tot*100:.1f}",
      "VX_GAP_LO": f"{g1['VXUS']/1000:,.0f}", "VX_GAP_HI": f"{g2['VXUS']/1000:,.0f}", "AV_GAP_LO": f"{g1['AVUV']/1000:,.0f}", "AV_GAP_HI": f"{g2['AVUV']/1000:,.0f}",
      "GAP_LO_K": f"{(g1['VXUS']+g1['AVUV'])/1000:,.0f}", "GAP_HI_K": f"{(g2['VXUS']+g2['AVUV'])/1000:,.0f}"})
def sub(m):
    k = m.group(1)
    if ":" in k:
        f, t = k.split(":"); r = R[t]
        return {"W": f"{r['mv']/tot*100:.1f}", "PX": f"{r['px']:,.2f}", "PX0": f"{r['px']:,.0f}", "PCT": f"{r['pct']:+.1f}", "VC": f"{r['vc']:+,.0f}"}[f]
    return T[k]
def fill(s): return re.sub(r"\{\{([A-Z_:0-9a-z]+)\}\}", sub, s)
body = fill(open(f"{ep}/narrative.html").read()); src = fill(open(f"{ep}/sources.html").read())
tr = ""
for title, turns in S:
    tr += f"<h3>{esc(title)}</h3>"
    for spk, txt in turns: tr += f"<p class='turn {'maya' if spk=='Maya' else 'dan'}'><span class='spk'>{spk}</span>{esc(txt)}</p>"
css = open(f"{HERE}/style.css").read() + ".player{padding:14px 48px 0}.player audio{width:100%}@media print{.player{display:none}}"
aud = f"{E['file_stem']}.mp3"
def page(player):
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{E['show']} — {E['date_long']}</title><style>{css}</style></head><body><article class="page">
<header class="cover"><div class="eyebrow">Investments · Senior Analyst to Portfolio Manager · Daily Podcast Companion</div><h1>{E['title']}</h1><div class="dek">{E['dek']} Audio episode ({E['duration_label']}) with the full transcript below.</div>
<div class="meta"><div><span>Prepared for</span><b>James Wilbur</b></div><div><span>Episode date</span><b>{E['date_long']}</b></div><div><span>Holdings basis</span><b>{E['basis']}</b></div><div><span>Mandate</span><b>Growth · $80K pension floor</b></div><div><span>Format</span><b>{E['duration_label']}</b></div></div></header>
{player}<main>{body}<h2>Full transcript</h2>{tr}<h2>Sources, method and limits</h2>{src}
<footer>Prepared {E['date_long']} by the senior analyst for the portfolio manager. Internal decision support, not trade instructions or investment advice; we are not financial advisors. Returns are not guaranteed and could be lower or negative. Estimates are analyst judgment.</footer></main></article></body></html>"""
open(f"{ep}/report.html", "w").write(page(f'<div class="player"><audio controls preload="none" src="{aud}"></audio></div>'))
from playwright.sync_api import sync_playwright
def pdf():
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(); pg.goto(f"file://{os.path.abspath(ep)}/report.html"); pg.pdf(path=f"{ep}/report.pdf", format="Letter", print_background=True); b.close()
pdf()
subprocess.run(f"ffmpeg -y -loglevel error -i {ep}/episode.mp3 -ac 1 -ar 24000 -c:a libmp3lame -b:a 48k {ep}/episode_web.mp3", shell=True, check=True)  # small copy for the website
if EMBED:
    os.replace(f"{ep}/episode_web.mp3", f"{ep}/embed.mp3"); import shutil; shutil.copy(f"{ep}/embed.mp3", f"{ep}/episode_web.mp3")
    open(f"{ep}/report_embedded.html", "w").write(page('<div class="player"><audio controls preload="none" src="data:audio/mpeg;base64,' + base64.b64encode(open(f"{ep}/embed.mp3", "rb").read()).decode() + '"></audio></div>'))
print("built", round(tot), round(t0), round(t1))
