# India read model (V0) — data through 2026-12-11, built 2026-12-14T08:01:04+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-11: Nifty 25,942. Nifty is above both its 50- and 200-day averages: an uptrend; +7.0% from the 50-day, +8.1% from the 200-day; 62% of the liquid 250 are above their 200-day.
- Stock paper book: 335 open positions; realised Rs +459,156 on the hold_20d exits across campaigns.
- New for the next session: 5 CTL, 4 REV.
- SP1 index line: Mon 14 Dec: 6 index decisions recorded, traded BANKNIFTY at D1 (short, exit T1515). Book over 32 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 27 scored trade(s) (2 scored late), index +873 bp, one option lot Rs 91,990 with realistic fills.
- Against the reference traders (1 session): Ananta held 12 of the top 20 trips, passed on 0, had no rule for 4; its picks sat at the 35th percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| PIIND | REV | 1348.1 | oversold reversal (RSI under 30, P01): volume 6.2x its 20-day, -16.4% from the 20-day average, -47.1% from the 200-day, liquidity rank 235 |
| PATANJALI | REV | 333.5 | oversold reversal (RSI under 30, P01): volume 6.8x its 20-day, -16.2% from the 20-day average, -19.1% from the 200-day, liquidity rank 166 |
| ADANIGREEN | REV | 1158.0 | oversold reversal (RSI under 30, P01): volume 0.7x its 20-day, -11.0% from the 20-day average, -9.4% from the 200-day, liquidity rank 76 |
| ADANIENT | REV | 2475.4 | oversold reversal (RSI under 30, P01): volume 1.8x its 20-day, -5.9% from the 20-day average, -7.5% from the 200-day, liquidity rank 41 |
| WIPRO | CTL | 197.74 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, +2.2% from the 20-day average, +5.7% from the 200-day, liquidity rank 75 |
| TATACHEM | CTL | 705.9 | random control: no edge is claimed, it is the yardstick: volume 0.3x its 20-day, +5.8% from the 20-day average, +3.8% from the 200-day, liquidity rank 247 |
| COCHINSHIP | CTL | 1124.5 | random control: no edge is claimed, it is the yardstick: volume 0.4x its 20-day, -0.8% from the 20-day average, -19.7% from the 200-day, liquidity rank 187 |
| BHARATFORG | CTL | 1902.0 | random control: no edge is claimed, it is the yardstick: volume 0.3x its 20-day, +6.0% from the 20-day average, -1.0% from the 200-day, liquidity rank 103 |
| TATASTEEL | CTL | 161.3 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, -4.2% from the 20-day average, -15.5% from the 200-day, liquidity rank 33 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 31 | 76 | +124,353 | +4,615 | 0.5526315789473685 | 0.5908371049844942 |
| CTL | random control: no edge is claimed, it is the yardstick | 84 | 101 | +145,267 | +66,687 | 0.5148514851485149 | 0.40505249657881814 |
| PULL | pullback in an uptrend | 14 | 76 | +7,891 | +33,887 | 0.3815789473684211 | 0.06416143861654977 |
| REV | oversold reversal (RSI under 30, P01) | 7 | 70 | +181,645 | +6,210 | 0.6285714285714286 | 0.7308604427605262 |

## SP1 index line

Mon 14 Dec: 6 index decisions recorded, traded BANKNIFTY at D1 (short, exit T1515). Book over 32 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 27 scored trade(s) (2 scored late), index +873 bp, one option lot Rs 91,990 with realistic fills

## Jobs

- autologin: ok
- dryrun_realtime: ok
- evening: ok
- evening_zerodha: ok
- factmap: PROBLEM exit 1: no error line in the log tail (that run ended Mon 14 Dec 00:30)
- kitefill: ok
- morning: ok
- morningview: ok
- nightly: ok
- openingview: ok
- paper: ok
- postclose: ok
- preopen: ok
- recorder_noon: ok
- replay: ok
- schedulecheck: ok
- shadowtrader: ok
- sp1paper: ok
- sp1paper.score: ok
- spreads: PROBLEM stuck: running (pid 14214) with no output for 69 h, since Fri 11 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Sun 13 Dec 20:40 Toronto); by hand only if it fails, Mon 14 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Tue 15 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '57 of 30 nightly runs; 37 clean sessions in a row (the gate needs 30 in a row)', 'D16': '51 of 30 snapshots', 'D32': '2026-12-08: knows 16 of 18, unknowns 5 of 7, why 3 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 39 of 39: FAIL; 5 of 11 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
