"""Shared calc: holdings + quotes -> rows/weights/gaps. No portfolio data lives in this repo."""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
CFG = json.load(open(os.path.join(HERE, "config.json")))

def load(ep_dir, holdings_path):
    qj = json.load(open(os.path.join(ep_dir, "quotes.json")))   # {"Q":{t:[prev,close]}, "BM":{t:[prev,close]}, "unpriced":[...] optional}
    Q = {k: tuple(v) for k, v in qj["Q"].items()}; BM = {k: tuple(v) for k, v in qj.get("BM", {}).items()}
    h = json.load(open(holdings_path)); pos = {}
    for p in h["positions"]:
        pos[p["ticker"] or "CASH"] = (p["quantity"], p["cost_basis_total_usd"], p["security_type"])
    return Q, BM, pos, h

def calc(Q, pos):
    rows = []
    for t, (q, c, ty) in pos.items():
        if t in Q and t != "VFFSX":
            a, b = Q[t]; v1 = q * b
            rows.append(dict(t=t, pct=(b / a - 1) * 100, d=q * (b - a), mv=v1, vc=(v1 / c - 1) * 100, px=b))
    t1 = sum(r["mv"] for r in rows); t0 = t1 - sum(r["d"] for r in rows)
    vff = pos["VFFSX"][0] * Q["VFFSX"][1] if "VFFSX" in pos and "VFFSX" in Q else 0
    cash = pos.get("CASH", (0, 0, ""))[0]
    unpriced = [k for k, v in pos.items() if k != "CASH" and k not in Q]   # carried at cost
    unp = sum(pos[k][1] for k in unpriced)
    tot = t1 + vff + cash + unp
    return dict(rows=rows, R={r["t"]: r for r in rows}, t0=t0, t1=t1, vff=vff, cash=cash, unpriced=unpriced, unp=unp, tot=tot)

def sg(v, f="{:+.1f}%"): return f.format(v)
def cls(v): return "pos" if v >= 0 else "neg"
def money(v): return ("+" if v >= 0 else "-") + "${:,.0f}".format(abs(v))
