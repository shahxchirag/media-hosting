"""python analyze.py HAL.NS  -> verified facts (daily + weekly) to write an episode JSON from. Pure numbers, no opinions."""
import json, sys
from pathlib import Path
def swings(rows, w):
    H = [r[2] for r in rows]; L = [r[3] for r in rows]; out = []
    for i in range(w, len(rows) - 1):
        if H[i] == max(H[max(0, i-w):i+w+1]): out.append(("H", rows[i][0], round(H[i], 2)))
        if L[i] == min(L[max(0, i-w):i+w+1]): out.append(("L", rows[i][0], round(L[i], 2)))
    return out
def zones(sw, kind, tol=.012):
    pts = sorted([(p, d) for k, d, p in sw if k == kind]); cl = []
    for p, d in pts:
        if cl and p <= cl[-1]["lo"] * (1 + tol): cl[-1]["pts"].append((d, p)); cl[-1]["hi"] = max(cl[-1]["hi"], p)
        else: cl.append({"lo": p, "hi": p, "pts": [(d, p)]})
    res = [{"zone": [round(c["lo"]), round(c["hi"])], "touches": len(c["pts"]), "dates": sorted(d for d, _ in c["pts"])} for c in cl if len(c["pts"]) >= 2]
    return sorted(res, key=lambda z: (-z["touches"], z["dates"][-1]))[:4]
def summarize(rows, w, mas):
    C = [r[4] for r in rows]; V = [r[5] for r in rows]; sw = swings(rows, w); g = [max(C[i]-C[i-1], 0) for i in range(1, len(C))]; l = [max(C[i-1]-C[i], 0) for i in range(1, len(C))]
    ag, al = sum(g[:14])/14, sum(l[:14])/14
    for i in range(14, len(g)): ag = (ag*13+g[i])/14; al = (al*13+l[i])/14
    recent = [s for s in sw][-10:]
    return {"last": {"date": rows[-1][0], "close": round(C[-1], 2), "high": round(rows[-1][2], 2), "low": round(rows[-1][3], 2), "chg_pct": round((C[-1]/C[-2]-1)*100, 2), "volume_vs_20avg": round(V[-1]/(sum(V[-21:-1])/20), 2)},
            "sma": {k: round(sum(C[-k:])/k, 1) for k in mas if len(C) >= k}, "rsi14": round(100-100/(1+ag/al), 1), "swing_points_recent": recent,
            "resistance_zones": zones(sw, "H"), "support_zones": zones(sw, "L"), "period_high": max(r[2] for r in rows), "period_low": min(r[3] for r in rows)}
if __name__ == "__main__":
    d = json.load(open(Path(__file__).parent / "data" / f"{sys.argv[1]}.json"))
    w = d["weekly"]; keep = [w[0]]
    for r in w[1:]:
        if (__import__("datetime").date.fromisoformat(r[0]) - __import__("datetime").date.fromisoformat(keep[-1][0])).days >= 6: keep.append(r)
    print(json.dumps({"ticker": sys.argv[1], "daily": summarize(d["daily"][-160:], 5, (20, 50, 100, 200)), "weekly": summarize(keep, 4, (20, 50))}, indent=1))
