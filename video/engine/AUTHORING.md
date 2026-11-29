# Daily video from one JSON

```
python fetch_data.py HAL.NS          # candles (daily 2y + weekly 5y), automatic inside make_video
python analyze.py HAL.NS             # verified facts: swing points, zones + touch counts, MAs, RSI, volume ratio (daily + weekly)
# write ../episodes/<name>.json  (by hand or with PROMPT_FOR_LLM.md)
python make_video.py ../episodes/<name>.json        # voice -> timing -> render -> out/<name>.mp4
python make_video.py ../episodes/<name>.json --check  # timing check only (fast)
```
Needs: Python env with `pocket-tts scipy cmudict`, Node + Playwright (Chromium), ffmpeg, Inter font woff2 files in `fonts/`.

## Episode file
```json
{ "meta": {"symbol":"HAL","name":"Hindustan Aeronautics","exchange":"NSE","ticker":"HAL.NS","date":"2026-11-27","channel":"Investonks"},
  "voice": {"sample":"voice_08_m.wav","temp":0.7,"speed":1.2},
  "beats": [ { "id":"b01", "say":"...", "caption":"...", "tf":"1D", "page":"chart", "hold":0.5, "actions":[ ... ] } ] }
```
**say**: Hindi in Devanagari, English words and numbers in Latin letters. The converter spells English in Devanagari (glossary.json overrides) and
speaks numbers in English, rounded (4,644 -> "forty six fifty"). Write the number you want spoken ("5100", not "5074").
**caption**: English subtitle. **tf**: `1D` or `1W` (cursor clicks the button when it changes). **page**: `chart` or `stats` (cursor switches tabs).
**hold**: extra seconds after speech. The engine also auto-extends beats so the cursor work always fits.
Each action has `at` (seconds into the beat when the mouse goes down). Objects only show on the timeframe they were drawn on (or `tfs`).
`until:"b17"` hides an object from the start of that beat (declutter).

## Anchors
`["2026-08-17","H"]` = that bar's High (`H L C O`), `["last","C"]`, `["last-5","L"]`, `["last+3",5675]`, `["end",5150]`, `["2026-09-29",4549]`,
and `["end","@tl1"]` = price on trendline/hline `tl1` at that date. On weekly, any date inside the week works.

## Actions (`do`)
| do | fields |
|---|---|
| hline | price, color, dashed, label, labelSide(left/right), from |
| trendline | id, p1, p2, extend, color, label, dx, dy, dur |
| arrow | p1, p2, color |
| zone | from, to(default end), top, bottom, color, fill, label, labelSide, dx, dy |
| polygon / polyline | points[], color, fill, label |
| measure | p1, p2, color, nobars (price-range tool with % label) |
| marker | pos, text, color, dx, dy (numbered circle) |
| text | pos, text, color, side(left/right/center), dx, dy, arrow_to |
| ellipse | pos, rx, ry, color |
| volhl | pos(date), text (highlight a volume bar) |
| indicator | periods[], colors[], until (moving averages via the Indicators dialog) |
| hover | pos, dur (cursor rests on a candle, legend shows its values) |
| scroll | to: `top` / `pros` / `quarters` or pixels (stats tab scrolls) |
| mark | target: `company`, `ratio:ROE`, `pros:1`, `cons:0`, `q:Sales:Sep 2026`, `qrow:OPM %` (cursor highlights it) |
| ratio_add | label, value (types a new ratio into the "Add ratio" box) |
| overlay | kind: disclaimer / subscribe |
| remove | ids[] (cursor selects and deletes) |
Colors: red green blue orange yellow purple cyan white pink gray or any hex.

## Stats tab (`"stats"` object in the episode)
Screener-style page: `company, price, chg, date, links, ratios[[label,value]...], pros[], cons[], quarters{title,sub,cols[],rows[[label,v1..]...]}`.
Fill it from a source you are licensed to use; figures on screen are labelled approximate.

## Guardrails
- Draw only levels in `analyze.py` output (zones, swing points, MAs). Never invent a price.
- Keep fundamentals approximate and labelled; sources differ.
- Keep the disclaimer beat. Educational framing; no buy/sell calls or price targets.
