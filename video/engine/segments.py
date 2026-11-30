"""segments.py: stock-segment fallbacks + 'Market Secret of the Day' (rules adapted from the user's design).
Python decides the structure; an LLM (optional) only explains/proposes a topic. Without an LLM the starter bank in lessons_bank.py is used."""
import json
from datetime import date
from difflib import SequenceMatcher
from pathlib import Path
from lessons_bank import LESSONS
LOG_FILE = Path(__file__).parent / "data" / "topic_log.json"
CATEGORIES = ["market_structure", "derivatives", "macro", "history", "psychology"]
CATEGORY_COOLDOWN_DAYS = 10
DUPLICATE_RATIO = 0.6
VARIANTS = {
    "research_picks": {"title": "Stocks on our radar"},
    "crash_day": {"title": "What broke and what held", "concepts": ["relative strength", "dip vs breakdown (volume + close below support)"]},
    "rally_day": {"title": "Breakouts and stretched leaders", "concepts": ["breakout confirmation by volume", "overbought signals and why chasing is risky"]},
    "hybrid": {"title": "One stock and one idea"},
    "concept_day": {"title": "Concept of the day", "concepts": ["gap fills", "volatility and ATR", "how India VIX works", "support turning into resistance"]},
}
def pick_stock_segment(nifty_pct, breadth_ratio, n_candidates):
    if nifty_pct <= -2 or breadth_ratio < 0.3: return "crash_day"
    if nifty_pct >= 2 or breadth_ratio > 3: return "rally_day"
    if n_candidates >= 2: return "research_picks"
    if n_candidates == 1: return "hybrid"
    return "concept_day"
TRIGGERS = {
    "expiry_day": ("derivatives", "how expiry day settlement and option decay make prices behave oddly"),
    "circuit_hit": ("market_structure", "how circuit limits work, who sets them and when they change"),
    "index_rebalance": ("market_structure", "how index rebalancing forces funds to buy and sell at the close"),
    "big_ipo_listing": ("market_structure", "how an IPO listing price is discovered in the pre-open session"),
    "rbi_policy": ("macro", "how a repo rate decision travels into stock prices"),
    "vix_spike": ("derivatives", "what India VIX measures and how it is calculated"),
    "asm_gsm_update": ("market_structure", "why stocks enter ASM or GSM surveillance lists"),
    "fii_heavy_flow": ("macro", "who FIIs are and how their flows move the market"),
    "muhurat_day": ("history", "why muhurat trading exists and how that session works"),
}
TRIGGER_PRIORITY = list(TRIGGERS)
BANK_BY_TRIGGER = {l["trigger"]: l for l in LESSONS if l.get("trigger")}
PROMPT = """You are writing the "Market Secret of the Day" for an Indian market education channel (Hindi with English terms).
Category: {category}
Hint (may be empty): {hint}
Already covered recently (do not repeat or paraphrase): {avoid}
Today's context from our data: {context}

Rules:
- Explain HOW something works or WHY it happens. Never say what to buy, sell, hold or any target or tip.
- It should be something most retail traders have never been told. No generic basics.
- 150 to 250 words of narration, simple Hinglish, one concrete example with numbers taken only from the context above.
- Choose ONE visual from: timeline, flow_diagram, bar_comparison, worked_example.
- End with one sentence: "Yeh sirf educational jaankari hai, investment advice nahi."
Return strict JSON: {{"title": "...", "narration": "...", "visual": "...", "visual_data": {{}}}}"""
def load_log(): return json.loads(LOG_FILE.read_text()) if LOG_FILE.exists() else []
def save_log(log): LOG_FILE.parent.mkdir(exist_ok=True); LOG_FILE.write_text(json.dumps(log, indent=2, ensure_ascii=False))
def is_duplicate(title, log):
    t = title.lower().strip(); return any(SequenceMatcher(None, t, e["title"].lower()).ratio() >= DUPLICATE_RATIO for e in log)
def compute_flags(today, ctx, extra=()):
    """Flags computable from our own data; the rest come from config ('flags': [...])."""
    f = set(extra)
    if today.weekday() == 1: f.add("expiry_day")                       # NSE weekly index expiry falls on Tuesday (override via config if it changes)
    v = ctx.get("vix")
    if v and (v["chg"] >= 10 or v["close"] >= 20): f.add("vix_spike")
    return f
def pick_secret_plan(today, flags, log):
    recent = [e for e in log if (today - date.fromisoformat(e["date"])).days < CATEGORY_COOLDOWN_DAYS]; blocked = {e["category"] for e in recent}
    for flag in TRIGGER_PRIORITY:
        if flag in flags:
            cat, hint = TRIGGERS[flag]
            if cat not in blocked or not any(e.get("hint") == hint for e in log): return {"mode": "news", "category": cat, "hint": hint, "flag": flag}
    last60 = [e for e in log if (today - date.fromisoformat(e["date"])).days <= 60]
    def score(c): used = [e["date"] for e in last60 if e["category"] == c]; return (len(used), max(used) if used else "0000-00-00")
    open_cats = [c for c in CATEGORIES if c not in blocked] or CATEGORIES
    return {"mode": "fallback", "category": min(open_cats, key=score), "hint": ""}
def _fmt(lesson, ctx):
    """fill {placeholders} in a bank lesson from the day's context"""
    v = {k: ctx[k] for k in ("vix", "daily", "pts", "nifty") if k in ctx}
    out = json.loads(json.dumps(lesson, ensure_ascii=False))
    for s in out["steps"]:
        for k in ("title", "sub", "say", "cap"):
            if s.get(k):
                try: s[k] = s[k].format(**v)
                except (KeyError, IndexError): pass
    return out
def _from_bank(plan, today, flags, context, log):
    used_ids = {e.get("id") for e in log}; cands = []
    if plan["mode"] == "news" and plan.get("flag") in BANK_BY_TRIGGER: cands.append(BANK_BY_TRIGGER[plan["flag"]])
    cats = [plan["category"]] + [c for c in CATEGORIES if c != plan["category"]]
    for c in cats: cands += [l for l in LESSONS if l["category"] == c and not l.get("trigger")] + [l for l in LESSONS if l["category"] == c and l.get("trigger")]
    for l in cands:
        if l["id"] in used_ids or is_duplicate(l["title"], log): continue
        if any(n not in context for n in l.get("needs", [])): continue
        return l
    return None
def make_secret(llm, today, flags, context, log, retries=3, record=False):
    """Returns a lesson dict or None (skip rather than repeat). record=True appends to the topic log."""
    plan = pick_secret_plan(today, flags, log); avoid = [e["title"] for e in log[-30:]]
    if llm is not None:
        for _ in range(retries):
            out = json.loads(llm(PROMPT.format(category=plan["category"], hint=plan["hint"], avoid=avoid, context=context)))
            if not is_duplicate(out["title"], log):
                if record: log.append({"date": today.isoformat(), "category": plan["category"], "title": out["title"], "mode": plan["mode"], "hint": plan["hint"]}); save_log(log)
                return {**out, "category": plan["category"], "mode": plan["mode"], "source": "llm"}
            avoid.append(out["title"])
        return None
    l = _from_bank(plan, today, flags, context, log)
    if not l: return None
    lf = _fmt(l, context); mode = plan["mode"] if (plan["mode"] == "news" and l.get("trigger") == plan.get("flag")) else "fallback"
    if record: log.append({"date": today.isoformat(), "category": l["category"], "title": l["title"], "mode": mode, "hint": plan.get("hint", ""), "id": l["id"]}); save_log(log)
    return {**lf, "mode": mode, "source": "bank"}
