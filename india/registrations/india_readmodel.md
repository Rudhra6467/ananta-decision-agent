# India read model (V0) — data through 2026-12-07, built 2026-12-08T07:48:14+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-07: Nifty 25,846. Nifty is above both its 50- and 200-day averages: an uptrend; +7.7% from the 50-day, +7.7% from the 200-day; 64% of the liquid 250 are above their 200-day.
- Stock paper book: 310 open positions; realised Rs +376,017 on the hold_20d exits across campaigns.
- New for the next session: 3 BRK, 5 CTL, 2 PULL, 1 REV.
- SP1 index line: Tue 8 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN), NIFTY at D3 (long, exit NEXTOPEN). Book over 28 scored session(s): NIFTY: 5 scored trade(s), index +56 bp, one option lot Rs 1,620 with realistic fills; BANKNIFTY: 23 scored trade(s) (2 scored late), index +790 bp, one option lot Rs 86,903 with realistic fills.
- Against the reference traders (1 session): Ananta held 13 of the top 20 trips, passed on 0, had no rule for 4; its picks sat at the 29th percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| TATAELXSI | BRK | 4071.0 | 20-session breakout on volume: volume 13.6x its 20-day, +6.3% from the 20-day average, +3.7% from the 200-day, liquidity rank 228 |
| TCS | BRK | 2664.6 | 20-session breakout on volume: volume 1.7x its 20-day, +6.9% from the 20-day average, +13.1% from the 200-day, liquidity rank 11 |
| SYRMA | BRK | 1660.0 | 20-session breakout on volume: volume 1.6x its 20-day, +9.1% from the 20-day average, +30.1% from the 200-day, liquidity rank 111 |
| HFCL | PULL | 174.17 | pullback in an uptrend: volume 0.6x its 20-day, -23.1% from the 20-day average, +38.1% from the 200-day, liquidity rank 24 |
| CHOLAFIN | PULL | 1716.8 | pullback in an uptrend: volume 0.8x its 20-day, -5.7% from the 20-day average, +2.1% from the 200-day, liquidity rank 68 |
| CHENNPETRO | REV | 1240.8 | oversold reversal (RSI under 30, P01): volume 0.9x its 20-day, -9.9% from the 20-day average, +2.1% from the 200-day, liquidity rank 101 |
| SOUTHBANK | CTL | 56.58 | random control: no edge is claimed, it is the yardstick: volume 1.0x its 20-day, -3.7% from the 20-day average, +23.9% from the 200-day, liquidity rank 245 |
| PIDILITIND | CTL | 1552.9 | random control: no edge is claimed, it is the yardstick: volume 1.4x its 20-day, -1.5% from the 20-day average, +2.7% from the 200-day, liquidity rank 202 |
| GMRAIRPORT | CTL | 98.64 | random control: no edge is claimed, it is the yardstick: volume 1.3x its 20-day, -2.5% from the 20-day average, -0.3% from the 200-day, liquidity rank 180 |
| ASHOKLEY | CTL | 150.2 | random control: no edge is claimed, it is the yardstick: volume 1.0x its 20-day, -6.4% from the 20-day average, -8.9% from the 200-day, liquidity rank 80 |
| UNIONBANK | CTL | 212.2 | random control: no edge is claimed, it is the yardstick: volume 1.2x its 20-day, +2.1% from the 20-day average, +18.0% from the 200-day, liquidity rank 77 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 40 | 55 | +80,182 | +69,552 | 0.5272727272727272 | 0.5606684340421547 |
| CTL | random control: no edge is claimed, it is the yardstick | 84 | 81 | +130,469 | +105,536 | 0.49382716049382713 | 0.4655878859690189 |
| PULL | pullback in an uptrend | 17 | 69 | -15,455 | +49,938 | 0.36231884057971014 | 0.018023155220456118 |
| REV | oversold reversal (RSI under 30, P01) | 9 | 67 | +180,822 | +3,453 | 0.6417910447761194 | 0.7677453101528097 |

## SP1 index line

Tue 8 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN), NIFTY at D3 (long, exit NEXTOPEN). Book over 28 scored session(s): NIFTY: 5 scored trade(s), index +56 bp, one option lot Rs 1,620 with realistic fills; BANKNIFTY: 23 scored trade(s) (2 scored late), index +790 bp, one option lot Rs 86,903 with realistic fills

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
- spreads: PROBLEM stuck: running (pid 80784) with no output for 21 h, since Mon 07 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Mon 07 Dec 20:40 Toronto); by hand only if it fails, Tue 08 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Wed 09 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '51 of 30 nightly runs; 32 clean sessions in a row (the gate needs 30 in a row)', 'D16': '45 of 30 snapshots', 'D32': '2026-11-30: knows 17 of 18, unknowns 6 of 7, why 4 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 38 of 39: PASS; 5 of 10 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
