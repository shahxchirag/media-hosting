"""Generate narration per chunk with Pocket TTS Hindi (voice_08_m), write audio/ and timeline.json."""
import json, sys, time, numpy as np, torch, scipy.io.wavfile as wav
from pathlib import Path
from huggingface_hub import hf_hub_download
from pocket_tts import TTSModel
TEMP = 0.7; GAP = 0.28; OUT = Path("audio"); OUT.mkdir(exist_ok=True)
voice = hf_hub_download("saryps-labs/pocket-tts-hindi", "samples/voice_08_m.wav")
m = TTSModel.load_model(config="hf://saryps-labs/pocket-tts-hindi/config.yaml", temp=TEMP, quantize=True)
st = m.get_state_for_audio_prompt(voice); sr = m.sample_rate
chunks = json.load(open("script.json"))["chunks"]
parts, tl, t = [], [], 0.0; gap = np.zeros(int(GAP*sr), np.float32)
for c in chunks:
    words = len(c["text"].split()); best = None
    for seed in range(1, 7):
        torch.manual_seed(seed); a = m.generate_audio(st, c["text"]).numpy().astype(np.float32)
        per = len(a)/sr/words
        if 0.2 <= per <= 0.55: best = a; break           # sane speech rate; else retry (runaway / skipped words)
        if best is None or abs(per-0.35) < abs(len(best)/sr/words-0.35): best = a
    d = len(best)/sr; tl.append({"id": c["id"], "text": c["text"], "start": round(t,3), "end": round(t+d,3)})
    print(f'{c["id"]} {d:.1f}s ({d/words:.2f}s/word) seed={seed}', flush=True)
    parts += [best, gap]; t += d + GAP
a = np.concatenate(parts); wav.write("narration_raw.wav", sr, a)
SPEED = 1.2   # pitch-preserving speed-up: faster, more energetic delivery
import subprocess
subprocess.run(["ffmpeg","-v","error","-y","-i","narration_raw.wav","-filter:a",f"atempo={SPEED}","narration.wav"],check=True)
for c in tl: c["start"]=round(c["start"]/SPEED,3); c["end"]=round(c["end"]/SPEED,3)
a = a[::1]; sr_total = len(a)/sr/SPEED
json.dump({"total": round(sr_total,3), "chunks": tl}, open("timeline.json","w"), ensure_ascii=False, indent=1)
print("TOTAL", round(sr_total,1), "s")
