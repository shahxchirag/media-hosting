"""Fetch daily (2y) and weekly (5y) OHLCV for a Yahoo ticker -> data/<ticker>.json"""
import json, sys, datetime as dt, urllib.request
from pathlib import Path
def get(ticker, rng, interval):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker}?range={rng}&interval={interval}"
    r = json.load(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]
    q = r["indicators"]["quote"][0]; out = []
    for i, t in enumerate(r["timestamp"]):
        if q["close"][i] is None: continue
        out.append([dt.datetime.fromtimestamp(t + 19800, dt.UTC).strftime("%Y-%m-%d"), q["open"][i], q["high"][i], q["low"][i], q["close"][i], q["volume"][i]])
    return out, r["meta"]
if __name__ == "__main__":
    ticker = sys.argv[1]; Path("data").mkdir(exist_ok=True)
    d, meta = get(ticker, "2y", "1d"); w, _ = get(ticker, "5y", "1wk")
    json.dump({"ticker": ticker, "daily": d, "weekly": w, "meta": {k: meta.get(k) for k in ("symbol", "currency", "fiftyTwoWeekHigh", "fiftyTwoWeekLow")}}, open(f"data/{ticker}.json", "w"))
    print(ticker, len(d), "daily", len(w), "weekly", d[-1][0])
