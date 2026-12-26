# India read model (V0) — data through 2026-12-24, built 2026-12-26T07:47:44+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-24: Nifty 25,280 (revised by Zerodha; first read 25,264, which the stock book decided on). Nifty is above both its 50- and 200-day averages: an uptrend; +2.0% from the 50-day, +5.3% from the 200-day; 55% of the liquid 250 are above their 200-day.
- Stock paper book: 327 open positions; realised Rs +311,352 on the hold_20d exits across campaigns.
- New for the next session: 5 CTL, 3 PULL, 2 REV.
- SP1 index line: Thu 24 Dec: 8 index decisions recorded, traded BANKNIFTY at D3 (short, exit NEXTOPEN). Book over 41 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 34 scored trade(s) (2 scored late), index +846 bp, one option lot Rs 82,823 with realistic fills.
- Against the reference traders (1 session): Ananta held 10 of the top 20 trips, passed on 3, had no rule for 5; its picks sat at the 42nd percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| INDIGO | PULL | 5300.0 | pullback in an uptrend: volume 1.7x its 20-day, -5.6% from the 20-day average, +7.6% from the 200-day, liquidity rank 38 |
| GAIL | PULL | 180.61 | pullback in an uptrend: volume 0.3x its 20-day, -5.5% from the 20-day average, +6.0% from the 200-day, liquidity rank 108 |
| HCLTECH | PULL | 1394.0 | pullback in an uptrend: volume 0.4x its 20-day, -5.1% from the 20-day average, +7.4% from the 200-day, liquidity rank 26 |
| HAVELLS | REV | 1017.7 | oversold reversal (RSI under 30, P01): volume 0.4x its 20-day, -6.8% from the 20-day average, -14.0% from the 200-day, liquidity rank 235 |
| RELIANCE | REV | 1228.8 | oversold reversal (RSI under 30, P01): volume 0.6x its 20-day, -5.2% from the 20-day average, -6.1% from the 200-day, liquidity rank 2 |
| DIACABS | CTL | 397.9 | random control: no edge is claimed, it is the yardstick: volume 0.3x its 20-day, +1.8% from the 20-day average, +92.7% from the 200-day, liquidity rank 220 |
| PIIND | CTL | 1278.0 | random control: no edge is claimed, it is the yardstick: volume 0.2x its 20-day, -13.2% from the 20-day average, -48.3% from the 200-day, liquidity rank 195 |
| TATAPOWER | CTL | 316.9 | random control: no edge is claimed, it is the yardstick: volume 0.7x its 20-day, -2.4% from the 20-day average, -15.9% from the 200-day, liquidity rank 133 |
| LTF | CTL | 262.05 | random control: no edge is claimed, it is the yardstick: volume 0.6x its 20-day, -1.8% from the 20-day average, -7.8% from the 200-day, liquidity rank 190 |
| HDFCBANK | CTL | 859.8 | random control: no edge is claimed, it is the yardstick: volume 0.6x its 20-day, -0.9% from the 20-day average, +11.2% from the 200-day, liquidity rank 1 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 17 | 96 | +86,831 | +36,256 | 0.46875 | 0.3292353274389153 |
| CTL | random control: no edge is claimed, it is the yardstick | 62 | 168 | +75,818 | +16,142 | 0.4107142857142857 | 0.10917260089830352 |
| PULL | pullback in an uptrend | 16 | 88 | +4,972 | +3,532 | 0.38636363636363635 | 0.01546871428920465 |
| REV | oversold reversal (RSI under 30, P01) | 16 | 83 | +143,732 | -2,720 | 0.5421686746987951 | 0.4873536497690945 |

## LifeSci-AI watch (LS1, shadow)

LifeSci-AI watch (LS1, a shadow; no decision uses it): 21 companies watched, 21 with a bar on the last evening; 17 above their 200-day average and 16 above their 50-day. The paper book holds 7 (ACUTAAS, BIOCON, DIVISLAB, GLENMARK, LAURUSLABS, NAVINFLUOR, SUNPHARMA) and picked 0 for the next session. 0 of 20 rows scored: nothing is read into the group's returns yet. Latest quarters of the 21 watched companies, read by the results playbook: 4 mixed, 2 not comparable, 6 stronger, 9 weaker. Suggestions to Madhav: keep watching: DIVISLAB, NAVINFLUOR; note risk: JUBLPHARMA, NEULANDLAB, PIIND, ZYDUSLIFE; review holding: BIOCON, SUNPHARMA, GLENMARK; study case: SYNGENE, ACUTAAS, DRREDDY; watch for setup: SAILIFE, PPLPHARMA, GLAND. Words to Madhav, never orders; no decision reads them. Since 2026-10-16, the 21 watched companies made 400 exchange announcements: 35 results, 20 regulatory, 9 deal, 0 ai, 0 policy. Company disclosures, not verdicts; no decision reads them. 82 of 83 investor presentations, press releases and call transcripts read since 2026-10-16; 7 companies name AI in their own words (BIOCON, JUBLPHARMA, NAVINFLUOR, NEULANDLAB, SAILIFE, SYNGENE, ZYDUSLIFE). The companies' own words, not proof.

## SP1 index line

Thu 24 Dec: 8 index decisions recorded, traded BANKNIFTY at D3 (short, exit NEXTOPEN). Book over 41 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 34 scored trade(s) (2 scored late), index +846 bp, one option lot Rs 82,823 with realistic fills

## Jobs

- autologin: ok
- dryrun_realtime: ok
- evening: ok
- evening_zerodha: ok
- factmap: PROBLEM exit 1: no error line in the log tail (that run ended Sat 26 Dec 00:30)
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
- spreads: ok
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Fri 25 Dec 20:40 Toronto); by hand only if it fails, Sun 27 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Mon 28 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '69 of 30 nightly runs; 46 clean sessions in a row (the gate needs 30 in a row)', 'D16': '63 of 30 snapshots', 'D32': '2026-12-19: knows 17 of 18, unknowns 7 of 7, why 3 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 38 of 39: FAIL; 5 of 13 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
