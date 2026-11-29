# HAL explainer video pipeline

1. `script.json`: narration chunks (Hinglish, English terms in Devanagari; Latin script breaks the Hindi tokenizer).
2. `python tts.py`: Pocket TTS Hindi (voice_08_m from the model repo) -> `narration.wav` (1.2x) + `timeline.json`.
3. Envelope for the audio-reactive bars: see commit notes (RMS per 1/25 s -> `envelope.json`).
4. `python build_data.py`: candles/indicators/timeline -> `data.js`.
5. `node render.mjs still OUT t1 t2 ...` to preview frames; `node render.mjs video START END OUT.mp4` to render.
   Render in segments and mux `narration.wav` with ffmpeg.

Fonts (not committed): Inter latin 500/700/800 and Noto Sans Devanagari 400/700/800 woff2 from @fontsource into `fonts/`.
Model attribution: Pocket TTS Hindi (saryps-labs, CC-BY-4.0). Credit it in the video description.
Educational content only, not investment advice.
