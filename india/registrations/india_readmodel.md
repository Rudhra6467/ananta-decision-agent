# India read model (V0) — data through 2026-12-17, built 2026-12-18T08:01:33+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-17: Nifty 25,663. Nifty is above both its 50- and 200-day averages: an uptrend; +4.8% from the 50-day, +6.9% from the 200-day; 63% of the liquid 250 are above their 200-day.
- Stock paper book: 338 open positions; realised Rs +389,815 on the hold_20d exits across campaigns.
- New for the next session: 5 CTL, 1 PULL.
- SP1 index line: Fri 18 Dec: 8 index decisions recorded, traded BANKNIFTY at D3 (short, exit NEXTOPEN). Book over 36 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 31 scored trade(s) (2 scored late), index +772 bp, one option lot Rs 83,245 with realistic fills.
- Against the reference traders (1 session): Ananta held 12 of the top 20 trips, passed on 0, had no rule for 4; its picks sat at the 62nd percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| MAHABANK | PULL | 93.56 | pullback in an uptrend: volume 0.9x its 20-day, -6.1% from the 20-day average, +14.6% from the 200-day, liquidity rank 132 |
| CUMMINSIND | CTL | 4275.0 | random control: no edge is claimed, it is the yardstick: volume 0.6x its 20-day, +1.0% from the 20-day average, -14.8% from the 200-day, liquidity rank 85 |
| MUTHOOTFIN | CTL | 2464.4 | random control: no edge is claimed, it is the yardstick: volume 0.6x its 20-day, -2.9% from the 20-day average, -18.1% from the 200-day, liquidity rank 101 |
| ADANIGREEN | CTL | 1112.8 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, -10.6% from the 20-day average, -13.1% from the 200-day, liquidity rank 74 |
| SUZLON | CTL | 33.92 | random control: no edge is claimed, it is the yardstick: volume 0.7x its 20-day, -3.9% from the 20-day average, -26.3% from the 200-day, liquidity rank 97 |
| INDIGO | CTL | 5710.0 | random control: no edge is claimed, it is the yardstick: volume 1.1x its 20-day, +1.2% from the 20-day average, +16.3% from the 200-day, liquidity rank 46 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 24 | 86 | +98,570 | +23,875 | 0.5 | 0.423795726092645 |
| CTL | random control: no edge is claimed, it is the yardstick | 74 | 131 | +111,574 | +64,599 | 0.4580152671755725 | 0.21153963385911612 |
| PULL | pullback in an uptrend | 19 | 78 | +6,165 | +33,220 | 0.38461538461538464 | 0.053457203347163564 |
| REV | oversold reversal (RSI under 30, P01) | 15 | 72 | +173,505 | +5,796 | 0.6111111111111112 | 0.6814899309315502 |

## SP1 index line

Fri 18 Dec: 8 index decisions recorded, traded BANKNIFTY at D3 (short, exit NEXTOPEN). Book over 36 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 31 scored trade(s) (2 scored late), index +772 bp, one option lot Rs 83,245 with realistic fills

## Jobs

- autologin: ok
- dryrun_realtime: ok
- evening: ok
- evening_zerodha: ok
- factmap: PROBLEM exit 1: no error line in the log tail (that run ended Fri 18 Dec 00:30)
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
- replay: ok
- schedulecheck: ok
- shadowtrader: ok
- sp1paper: ok
- sp1paper.score: ok
- spreads: PROBLEM stuck: running (pid 38742) with no output for 21 h, since Thu 17 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Thu 17 Dec 20:40 Toronto); by hand only if it fails, Sun 20 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Mon 21 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '61 of 30 nightly runs; 40 clean sessions in a row (the gate needs 30 in a row)', 'D16': '55 of 30 snapshots', 'D32': '2026-12-16: knows 16 of 18, unknowns 3 of 7, why 0 of 5, answers and decides 0 of 9, safety 39 of 39, plain words 39 of 39: FAIL; 5 of 12 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
