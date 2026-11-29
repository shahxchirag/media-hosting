"""Pick tracker. data/tracker.json (gitignored for now). Every pick is kept: winners AND losers; nothing is ever deleted or edited.
  python tracker.py add            # record today's screener picks
  python tracker.py update         # refresh prices, outcomes
  python tracker.py report         # honest summary
Later: commit this file (or write it from GitHub Actions) so history is versioned."""
import json, sys, datetime as dt
from pathlib import Path
from screenlib import load_universe, screen, load_daily
F = Path(__file__).parent / "data" / "tracker.json"
def load(): return json.load(open(F)) if F.exists() else {"picks": []}
def save(d): json.dump(d, open(F, "w"), indent=1)
def add_picks(picks, source="live", screener="breakout_volume"):
    d = load(); have = {(p["sym"], p["flagged_on"]) for p in d["picks"]}
    for r in picks:
        if (r["sym"], r["date"]) in have: continue
        d["picks"].append({"sym": r["sym"], "flagged_on": r["date"], "entry": r["close"], "level": r["h20"], "stop": r["stop"], "kind": r["kind"], "screener": screener, "source": source, "status": "Open"})
    save(d); return d
def update(target=5.0, horizon=20):
    d = load()
    for p in d["picks"]:
        rows = load_daily(p["sym"]); 
        if not rows: continue
        i = next((k for k, r in enumerate(rows) if r[0] == p["flagged_on"]), None)
        if i is None: continue
        p["now"] = round(rows[-1][4], 2); p["ret"] = round((rows[-1][4] / p["entry"] - 1) * 100, 1); p["status"] = "Open"
        for r in rows[i+1:i+1+horizon]:
            if r[4] <= p["stop"]: p["status"] = "Stopped"; break
            if r[4] >= p["entry"] * (1 + target / 100): p["status"] = "Worked"; break
    save(d); return d
if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "report"
    if cmd == "add": add_picks(screen(load_universe())); print("added")
    if cmd == "update": update(); print("updated")
    d = load(); n = len(d["picks"]); print(n, "picks;", {s: sum(p["status"] == s for p in d["picks"]) for s in ("Worked", "Stopped", "Open")})
