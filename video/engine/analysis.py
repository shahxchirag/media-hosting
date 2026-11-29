"""Facts for narration. Pure numbers computed from candles; no opinions."""
from analyze import swings, zones, summarize
def intraday_facts(rows, prev_close, prev_day):
    """rows: 5m bars [dt,o,h,l,c,v] for one session (09:15..15:25). prev_day: [date,o,h,l,c,v]."""
    rows = [r for r in rows if r[0][11:16] < "15:30"]; o = rows[0][1]; c = rows[-1][4]; hi = max(r[2] for r in rows); lo = min(r[3] for r in rows)
    ti = lambda p: next(r[0][11:16] for r in rows if (r[2] == hi if p == "H" else r[3] == lo))
    orb = rows[:3]; first_hr = rows[:12]
    def phase(a, b):
        seg = [r for r in rows if a <= r[0][11:16] < b]; return {"from": seg[0][1], "to": seg[-1][4], "chg": round(seg[-1][4] - seg[0][1], 1), "hi": max(r[2] for r in seg), "lo": min(r[3] for r in seg)}
    ph = {"morning": phase("09:15", "11:30"), "midday": phase("11:30", "13:30"), "afternoon": phase("13:30", "15:30")}
    biggest = max(rows, key=lambda r: r[2] - r[3]); broke_prev_low = next((r[0][11:16] for r in rows if r[3] < prev_day[3]), None); broke_prev_high = next((r[0][11:16] for r in rows if r[2] > prev_day[2]), None)
    return {"date": rows[0][0][:10], "prev_close": prev_close, "open": o, "gap": round(o - prev_close, 1), "gap_pct": round((o / prev_close - 1) * 100, 2), "high": hi, "low": lo, "high_time": ti("H"), "low_time": ti("L"), "close": c,
            "chg": round(c - prev_close, 1), "chg_pct": round((c / prev_close - 1) * 100, 2), "range": round(hi - lo, 1), "close_in_range_pct": round((c - lo) / (hi - lo) * 100),
            "orb_high": max(r[2] for r in orb), "orb_low": min(r[3] for r in orb), "first_hr_high": max(r[2] for r in first_hr), "first_hr_low": min(r[3] for r in first_hr), "phases": ph,
            "biggest_candle": {"time": biggest[0][11:16], "range": round(biggest[2] - biggest[3], 1)}, "prev_day": {"high": prev_day[2], "low": prev_day[3], "close": prev_day[4]},
            "broke_prev_low_at": broke_prev_low, "broke_prev_high_at": broke_prev_high, "bars": rows}
def daily_facts(rows):
    return summarize(rows[-160:], 5, (20, 50, 100))
