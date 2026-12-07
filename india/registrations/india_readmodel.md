# India read model (V0) — data through 2026-12-04, built 2026-12-07T07:48:42+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-04: Nifty 25,699. Nifty is above both its 50- and 200-day averages: an uptrend; +7.3% from the 50-day, +7.1% from the 200-day; 62% of the liquid 250 are above their 200-day.
- Stock paper book: 306 open positions; realised Rs +375,048 on the hold_20d exits across campaigns.
- New for the next session: 1 BRK, 5 CTL.
- SP1 index line: Mon 7 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN). Book over 27 scored session(s): NIFTY: 5 scored trade(s), index +56 bp, one option lot Rs 1,620 with realistic fills; BANKNIFTY: 23 scored trade(s) (2 scored late), index +790 bp, one option lot Rs 86,903 with realistic fills.
- Against the reference traders (1 session): Ananta held 18 of the top 20 trips, passed on 0, had no rule for 1; its picks sat at the 78th percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| RBLBANK | BRK | 408.9 | 20-session breakout on volume: volume 2.7x its 20-day, +5.0% from the 20-day average, +13.8% from the 200-day, liquidity rank 149 |
| BIOCON | CTL | 377.0 | random control: no edge is claimed, it is the yardstick: volume 0.9x its 20-day, +3.0% from the 20-day average, -3.3% from the 200-day, liquidity rank 188 |
| LICHSGFIN | CTL | 604.0 | random control: no edge is claimed, it is the yardstick: volume 2.5x its 20-day, +2.3% from the 20-day average, +12.1% from the 200-day, liquidity rank 126 |
| DRREDDY | CTL | 1383.6 | random control: no edge is claimed, it is the yardstick: volume 1.2x its 20-day, -0.0% from the 20-day average, +9.4% from the 200-day, liquidity rank 91 |
| SUNPHARMA | CTL | 1872.4 | random control: no edge is claimed, it is the yardstick: volume 0.7x its 20-day, -0.9% from the 20-day average, +2.2% from the 200-day, liquidity rank 53 |
| APOLLO | CTL | 447.55 | random control: no edge is claimed, it is the yardstick: volume 0.8x its 20-day, +1.5% from the 20-day average, +25.8% from the 200-day, liquidity rank 45 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 42 | 52 | +77,739 | +68,860 | 0.5192307692307693 | 0.5817863868370681 |
| CTL | random control: no edge is claimed, it is the yardstick | 81 | 79 | +130,238 | +83,446 | 0.4936708860759494 | 0.47644466414562875 |
| PULL | pullback in an uptrend | 18 | 68 | -10,814 | +45,700 | 0.36764705882352944 | 0.03350342221852315 |
| REV | oversold reversal (RSI under 30, P01) | 10 | 66 | +177,886 | +5,752 | 0.6363636363636364 | 0.7708660810099296 |

## SP1 index line

Mon 7 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN). Book over 27 scored session(s): NIFTY: 5 scored trade(s), index +56 bp, one option lot Rs 1,620 with realistic fills; BANKNIFTY: 23 scored trade(s) (2 scored late), index +790 bp, one option lot Rs 86,903 with realistic fills

## Jobs

- autologin: ok
- evening: ok
- evening_zerodha: ok
- factmap: ok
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
- spreads: PROBLEM stuck: running (pid 28224) with no output for 69 h, since Fri 04 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Sun 06 Dec 20:40 Toronto); by hand only if it fails, Mon 07 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Tue 08 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '50 of 30 nightly runs; 32 clean sessions in a row (the gate needs 30 in a row)', 'D16': '44 of 30 snapshots', 'D32': '2026-11-30: knows 17 of 18, unknowns 6 of 7, why 4 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 38 of 39: PASS; 5 of 10 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
