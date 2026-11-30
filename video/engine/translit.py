"""Turn mixed Hindi (Devanagari) + English (Latin) + digits into pure Devanagari the Hindi TTS can read.
 - digits -> English number words (rounded: >=1000 to nearest 50, 100..999 to nearest 10)
 - English words -> glossary override, else CMU dict phonemes -> Devanagari, ALLCAPS (<=5 letters) -> spelled letters
"""
import re, json
from pathlib import Path
import cmudict
_CMU = cmudict.dict(); _GLOSS = json.load(open(Path(__file__).with_name("glossary.json")))
ONES = ["", "वन","टू","थ्री","फोर","फाइव","सिक्स","सेवन","एट","नाइन","टेन","इलेवन","ट्वेल्व","थर्टीन","फोर्टीन","फिफ्टीन","सिक्स्टीन","सेवेंटीन","एटीन","नाइनटीन"]
TENS = ["", "", "ट्वेंटी","थर्टी","फोर्टी","फिफ्टी","सिक्स्टी","सेवेंटी","एटी","नाइंटी"]
LET = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ", "ए बी सी डी ई एफ जी एच आई जे के एल एम एन ओ पी क्यू आर एस टी यू वी डब्ल्यू एक्स वाई ज़ेड".split()))
def num2(n): return "ज़ीरो" if n == 0 else ONES[n] if n < 20 else TENS[n//10] + (" " + ONES[n%10] if n % 10 else "")
def say_int(n):
    """Spoken (rounded) English-style number. 5150 -> 'fifty one fifty', 4600 -> 'forty six hundred', 22400 -> 'twenty two thousand four hundred'."""
    if n < 100: return num2(n)
    if n < 1000: n = round(n / 10) * 10; h, r = divmod(n, 100); return ONES[h] + " हंड्रेड" + (" " + num2(r) if r else "")
    if n >= 10000: n = round(n / 100) * 100; th, r = divmod(n, 1000); s = num2(th) + " थाउज़ेंड"; return s + (" " + ONES[r//100] + " हंड्रेड" if r else "")
    n = round(n / 50) * 50; h, r = divmod(n, 100)
    if h < 10 or h >= 10 and False: pass
    return num2(h) + (" " + (num2(r) if r else "हंड्रेड"))
V = {"AA":("आ","ा"),"AE":("ऐ","ै"),"AH":("अ",""),"AO":("ऑ","ॉ"),"AW":("आउ","ाउ"),"AY":("आइ","ाइ"),"EH":("ए","े"),"EY":("ए","े"),"IH":("इ","ि"),"IY":("ई","ी"),
     "OW":("ओ","ो"),"OY":("ऑय","ॉय"),"UH":("उ","ु"),"UW":("ऊ","ू")}
C = {"B":"ब","CH":"च","D":"ड","DH":"द","F":"फ","G":"ग","HH":"ह","JH":"ज","K":"क","L":"ल","M":"म","N":"न","P":"प","R":"र","S":"स","SH":"श","T":"ट","TH":"थ","V":"व","W":"व","Y":"य","Z":"ज़","ZH":"ज़"}
def phones_to_deva(ph):
    out, pend = "", False   # pend: last emitted char is a bare consonant (may take a matra / halant)
    for p in ph:
        base = re.sub(r"\d", "", p)
        if base == "ER": out += ("" if pend else "अ") + "र"; pend = True; continue
        if base in V:
            ind, mat = V[base]
            if pend: out += mat
            else: out += ind
            pend = False
        elif base == "NG": out += ("ं" if pend else "अं") + "ग"; pend = True
        elif base in C:
            if pend: out += "्"
            out += C[base]; pend = True
    return out
def word(w):
    lw = w.lower()
    if lw in _GLOSS: return _GLOSS[lw]
    if w.isupper() and 2 <= len(w) <= 5 and w.isalpha(): return " ".join(LET[c] for c in w)
    if lw in _CMU: return phones_to_deva(_CMU[lw][0])
    if lw.endswith("s") and lw[:-1] in _GLOSS: return _GLOSS[lw[:-1]] + "्स" if False else _GLOSS[lw[:-1]] + "स"
    return " ".join(LET.get(c.upper(), c) for c in w) if w.isalpha() else w
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
def number(tok):
    s = tok.replace(",", "")
    if "." in s: a, b = s.split("."); return say_int(int(a)) + " पॉइंट " + " ".join(ONES[int(d)] if d != "0" else "ज़ीरो" for d in b)
    return say_int(int(s))
def prep(text):
    for k_, v_ in (("USD/INR", "dollar rupee"), ("S&P 500", "S and P five hundred"), ("10Y", "10 year"), ("P/E", "PE"), ("M&M", "Mahindra")): text = text.replace(k_, v_)
    text = re.sub(r"\b(\d{1,2}):(\d{2})\b", lambda m: " " + num2(int(m.group(1))) + ("" if m.group(2) == "00" else " " + (num2(int(m.group(2))) if m.group(2)[0] != "0" else "ओ " + ONES[int(m.group(2)[1])])) + " ", text)
    text = re.sub(r"(\d)x\b", r"\1 times", text)
    text = text.replace("%", " percent").replace("&", " and ").replace("₹", " rupees ")
    out = []
    for tok in re.split(r"\s+", text.strip()):
        t = tok.strip(".,;:!?()\"'")
        if not t: continue
        if t.lower() in _GLOSS: out.append(_GLOSS[t.lower()])                      # whole-token glossary hit (tickers like BAJAJ-AUTO)
        elif re.search(r"[ऀ-ॿ]", t): out.append(t)                          # already Devanagari
        elif NUM.fullmatch(t): out.append(number(t))
        elif re.fullmatch(r"[A-Za-z][A-Za-z\-]*[A-Za-z]?\d?[A-Za-z]?", t) or t.isalpha():
            out.append(" ".join(word(p) for p in t.split("-") if p))
        elif NUM.search(t): out.append(NUM.sub(lambda m: " " + number(m.group()) + " ", t).strip())
        else: out.append(t)
    return re.sub(r"\s+", " ", " ".join(out))
if __name__ == "__main__":
    for s in ["HAL आज 5074 पर क्लोज़ हुआ और 3 percent से ज़्यादा उछला", "support zone 4550 से 4650, resistance 5150", "order book 2.5 lakh crore, ROE 24%", "all-time high 5675, trend line, moving average, educational purpose, investment advice", "volume 3x average, breakout above 5150, setup fail, Tejas Mk1A deliveries", "RSI 62, 20 DMA, PE 31 times, 22400"]:
        print(s, "\n  ->", prep(s))
