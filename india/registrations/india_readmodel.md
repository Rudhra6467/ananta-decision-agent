# India read model (V0) — data through 2026-12-23, built 2026-12-24T07:48:46+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-23: Nifty 25,526. Nifty is above both its 50- and 200-day averages: an uptrend; +3.2% from the 50-day, +6.3% from the 200-day; 59% of the liquid 250 are above their 200-day.
- Stock paper book: 329 open positions; realised Rs +323,842 on the hold_20d exits across campaigns.
- New for the next session: 5 CTL, 1 REV.
- SP1 index line: Thu 24 Dec: 8 index decisions recorded, traded BANKNIFTY at D3 (short, exit NEXTOPEN). Book over 40 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 33 scored trade(s) (2 scored late), index +794 bp, one option lot Rs 81,263 with realistic fills.
- Against the reference traders (1 session): Ananta held 15 of the top 20 trips, passed on 0, had no rule for 2; its picks sat at the 16th percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| RATNAVEER | REV | 329.35 | oversold reversal (RSI under 30, P01): volume 0.2x its 20-day, -28.6% from the 20-day average, +30.7% from the 200-day, liquidity rank 159 |
| SONACOMS | CTL | 978.8 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, +1.6% from the 20-day average, +35.6% from the 200-day, liquidity rank 130 |
| VOLTAS | CTL | 1177.3 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, -2.6% from the 20-day average, -5.7% from the 200-day, liquidity rank 202 |
| HCLTECH | CTL | 1425.0 | random control: no edge is claimed, it is the yardstick: volume 0.3x its 20-day, -3.2% from the 20-day average, +9.8% from the 200-day, liquidity rank 26 |
| RECLTD | CTL | 282.4 | random control: no edge is claimed, it is the yardstick: volume 1.4x its 20-day, -2.7% from the 20-day average, -14.2% from the 200-day, liquidity rank 182 |
| ONGC | CTL | 217.89 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, -1.2% from the 20-day average, -12.4% from the 200-day, liquidity rank 88 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 18 | 95 | +90,110 | +41,492 | 0.47368421052631576 | 0.3438440122225963 |
| CTL | random control: no edge is claimed, it is the yardstick | 64 | 161 | +87,019 | +40,519 | 0.4161490683229814 | 0.14078785862444512 |
| PULL | pullback in an uptrend | 17 | 87 | +610 | +19,947 | 0.3793103448275862 | 0.005935078441627334 |
| REV | oversold reversal (RSI under 30, P01) | 17 | 81 | +146,102 | -735 | 0.5555555555555556 | 0.5050564342953959 |

## LifeSci-AI watch (LS1, shadow)

LifeSci-AI watch (LS1, a shadow; no decision uses it): 21 companies watched, 21 with a bar on the last evening; 17 above their 200-day average and 16 above their 50-day. The paper book holds 7 (ACUTAAS, BIOCON, DIVISLAB, GLENMARK, LAURUSLABS, NAVINFLUOR, SUNPHARMA) and picked 0 for the next session. 0 of 20 rows scored: nothing is read into the group's returns yet. Latest quarters of the 21 watched companies, read by the results playbook: 4 mixed, 2 not comparable, 6 stronger, 9 weaker. Suggestions to Madhav: keep watching: DIVISLAB, NAVINFLUOR; note risk: JUBLPHARMA, NEULANDLAB, PIIND, ZYDUSLIFE; review holding: BIOCON, SUNPHARMA, GLENMARK; study case: SYNGENE, ACUTAAS, DRREDDY; watch for setup: SAILIFE, PPLPHARMA, GLAND. Words to Madhav, never orders; no decision reads them. Since 2026-10-16, the 21 watched companies made 384 exchange announcements: 35 results, 20 regulatory, 9 deal, 0 ai, 0 policy. Company disclosures, not verdicts; no decision reads them. 82 of 83 investor presentations, press releases and call transcripts read since 2026-10-16; 7 companies name AI in their own words (BIOCON, JUBLPHARMA, NAVINFLUOR, NEULANDLAB, SAILIFE, SYNGENE, ZYDUSLIFE). The companies' own words, not proof.

## SP1 index line

Thu 24 Dec: 8 index decisions recorded, traded BANKNIFTY at D3 (short, exit NEXTOPEN). Book over 40 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 33 scored trade(s) (2 scored late), index +794 bp, one option lot Rs 81,263 with realistic fills

## Jobs

- autologin: ok
- dryrun_realtime: ok
- evening: ok
- evening_zerodha: ok
- factmap: PROBLEM exit 1: no error line in the log tail (that run ended Thu 24 Dec 00:30)
- kitefill: ok
- morning: ok
- morningview: ok
- nightly: ok
- ohl1paper.score: ok
- ohl1paper.signal: ok
- openingview: ok
- paper: ok
- postclose: ok
- preopen: ok
- recorder_noon: ok
- rehearsal: ok
- replay: ok
- schedulecheck: ok
- shadowtrader: ok
- sp1paper: ok
- sp1paper.score: ok
- spreads: PROBLEM stuck: running (pid 49747) with no output for 21 h, since Wed 23 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Wed 23 Dec 20:40 Toronto); by hand only if it fails, Sun 27 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Mon 28 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '67 of 30 nightly runs; 44 clean sessions in a row (the gate needs 30 in a row)', 'D16': '61 of 30 snapshots', 'D32': '2026-12-19: knows 17 of 18, unknowns 7 of 7, why 3 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 38 of 39: FAIL; 5 of 13 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
