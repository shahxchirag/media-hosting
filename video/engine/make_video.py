#!/usr/bin/env python
"""One command: python make_video.py episodes/<name>.json [--no-tts] [--check] [--segments N]
fetch data -> narration (TTS) -> build page -> render in parallel segments -> mux audio -> out/<name>.mp4"""
import json, shutil, subprocess, sys, os
from pathlib import Path
HERE = Path(__file__).parent; ROOT = HERE.parent
args = [a for a in sys.argv[1:] if not a.startswith("--")]; flags = {a for a in sys.argv[1:] if a.startswith("--")}
ep_path = Path(args[0]).resolve(); name = ep_path.stem; ep = json.load(open(ep_path))
if ep.get("type") == "daily":                       # modular daily config -> expanded episode (beats, data-driven narration, persona)
    sys.path.insert(0, str(HERE)); from expand import expand
    ep_path, ep = expand(ep_path); ep_path = Path(ep_path).resolve()
build = HERE / "build" / name; build.mkdir(parents=True, exist_ok=True)
SEG = int(next((f.split("=")[1] for f in flags if f.startswith("--segments=")), 4))
run = lambda *c, **k: subprocess.run([str(x) for x in c], check=True, cwd=HERE, **k)
# 1 data
sys.path.insert(0, str(HERE)); from datalib import load_symbol
if "instruments" in ep:
    syms = {}
    for sym, ins in ep["instruments"].items():
        d = load_symbol(ins["ticker"], intraday=ins.get("intraday", False), refresh="--refresh" in flags)
        syms[sym] = {"name": ins.get("name", sym), "exchange": ins.get("exchange", "NSE"), "daily": d["daily"], "weekly": d["weekly"]}
        if "intraday" in d: syms[sym]["intraday"] = [r for r in d["intraday"] if r[0][11:16] < "15:30"]
    data = {"symbols": syms}
else:
    d = HERE / "data" / f"{ep['meta']['ticker']}.json"
    if not d.exists() or "--refresh" in flags: run(sys.executable, "fetch_data.py", ep["meta"]["ticker"])
# 2 narration (speech per beat, cached) then assemble with auto-holds
if "--no-tts" not in flags: run(sys.executable, "tts_episode.py", ep_path)
sys.path.insert(0, str(HERE)); from assemble import assemble
data = data if "instruments" in ep else json.load(open(d)); autohold = {}
def bundle():
    tl = json.load(open(build / "timeline.json"))
    shutil.copy(HERE / "player.html", build / "player.html"); (build / "fonts").mkdir(exist_ok=True)
    for f in (HERE / "fonts").glob("*.woff2"): shutil.copy(f, build / "fonts" / f.name)
    (build / "episode_data.js").write_text("window.EPISODE=" + json.dumps(ep, ensure_ascii=False) + ";window.TIMELINE=" + json.dumps(tl) + ";window.DATA=" + json.dumps(data) + ";")
    return tl
for it in range(40):   # give each beat enough time for its cursor work; shifts later beats, so re-check until stable
    assemble(ep_path, autohold); tl = bundle()
    res = subprocess.run(["node", "render.mjs", str(build), "check"], cwd=HERE, capture_output=True, text=True); out = res.stdout
    over = json.loads([l for l in out.splitlines() if l.startswith("OVER ")][0][5:]); bad = [(b["id"], over[b["id"]]) for b in ep["beats"] if over[b["id"]] > .02]
    if not bad: break
    autohold[bad[0][0]] = autohold.get(bad[0][0], 0) + bad[0][1] + .1
print(out.split("OVER")[0].strip()); print("auto-holds:", {k: round(v, 1) for k, v in autohold.items()})
if "--check" in flags: sys.exit(0)
# 4 render segments in parallel, mux
FPS = 25; total_frames = round(tl["total"] * FPS); per = -(-total_frames // SEG); procs = []; parts = []
for i in range(SEG):
    s, e = i * per, min(total_frames, (i + 1) * per)
    if s >= e: break
    out = build / f"seg{i}.mp4"; parts.append(out)
    procs.append(subprocess.Popen(["node", "render.mjs", str(build), "video", str(s / FPS), str(e / FPS), str(out), str(FPS)], cwd=HERE))
for p in procs:
    if p.wait(): sys.exit("render failed")
(build / "list.txt").write_text("".join(f"file '{p}'\n" for p in parts)); Path(HERE / "out").mkdir(exist_ok=True); final = HERE / "out" / f"{name}.mp4"
run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", build / "list.txt", "-i", build / "narration.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", final)
print("DONE", final)
