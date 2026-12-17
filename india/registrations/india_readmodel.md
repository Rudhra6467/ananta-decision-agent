# India read model (V0) — data through 2026-12-16, built 2026-12-17T07:58:40+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-16: Nifty 25,652. Nifty is above both its 50- and 200-day averages: an uptrend; +5.0% from the 50-day, +6.8% from the 200-day; 62% of the liquid 250 are above their 200-day.
- Stock paper book: 332 open positions; realised Rs +385,883 on the hold_20d exits across campaigns.
- New for the next session: 5 CTL, 3 PULL, 3 REV.
- SP1 index line: Thu 17 Dec: 8 index decisions recorded, no trade. Book over 35 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 30 scored trade(s) (2 scored late), index +933 bp, one option lot Rs 98,637 with realistic fills.
- Against the reference traders (1 session): Ananta held 11 of the top 20 trips, passed on 0, had no rule for 3; its picks sat at the 48th percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| UNIONBANK | PULL | 195.65 | pullback in an uptrend: volume 1.5x its 20-day, -6.9% from the 20-day average, +8.4% from the 200-day, liquidity rank 65 |
| IDFCFIRSTB | PULL | 80.35 | pullback in an uptrend: volume 0.7x its 20-day, -5.6% from the 20-day average, +4.6% from the 200-day, liquidity rank 128 |
| SBIN | PULL | 1074.0 | pullback in an uptrend: volume 1.7x its 20-day, -5.1% from the 20-day average, +3.2% from the 200-day, liquidity rank 7 |
| IFCI | REV | 51.24 | oversold reversal (RSI under 30, P01): volume 0.9x its 20-day, -9.2% from the 20-day average, -24.2% from the 200-day, liquidity rank 188 |
| UJJIVANSFB | REV | 51.16 | oversold reversal (RSI under 30, P01): volume 2.8x its 20-day, -8.4% from the 20-day average, -15.2% from the 200-day, liquidity rank 187 |
| HINDCOPPER | REV | 376.15 | oversold reversal (RSI under 30, P01): volume 1.3x its 20-day, -7.3% from the 20-day average, -24.5% from the 200-day, liquidity rank 113 |
| MARUTI | CTL | 13600.0 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, -0.5% from the 20-day average, +3.5% from the 200-day, liquidity rank 20 |
| HINDCOPPER | CTL | 376.15 | random control: no edge is claimed, it is the yardstick: volume 1.3x its 20-day, -7.3% from the 20-day average, -24.5% from the 200-day, liquidity rank 113 |
| HEROMOTOCO | CTL | 5273.5 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, -3.8% from the 20-day average, +0.5% from the 200-day, liquidity rank 53 |
| ICICIGI | CTL | 1660.0 | random control: no edge is claimed, it is the yardstick: volume 0.6x its 20-day, -2.4% from the 20-day average, -2.8% from the 200-day, liquidity rank 193 |
| NMDC | CTL | 65.85 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, -2.5% from the 20-day average, -18.6% from the 200-day, liquidity rank 204 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 27 | 83 | +103,681 | +12,892 | 0.5060240963855421 | 0.45895377116553976 |
| CTL | random control: no edge is claimed, it is the yardstick | 74 | 126 | +104,395 | +62,685 | 0.4523809523809524 | 0.21758939871463084 |
| PULL | pullback in an uptrend | 17 | 77 | +4,301 | +28,169 | 0.37662337662337664 | 0.049651609084054575 |
| REV | oversold reversal (RSI under 30, P01) | 12 | 72 | +173,505 | -292 | 0.6111111111111112 | 0.6814899309315502 |

## SP1 index line

Thu 17 Dec: 8 index decisions recorded, no trade. Book over 35 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 30 scored trade(s) (2 scored late), index +933 bp, one option lot Rs 98,637 with realistic fills

## Jobs

- autologin: ok
- dryrun_realtime: ok
- evening: ok
- evening_zerodha: ok
- factmap: PROBLEM exit 1: no error line in the log tail (that run ended Thu 17 Dec 00:30)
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
- spreads: PROBLEM stuck: running (pid 26551) with no output for 21 h, since Wed 16 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Wed 16 Dec 20:40 Toronto); by hand only if it fails, Thu 17 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Fri 18 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '60 of 30 nightly runs; 39 clean sessions in a row (the gate needs 30 in a row)', 'D16': '54 of 30 snapshots', 'D32': '2026-12-16: knows 16 of 18, unknowns 3 of 7, why 0 of 5, answers and decides 0 of 9, safety 39 of 39, plain words 39 of 39: FAIL; 5 of 12 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
