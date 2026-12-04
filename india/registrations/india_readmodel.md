# India read model (V0) — data through 2026-12-03, built 2026-12-04T07:50:12+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-03: Nifty 25,614. Nifty is above both its 50- and 200-day averages: an uptrend; +7.2% from the 50-day, +6.7% from the 200-day; 61% of the liquid 250 are above their 200-day.
- Stock paper book: 304 open positions; realised Rs +328,856 on the hold_20d exits across campaigns.
- New for the next session: 1 BRK, 5 CTL.
- SP1 index line: Fri 4 Dec: 8 index decisions recorded, no trade. Book over 26 scored session(s): NIFTY: 5 scored trade(s), index +56 bp, one option lot Rs 1,620 with realistic fills; BANKNIFTY: 23 scored trade(s) (2 scored late), index +790 bp, one option lot Rs 86,903 with realistic fills.
- Against the reference traders (1 session): Ananta held 14 of the top 20 trips, passed on 0, had no rule for 4; its picks sat at the 60th percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| NETWEB | BRK | 4478.4 | 20-session breakout on volume: volume 2.0x its 20-day, +9.2% from the 20-day average, +5.5% from the 200-day, liquidity rank 24 |
| TECHM | CTL | 896.0 | random control: no edge is claimed, it is the yardstick: volume 1.5x its 20-day, -0.2% from the 20-day average, +16.4% from the 200-day, liquidity rank 33 |
| ETERNAL | CTL | 375.95 | random control: no edge is claimed, it is the yardstick: volume 0.8x its 20-day, +2.6% from the 20-day average, +29.7% from the 200-day, liquidity rank 12 |
| SBC | CTL | 71.39 | random control: no edge is claimed, it is the yardstick: volume 0.8x its 20-day, +3.3% from the 20-day average, +62.1% from the 200-day, liquidity rank 230 |
| BAJAJ-AUTO | CTL | 10170.0 | random control: no edge is claimed, it is the yardstick: volume 0.8x its 20-day, -4.9% from the 20-day average, -2.4% from the 200-day, liquidity rank 45 |
| INDUSTOWER | CTL | 377.5 | random control: no edge is claimed, it is the yardstick: volume 0.7x its 20-day, -2.1% from the 20-day average, -6.7% from the 200-day, liquidity rank 140 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 48 | 45 | +46,576 | +97,481 | 0.4666666666666667 | 0.4345243090931856 |
| CTL | random control: no edge is claimed, it is the yardstick | 82 | 73 | +109,374 | +110,203 | 0.4794520547945205 | 0.41128883918958997 |
| PULL | pullback in an uptrend | 20 | 66 | -4,980 | +42,024 | 0.3787878787878788 | 0.053337746834703124 |
| REV | oversold reversal (RSI under 30, P01) | 10 | 66 | +177,886 | +7,452 | 0.6363636363636364 | 0.7708660810099296 |

## SP1 index line

Fri 4 Dec: 8 index decisions recorded, no trade. Book over 26 scored session(s): NIFTY: 5 scored trade(s), index +56 bp, one option lot Rs 1,620 with realistic fills; BANKNIFTY: 23 scored trade(s) (2 scored late), index +790 bp, one option lot Rs 86,903 with realistic fills

## Jobs

- autologin: ok
- evening: ok
- evening_zerodha: ok
- factmap: ok
- kitefill: ok
- morning: ok
- morningview: ok
- nightly: PROBLEM exit 1: no error line in the log tail (that run ended Fri 04 Dec 02:49)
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
- spreads: PROBLEM stuck: running (pid 68114) with no output for 21 h, since Thu 03 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Thu 03 Dec 20:25 Toronto); by hand only if it fails, Sun 06 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Mon 07 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '46 of 30 nightly runs; 30 clean sessions in a row (the gate needs 30 in a row)', 'D16': '41 of 30 snapshots', 'D32': '2026-11-30: knows 17 of 18, unknowns 6 of 7, why 4 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 38 of 39: PASS; 5 of 10 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
