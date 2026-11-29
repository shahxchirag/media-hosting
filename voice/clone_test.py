"""Pocket TTS Hindi voice-clone test (CPU).

    pip install pocket-tts scipy
    python clone_test.py reference_20s.wav [--quantize]

Writes out/<ref>_<test>.wav and prints the real-time factor for each.
"""
import sys, time
from pathlib import Path
import scipy.io.wavfile as wav
from pocket_tts import TTSModel

CONFIG = "hf://saryps-labs/pocket-tts-hindi/config.yaml"
QUANT = "--quantize" in sys.argv
refs = [a for a in sys.argv[1:] if not a.startswith("--")] or ["reference_20s.wav"]

# Model was trained on unpunctuated Hindi, so keep text unpunctuated.
TESTS = {
    "t1_plain": "नमस्ते दोस्तों आज के बाज़ार में निफ्टी ने दिन भर सीमित दायरे में कारोबार किया",
    "t2_devanagari_terms": "निफ्टी सपोर्ट के ऊपर टिका रहा लेकिन रेजिस्टेंस के पास रुक गया कल इन दोनों लेवल पर नज़र रखना",
    "t3_latin_word": "आज का support level बहुत महत्वपूर्ण है",
    "t4_long": "आज निफ्टी पचास ने बाईस हज़ार चार सौ के स्तर पर बंद किया पुट कॉल रेशियो एक के ऊपर रहा जो बताता है कि बाज़ार में खरीदारी का रुझान बना हुआ है",
}

t0 = time.time()
model = TTSModel.load_model(config=CONFIG, quantize=QUANT)
print(f"model loaded in {time.time()-t0:.1f}s (quantize={QUANT})")
out = Path("out"); out.mkdir(exist_ok=True)
for ref in refs:
    t0 = time.time()
    state = model.get_state_for_audio_prompt(ref)
    print(f"[{ref}] voice encoded in {time.time()-t0:.1f}s")
    for name, text in TESTS.items():
        t0 = time.time()
        audio = model.generate_audio(state, text).numpy()
        took = time.time() - t0
        secs = len(audio) / model.sample_rate
        tag = Path(ref).stem + ("_int8" if QUANT else "")
        wav.write(out / f"{tag}_{name}.wav", model.sample_rate, audio)
        print(f"  {name}: {secs:.1f}s audio in {took:.1f}s (x{secs/took:.2f} real time)")
