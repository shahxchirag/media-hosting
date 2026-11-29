"""episode.json -> build/<name>/narration.wav (+speed-up) and timeline.json (start/end per beat, in final seconds)."""
import json, re, sys, hashlib, subprocess, numpy as np, torch, scipy.io.wavfile as wav
from pathlib import Path
from huggingface_hub import hf_hub_download
from pocket_tts import TTSModel
from translit import prep
ep_path = Path(sys.argv[1]); ep = json.load(open(ep_path)); out = Path("build") / ep_path.stem; out.mkdir(parents=True, exist_ok=True)
cache = Path("build/_tts_cache"); cache.mkdir(parents=True, exist_ok=True)
V = ep.get("voice", {}); SPEED = V.get("speed", 1.2); TEMP = V.get("temp", 0.7); GAP_PART = 0.14; GAP_BEAT = V.get("beat_gap", 0.3)
voice = hf_hub_download("saryps-labs/pocket-tts-hindi", "samples/" + V.get("sample", "voice_08_m.wav"))
m = TTSModel.load_model(config="hf://saryps-labs/pocket-tts-hindi/config.yaml", temp=TEMP, quantize=True)
st = m.get_state_for_audio_prompt(voice); sr = m.sample_rate
def split_parts(say):
    parts = [p.strip() for p in re.split(r"[,.;?!।]\s+|[?!।]$|[.]$", say) if p and p.strip()]
    res = []
    for p in parts:
        w = p.split()
        while len(w) > 13: k = len(w)//2 if len(w) < 26 else 12; res.append(" ".join(w[:k])); w = w[k:]
        res.append(" ".join(w))
    return res
def speak(text):
    key = hashlib.md5(f"{text}|{TEMP}|{V.get('sample')}".encode()).hexdigest(); f = cache / f"{key}.npy"
    if f.exists(): return np.load(f)
    n = len(text.split()); best = None
    for seed in range(1, 8):
        torch.manual_seed(seed); a = m.generate_audio(st, text).numpy().astype(np.float32); per = len(a)/sr/n
        if 0.2 <= per <= 0.6: best = a; break
        if best is None or abs(per-.35) < abs(len(best)/sr/n-.35): best = a
    np.save(f, best); return best
beats_dir = out / "beats"; beats_dir.mkdir(exist_ok=True); speech = {}
for b in ep["beats"]:
    segs = []
    for p in split_parts(b["say"]):
        segs += [speak(prep(p)), np.zeros(int(GAP_PART*sr), np.float32)]
    a = np.concatenate(segs[:-1]); wav.write(beats_dir/f'{b["id"]}_raw.wav', sr, a)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", beats_dir/f'{b["id"]}_raw.wav', "-filter:a", f"atempo={SPEED}", beats_dir/f'{b["id"]}.wav'], check=True)
    speech[b["id"]] = round(len(a)/sr/SPEED, 3); print(f'{b["id"]}: {speech[b["id"]]:.1f}s  "{prep(b["say"])[:70]}"', flush=True)
json.dump({"sr": sr, "gap": GAP_BEAT, "speech": speech}, open(out/"speech.json", "w"), indent=1)
