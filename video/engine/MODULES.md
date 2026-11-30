# Daily show: modules controlled by one JSON

`python make_video.py ../episodes/daily-<date>.json`  (expands modules -> narration -> render -> out/*.mp4; `--check` = timing only)

```json
{ "type":"daily", "meta":{"date":"2026-11-27","channel":"Investonks"}, "persona":"senior",
  "voice":{"sample":"voice_08_m.wav","temp":0.7,"speed":1.3},
  "instruments":{"NIFTY":{"ticker":"^NSEI","name":"Nifty 50","exchange":"NSE","intraday":true}},
  "modules":[ {"type":"intro"}, {"type":"nifty_wrap"}, {"type":"nifty_options","chain_file":"data/chain/NIFTY.json"},
              {"type":"macro","items":[...]}, {"type":"screener","count":3}, {"type":"track_record","lookback":110}, {"type":"outro"} ] }
```
Reorder, remove or repeat modules freely. Each module builds its own beats from data:
| module | what it does |
|---|---|
| intro | persona opening (hook, "do your own research"), promise of the day |
| nifty_wrap | Nifty daily chart + levels, then 5-minute session: gap, opening range, day high/low, prev-day-low break, close location |
| nifty_options | OI chain page: PCR, call/put walls, OI change, max pain, then correlates the walls with the 5-minute chart; teaches OI concepts |
| macro | `items[{title,sub,say,cap}]` -> flow diagram + narration (write items from your research note; cite sources in `note`) |
| sectors | ranks 10 NSE sector indices on the last completed session, heatmap page + global cues, then each top/bottom sector on its own chart with a data-driven explanation (cue move, 60-day correlation, honest 'link weak' when it is). `n` = sectors per side (2 -> ~1:45, 3 -> ~2:15) |
| closing | disclaimer + subscribe (short ending) |
| screener | runs rules over `universe.json`, shows the table, then one chart walk-through per match with trigger/invalidation levels |
| track_record | backtest of the same screen (or `tracker.json` once live picks exist). Always shows winners AND losers |
| outro | recap card, comment prompt, disclaimer, subscribe |

## Data
- Prices: Yahoo Finance (daily, weekly, 5m, any ticker). Index volume is 0 on Yahoo, so no VWAP.
- Sessions: the data layer drops any session still trading (before 15:45 IST), so every module uses the last COMPLETED day.
- Option chain for Nifty AND Bank Nifty (`{"type":"nifty_options","symbol":"BANKNIFTY"}`): **normalized JSON file you provide** at `data/chain/NIFTY.json` (schema in `chainlib.py`). Produce it from a licensed source
  (broker API / NSE data subscription). The engine does NOT scrape NSE. If the file is missing, a SAMPLE chain is generated and the video is watermarked "SAMPLE OPTION DATA".
- Picks history: `python tracker.py add|update|report` writes `data/tracker.json` (local for now, not in git). Later commit it so history is versioned.

## Persona
`persona/senior.json`: lines in Devanagari+English (`say`) with Hinglish captions (`cap`). Edit freely; lines rotate by date seed.
Guardrail baked into track_record: boast lines are chosen from real stats and are always followed by the losers and the "backtest, not live calls" note.

## Getting real option-chain data (no scraping)
1. On NSE's option-chain page click **Download (.csv)** (manually, once a day), or export from your broker.
2. `python chain_adapters.py nse_csv <file.csv> NIFTY <spot> <expiry> <asof>` -> writes `data/chain/NIFTY.json`. Repeat for BANKNIFTY.
3. The next `make_video.py` run uses it and the SAMPLE watermark disappears.
StockMojo's chart is a login/broker-fed live app with no data export, and their terms limit automated use to personal, non-commercial; it is not used as an automated source.

## Stock segment fallbacks + Market Secret (segments.py)
`{"type":"stock_segment"}` picks the variant by rule: crash_day (Nifty <= -2% or breadth < 0.3), rally_day (>= +2% or breadth > 3), research_picks (2+ screen matches), hybrid (1 match + a concept scene), concept_day (none: gap fills / ATR / India VIX / role reversal, rotating by date). `force_variant` overrides for testing.
`{"type":"market_secret","record":true}` ends the episode with a how-it-works lesson: news trigger first (expiry day, VIX spike computed automatically; others via config `flags`), else the least-covered category of the last 60 days; no category repeats within 10 days; repeated titles are rejected; if nothing fresh exists the segment is skipped.
Without an LLM it draws from `lessons_bank.py` (9 starter lessons). To use a model, set ctx["llm"] to a function(prompt)->JSON text; `segments.PROMPT` is the prompt. `record:true` writes `data/topic_log.json` (local for now).
