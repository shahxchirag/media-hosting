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
| screener | runs rules over `universe.json`, shows the table, then one chart walk-through per match with trigger/invalidation levels |
| track_record | backtest of the same screen (or `tracker.json` once live picks exist). Always shows winners AND losers |
| outro | recap card, comment prompt, disclaimer, subscribe |

## Data
- Prices: Yahoo Finance (daily, weekly, 5m, any ticker). Index volume is 0 on Yahoo, so no VWAP.
- Option chain: **normalized JSON file you provide** at `data/chain/NIFTY.json` (schema in `chainlib.py`). Produce it from a licensed source
  (broker API / NSE data subscription). The engine does NOT scrape NSE. If the file is missing, a SAMPLE chain is generated and the video is watermarked "SAMPLE OPTION DATA".
- Picks history: `python tracker.py add|update|report` writes `data/tracker.json` (local for now, not in git). Later commit it so history is versioned.

## Persona
`persona/senior.json`: lines in Devanagari+English (`say`) with Hinglish captions (`cap`). Edit freely; lines rotate by date seed.
Guardrail baked into track_record: boast lines are chosen from real stats and are always followed by the losers and the "backtest, not live calls" note.
