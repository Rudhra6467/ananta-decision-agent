# India read model (V0) — data through 2026-12-22, built 2026-12-23T08:00:30+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-22: Nifty 25,465. Nifty is above both its 50- and 200-day averages: an uptrend; +3.2% from the 50-day, +6.1% from the 200-day; 58% of the liquid 250 are above their 200-day.
- Stock paper book: 323 open positions; realised Rs +323,944 on the hold_20d exits across campaigns.
- New for the next session: 5 CTL, 3 PULL, 6 REV.
- SP1 index line: Wed 23 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN). Book over 39 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 33 scored trade(s) (2 scored late), index +794 bp, one option lot Rs 81,263 with realistic fills.
- Against the reference traders (1 session): Ananta held 14 of the top 20 trips, passed on 0, had no rule for 4; its picks sat at the 41st percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| RATNAVEER | PULL | 411.65 | pullback in an uptrend: volume 0.8x its 20-day, -11.4% from the 20-day average, +63.9% from the 200-day, liquidity rank 158 |
| TFCILTD | PULL | 156.66 | pullback in an uptrend: volume 3.6x its 20-day, -8.6% from the 20-day average, +41.0% from the 200-day, liquidity rank 118 |
| WELSPUNLIV | PULL | 261.2 | pullback in an uptrend: volume 1.3x its 20-day, -8.3% from the 20-day average, +43.2% from the 200-day, liquidity rank 231 |
| SUZLON | REV | 31.02 | oversold reversal (RSI under 30, P01): volume 2.1x its 20-day, -10.5% from the 20-day average, -32.3% from the 200-day, liquidity rank 95 |
| SOUTHBANK | REV | 47.76 | oversold reversal (RSI under 30, P01): volume 1.9x its 20-day, -14.6% from the 20-day average, +2.9% from the 200-day, liquidity rank 240 |
| MANAPPURAM | REV | 239.0 | oversold reversal (RSI under 30, P01): volume 0.5x its 20-day, -9.0% from the 20-day average, -22.1% from the 200-day, liquidity rank 149 |
| JIOFIN | REV | 201.78 | oversold reversal (RSI under 30, P01): volume 2.0x its 20-day, -6.4% from the 20-day average, -13.5% from the 200-day, liquidity rank 71 |
| HYUNDAI | REV | 1833.3 | oversold reversal (RSI under 30, P01): volume 1.1x its 20-day, -6.2% from the 20-day average, -8.0% from the 200-day, liquidity rank 161 |
| TIINDIA | REV | 2014.9 | oversold reversal (RSI under 30, P01): volume 1.1x its 20-day, -8.1% from the 20-day average, -24.4% from the 200-day, liquidity rank 250 |
| SYRMA | CTL | 1690.2 | random control: no edge is claimed, it is the yardstick: volume 0.8x its 20-day, +4.6% from the 20-day average, +28.0% from the 200-day, liquidity rank 127 |
| JSWENERGY | CTL | 482.5 | random control: no edge is claimed, it is the yardstick: volume 0.4x its 20-day, -1.6% from the 20-day average, -8.3% from the 200-day, liquidity rank 235 |
| ITC | CTL | 301.9 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, -0.5% from the 20-day average, +5.2% from the 200-day, liquidity rank 24 |
| GRASIM | CTL | 3061.5 | random control: no edge is claimed, it is the yardstick: volume 0.7x its 20-day, -2.1% from the 20-day average, +1.0% from the 200-day, liquidity rank 133 |
| IDFCFIRSTB | CTL | 81.0 | random control: no edge is claimed, it is the yardstick: volume 0.7x its 20-day, -4.0% from the 20-day average, +5.1% from the 200-day, liquidity rank 134 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 20 | 93 | +93,306 | +32,319 | 0.4838709677419355 | 0.3632568982588637 |
| CTL | random control: no edge is claimed, it is the yardstick | 64 | 156 | +83,422 | +33,103 | 0.4166666666666667 | 0.13463893241083008 |
| PULL | pullback in an uptrend | 15 | 86 | +4,548 | +7,800 | 0.38372093023255816 | 0.018190452419912257 |
| REV | oversold reversal (RSI under 30, P01) | 12 | 80 | +142,669 | -6,829 | 0.55 | 0.5039231278366172 |

## LifeSci-AI watch (LS1, shadow)

LifeSci-AI watch (LS1, a shadow; no decision uses it): 21 companies watched, 21 with a bar on the last evening; 17 above their 200-day average and 17 above their 50-day. The paper book holds 7 (ACUTAAS, BIOCON, DIVISLAB, GLENMARK, LAURUSLABS, NAVINFLUOR, SUNPHARMA) and picked 0 for the next session. 0 of 20 rows scored: nothing is read into the group's returns yet. Latest quarters of the 21 watched companies, read by the results playbook: 4 mixed, 2 not comparable, 6 stronger, 9 weaker. Suggestions to Madhav: keep watching: DIVISLAB, NAVINFLUOR; note risk: JUBLPHARMA, NEULANDLAB, PIIND, ZYDUSLIFE; review holding: BIOCON, DRREDDY, SUNPHARMA, GLENMARK; study case: SYNGENE, ACUTAAS; watch for setup: SAILIFE, PPLPHARMA, GLAND. Words to Madhav, never orders; no decision reads them. Since 2026-10-16, the 21 watched companies made 381 exchange announcements: 35 results, 20 regulatory, 9 deal, 0 ai, 0 policy. Company disclosures, not verdicts; no decision reads them. 82 of 83 investor presentations, press releases and call transcripts read since 2026-10-16; 7 companies name AI in their own words (BIOCON, JUBLPHARMA, NAVINFLUOR, NEULANDLAB, SAILIFE, SYNGENE, ZYDUSLIFE). The companies' own words, not proof.

## SP1 index line

Wed 23 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN). Book over 39 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 33 scored trade(s) (2 scored late), index +794 bp, one option lot Rs 81,263 with realistic fills

## Jobs

- autologin: ok
- dryrun_realtime: ok
- evening: ok
- evening_zerodha: ok
- factmap: PROBLEM exit 1: no error line in the log tail (that run ended Wed 23 Dec 00:30)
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
- spreads: PROBLEM stuck: running (pid 22868) with no output for 21 h, since Tue 22 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Tue 22 Dec 20:40 Toronto); by hand only if it fails, Wed 23 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Thu 24 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '66 of 30 nightly runs; 43 clean sessions in a row (the gate needs 30 in a row)', 'D16': '60 of 30 snapshots', 'D32': '2026-12-19: knows 17 of 18, unknowns 7 of 7, why 3 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 38 of 39: FAIL; 5 of 13 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
