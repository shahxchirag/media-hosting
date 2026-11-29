"""Build data.js (candles, indicators, narration timeline, audio envelope) for render.html."""
import json
R = json.load(open("candles.json")); C = [r[4] for r in R]; n = len(C)
def sma(k): return [None if i < k-1 else round(sum(C[i-k+1:i+1])/k, 2) for i in range(n)]
g=[max(C[i]-C[i-1],0) for i in range(1,n)]; l=[max(C[i-1]-C[i],0) for i in range(1,n)]
ag=sum(g[:14])/14; al=sum(l[:14])/14
for i in range(14,len(g)): ag=(ag*13+g[i])/14; al=(al*13+l[i])/14
data = {"candles": R, "sma": {k: sma(k) for k in (20,50,100,200)}, "rsi": round(100-100/(1+ag/al),1),
        "timeline": json.load(open("timeline.json")), "envelope": json.load(open("envelope.json"))}
open("data.js","w").write("window.DATA = " + json.dumps(data, ensure_ascii=False) + ";")
print("data.js ok", n, "candles, rsi", data["rsi"])
