"""Sector ranking + global cues, with honest alignment (US cue = previous US session; Asia/commodities/FX = same day) and 60-day correlations."""
import math
from concurrent.futures import ThreadPoolExecutor
from datalib import load_symbol, fetch_rows, DATA, _safe, fresh
import json
SECTORS = {"Bank": "^NSEBANK", "IT": "^CNXIT", "Pharma": "^CNXPHARMA", "Auto": "^CNXAUTO", "FMCG": "^CNXFMCG", "Metal": "^CNXMETAL", "Energy": "^CNXENERGY", "Realty": "^CNXREALTY", "PSU Bank": "^CNXPSUBANK", "Infra": "^CNXINFRA"}
CUES = {"S&P 500": ("^GSPC", "us"), "Nasdaq": ("^IXIC", "us"), "US 10Y yield": ("^TNX", "us"), "Dollar index": ("DX-Y.NYB", "same"), "Brent": ("BZ=F", "same"), "Gold": ("GC=F", "same"), "Copper": ("HG=F", "same"), "USD/INR": ("USDINR=X", "same"), "Nikkei": ("^N225", "same"), "Hang Seng": ("^HSI", "same"), "India VIX": ("^INDIAVIX", "same")}
# sector -> [(cue, mechanism_say, mechanism_cap)]
LINKS = {
 "IT": [("Nasdaq", "IT की कमाई US clients से आती है", "IT ki kamaai US clients se aati hai"), ("USD/INR", "कमज़ोर rupee से IT का margin बढ़ता है", "Kamzor rupee se IT ka margin badhta hai")],
 "Pharma": [("USD/INR", "pharma की कमाई export से, कमज़ोर rupee मदद करता है", "Pharma ki kamaai export se, kamzor rupee madad karta hai"), ("S&P 500", "यह defensive sector है, risk-on में पैसा निकलता है", "Yeh defensive sector hai, risk-on mein paisa nikalta hai")],
 "Metal": [("Copper", "metal prices सीधे कमाई तय करती हैं", "Metal prices seedhe kamaai tay karti hain"), ("Dollar index", "मज़बूत dollar commodities पर दबाव डालता है", "Mazboot dollar commodities par dabaav daalta hai")],
 "Energy": [("Brent", "crude की कीमत energy की कमाई पर असर डालती है", "Crude ki keemat energy ki kamaai par asar daalti hai")],
 "Auto": [("Brent", "fuel महंगा तो demand और cost पर दबाव", "Fuel mehenga toh demand aur cost par dabaav")],
 "FMCG": [("India VIX", "डर बढ़े तो पैसा defensive FMCG में आता है", "Darr badhe toh paisa defensive FMCG mein aata hai"), ("Brent", "crude महंगा तो packaging और transport cost बढ़ता है", "Crude mehenga toh packaging aur transport cost badhta hai")],
 "Bank": [("US 10Y yield", "US yields ऊपर तो foreign पैसा बाहर जाता है", "US yields upar toh foreign paisa bahar jaata hai"), ("India VIX", "volatility कम हो तो banks में खरीदारी आसान", "Volatility kam ho toh banks mein kharidaari aasan")],
 "PSU Bank": [("US 10Y yield", "US yields ऊपर तो foreign पैसा बाहर जाता है", "US yields upar toh foreign paisa bahar jaata hai"), ("India VIX", "volatility घटे तो risk लेना आसान", "Volatility ghate toh risk lena aasan")],
 "Realty": [("US 10Y yield", "rates ऊपर तो कर्ज़ वाले sectors पर दबाव", "Rates upar toh karz wale sectors par dabaav"), ("India VIX", "risk appetite बढ़े तो realty चलती है", "Risk appetite badhe toh realty chalti hai")],
 "Infra": [("Copper", "copper जैसी input costs margin पर असर डालती हैं", "Copper jaisi input costs margin par asar daalti hain"), ("India VIX", "risk appetite बढ़े तो infra में पैसा आता है", "Risk appetite badhe toh infra mein paisa aata hai")],
}
def _daily(t):
    f = DATA / f"{_safe(t)}_d6.json"
    if fresh(f): return json.load(open(f))
    try: r, _ = fetch_rows(t, "1y", "1d"); json.dump(r, open(f, "w")); return r
    except Exception: return None
def load_all():
    items = {**{k: v for k, v in SECTORS.items()}, **{k: v[0] for k, v in CUES.items()}}
    with ThreadPoolExecutor(8) as ex: res = dict(zip(items, ex.map(_daily, items.values())))
    return {k: v for k, v in res.items() if v and len(v) > 70}
def _ret(rows, i): return rows[i][4] / rows[i-1][4] - 1
def cue_index(rows, d, kind):
    """index in cue rows used for Indian date d: previous US session for 'us', same date (or latest before) otherwise."""
    idx = None
    for i, r in enumerate(rows):
        if (r[0] < d if kind == "us" else r[0] <= d): idx = i
        else: break
    return idx
def cue_move(rows, d, kind):
    i = cue_index(rows, d, kind)
    return (None, None) if i is None or i < 1 else (round(_ret(rows, i) * 100, 2), rows[i][0])
def corr(srows, crows, kind, n=60):
    xs, ys = [], []
    for i in range(max(1, len(srows) - n), len(srows)):
        j = cue_index(crows, srows[i][0], kind)
        if j is None or j < 1: continue
        xs.append(_ret(srows, i)); ys.append(_ret(crows, j))
    if len(xs) < 30: return None
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys); sx = math.sqrt(sum((x - mx) ** 2 for x in xs)); sy = math.sqrt(sum((y - my) ** 2 for y in ys))
    return round(sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sx * sy), 2) if sx and sy else None
def sector_facts(D, data):
    out = []
    for name in SECTORS:
        rows = data.get(name)
        if not rows: continue
        i = next((k for k, r in enumerate(rows) if r[0] == D), None)
        if i is None or i < 25: continue
        C = [r[4] for r in rows[:i+1]]; sma20 = sum(C[-20:]) / 20; links = []
        for cue, say, cap in LINKS.get(name, []):
            if cue not in data: continue
            mv, dt_ = cue_move(data[cue], D, CUES[cue][1]); c = corr(rows[:i+1], data[cue], CUES[cue][1])
            links.append({"cue": cue, "move": mv, "date": dt_, "corr": c, "say": say, "cap": cap})
        out.append({"name": name, "ticker": SECTORS[name], "chg": round(_ret(rows, i) * 100, 2), "chg5": round((C[-1] / C[-6] - 1) * 100, 2), "close": C[-1], "vs20": round((C[-1] / sma20 - 1) * 100, 2), "links": links})
    return sorted(out, key=lambda s: -s["chg"])
def cue_table(D, data):
    t = []
    for name, (tk, kind) in CUES.items():
        if name not in data: continue
        mv, dt_ = cue_move(data[name], D, kind)
        if mv is not None: t.append({"name": name, "chg": mv, "date": dt_})
    return t
if __name__ == "__main__":
    D = "2026-11-27"; data = load_all(); print(len(data), "series"); sf = sector_facts(D, data)
    for s in sf: print(f"{s['name']:9s} {s['chg']:+.2f}%  5d {s['chg5']:+.2f}%  vs20DMA {s['vs20']:+.2f}%", [(l['cue'], l['move'], l['corr']) for l in s['links']])
    print(cue_table(D, data))
