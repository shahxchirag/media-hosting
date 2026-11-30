"""Option-chain handling. NO scraping: the engine reads a normalized JSON file that YOU produce from a licensed source
(broker API / NSE data subscription). A watermarked SAMPLE generator exists for development only.
Normalized schema:  {"symbol":"NIFTY","name":"Nifty 50","expiry":"2026-12-01","spot":25607.2,"asof":"2026-11-27","sample":false,
                     "rows":[{"strike":25600,"call_oi":..,"call_chg":..,"call_ltp":..,"put_oi":..,"put_chg":..,"put_ltp":..}, ...]}  (OI in contracts)"""
import json, math, random
from pathlib import Path
def sample_chain(spot, asof, expiry, call_peak, put_peak, step=50, seed=7, symbol="NIFTY", name="Nifty 50", width=260):
    rnd = random.Random(seed); rows = []; atm = round(spot / step) * step
    for k in range(-16, 17):
        K = atm + k * step; dist = (K - spot)
        cw = math.exp(-((K - call_peak) / width) ** 2) * (1.0 if K >= spot - 100 else .25); pw = math.exp(-((K - put_peak) / width) ** 2) * (1.0 if K <= spot + 100 else .25)
        c_oi = int((7.5e5 * cw + 1.2e5) * rnd.uniform(.8, 1.15)); p_oi = int((7.0e5 * pw + 1.2e5) * rnd.uniform(.8, 1.15))
        rows.append({"strike": K, "call_oi": c_oi, "call_chg": int(c_oi * rnd.uniform(-.1, .35)), "call_ltp": round(max(.5, spot - K + 80 if K < spot else 80 * math.exp(-dist / 120)), 1),
                     "put_oi": p_oi, "put_chg": int(p_oi * rnd.uniform(-.1, .35)), "put_ltp": round(max(.5, K - spot + 80 if K > spot else 80 * math.exp(dist / 120)), 1)})
    return {"symbol": symbol, "name": name, "expiry": expiry, "spot": spot, "asof": asof, "sample": True, "rows": rows}
def analyze_chain(c):
    R = c["rows"]; tc = sum(r["call_oi"] for r in R); tp = sum(r["put_oi"] for r in R)
    call_wall = max(R, key=lambda r: r["call_oi"])["strike"]; put_wall = max(R, key=lambda r: r["put_oi"])["strike"]
    pain = min(R, key=lambda K: sum(max(0, K["strike"] - r["strike"]) * r["call_oi"] + max(0, r["strike"] - K["strike"]) * r["put_oi"] for r in R))["strike"]
    top_c = max(R, key=lambda r: r["call_chg"]); top_p = max(R, key=lambda r: r["put_chg"])
    c.update({"pcr": round(tp / tc, 2), "call_wall": call_wall, "put_wall": put_wall, "max_pain": pain, "total_call_oi": tc, "total_put_oi": tp,
              "top_call_add": {"strike": top_c["strike"], "chg": top_c["call_chg"]}, "top_put_add": {"strike": top_p["strike"], "chg": top_p["put_chg"]}}); return c
def correlate(c, day):
    """How did the session behave vs the OI levels? Returns plain facts (tolerance 0.12%)."""
    tol = c["spot"] * .0012; hi, lo, cl = day["high"], day["low"], day["close"]
    return {"call_wall": c["call_wall"], "put_wall": c["put_wall"], "high_vs_call_wall": round(hi - c["call_wall"], 1), "low_vs_put_wall": round(lo - c["put_wall"], 1),
            "high_respected_call_wall": hi <= c["call_wall"] + tol, "low_respected_put_wall": lo >= c["put_wall"] - tol, "close_vs_max_pain": round(cl - c["max_pain"], 1),
            "close_between_walls": c["put_wall"] <= cl <= c["call_wall"], "range_between_walls": c["put_wall"] - tol <= lo and hi <= c["call_wall"] + tol}
