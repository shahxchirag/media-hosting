"""daily config (modules) -> full episode JSON (beats + data). python expand.py ../episodes/daily-2026-11-27.json
Modules: intro, nifty_wrap, nifty_options, macro, screener, track_record, outro. Narration is data-driven; persona lines come from persona/<name>.json."""
import json, random, sys, datetime as dt
from pathlib import Path
from datalib import load_symbol
from analysis import intraday_facts, daily_facts
from analyze import swings, zones
import chainlib, screenlib, tracker, globalcues, segments
HERE = Path(__file__).parent
n0 = lambda x: f"{x:,.0f}"; sp = lambda x: str(int(round(x)))
NAMES = {"NIFTY": "Nifty", "BANKNIFTY": "Bank Nifty"}
LESSONS = {
 "rotation": ("Sector rotation", "Paisa gayab nahi hota, ek sector se doosre mein ghoomta hai. Jab Nifty girta hai, kuch sectors tikte hain."),
 "correlation": ("Correlation != cause", "Do cheezein saath chalein toh woh wajah nahi hoti. Link kamzor ho toh use akeli wajah mat maniye."),
 "opening_range": ("Opening range", "Pehle 15 minute ka high/low din ka pehla battlefield hai. Din ka high yahin ban jaye, toh subah ke buyers trap ho sakte hain."),
 "close_location": ("Where the day closed", "Close day ki range ke upar ho toh buyers ka control, neeche ho toh sellers ka. Close low ke paas matlab kal bhi dabaav ho sakta hai."),
 "prev_day_low": ("Prev day high/low", "Pichhle din ka low tootna sirf ek line nahi, wahan stop-loss bhi trigger hote hain. Isliye move tez ho jata hai."),
 "oi_basics": ("OI basics", "OI = kitne contracts khule hain. Call writer maanta hai bhaav upar nahi jayega, put writer maanta hai neeche nahi jayega."),
 "pcr": ("PCR", "PCR = put OI ÷ call OI. Ek signal hai, prediction nahi. Extremes zyada maayne rakhte hain."),
 "walls": ("OI walls", "Sabse zyada call OI = ceiling, sabse zyada put OI = floor. Walls map hain, entry signal nahi."),
 "oi_change": ("OI change", "Naya OI batata hai ki aaj ke traders lines kahaan kheench rahe hain. Total OI purani kahaani hai."),
 "max_pain": ("Max pain", "Woh strike jahan option buyers ka nuksaan sabse zyada. Expiry ke paas bhaav kabhi kabhi wahan kheenchta hai, hamesha nahi."),
 "price_oi": ("Price + OI together", "Price up + OI up = long buildup. Price down + OI up = short buildup. Price up + OI down = short covering. Price down + OI down = long unwinding."),
 "breakout": ("Breakout needs volume", "Resistance ke upar close tab matter karta hai jab volume average se zyada ho. Kam volume ka breakout aksar fail hota hai."),
 "near": ("Coiled near a level", "Level ke bilkul neeche volume ke saath tikna matlab pressure ban raha hai. Confirmation = level ke upar daily close."),
}
class Builder:
    def __init__(s, persona, seed): s.B = []; s.P = persona; s.rnd = random.Random(seed); s.n = 0; s.lessons_used = []
    def id(s, p): s.n += 1; return f"{p}{s.n:02d}"
    def beat(s, say, cap, p="b", **kw): b = {"id": s.id(p), "say": say, "caption": cap}; b.update({k: v for k, v in kw.items() if v is not None}); s.B.append(b); return b
    def persona(s, key, p="p", **fmt):
        l = s.rnd.choice(s.P[key]); say, cap = l["say"].format(**fmt), l["cap"].format(**fmt); return s.beat(say, cap, p)
    @staticmethod
    def L(key, at=0.4): t, x = LESSONS[key]; return {"do": "lesson", "title": t, "text": x, "at": at}
def hl(price, label, color, at, dashed=True, side="left", id=None): return {"do": "hline", "price": round(price, 1), "color": color, "dashed": dashed, "label": label, "labelSide": side, "at": at, **({"id": id} if id else {})}

# ------------------------------------------------------------------ modules
def mod_intro(b, cfg, ctx):
    b.persona("intro_hook"); b.persona("roast_freebies"); b.persona("promise")
def mod_nifty(b, cfg, ctx):
    sym = cfg.get("symbol", "NIFTY"); d = ctx["data"][sym]; f = ctx["nifty_facts"]; rows = d["daily"]; df = daily_facts(rows); last = df["last"]; sma = df["sma"]
    H30 = max(r[2] for r in rows[-31:-1]); L30 = min(r[3] for r in rows[-31:-1]); pos = round((last["close"] - L30) / (H30 - L30) * 100); up = last["chg_pct"] > 0
    ids = []
    x = b.beat(f"सबसे पहले Nifty का daily chart. आज Nifty {sp(last['close'])} पर बंद हुआ, यानी {abs(last['chg_pct'])} percent {'ऊपर' if up else 'नीचे'}. और यह अपने 20 DMA {sp(sma[20])} के {'ऊपर' if last['close'] > sma[20] else 'नीचे'} है",
      f"Sabse pehle Nifty ka daily chart. Aaj Nifty {n0(last['close'])} par band hua, yaani {abs(last['chg_pct'])} percent {'upar' if up else 'neeche'}. Aur yeh apne 20 DMA {n0(sma[20])} ke {'upar' if last['close'] > sma[20] else 'neeche'} hai.",
      "n", symbol=sym, tf="1D", actions=[{"do": "indicator", "periods": [20, 50], "colors": ["#2962ff", "#ff9800"], "at": 1.6, "id": "nm", "until": "__after_nifty__"}, {"do": "hover", "pos": ["last", "C"], "dur": 2, "at": 4.2}]); ids.append(x["id"])
    x = b.beat(f"पिछले 30 sessions की range {sp(L30)} से {sp(H30)} है. आज का भाव इस range के {pos} percent पर है. यानी {'ऊपरी' if pos > 66 else 'निचले' if pos < 34 else 'बीच के'} हिस्से में",
      f"Pichhle 30 sessions ki range {n0(L30)} se {n0(H30)} hai. Aaj ka bhaav is range ke {pos} percent par hai. Yaani {'upari' if pos > 66 else 'nichle' if pos < 34 else 'beech ke'} hisse mein.",
      "n", actions=[hl(H30, f"30-day high {n0(H30)}", "red", 1.8, id="n_h30", ), hl(L30, f"30-day low {n0(L30)}", "green", 3.6, id="n_l30")]); 
    for a in x["actions"]: a["until"] = "__after_nifty__"
    # ---- 5-minute session
    gap_dir = "gap down" if f["gap"] < 0 else "gap up"; first_dt = f["bars"][0][0]
    x = b.beat(f"अब अंदर चलते हैं, 5 minute chart पर. कल का close {sp(f['prev_close'])}, आज open {sp(f['open'])}, यानी {abs(round(f['gap']))} points का {gap_dir}",
      f"Ab andar chalte hain, 5 minute chart par. Kal ka close {n0(f['prev_close'])}, aaj open {n0(f['open'])}, yaani {abs(round(f['gap']))} points ka {gap_dir}.",
      "n", tf="5m", actions=[hl(f["prev_close"], f"Prev close {n0(f['prev_close'])}", "gray", 1.8, id="n_pc"), {"do": "hover", "pos": [first_dt, "C"], "dur": 2, "at": 4.0}])
    x["actions"][0]["until"] = "__after_nifty__"
    hi_dt = next(r[0] for r in f["bars"] if r[2] == f["high"]); lo_dt = next(r[0] for r in f["bars"] if r[3] == f["low"]); early_high = f["high_time"] <= "09:45"
    third_dt = f["bars"][2][0]
    acts = [{"do": "zone", "id": "n_orb", "from": first_dt, "to": third_dt, "top": round(f["orb_high"], 1), "bottom": round(f["orb_low"], 1), "color": "blue", "fill": .18, "label": "ORB", "dy": -14, "dur": 1.0, "at": 1.8, "until": "__after_nifty__"},
            {"do": "text", "id": "n_dh", "pos": [hi_dt, "H"], "text": f"Day high {n0(f['high'])} ({f['high_time']})", "dy": -22, "dx": 12, "side": "right", "color": "red", "at": 4.0, "until": "__after_nifty__"}, b.L("opening_range", 0.5)]
    tail = "दिन का high सुबह ही बन गया, यानी सुबह के खरीदार फँस गए" if early_high else f"दिन का high {f['high_time']} पर बना"
    tailc = "Din ka high subah hi ban gaya, yaani subah ke kharidaar phans gaye" if early_high else f"Din ka high {f['high_time']} par bana"
    b.beat(f"पहले 15 minute में भाव {sp(f['orb_low'])} से {sp(f['orb_high'])} के बीच रहा. और {tail}", f"Pehle 15 minute mein bhaav {n0(f['orb_low'])} se {n0(f['orb_high'])} ke beech raha. Aur {tailc}.", "n", actions=acts)
    if f["broke_prev_low_at"]:
        brk = next(r[0] for r in f["bars"] if r[0][11:16] == f["broke_prev_low_at"])
        b.beat(f"फिर {f['broke_prev_low_at']} के आसपास कल का low {sp(f['prev_day']['low'])} टूट गया. जब पिछले दिन का low टूटता है, तो नए sellers भी आते हैं और stop-loss भी चलते हैं",
          f"Phir {f['broke_prev_low_at']} ke aaspaas kal ka low {n0(f['prev_day']['low'])} toot gaya. Jab pichhle din ka low tootta hai, toh naye sellers bhi aate hain aur stop-loss bhi chalte hain.", "n",
          actions=[{**hl(f["prev_day"]["low"], f"Prev day low {n0(f['prev_day']['low'])}", "orange", 1.8, id="n_pdl"), "until": "__after_nifty__"}, {"do": "text", "id": "n_brk", "pos": [brk, "L"], "text": f"Broke prev low {f['broke_prev_low_at']}", "dy": 30, "side": "center", "color": "orange", "at": 3.8, "until": "__after_nifty__"}, b.L("prev_day_low", 0.5)])
    ph = f["phases"]
    b.beat(f"दोपहर में भाव {sp(ph['midday']['lo'])} से {sp(ph['midday']['hi'])} के बीच घूमता रहा, और आखिरी घंटे में नया low {sp(f['low'])} {f['low_time']} पर बना",
      f"Dopahar mein bhaav {n0(ph['midday']['lo'])} se {n0(ph['midday']['hi'])} ke beech ghoomta raha, aur aakhri ghante mein naya low {n0(f['low'])} {f['low_time']} par bana.", "n",
      actions=[{"do": "measure", "id": "n_meas", "p1": [hi_dt, "H"], "p2": [lo_dt, "L"], "color": "red", "dur": 1.6, "at": 1.8, "nobars": True, "until": "__after_nifty__"}, {"do": "text", "id": "n_dl", "pos": [lo_dt, "L"], "text": f"Day low {n0(f['low'])} ({f['low_time']})", "dy": 26, "side": "center", "color": "green", "at": 4.2, "until": "__after_nifty__"}])
    cp = f["close_in_range_pct"]; verdict = ("high के पास, यानी buyers का control", "high ke paas, yaani buyers ka control") if cp >= 70 else (("low के पास, यानी sellers का control", "low ke paas, yaani sellers ka control") if cp <= 30 else ("बीच में, यानी कोई साफ control नहीं", "beech mein, yaani koi saaf control nahi"))
    b.beat(f"आज Nifty दिन की range के {cp} percent पर बंद हुआ, {verdict[0]}. close कहाँ हुआ, यह दिन का असली फैसला बताता है", f"Aaj Nifty din ki range ke {cp} percent par band hua, {verdict[1]}. Close kahaan hua, yeh din ka asli faisla batata hai.", "n", actions=[b.L("close_location", 0.5)])
    b.persona("emotions")
    return ids
def mod_options(b, cfg, ctx):
    sym = cfg.get("symbol", "NIFTY"); nm = NAMES.get(sym, sym); page = "chain" if sym == ctx["first_chain"] else f"chain:{sym}"; first = sym == ctx["first_chain"]; f = ctx["facts"][sym]; c = ctx["chains"][sym]; cor = chainlib.correlate(c, f); (b.persona("to_options") if first else None); exp_d = dt.date.fromisoformat(c["expiry"]) if c.get("expiry") else None; exp_t = (str(exp_d.day) + " " + exp_d.strftime("%B")) if exp_d else "weekly"
    ids = {}
    if first:
        b.beat(f"यह {nm} की option chain है, expiry {exp_t}. OI यानी open interest, कितने contracts अभी खुले हैं. ज़्यादातर बड़े players option बेचते हैं, यानी writers. call writer मानता है भाव ऊपर नहीं जाएगा, और put writer मानता है भाव नीचे नहीं जाएगा",
          f"Yeh {nm} ki option chain hai, expiry {exp_t}. OI yaani open interest, kitne contracts abhi khule hain. Zyadatar bade players option bechte hain, yaani writers. Call writer maanta hai bhaav upar nahi jayega, aur put writer maanta hai bhaav neeche nahi jayega.", "o", page=page, actions=[b.L("oi_basics", 0.6)])
    else:
        b.beat(f"अब {nm} की option chain, expiry {exp_t}. वही नियम, call OI छत और put OI ज़मीन", f"Ab {nm} ki option chain, expiry {exp_t}. Wahi niyam, call OI chhat aur put OI zameen.", "o", page=page)
    if c.get("sample"): b.persona("sample_warning", "o")
    pcr = c["pcr"]; low = pcr < 1
    b.beat(f"PCR यानी put OI भाग call OI, आज {pcr}. {'1 से नीचे का मतलब, call writing ज़्यादा है, यानी ऊपर की छत ज़्यादा मज़बूत' if low else '1 से ऊपर का मतलब, put writing ज़्यादा है, यानी नीचे की ज़मीन ज़्यादा मज़बूत'}. पर PCR सिर्फ एक संकेत है, भविष्यवाणी नहीं",
      f"PCR yaani put OI bhaag call OI, aaj {pcr}. {'1 se neeche ka matlab, call writing zyada hai, yaani upar ki chhat zyada mazboot' if low else '1 se upar ka matlab, put writing zyada hai, yaani neeche ki zameen zyada mazboot'}. Par PCR sirf ek sanket hai, bhavishyavaani nahi.",
      "o", actions=[{"do": "mark", "target": "tile:pcr", "at": 2.0}, b.L("pcr", 0.5)])
    cw, pw = c["call_wall"], c["put_wall"]
    b.beat(f"सबसे ज़्यादा call OI {sp(cw)} पर है, यानी ऊपर की छत. सबसे ज़्यादा put OI {sp(pw)} पर, यानी नीचे की ज़मीन. यह दोनों मिलकर वह range बनाते हैं जिसमें writers भाव को रखना चाहते हैं",
      f"Sabse zyada call OI {n0(cw)} par hai, yaani upar ki chhat. Sabse zyada put OI {n0(pw)} par, yaani neeche ki zameen. Yeh dono milkar woh range banate hain jisme writers bhaav ko rakhna chahte hain.",
      "o", actions=[{"do": "unmark", "at": 0.1}, {"do": "mark", "target": f"call:{cw}", "at": 1.6}, {"do": "mark", "target": f"put:{pw}", "at": 3.4}, b.L("walls", 0.5)])
    tc, tp = c["top_call_add"], c["top_put_add"]
    b.beat(f"आज सबसे ज़्यादा नई call writing {sp(tc['strike'])} पर हुई, {round(tc['chg']/1e5,1)} lakh, और नई put writing {sp(tp['strike'])} पर, {round(tp['chg']/1e5,1)} lakh. नया OI बताता है कि आज के traders अपनी lines कहाँ खींच रहे हैं",
      f"Aaj sabse zyada nayi call writing {n0(tc['strike'])} par hui, {round(tc['chg']/1e5,1)} lakh, aur nayi put writing {n0(tp['strike'])} par, {round(tp['chg']/1e5,1)} lakh. Naya OI batata hai ki aaj ke traders apni lines kahaan kheench rahe hain.",
      "o", actions=[{"do": "unmark", "at": 0.1}, {"do": "mark", "target": f"call:{tc['strike']}", "at": 1.8}, {"do": "mark", "target": f"put:{tp['strike']}", "at": 3.6}, b.L("oi_change", 0.5)])
    b.beat(f"और max pain {sp(c['max_pain'])}. यह वह strike है जहाँ option buyers का सबसे ज़्यादा नुकसान होता है. expiry के पास भाव अक्सर यहाँ खिंचता है, पर हर बार नहीं",
      f"Aur max pain {n0(c['max_pain'])}. Yeh woh strike hai jahaan option buyers ka sabse zyada nuksaan hota hai. Expiry ke paas bhaav aksar yahaan kheenchta hai, par har baar nahi.",
      "o", actions=[{"do": "unmark", "at": 0.1}, {"do": "mark", "target": "tile:maxpain", "at": 1.8}, b.L("max_pain", 0.5)])
    # ---- correlate with the 5m chart
    first_dt = f["bars"][0][0]; hi_ok = cor["high_respected_call_wall"]; lo_ok = cor["low_respected_put_wall"]
    brk_pw = next((r[0][11:16] for r in f["bars"] if r[3] < pw - 1), None)
    t1 = (f"दिन का high {sp(f['high'])} call wall {sp(cw)} से {abs(round(cor['high_vs_call_wall']))} points नीचे रहा, यानी छत टिकी" if hi_ok else f"दिन का high {sp(f['high'])} call wall {sp(cw)} के ऊपर निकला, यानी छत टूटी")
    t1c = (f"Din ka high {n0(f['high'])} call wall {n0(cw)} se {abs(round(cor['high_vs_call_wall']))} points neeche raha, yaani chhat tiki" if hi_ok else f"Din ka high {n0(f['high'])} call wall {n0(cw)} ke upar nikla, yaani chhat tooti")
    t2 = (f"और low {sp(f['low'])} put wall {sp(pw)} के ऊपर टिका, यानी ज़मीन बची" if lo_ok else f"पर low {sp(f['low'])} put wall {sp(pw)} के {abs(round(cor['low_vs_put_wall']))} points नीचे गया{(', ' + brk_pw + ' के आसपास') if brk_pw else ''}, यानी ज़मीन टूटी")
    t2c = (f"Aur low {n0(f['low'])} put wall {n0(pw)} ke upar tika, yaani zameen bachi" if lo_ok else f"Par low {n0(f['low'])} put wall {n0(pw)} ke {abs(round(cor['low_vs_put_wall']))} points neeche gaya{(', ' + brk_pw + ' ke aaspaas') if brk_pw else ''}, yaani zameen tooti")
    end = "जब ज़मीन टूटती है, तो put writers को नुकसान होता है और वे hedge करते हैं, जिससे selling और तेज़ हो सकती है" if not lo_ok else "जब ज़मीन टिकती है, तो put writers निश्चिंत रहते हैं, और वहाँ से bounce मिलना आसान होता है"
    endc = "Jab zameen tootti hai, toh put writers ko nuksaan hota hai aur woh hedge karte hain, jisse selling aur tez ho sakti hai" if not lo_ok else "Jab zameen tikti hai, toh put writers nishchint rehte hain, aur wahaan se bounce milna aasan hota hai"
    b.beat(f"अब इन्हें chart से जोड़िए. {t1}", f"Ab inhe chart se jodiye. {t1c}.", "o", page="chart", symbol=sym, tf="5m", actions=[{**hl(cw, f"Call wall {n0(cw)}", "red", 2.0, id="o_cw"), "labelSide": "right"}, {**hl(c["max_pain"], f"Max pain {n0(c['max_pain'])}", "yellow", 3.8, dashed=True, id="o_mp"), "labelSide": "right"}])
    for a in b.B[-1]["actions"]: a["until"] = "__after_options__"
    b.beat(f"{t2}. {end}", f"{t2c}. {endc}.", "o", actions=[hl(pw, f"Put wall {n0(pw)}", "green", 1.8, id="o_pw", ), {"do": "text", "id": "o_pwt", "pos": [f["bars"][len(f["bars"]) // 2][0], pw], "text": "Floor" if lo_ok else "Floor broke", "dy": 22 if not lo_ok else -22, "side": "center", "color": "green" if lo_ok else "red", "at": 3.6}])
    for a in b.B[-1]["actions"]: a["until"] = "__after_options__"
    if first:
        b.beat("options trader के लिए सबक. walls को entry signal मत समझिए, उन्हें नक्शा समझिए. और OI को हमेशा price के साथ पढ़िए, अकेला OI आधी कहानी है",
          "Options trader ke liye sabak. Walls ko entry signal mat samajhiye, unhe naksha samajhiye. Aur OI ko hamesha price ke saath padhiye, akela OI aadhi kahaani hai.", "o", actions=[b.L("price_oi", 0.5)])
        b.persona("dyor")
    else:
        b.beat(f"{nm} में भी सबक वही है. walls नक्शा हैं, signal नहीं", f"{nm} mein bhi sabak wahi hai. Walls naksha hain, signal nahi.", "o")
def mod_macro(b, cfg, ctx):
    b.persona("to_macro"); items = cfg["items"]; steps = []; first = b.B[-1]
    chain_beat = b.beat(cfg.get("intro_say", "बड़ी तस्वीर देखिए"), cfg.get("intro_cap", "Badi tasveer dekhiye."), "m", actions=[{"do": "overlay", "kind": "chain", "title": cfg.get("title", "What is moving markets"), "steps": steps, "note": cfg.get("note", ""), "at": 1.0, "until": "__after_macro__"}])
    for it in items:
        bt = b.beat(it["say"], it["cap"], "m"); steps.append({"beat": bt["id"], "at": it.get("at", 1.0), "title": it["title"], "sub": it["sub"]})
def mod_screener(b, cfg, ctx):
    U = ctx["universe"]; strict = screenlib.screen(U, cfg.get("params")); relaxed = screenlib.screen(U, {"near_pct": 3.5, "near_vol_x": 1.1, "breakout_vol_x": 1.2, **(cfg.get("params") or {})})
    picks = strict[:cfg.get("count", 3)]; shown = (strict + [r for r in relaxed if r["sym"] not in {s["sym"] for s in strict}])[:9]
    ctx["picks"] = picks; b.persona("to_screener")
    rows = [{"sym": r["sym"], "pick": r["sym"] in {p["sym"] for p in picks}, "vals": [f"{r['close']:,.1f}", f"{r['chg']:+.2f}%", f"{r['vol_x']:.1f}x", f"{r['rsi']:.0f}", f"{r['h20']:,.1f}", f"{r['gap52']:+.1f}%"]} for r in shown]
    ctx["screener_page"] = {"title": "Screener · Breakout with volume", "short": "Breakout", "rules": ["Close above 20-day high (or within 1.5%)", "Volume ≥ 1.5x 20-day avg", "Above 50-DMA", "RSI 55 to 80"], "universe": f"{len(U)} large/mid caps", "cols": ["Symbol", "Close", "Chg %", "Volume x avg", "RSI", "20D high", "vs 52W high"], "rows": rows,
                              "note": "Rows without a SCREEN MATCH tag only partly match (relaxed filters). This is a screen, not advice."}
    pk = ", ".join(p["sym"] for p in picks)
    acts = [{"do": "mark", "target": f"row:{p['sym']}", "at": 2.4 + i * 1.6} for i, p in enumerate(picks)]
    b.beat(f"यह हमारा screener है. rules सीधे हैं. 20 दिन के high के ऊपर या उसके बहुत पास close, volume average से डेढ़ गुना, 50 DMA के ऊपर, और RSI 55 से 80. आज {len(picks)} stocks पूरी तरह match हुए: {pk}",
      f"Yeh humara screener hai. Rules seedhe hain. 20 din ke high ke upar ya uske bahut paas close, volume average se dedh guna, 50 DMA ke upar, aur RSI 55 se 80. Aaj {len(picks)} stocks poori tarah match hue: {pk}.", "s", page="screener", actions=acts)
    for k, p in enumerate(picks):
        near = p["kind"] == "near"; sym = p["sym"]
        b.beat(f"{sym}. आज {abs(p['chg'])} percent {'ऊपर' if p['chg'] > 0 else 'नीचे'}, volume average से {p['vol_x']} गुना, RSI {sp(p['rsi'])}. " + (f"यह अभी breakout नहीं है, 20 दिन के high {sp(p['h20'])} से {abs(p['dist20'])} percent नीचे है" if near else f"यह 20 दिन के high {sp(p['h20'])} के ऊपर बंद हुआ है, यानी breakout"),
          f"{sym}. Aaj {abs(p['chg'])} percent {'upar' if p['chg'] > 0 else 'neeche'}, volume average se {p['vol_x']} guna, RSI {sp(p['rsi'])}. " + (f"Yeh abhi breakout nahi hai, 20 din ke high {n0(p['h20'])} se {abs(p['dist20'])} percent neeche hai." if near else f"Yeh 20 din ke high {n0(p['h20'])} ke upar band hua hai, yaani breakout."),
          "s", page="chart", symbol=sym, tf="1D", actions=[b.L("near" if near else "breakout", 0.5), hl(p["h20"], f"20-day high {n0(p['h20'])}", "white", 4.8, id=f"sh{k}"), {"do": "volhl", "pos": ["last", 0], "color": "yellow", "text": f"{p['vol_x']}x volume", "at": 6.8, "id": f"sv{k}"}, {"do": "indicator", "periods": [50], "colors": ["#ff9800"], "at": 8.4, "id": f"sm{k}", "until": f"__after_pick{k}__"}])
        for a in b.B[-1]["actions"]: a["until"] = a.get("until") or f"__after_pick{k}__"
        b.beat(f"यह कब गलत माना जाएगा? पिछले 10 दिन का low {sp(p['stop'])}. उसके नीचे बंद हुआ, तो setup खत्म. {'' if k else ''}",
          f"Yeh kab galat maana jayega? Pichhle 10 din ka low {n0(p['stop'])}. Uske neeche band hua, toh setup khatam.", "s", actions=[{**hl(p["stop"], f"Invalid below {n0(p['stop'])}", "red", 1.8, id=f"si{k}"), "until": f"__after_pick{k}__"}])
        if k == 0: b.persona("pick_caveat", "s")
        ctx.setdefault("pick_after", []).append(b.B[-1]["id"])
    return picks
def mod_record(b, cfg, ctx):
    U = ctx["universe"]; ev = screenlib.backtest(U, cfg.get("params"), lookback=cfg.get("lookback", 110)); S = screenlib.summarize(ev); rnd = random.Random(ctx["seed"])
    srt = sorted(ev, key=lambda e: e["ret"]); show = srt[:4] + srt[-4:] + rnd.sample(srt[4:-4], 3); show = sorted(show, key=lambda e: e["date"])
    tone = lambda e: "good" if e["ret"] > 0 else "bad"; rows = [{"sym": e["sym"], "date": e["date"], "entry": f"{e['entry']:,.1f}", "now": f"{e['now']:,.1f}", "ret": f"{e['ret']:+.1f}%", "status": {"Worked": "Hit +5% first", "Stopped": "Hit stop first", "Open": "Still open"}[e["outcome"]], "tone": tone(e)} for e in show]
    pos = round(100 * S["positive_now"] / S["n"]); stopped_pct = round(100 * S["stopped"] / S["n"]); good = pos >= 55
    ctx["record_page"] = {"title": "Track record: every flag, winners and losers", "sub": f"Backtest of the same screen over the last {cfg.get('lookback',110)} sessions. Not live calls.", "summary": [
        {"k": "Stocks flagged", "v": str(S["n"])}, {"k": "Hit +5% before stop", "v": f"{S['worked_pct']}%", "tone": "good"}, {"k": "Hit stop first", "v": f"{stopped_pct}%", "tone": "bad"}, {"k": "Avg return to date", "v": f"{S['avg_ret']:+.1f}%", "tone": "good" if S["avg_ret"] > 0 else "bad"}],
        "rows": rows, "note": f"Shown: 4 best, 4 worst and 3 random of {S['n']}. Current large/mid-cap list (survivorship bias possible). Past performance does not guarantee future results."}
    best, worst = S["best"], S["worst"]; b.persona("to_record")
    b.beat(f"यह पुराने data पर हमारे screener का backtest है. कुल {S['n']} stocks पकड़े गए. {S['worked_pct']} percent अपने stop से पहले 5 percent ऊपर गए, और {stopped_pct} percent stop तक गए",
      f"Yeh purane data par humare screener ka backtest hai. Kul {S['n']} stocks pakde gaye. {S['worked_pct']} percent apne stop se pehle 5 percent upar gaye, aur {stopped_pct} percent stop tak gaye.", "r", page="record", actions=[{"do": "mark", "target": "sum:0", "at": 1.8}, {"do": "mark", "target": "sum:1", "at": 3.4}, {"do": "mark", "target": "sum:2", "at": 5.0}])
    fm = dict(days=cfg.get("lookback", 110), n=S["n"], pos=pos, best_sym=best["sym"], best_ret=best["ret"], worst_sym=worst["sym"], worst_ret=abs(worst["ret"]), stopped=stopped_pct)
    bkey = next(r for r in rows if r["sym"] == best["sym"] and r["date"] == best["date"]); wkey = next(r for r in rows if r["sym"] == worst["sym"] and r["date"] == worst["date"])
    bb = b.persona("boast_good" if good else "boast_modest", "r", **fm); bb["actions"] = [{"do": "unmark", "at": 0.1}, {"do": "mark", "target": f"rec:{best['sym']}:{best['date']}", "at": 3.0}]
    bl = b.persona("honest_losers", "r", **fm); bl["actions"] = [{"do": "unmark", "at": 0.1}, {"do": "mark", "target": f"rec:{worst['sym']}:{worst['date']}", "at": 3.0}]
    b.persona("backtest_note", "r"); b.persona("accountability", "r")
def mod_outro(b, cfg, ctx):
    rec = cfg.get("recap") or [{"text": "Din ki range mein close kahaan hua, yeh dikhata hai ki control kiska tha."}, {"text": "OI walls naksha hain, signal nahi. Price ke saath padhiye."}, {"text": "Screener shuruaat hai. Analysis aur risk aapka kaam hai."}]
    steps = [{"beat": "__RECAP__", "at": 2.0 + i * 3.2, "text": r["text"]} for i, r in enumerate(rec)]
    b.persona("emotions", "x"); rb = b.beat("आज की सीख. 1, दिन का close बताता है कि control किसका था. 2, OI walls नक्शा हैं, signal नहीं. 3, screener शुरुआत है, analysis और risk आपका काम है",
      "Aaj ki seekh. 1, din ka close batata hai ki control kiska tha. 2, OI walls naksha hain, signal nahi. 3, screener shuruaat hai, analysis aur risk aapka kaam hai.", "x")
    for s_ in steps: s_["beat"] = rb["id"]
    rb["actions"] = [{"do": "overlay", "kind": "recap", "title": "Aaj ki 3 seekh", "steps": steps, "at": 0.4, "until": "__after_recap__"}]
    b.persona("outro_rant", "x"); b.beat("यह सिर्फ educational purpose के लिए है, investment advice नहीं. फैसला अपनी research से लीजिए", "Yeh sirf educational purpose ke liye hai, investment advice nahi. Faisla apni research se lijiye.", "x", actions=[{"do": "overlay", "kind": "disclaimer", "at": 0.3, "until": "__after_disc__"}])
    b.beat("कल फिर एक नया दिन और एक नया सबक. subscribe कीजिए, और homework करके आइए", "Kal phir ek naya din aur ek naya sabak. Subscribe kijiye, aur homework karke aaiye.", "x", actions=[{"do": "overlay", "kind": "subscribe", "at": 0.3}])

def _hin_dir(x): return ("ऊपर", "upar") if x >= 0 else ("नीचे", "neeche")
def _phase(s, nchg):
    rel = (s["chg"] < 0 and s["chg"] > nchg)
    if s["chg"] > 0 and s["vs20"] < 0: return ("गिरावट के बाद bounce, 20 DMA के नीचे", "giraawat ke baad bounce, 20 DMA ke neeche")
    if s["chg"] > 0: return ("मज़बूत trend, 20 DMA के ऊपर", "mazboot trend, 20 DMA ke upar")
    if s["chg5"] > 3: return (f"5 दिन में {round(s['chg5'])} percent चढ़ने के बाद profit booking", f"5 din mein {round(s['chg5'])} percent chadhne ke baad profit booking")
    if rel: return ("Nifty से बेहतर टिका", "Nifty se behtar tika")
    if s["vs20"] > 0: return ("uptrend के अंदर pullback", "uptrend ke andar pullback")
    return ("कमज़ोर trend में और कमज़ोरी", "kamzor trend mein aur kamzori")
def _link(s):
    """Global cue + mechanism, stated plainly. (Link-strength caveats live in one closing line and on the heatmap footnote, not in every beat.)"""
    ls = [l for l in s["links"] if l["move"] is not None]
    if not ls: return ("", "")
    L = max(ls, key=lambda l: abs(l["corr"] or 0)); mv = L["move"]; c = L["corr"]
    when_h, when_c = ("पिछले US session में", "pichhle US session mein") if L["cue"] in ("S&P 500", "Nasdaq", "US 10Y yield") else ("उसी दिन", "usi din")
    d_h, d_c = _hin_dir(mv); extra_h = extra_c = ""
    if s["name"] == "Energy" and L["cue"] == "Brent" and c is not None and c < -.3: extra_h = ", हालाँकि इस index में power कंपनियाँ भी हैं"; extra_c = ", haalaanki is index mein power companies bhi hain"
    return (f"{L['cue']} {when_h} {abs(mv)} percent {d_h}. {L['say']}{extra_h}", f"{L['cue']} {when_c} {abs(mv)} percent {d_c}. {L['cap']}{extra_c}")
def mod_sectors(b, cfg, ctx):
    D = ctx["date"]; data = ctx["sector_data"]; sf = globalcues.sector_facts(D, data); cues = globalcues.cue_table(D, data); n = cfg.get("n", 3); nchg = ctx["nifty_chg"]
    top, bot = sf[:n], sf[-n:][::-1]; npos = sum(s["chg"] > 0 for s in sf); dd = dt.date.fromisoformat(D); dtxt = f"{dd.day} {dd.strftime('%B')}"
    order = ["Nasdaq", "S&P 500", "US 10Y yield", "Dollar index", "Brent", "Copper", "Gold", "USD/INR"]; cmap = {c["name"]: c for c in cues}
    ctx["heatmap"] = {"title": f"Sector performance · {dtxt}", "sub": "NSE sector indices, % change vs previous close", "cue_note": "US = previous US session · others = same day",
        "rows": [{"name": s["name"], "chg": s["chg"], "chg5": s["chg5"], "vs20": s["vs20"]} for s in sf], "cues": [{"name": k, "chg": cmap[k]["chg"], "when": "prev US" if k in ("Nasdaq", "S&P 500", "US 10Y yield") else "same day"} for k in order if k in cmap],
        "note": "Yahoo Finance data. Correlations are 60-day, descriptive only; correlation is not causation."}
    b.persona("to_sectors", "t")
    names = lambda L_: ", ".join(s["name"] for s in L_)
    marks = [{"do": "mark", "target": f"sec:{s['name']}", "at": 3.2 + i * 1.0} for i, s in enumerate(top + bot)]
    b.beat(f"{dtxt} को Nifty {abs(nchg)} percent {'नीचे' if nchg < 0 else 'ऊपर'} बंद हुआ. {len(sf)} sectors में से सिर्फ {npos} हरे में. सबसे आगे {names(top)}, और सबसे पीछे {names(bot)}",
      f"{dtxt} ko Nifty {abs(nchg)} percent {'neeche' if nchg < 0 else 'upar'} band hua. {len(sf)} sectors mein se sirf {npos} hare mein. Sabse aage {names(top)}, aur sabse peeche {names(bot)}.", "t", page="heatmap", actions=marks, hold=.2)
    for grp, label in ((top, "strong"), (bot, "weak")):
        for s in grp:
            key = f"NIFTY {s['name'].upper()}"; ctx.setdefault("extra_instruments", {})[key] = {"ticker": s["ticker"], "name": f"Nifty {s['name']}", "exchange": "NSE"}
            d_h, d_c = _hin_dir(s["chg"]); ph = _phase(s, nchg); lk = _link(s)
            b.beat(f"{s['name']}, {abs(s['chg'])} percent {d_h}. {ph[0]}. {lk[0]}", f"{s['name']}, {abs(s['chg'])} percent {d_c}. {ph[1][0].upper() + ph[1][1:]}. {lk[1]}.", "t", page="chart", symbol=key, tf="1D",
              actions=[{"do": "indicator", "periods": [20], "colors": ["#2962ff"], "at": 4.4, "id": "t" + s["name"].replace(" ", "")}, {"do": "hover", "pos": ["last", "C"], "dur": 2.5, "at": 6.8}])
    b.beat("यह rotation है. पैसा गायब नहीं होता, ऊपर नीचे घूमता है. और correlation सुराग है, वजह नहीं. अपना homework कीजिए",
      "Yeh rotation hai. Paisa gayab nahi hota, upar neeche ghoomta hai. Aur correlation suraag hai, wajah nahi. Apna homework kijiye.", "t", actions=[b.L("rotation", 0.4), b.L("correlation", 5.0)])


def mod_closing(b, cfg, ctx):
    b.beat("यह सिर्फ educational purpose के लिए है, investment advice नहीं. subscribe कीजिए, और homework करके आइए", "Yeh sirf educational purpose ke liye hai, investment advice nahi. Subscribe kijiye, aur homework karke aaiye.", "x", actions=[{"do": "overlay", "kind": "subscribe", "at": 0.3}])


# ------------------------------------------------------------------ market secret + stock-segment fallbacks
VIS_KIND = {"timeline": "chain", "flow_diagram": "chain", "bar_comparison": "bars", "worked_example": "example"}
def _emit_lesson(b, sec, title_prefix="Market Secret of the Day", intro=None):
    """lesson dict (from bank or LLM) -> beats + overlay visual that builds step by step"""
    kind = VIS_KIND.get(sec.get("visual"), "chain"); steps = []
    head = b.beat(intro[0] if intro else f"आज का topic, {sec['title_say']}", intro[1] if intro else f"Aaj ka topic, {sec['title']}.", "k", actions=[{"do": "overlay", "kind": kind, "title": f"{title_prefix}: {sec['title']}", "steps": steps, "note": "Educational, how it works. Not advice.", "at": 1.0, "until": "__after_secret__"}])
    lst = sec["steps"]
    for i, st in enumerate(lst):
        say, cap = st["say"], st["cap"]
        if i == len(lst) - 1: say += ". यह सिर्फ educational जानकारी है, investment advice नहीं"; cap += " Yeh sirf educational jaankari hai, investment advice nahi."
        bt = b.beat(say, cap, "k")
        if st.get("title"): steps.append({"beat": bt["id"], "at": 0.8, "title": st["title"], "sub": st.get("sub", ""), "value": st.get("value")})
def mod_market_secret(b, cfg, ctx):
    today = dt.date.fromisoformat(cfg.get("date", ctx["meta_date"])); nifty = ctx["data"]["NIFTY"]["daily"][-1][4]; v = ctx.get("vix"); context = {"nifty": f"{nifty:,.0f}"}
    if v: context.update({"vix": round(v["close"], 1), "daily": f"{v['close'] / 15.87:.1f}", "pts": f"{nifty * v['close'] / 15.87 / 100:,.0f}"})
    flags = segments.compute_flags(today, ctx, cfg.get("flags", [])); sec = segments.make_secret(ctx.get("llm"), today, flags, context, segments.load_log() + ctx.get("shadow_log", []), record=cfg.get("record", False))
    ctx["secret"] = {"title": sec["title"], "mode": sec["mode"], "category": sec["category"]} if sec else None
    if not sec: return                                    # skip the segment rather than repeat a topic
    b.persona("to_secret", "k"); _emit_lesson(b, sec)
def _day_stats(ctx):
    out = []
    for s, rows in ctx["universe"].items():
        i = next((k for k, r in enumerate(rows) if r[0] == ctx["date"]), None)
        if i is None or i < 60: continue
        m = screenlib.metrics(rows, i); C = [r[4] for r in rows[:i + 1]]; sma20 = sum(C[-20:]) / 20; low20 = min(r[3] for r in rows[i - 20:i])
        zs = zones(swings(rows[max(0, i - 160):i + 1], 5), "L"); sup = next((z for z in zs if z["touches"] >= 3 and z["zone"][0] * .995 <= m["close"] <= z["zone"][1] * 1.02), None)
        row = {"sym": s, **m, "vs20": (m["close"] / sma20 - 1) * 100, "low20": low20, "support": sup}; out.append({k: (round(v, 2) if isinstance(v, float) else v) for k, v in row.items()})
    return out
def _scene(b, ctx, st, role, first):
    sym = st["sym"]; ctx.setdefault("extra_instruments", {})[sym] = {"ticker": sym + ".NS", "name": sym, "exchange": "NSE"}; nchg = ctx["nifty_chg"]
    if role == "faller": say = f"{sym}. आज {abs(st['chg'])} percent नीचे, volume average से {st['vol_x']} गुना. सवाल यह कि dip है या breakdown. 20 दिन के low {sp(st['low20'])} के नीचे बंद हुआ तो breakdown, ऊपर टिका तो सिर्फ dip"; cap = f"{sym}. Aaj {abs(st['chg'])} percent neeche, volume average se {st['vol_x']} guna. Sawaal yeh ki dip hai ya breakdown. 20 din ke low {n0(st['low20'])} ke neeche band hua toh breakdown, upar tika toh sirf dip."
    elif role == "held": say = f"{sym}. Nifty {abs(nchg)} percent नीचे था, पर {sym} {'ऊपर' if st['chg'] > 0 else 'कम नीचे'} {abs(st['chg'])} percent. यह relative strength है. देखना यह है कि अगले दिनों में भी टिकता है या नहीं"; cap = f"{sym}. Nifty {abs(nchg)} percent neeche tha, par {sym} {'upar' if st['chg'] > 0 else 'kam neeche'} {abs(st['chg'])} percent. Yeh relative strength hai. Dekhna yeh hai ki agle dinon mein bhi tikta hai ya nahi."
    elif role == "support": z = st["support"]["zone"]; say = f"{sym} {sp(z[0])} से {sp(z[1])} के support zone पर है, जो {st['support']['touches']} बार टिका है. यहाँ volume और close तय करेंगे कि यह टिकेगा या टूटेगा"; cap = f"{sym} {n0(z[0])} se {n0(z[1])} ke support zone par hai, jo {st['support']['touches']} baar tika hai. Yahaan volume aur close tay karenge ki yeh tikega ya tootega."
    elif role == "breakout": say = f"{sym}. आज {abs(st['chg'])} percent ऊपर, volume {st['vol_x']} गुना, और 20 दिन के high {sp(st['h20'])} के ऊपर बंद. volume के साथ breakout ज़्यादा भरोसेमंद माना जाता है"; cap = f"{sym}. Aaj {abs(st['chg'])} percent upar, volume {st['vol_x']} guna, aur 20 din ke high {n0(st['h20'])} ke upar band. Volume ke saath breakout zyada bharosemand maana jaata hai."
    else: say = f"{sym}. 20 DMA से {round(st['vs20'])} percent ऊपर, RSI {sp(st['rsi'])}. ऐसे stretched stocks trend में रह सकते हैं, पर यहाँ पीछा करना जोखिम भरा होता है, क्योंकि ज़रा सी गिरावट भी तेज़ लगती है"; cap = f"{sym}. 20 DMA se {round(st['vs20'])} percent upar, RSI {sp(st['rsi'])}. Aise stretched stocks trend mein reh sakte hain, par yahaan peecha karna jokhim bhara hota hai, kyunki zara si giraawat bhi tez lagti hai."
    acts = []
    if role == "faller": acts += [hl(st["low20"], f"20-day low {n0(st['low20'])}", "red", 4.8)]
    if role == "breakout": acts += [hl(st["h20"], f"20-day high {n0(st['h20'])}", "white", 4.8)]
    if role == "support": acts += [{"do": "zone", "from": "start", "top": round(st["support"]["zone"][1], 1), "bottom": round(st["support"]["zone"][0], 1), "color": "green", "fill": .2, "label": "Support zone", "dur": 1.0, "at": 4.8}]
    acts += [{"do": "indicator", "periods": [50 if role in ("faller", "support") else 20], "colors": ["#ff9800" if role in ("faller", "support") else "#2962ff"], "at": 6.6, "id": f"ss_{sym}"}, {"do": "hover", "pos": ["last", "C"], "dur": 2.2, "at": 8.4}]
    b.beat(say, cap, "g", page="chart", symbol=sym, tf="1D", actions=acts)
    for a in b.B[-1]["actions"]: a["until"] = a.get("until") or f"__after_scene_{sym}__"
    ctx.setdefault("scene_after", []).append((sym, b.B[-1]["id"]))
def _concept_scene(b, ctx, name):
    d = ctx["data"]["NIFTY"]; f = ctx.get("nifty_facts"); rows = d["daily"]
    if name == "gap fills" and f:
        gd = "gap down" if f["gap"] < 0 else "gap up"; filled = next((r[0][11:16] for r in f["bars"] if (r[2] >= f["prev_close"] if f["gap"] < 0 else r[3] <= f["prev_close"])), None)
        b.beat(f"आज का concept, gap fill. gap यानी पिछले close और आज के open के बीच का फ़र्क. आज Nifty {abs(round(f['gap']))} points का {gd} खुला", f"Aaj ka concept, gap fill. Gap yaani pichhle close aur aaj ke open ke beech ka fark. Aaj Nifty {abs(round(f['gap']))} points ka {gd} khula.", "c", page="chart", symbol="NIFTY", tf="5m", actions=[{**hl(f["prev_close"], f"Prev close {n0(f['prev_close'])}", "gray", 2.0), "until": "__after_concept__"}])
        b.beat((f"और {filled} पर भाव ने gap भर दिया" if filled else "और आज भाव ने gap नहीं भरा") + ". अक्सर भाव gap को वापस भरने की कोशिश करता है, पर हमेशा नहीं. बड़े volume के साथ बड़ा gap नया trend भी बना सकता है", (f"Aur {filled} par bhaav ne gap bhar diya" if filled else "Aur aaj bhaav ne gap nahi bhara") + ". Aksar bhaav gap ko wapas bharne ki koshish karta hai, par hamesha nahi. Bade volume ke saath bada gap naya trend bhi bana sakta hai.", "c", actions=[{"do": "lesson", "title": "Gap fill", "text": "Gap aksar bharte hain, hamesha nahi. Volume ke saath bada gap naya trend bhi bana sakta hai.", "at": 0.4}]); return
    if name == "volatility and ATR":
        R = rows[-15:]; trs = [max(R[i][2] - R[i][3], abs(R[i][2] - R[i - 1][4]), abs(R[i][3] - R[i - 1][4])) for i in range(1, 15)]; atr = sum(trs) / 14; rng = rows[-1][2] - rows[-1][3]
        b.beat(f"आज का concept, ATR यानी Average True Range, पिछले 14 दिनों की औसत daily range. Nifty का ATR अभी {sp(atr)} points है, और आज की range {sp(rng)} points रही, यानी ATR का {round(rng / atr, 1)} गुना", f"Aaj ka concept, ATR yaani Average True Range, pichhle 14 dinon ki ausat daily range. Nifty ka ATR abhi {n0(atr)} points hai, aur aaj ki range {n0(rng)} points rahi, yaani ATR ka {round(rng / atr, 1)} guna.", "c", page="chart", symbol="NIFTY", tf="1D", actions=[{"do": "hover", "pos": ["last", "C"], "dur": 2.5, "at": 3.0}, {"do": "lesson", "title": "ATR", "text": "ATR bataata hai ki aam taur par ek din mein kitna hilta hai. Stop-loss aur position size andaze se nahi, ATR jaise number se tay hone chahiye.", "at": 0.4}])
        b.beat("जब range ATR से कहीं बड़ी हो, तो उस दिन कुछ असामान्य हुआ है. और जब range ATR से बहुत छोटी हो, तो अक्सर बाद में बड़ी चाल की तैयारी होती है. यह संकेत है, भविष्यवाणी नहीं", "Jab range ATR se kahin badi ho, toh us din kuch asaamanya hua hai. Aur jab range ATR se bahut chhoti ho, toh aksar baad mein badi chaal ki taiyaari hoti hai. Yeh sanket hai, bhavishyavaani nahi.", "c"); return
    if name == "how India VIX works" and ctx.get("vix"):
        v = ctx["vix"]["close"]; nifty = rows[-1][4]; ctx.setdefault("shadow_log", []).append({"date": ctx["date"], "category": "derivatives", "title": next(l for l in segments.LESSONS if l["id"] == "vix_mechanics")["title"], "id": "vix_mechanics", "mode": "fallback", "hint": ""}); sec = segments._fmt(next(l for l in segments.LESSONS if l["id"] == "vix_mechanics"), {"vix": round(v, 1), "daily": f"{v / 15.87:.1f}", "pts": f"{nifty * v / 15.87 / 100:,.0f}", "nifty": f"{nifty:,.0f}"}); _emit_lesson(b, sec, "Concept of the day", (f"आज का concept, {sec['title_say']}", f"Aaj ka concept, {sec['title']}.")); return
    zs = daily_facts(rows)["resistance_zones"]; c = rows[-1][4]; below = [z for z in zs if z["zone"][1] < c]
    if below:
        z = max(below, key=lambda z: z["touches"]); first = z["dates"][0]
        b.beat(f"आज का concept, support बनता resistance, या उल्टा. Nifty में {sp(z['zone'][0])} से {sp(z['zone'][1])} का zone {z['touches']} बार ऊपर से रोक चुका था, और अब भाव उसके ऊपर है", f"Aaj ka concept, support banta resistance, ya ulta. Nifty mein {n0(z['zone'][0])} se {n0(z['zone'][1])} ka zone {z['touches']} baar upar se rok chuka tha, aur ab bhaav uske upar hai.", "c", page="chart", symbol="NIFTY", tf="1D", actions=[{"do": "zone", "from": first, "top": round(z["zone"][1], 1), "bottom": round(z["zone"][0], 1), "color": "green", "fill": .2, "label": "Old resistance", "dur": 1.2, "at": 3.0, "until": "__after_concept__"}])
        b.beat("जो resistance टूटकर पीछे रह जाए, वह अक्सर support बन जाता है, क्योंकि पुराने sellers और नए खरीदार वहीं अपना भाव याद रखते हैं. हर बार नहीं, इसलिए volume और close देखिए", "Jo resistance tootkar peeche reh jaaye, woh aksar support ban jaata hai, kyunki purane sellers aur naye kharidaar wahin apna bhaav yaad rakhte hain. Har baar nahi, isliye volume aur close dekhiye.", "c", actions=[{"do": "lesson", "title": "Role reversal", "text": "Purana resistance aksar naya support banta hai. Confirmation: wahan volume aur close dekhiye.", "at": 0.4}])
def mod_stock_segment(b, cfg, ctx):
    ctx["extra_instruments"] = ctx.get("extra_instruments", {}); st = _day_stats(ctx); adv = sum(s["chg"] > 0 for s in st); dec = sum(s["chg"] < 0 for s in st); breadth = adv / max(1, dec); nchg = ctx["nifty_chg"]
    strict = screenlib.screen(ctx["universe"], cfg.get("params")); variant = cfg.get("force_variant") or segments.pick_stock_segment(nchg, breadth, len(strict)); ctx["stock_variant"] = {"variant": variant, "nifty_pct": nchg, "breadth": round(breadth, 2), "candidates": len(strict)}
    if variant == "research_picks": mod_screener(b, {"count": cfg.get("count", 3), "params": cfg.get("params")}, ctx); return
    used = set(); first = [True]
    def scenes(lst, role):
        for s in lst:
            if s["sym"] in used: continue
            used.add(s["sym"]); _scene(b, ctx, s, role, first[0])
            if first[0]: b.persona("pick_caveat", "g"); first[0] = False
    if variant == "crash_day":
        b.beat(f"आज बाज़ार में हलचल है. Nifty {abs(nchg)} percent {'नीचे' if nchg < 0 else 'ऊपर'}, और {adv} stocks ऊपर, {dec} नीचे. ऐसे दिन देखना यह है कि क्या टूटा, और क्या टिका", f"Aaj bazaar mein halchal hai. Nifty {abs(nchg)} percent {'neeche' if nchg < 0 else 'upar'}, aur {adv} stocks upar, {dec} neeche. Aise din dekhna yeh hai ki kya toota, aur kya tika.", "g")
        scenes(sorted(st, key=lambda s: s["chg"])[:2], "faller"); scenes([s for s in sorted(st, key=lambda s: -s["chg"]) if s["chg"] > nchg][:2], "held"); scenes([s for s in st if s["support"]][:1], "support")
    elif variant == "rally_day":
        b.beat(f"आज बाज़ार में तेज़ी है. Nifty {abs(nchg)} percent ऊपर, और {adv} stocks ऊपर, {dec} नीचे. ऐसे दिन असली breakout और थके हुए leaders में फ़र्क करना ज़रूरी है", f"Aaj bazaar mein tezi hai. Nifty {abs(nchg)} percent upar, aur {adv} stocks upar, {dec} neeche. Aise din asli breakout aur thake hue leaders mein fark karna zaroori hai.", "g")
        top = [next((x for x in st if x["sym"] == r["sym"]), None) for r in sorted(strict, key=lambda s: -s["vol_x"])[:2]]; scenes([x for x in top if x], "breakout")
        scenes(sorted([s for s in st if s["rsi"] > 70], key=lambda s: -s["vs20"])[:1] or sorted(st, key=lambda s: -s["vs20"])[:1], "stretched")
    elif variant == "hybrid":
        mod_screener(b, {"count": 1, "params": cfg.get("params")}, ctx); b.persona("to_concept", "c"); _concept_scene(b, ctx, cfg.get("concept") or segments.VARIANTS["concept_day"]["concepts"][dt.date.fromisoformat(ctx["date"]).toordinal() % 4])
    else:
        b.persona("to_concept", "c"); _concept_scene(b, ctx, cfg.get("concept") or segments.VARIANTS["concept_day"]["concepts"][dt.date.fromisoformat(ctx["date"]).toordinal() % 4])
    if variant in ("crash_day", "rally_day"):
        rows = [{"sym": s["sym"], "pick": False, "vals": [f"{s['close']:,.1f}", f"{s['chg']:+.2f}%", f"{s['vol_x']:.1f}x", f"{s['rsi']:.0f}", f"{s['h20']:,.1f}", f"{s['gap52']:+.1f}%"]} for s in st if s["sym"] in used]
        ctx["screener_page"] = {"title": segments.VARIANTS[variant]["title"], "short": variant, "rules": [f"Nifty {nchg:+.2f}%", f"Breadth {adv} up / {dec} down"], "universe": f"{len(st)} large/mid caps", "cols": ["Symbol", "Close", "Chg %", "Volume x avg", "RSI", "20D high", "vs 52W high"], "rows": rows, "note": "A scan of today's behaviour, not advice."}

MODULES = {"market_secret": mod_market_secret, "stock_segment": mod_stock_segment, "closing": mod_closing, "sectors": mod_sectors, "intro": mod_intro, "nifty_wrap": mod_nifty, "nifty_options": mod_options, "macro": mod_macro, "screener": mod_screener, "track_record": mod_record, "outro": mod_outro}

def expand(cfg_path):
    cfg = json.load(open(cfg_path)); persona = json.load(open(HERE / "persona" / (cfg.get("persona", "senior") + ".json"))); date = cfg["meta"]["date"]; seed = int(date.replace("-", ""))
    b = Builder(persona, seed); ctx = {"seed": seed, "data": {}}; instruments = {}
    for sym, ins in cfg["instruments"].items():
        d = load_symbol(ins["ticker"], intraday=ins.get("intraday", False)); ctx["data"][sym] = d; instruments[sym] = ins
    ctx["facts"] = {}
    for sym_, d in ctx["data"].items():
        if "intraday" in d: ctx["facts"][sym_] = intraday_facts(d["intraday"], d["prev_close"], d["daily"][-2]); d["intraday"] = [r for r in d["intraday"] if r[0][11:16] < "15:30"]
    if "NIFTY" in ctx["facts"]: ctx["nifty_facts"] = ctx["facts"]["NIFTY"]
    if "NIFTY" in ctx["data"]: nd = ctx["data"]["NIFTY"]["daily"]; ctx["date"] = nd[-1][0]; ctx["nifty_chg"] = round((nd[-1][4] / nd[-2][4] - 1) * 100, 2)
    mods = cfg["modules"]
    if any(m["type"] in ("screener", "track_record", "stock_segment") for m in mods): ctx["universe"] = screenlib.load_universe()
    ctx["meta_date"] = date; ctx["llm"] = None
    if any(m["type"] in ("market_secret", "stock_segment") for m in mods):
        try:
            vr = globalcues._daily("^INDIAVIX"); vi = next((k for k, r in enumerate(vr) if r[0] == ctx["date"]), None)
            if vi: ctx["vix"] = {"close": vr[vi][4], "chg": round((vr[vi][4] / vr[vi - 1][4] - 1) * 100, 2)}
        except Exception: pass
    ctx["chains"] = {}; ctx["first_chain"] = None
    for m in mods:
        if m["type"] == "nifty_options":
            sym_ = m.get("symbol", "NIFTY"); ctx["first_chain"] = ctx["first_chain"] or sym_; f = Path(HERE / m.get("chain_file", f"data/chain/{sym_}.json")); d = ctx["data"][sym_]
            if f.exists(): ctx["chains"][sym_] = chainlib.analyze_chain(json.load(open(f)))
            else:
                spot = d["daily"][-1][4]; big = sym_ == "BANKNIFTY"; sp_ = m.get("sample", {})
                ctx["chains"][sym_] = chainlib.analyze_chain(chainlib.sample_chain(spot, date, m.get("expiry", ""), sp_.get("call_peak", spot + (700 if big else 250)), sp_.get("put_peak", spot - (300 if big else 50)), step=100 if big else 50, width=700 if big else 260, symbol=sym_, name="Bank Nifty" if big else "Nifty 50"))
        if m["type"] == "sectors": ctx["sector_data"] = globalcues.load_all()
    marks = {}
    for m in mods:
        start = len(b.B); MODULES[m["type"]](b, m, ctx); marks[m["type"]] = (start, len(b.B))
    # picks need their instruments loaded for the player
    for p in ctx.get("picks", []): instruments[p["sym"]] = {"ticker": p["sym"] + ".NS", "name": p["sym"], "exchange": "NSE"}
    # resolve placeholders ('__after_xxx__') to the id of the beat that follows the module
    B = b.B; nxt = lambda end: B[end]["id"] if end < len(B) else "zz_end"
    rep = {"__after_nifty__": nxt(marks["nifty_wrap"][1]) if "nifty_wrap" in marks else None, "__after_options__": nxt(marks["nifty_options"][1]) if "nifty_options" in marks else None, "__after_macro__": nxt(marks["macro"][1]) if "macro" in marks else None}
    if "market_secret" in marks: rep["__after_secret__"] = nxt(marks["market_secret"][1])
    if "stock_segment" in marks:
        rep["__after_concept__"] = nxt(marks["stock_segment"][1])
        for sym_, bid in ctx.get("scene_after", []): rep[f"__after_scene_{sym_}__"] = nxt(next(i for i, x in enumerate(B) if x["id"] == bid) + 1)
    for k, pid in enumerate(ctx.get("pick_after", [])): rep[f"__after_pick{k}__"] = nxt(next(i for i, x in enumerate(B) if x["id"] == pid) + 1)
    last = B[-1]["id"]; rep["__after_recap__"] = next(x["id"] for i, x in enumerate(B) if x["id"] > "" and any(a.get("kind") == "recap" for a in x.get("actions", [])) and False) if False else None
    recap_i = next(i for i, x in enumerate(B) if any(a.get("kind") == "recap" for a in x.get("actions", []))) if "outro" in marks else None
    if recap_i is not None: rep["__after_recap__"] = B[recap_i + 2]["id"]; rep["__after_disc__"] = B[recap_i + 3]["id"]
    for x in B:
        for a in x.get("actions", []):
            if isinstance(a.get("until"), str) and a["until"] in rep: a["until"] = rep[a["until"]]
    ep = {"meta": {**cfg["meta"], "symbol": "NIFTY", "name": "Nifty 50", "exchange": "NSE", "ticker": "^NSEI"}, "voice": cfg.get("voice", {"sample": "voice_08_m.wav", "temp": 0.7, "speed": 1.3}), "instruments": instruments, "beats": B}
    if ctx["chains"]:
        keys = ("symbol", "name", "expiry", "spot", "sample", "rows", "pcr", "call_wall", "put_wall", "max_pain", "top_call_add", "top_put_add"); ep["chains"] = {k: {kk: c_[kk] for kk in keys} for k, c_ in ctx["chains"].items()}; ep["sample"] = any(c_.get("sample") for c_ in ctx["chains"].values())
    if "heatmap" in ctx: ep["heatmap"] = ctx["heatmap"]
    instruments.update(ctx.get("extra_instruments", {}))
    if "screener_page" in ctx: ep["screener"] = ctx["screener_page"]
    if "record_page" in ctx: ep["record"] = ctx["record_page"]
    if "picks" in ctx and cfg.get("record_picks"): tracker.add_picks(ctx["picks"])
    out = HERE.parent / "episodes" / "_built"; out.mkdir(exist_ok=True); p = out / (Path(cfg_path).stem + ".json"); json.dump(ep, open(p, "w"), ensure_ascii=False, indent=1); return p, ep
if __name__ == "__main__":
    p, ep = expand(sys.argv[1]); print("built", p, len(ep["beats"]), "beats")
