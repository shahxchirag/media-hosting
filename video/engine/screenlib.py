"""Screener + honest backtest. Rules are plain parameters (JSON-controllable)."""
import json
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datalib import DATA, _safe, fetch_rows, fresh
UNIVERSE = json.load(open(Path(__file__).with_name("universe.json")))["symbols"]
def load_daily(sym):
    t = sym + ".NS"; f = DATA / f"{_safe(t)}_d.json"
    if fresh(f): return json.load(open(f))
    try: rows, _ = fetch_rows(t, "2y", "1d"); json.dump(rows, open(f, "w")); return rows
    except Exception: return None
def load_universe(symbols=None):
    syms = symbols or UNIVERSE
    with ThreadPoolExecutor(8) as ex: res = list(ex.map(load_daily, syms))
    return {s: r for s, r in zip(syms, res) if r and len(r) > 230}
def rsi14(C):
    g = [max(C[i] - C[i-1], 0) for i in range(1, len(C))]; l = [max(C[i-1] - C[i], 0) for i in range(1, len(C))]; ag, al = sum(g[:14]) / 14, sum(l[:14]) / 14
    for i in range(14, len(g)): ag = (ag * 13 + g[i]) / 14; al = (al * 13 + l[i]) / 14
    return 100 - 100 / (1 + ag / al) if al else 100
def metrics(rows, i):
    """Metrics using only data up to index i (inclusive) - no look-ahead."""
    C = [r[4] for r in rows[:i+1]]; H = [r[2] for r in rows[:i+1]]; V = [r[5] for r in rows[:i+1]]; Lw = [r[3] for r in rows[:i+1]]
    h20 = max(H[-21:-1]); sma50 = sum(C[-50:]) / 50; v20 = sum(V[-21:-1]) / 20 or 1; h52 = max(H[-252:])
    return {"close": C[-1], "prev": C[-2], "chg": (C[-1] / C[-2] - 1) * 100, "h20": h20, "vol_x": V[-1] / v20, "rsi": rsi14(C[-60:]), "sma50": sma50, "gap52": (C[-1] / h52 - 1) * 100,
            "dist20": (C[-1] / h20 - 1) * 100, "stop": min(Lw[-10:])}
def classify(m, p):
    if m["close"] > m["h20"] and m["vol_x"] >= p["breakout_vol_x"] and m["close"] > m["sma50"] and p["rsi_min"] <= m["rsi"] <= p["rsi_max"]: return "breakout"
    if -p["near_pct"] <= m["dist20"] <= 0 and m["vol_x"] >= p["near_vol_x"] and m["close"] > m["sma50"] and m["rsi"] >= p["rsi_min"] - 5: return "near"
    return None
DEFAULT = {"breakout_vol_x": 1.5, "near_vol_x": 1.5, "near_pct": 1.5, "rsi_min": 55, "rsi_max": 80}
def screen(universe, params=None, at=-1):
    p = {**DEFAULT, **(params or {})}; out = []
    for s, rows in universe.items():
        i = len(rows) - 1 if at == -1 else at
        if i < 60: continue
        m = metrics(rows, i); k = classify(m, p)
        if k: out.append({"sym": s, "kind": k, **{a: round(b, 2) for a, b in m.items()}, "date": rows[i][0]})
    return sorted(out, key=lambda r: (r["kind"] != "breakout", -r["vol_x"]))
def backtest(universe, params=None, lookback=110, horizon=20, target=5.0, dedupe=10):
    """Run the SAME screen on past dates and see what happened next. Honest: counts stopped-out and open picks too."""
    p = {**DEFAULT, **(params or {})}; ev = []; last_flag = {}
    n = min(len(r) for r in universe.values())
    for off in range(lookback, 4, -1):                       # sessions back from the latest
        for s, rows in universe.items():
            i = len(rows) - 1 - off
            if i < 60 or (s in last_flag and i - last_flag[s] < dedupe): continue
            m = metrics(rows, i); k = classify(m, p)
            if not k: continue
            last_flag[s] = i; entry = m["close"]; stop = m["stop"]; fut = rows[i+1:i+1+horizon]; outcome = "Open"; reached = None
            for r in fut:
                if r[4] <= stop: outcome = "Stopped"; break
                if r[4] >= entry * (1 + target / 100): outcome = "Worked"; break
            now = rows[-1][4]; ev.append({"sym": s, "kind": k, "date": rows[i][0], "entry": round(entry, 2), "now": round(now, 2), "ret": round((now / entry - 1) * 100, 1), "outcome": outcome, "stop": round(stop, 2)})
    return ev
def summarize(ev):
    n = len(ev); w = sum(e["outcome"] == "Worked" for e in ev); st = sum(e["outcome"] == "Stopped" for e in ev); op = n - w - st; rets = sorted(e["ret"] for e in ev)
    return {"n": n, "worked": w, "stopped": st, "open": op, "worked_pct": round(100 * w / n) if n else 0, "avg_ret": round(sum(rets) / n, 1) if n else 0, "median_ret": rets[n // 2] if n else 0, "best": max(ev, key=lambda e: e["ret"]) if n else None, "worst": min(ev, key=lambda e: e["ret"]) if n else None,
            "positive_now": sum(r > 0 for r in rets)}
if __name__ == "__main__":
    import time; t0 = time.time(); U = load_universe(); print(len(U), "symbols loaded in", round(time.time() - t0), "s")
    s = screen(U); print("TODAY:", [(r["sym"], r["kind"], r["chg"], r["vol_x"], r["rsi"]) for r in s][:12])
    ev = backtest(U); print(summarize(ev)); print(ev[:3])
