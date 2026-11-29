"""Assemble narration.wav + timeline.json from per-beat speech, beat `hold`s and engine-computed `autohold`s (no TTS needed)."""
import json, sys, numpy as np, scipy.io.wavfile as wav
from pathlib import Path
def assemble(ep_path, autohold=None):
    ep = json.load(open(ep_path)); build = Path(__file__).parent / "build" / Path(ep_path).stem; sp = json.load(open(build / "speech.json")); sr = sp["sr"]
    parts, tl, t = [], [], 0.0; autohold = autohold or {}
    for b in ep["beats"]:
        _, a = wav.read(build / "beats" / f'{b["id"]}.wav'); a = a.astype(np.float32) / 32768.0 if a.dtype == np.int16 else a.astype(np.float32); dur = len(a) / sr
        hold = b.get("hold", 0) + autohold.get(b["id"], 0); pad = hold + sp["gap"]
        parts += [a, np.zeros(int(pad * sr), np.float32)]; tl.append({"id": b["id"], "start": round(t, 3), "speech_end": round(t + dur, 3), "end": round(t + dur + pad, 3)}); t += dur + pad
    wav.write(build / "narration.wav", sr, np.concatenate(parts)); json.dump({"total": round(t, 3), "beats": tl}, open(build / "timeline.json", "w"), indent=1); return t
if __name__ == "__main__": print("TOTAL", round(assemble(sys.argv[1]), 1))
