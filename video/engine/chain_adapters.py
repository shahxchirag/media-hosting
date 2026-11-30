"""Turn the option-chain CSV that NSE lets you download from its option-chain page (manual 'Download (.csv)') into the engine's normalized JSON.
   python chain_adapters.py nse_csv <file.csv> <SYMBOL> <spot> <expiry YYYY-MM-DD> <asof YYYY-MM-DD>   -> data/chain/<SYMBOL>.json
No scraping: you download the file in your browser; the engine only reads it. Column order follows NSE's layout: CALLS (OI, CHNG IN OI, VOLUME, IV, LTP, ...) | STRIKE | PUTS (... LTP, IV, VOLUME, CHNG IN OI, OI)."""
import csv, json, sys, re
from pathlib import Path
def _num(x):
    x = re.sub(r"[,\s\"]", "", str(x)); return 0.0 if x in ("", "-", "--") else float(x)
def from_nse_csv(path, symbol, spot, expiry, asof, name=None):
    rows = list(csv.reader(open(path, encoding="utf-8-sig"))); hi = next(i for i, r in enumerate(rows) if any(c.strip().upper() == "STRIKE" for c in r))
    head = [c.strip().upper() for c in rows[hi]]; k = head.index("STRIKE"); out = []
    for r in rows[hi + 1:]:
        if len(r) <= k or not re.sub(r"[,\s\"]", "", r[k]).replace(".", "").isdigit(): continue
        L, R = r[:k], r[k + 1:]; lh, rh = head[:k], head[k + 1:]
        g = lambda side, hd, key, last=False: _num(side[[i for i, h in enumerate(hd) if h.startswith(key)][-1 if last else 0]]) if any(h.startswith(key) for h in hd) else 0.0
        out.append({"strike": _num(r[k]), "call_oi": g(L, lh, "OI"), "call_chg": g(L, lh, "CHNG IN OI"), "call_ltp": g(L, lh, "LTP"), "put_oi": g(R, rh, "OI", True), "put_chg": g(R, rh, "CHNG IN OI"), "put_ltp": g(R, rh, "LTP")})
    return {"symbol": symbol, "name": name or symbol, "expiry": expiry, "spot": float(spot), "asof": asof, "sample": False, "source": "NSE option chain CSV (manual download)", "rows": out}
if __name__ == "__main__":
    if sys.argv[1] == "nse_csv":
        c = from_nse_csv(*sys.argv[2:7]); p = Path(__file__).parent / "data" / "chain" / f"{c['symbol']}.json"; p.parent.mkdir(parents=True, exist_ok=True); json.dump(c, open(p, "w")); print("wrote", p, len(c["rows"]), "strikes")
