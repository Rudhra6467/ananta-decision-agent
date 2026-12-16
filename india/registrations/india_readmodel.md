# India read model (V0) — data through 2026-12-15, built 2026-12-16T07:59:47+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-15: Nifty 25,939. Nifty is above both its 50- and 200-day averages: an uptrend; +6.4% from the 50-day, +8.0% from the 200-day; 62% of the liquid 250 are above their 200-day.
- Stock paper book: 335 open positions; realised Rs +417,637 on the hold_20d exits across campaigns.
- New for the next session: 1 BRK, 5 CTL, 2 PULL, 1 REV.
- SP1 index line: Wed 16 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN). Book over 34 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 29 scored trade(s) (2 scored late), index +1037 bp, one option lot Rs 107,084 with realistic fills.
- Against the reference traders (1 session): Ananta held 12 of the top 20 trips, passed on 1, had no rule for 4; its picks sat at the 43rd percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| LT | BRK | 4261.0 | 20-session breakout on volume: volume 2.1x its 20-day, +2.6% from the 20-day average, +7.8% from the 200-day, liquidity rank 15 |
| KARURVYSYA | PULL | 321.4 | pullback in an uptrend: volume 1.1x its 20-day, -9.3% from the 20-day average, +0.6% from the 200-day, liquidity rank 184 |
| E2E | PULL | 449.6 | pullback in an uptrend: volume 2.9x its 20-day, -8.4% from the 20-day average, +28.2% from the 200-day, liquidity rank 249 |
| VMM | REV | 79.25 | oversold reversal (RSI under 30, P01): volume 4.1x its 20-day, -12.5% from the 20-day average, -26.7% from the 200-day, liquidity rank 244 |
| CDSL | CTL | 1418.0 | random control: no edge is claimed, it is the yardstick: volume 0.6x its 20-day, -0.7% from the 20-day average, +8.2% from the 200-day, liquidity rank 125 |
| DATAPATTNS | CTL | 4645.0 | random control: no edge is claimed, it is the yardstick: volume 0.4x its 20-day, +5.8% from the 20-day average, +12.9% from the 200-day, liquidity rank 135 |
| VMM | CTL | 79.25 | random control: no edge is claimed, it is the yardstick: volume 4.1x its 20-day, -12.5% from the 20-day average, -26.7% from the 200-day, liquidity rank 244 |
| IDEA | CTL | 11.5 | random control: no edge is claimed, it is the yardstick: volume 1.3x its 20-day, -2.8% from the 20-day average, -7.8% from the 200-day, liquidity rank 35 |
| COALINDIA | CTL | 384.95 | random control: no edge is claimed, it is the yardstick: volume 0.7x its 20-day, -1.0% from the 20-day average, -10.1% from the 200-day, liquidity rank 60 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 29 | 80 | +113,383 | +13,387 | 0.525 | 0.5167276500918657 |
| CTL | random control: no edge is claimed, it is the yardstick | 81 | 114 | +126,447 | +73,388 | 0.4824561403508772 | 0.2984898505332796 |
| PULL | pullback in an uptrend | 15 | 77 | +4,301 | +35,287 | 0.37662337662337664 | 0.049651609084054575 |
| REV | oversold reversal (RSI under 30, P01) | 11 | 72 | +173,505 | +4,504 | 0.6111111111111112 | 0.6814899309315502 |

## SP1 index line

Wed 16 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN). Book over 34 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 29 scored trade(s) (2 scored late), index +1037 bp, one option lot Rs 107,084 with realistic fills

## Jobs

- autologin: ok
- dryrun_realtime: ok
- evening: ok
- evening_zerodha: ok
- factmap: PROBLEM exit 1: no error line in the log tail (that run ended Wed 16 Dec 00:30)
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
- spreads: PROBLEM stuck: running (pid 14745) with no output for 21 h, since Tue 15 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Tue 15 Dec 20:40 Toronto); by hand only if it fails, Wed 16 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Thu 17 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '59 of 30 nightly runs; 38 clean sessions in a row (the gate needs 30 in a row)', 'D16': '53 of 30 snapshots', 'D32': '2026-12-08: knows 16 of 18, unknowns 5 of 7, why 3 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 39 of 39: FAIL; 5 of 11 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
