"""Market data via Yahoo Finance (public chart endpoint). Any ticker: daily (2y), weekly (5y), optional 5m (last session)."""
import json, datetime as dt, urllib.request
from pathlib import Path
DATA = Path(__file__).parent / "data"; DATA.mkdir(exist_ok=True)
def _safe(t): return t.replace("^", "_").replace("&", "and").replace("/", "_")
def _ist_now(): return dt.datetime.now(dt.UTC) + dt.timedelta(hours=5, minutes=30)
def drop_incomplete(rows, intraday=False):
    """Never analyze a session that is still trading: drop today's bars if IST time is before 15:45 (Indian markets close 15:30)."""
    now = _ist_now()
    if now.strftime("%H:%M") >= "15:45" or not rows: return rows
    today = now.strftime("%Y-%m-%d"); return [r for r in rows if r[0][:10] != today]
def fetch_rows(ticker, rng, interval, intraday=False, complete=True):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(ticker)}?range={rng}&interval={interval}"
    r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]; fmt = "%Y-%m-%dT%H:%M" if intraday else "%Y-%m-%d"; out = []
    for i, t in enumerate(r["timestamp"]):
        if q["close"][i] is None: continue
        out.append([dt.datetime.fromtimestamp(t + 19800, dt.UTC).strftime(fmt), q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i] or 0])
    # only Indian tickers are cut at today's IST session; other markets keep their own last bar
    if complete and (ticker.endswith(".NS") or ticker.startswith("^NSE") or ticker.startswith("^CNX") or ticker == "^INDIAVIX"): out = drop_incomplete(out, intraday)
    return out, r["meta"]
import urllib.parse
def dedupe_weekly(w):
    out = []
    for r in w:
        if out and (dt.date.fromisoformat(r[0]) - dt.date.fromisoformat(out[-1][0])).days < 6: continue
        out.append(r)
    return out
import time
def fresh(f, hours=3): return f.exists() and (time.time() - f.stat().st_mtime) < hours * 3600
def load_symbol(ticker, intraday=False, refresh=False):
    f = DATA / f"{_safe(ticker)}.json"
    if fresh(f) and not refresh: d = json.load(open(f))
    else:
        daily, meta = fetch_rows(ticker, "2y", "1d"); weekly, _ = fetch_rows(ticker, "5y", "1wk")
        d = {"ticker": ticker, "daily": daily, "weekly": dedupe_weekly(weekly), "meta": {k: meta.get(k) for k in ("symbol", "currency", "fiftyTwoWeekHigh", "fiftyTwoWeekLow")}}; json.dump(d, open(f, "w"))
    if intraday:
        f5 = DATA / f"{_safe(ticker)}_5m.json"
        if fresh(f5) and not refresh: d["intraday_all"] = json.load(open(f5))
        else: rows, _ = fetch_rows(ticker, "5d", "5m", intraday=True); json.dump(rows, open(f5, "w")); d["intraday_all"] = rows
        last = d["intraday_all"][-1][0][:10]; d["intraday"] = [r for r in d["intraday_all"] if r[0][:10] == last]
        prev = [r for r in d["intraday_all"] if r[0][:10] < last]; d["prev_close"] = prev[-1][4] if prev else d["daily"][-2][4]
    return d
if __name__ == "__main__":
    import sys
    d = load_symbol(sys.argv[1], intraday=len(sys.argv) > 2, refresh=True)
    print(sys.argv[1], len(d["daily"]), "daily", len(d["weekly"]), "weekly", d["daily"][-1][0], ("| 5m bars " + str(len(d["intraday"])) + " " + d["intraday"][0][0] + " -> " + d["intraday"][-1][0]) if "intraday" in d else "")
