# India read model (V0) — data through 2026-12-08, built 2026-12-09T07:48:43+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-08: Nifty 25,931. Nifty is above both its 50- and 200-day averages: an uptrend; +7.8% from the 50-day, +8.0% from the 200-day; 65% of the liquid 250 are above their 200-day.
- Stock paper book: 320 open positions; realised Rs +418,436 on the hold_20d exits across campaigns.
- New for the next session: 5 BRK, 5 CTL.
- SP1 index line: Wed 9 Dec: 8 index decisions recorded, traded BANKNIFTY at D3 (short, exit ORSTOP). Book over 29 scored session(s): NIFTY: 5 scored trade(s), index +56 bp, one option lot Rs 1,620 with realistic fills; BANKNIFTY: 24 scored trade(s) (2 scored late), index +835 bp, one option lot Rs 89,909 with realistic fills.
- Against the reference traders (1 session): Ananta held 10 of the top 20 trips, passed on 3, had no rule for 4; its picks sat at the 55th percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| HSCL | BRK | 614.1 | 20-session breakout on volume: volume 37.0x its 20-day, +10.4% from the 20-day average, +1.5% from the 200-day, liquidity rank 223 |
| BHARATFORG | BRK | 1967.2 | 20-session breakout on volume: volume 8.6x its 20-day, +11.0% from the 20-day average, +2.5% from the 200-day, liquidity rank 109 |
| INFY | BRK | 1228.9 | 20-session breakout on volume: volume 2.1x its 20-day, +6.7% from the 20-day average, +6.0% from the 200-day, liquidity rank 6 |
| CPPLUS | BRK | 4524.6 | 20-session breakout on volume: volume 1.9x its 20-day, +8.1% from the 20-day average, +43.8% from the 200-day, liquidity rank 218 |
| LTM | BRK | 4546.8 | 20-session breakout on volume: volume 1.9x its 20-day, +6.5% from the 20-day average, +6.6% from the 200-day, liquidity rank 136 |
| UPL | CTL | 565.0 | random control: no edge is claimed, it is the yardstick: volume 1.3x its 20-day, +0.9% from the 20-day average, -5.1% from the 200-day, liquidity rank 173 |
| BAJFINANCE | CTL | 1080.5 | random control: no edge is claimed, it is the yardstick: volume 1.0x its 20-day, -1.4% from the 20-day average, +9.3% from the 200-day, liquidity rank 9 |
| MOTHERSON | CTL | 165.0 | random control: no edge is claimed, it is the yardstick: volume 0.7x its 20-day, -0.2% from the 20-day average, +13.4% from the 200-day, liquidity rank 94 |
| TDPOWERSYS | CTL | 687.25 | random control: no edge is claimed, it is the yardstick: volume 0.3x its 20-day, +8.0% from the 20-day average, +12.4% from the 200-day, liquidity rank 82 |
| IOC | CTL | 147.7 | random control: no edge is claimed, it is the yardstick: volume 0.9x its 20-day, +1.7% from the 20-day average, +3.4% from the 200-day, liquidity rank 158 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 35 | 63 | +103,217 | +50,822 | 0.5555555555555556 | 0.6073768500365664 |
| CTL | random control: no edge is claimed, it is the yardstick | 85 | 85 | +130,872 | +117,726 | 0.49411764705882355 | 0.4350251385353156 |
| PULL | pullback in an uptrend | 17 | 71 | +3,525 | +40,465 | 0.38028169014084506 | 0.06654684786485764 |
| REV | oversold reversal (RSI under 30, P01) | 10 | 67 | +180,822 | +12,264 | 0.6417910447761194 | 0.7677453101528097 |

## SP1 index line

Wed 9 Dec: 8 index decisions recorded, traded BANKNIFTY at D3 (short, exit ORSTOP). Book over 29 scored session(s): NIFTY: 5 scored trade(s), index +56 bp, one option lot Rs 1,620 with realistic fills; BANKNIFTY: 24 scored trade(s) (2 scored late), index +835 bp, one option lot Rs 89,909 with realistic fills

## Jobs

- autologin: ok
- evening: ok
- evening_zerodha: ok
- factmap: PROBLEM exit 1: no error line in the log tail (that run ended Wed 09 Dec 00:30)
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
- spreads: PROBLEM stuck: running (pid 32128) with no output for 21 h, since Tue 08 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Tue 08 Dec 20:40 Toronto); by hand only if it fails, Wed 09 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Thu 10 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '52 of 30 nightly runs; 33 clean sessions in a row (the gate needs 30 in a row)', 'D16': '46 of 30 snapshots', 'D32': '2026-12-08: knows 16 of 18, unknowns 5 of 7, why 3 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 39 of 39: FAIL; 5 of 11 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
