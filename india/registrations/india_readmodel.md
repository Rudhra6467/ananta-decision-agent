# India read model (V0) — data through 2026-12-10, built 2026-12-11T07:48:08+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-10: Nifty 25,723. Nifty is above both its 50- and 200-day averages: an uptrend; +6.4% from the 50-day, +7.2% from the 200-day; 64% of the liquid 250 are above their 200-day.
- Stock paper book: 336 open positions; realised Rs +463,035 on the hold_20d exits across campaigns.
- New for the next session: 5 CTL, 1 PULL.
- SP1 index line: Fri 11 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN). Book over 31 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 27 scored trade(s) (2 scored late), index +873 bp, one option lot Rs 91,990 with realistic fills.
- Against the reference traders (1 session): Ananta held 12 of the top 20 trips, passed on 0, had no rule for 5; its picks sat at the 52nd percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| JSWINFRA | PULL | 329.1 | pullback in an uptrend: volume 3.8x its 20-day, -5.1% from the 20-day average, +6.7% from the 200-day, liquidity rank 236 |
| GAIL | CTL | 201.38 | random control: no edge is claimed, it is the yardstick: volume 1.6x its 20-day, +5.4% from the 20-day average, +18.9% from the 200-day, liquidity rank 142 |
| CANBK | CTL | 135.8 | random control: no edge is claimed, it is the yardstick: volume 0.9x its 20-day, +1.9% from the 20-day average, +3.8% from the 200-day, liquidity rank 78 |
| HDFCAMC | CTL | 2678.6 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, +0.7% from the 20-day average, +4.6% from the 200-day, liquidity rank 121 |
| POLYCAB | CTL | 7450.0 | random control: no edge is claimed, it is the yardstick: volume 0.8x its 20-day, -1.4% from the 20-day average, -12.0% from the 200-day, liquidity rank 64 |
| TITAN | CTL | 4813.7 | random control: no edge is claimed, it is the yardstick: volume 0.9x its 20-day, +1.9% from the 20-day average, +6.3% from the 200-day, liquidity rank 38 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 38 | 69 | +117,351 | +16,150 | 0.5652173913043478 | 0.6115388442291383 |
| CTL | random control: no edge is claimed, it is the yardstick | 87 | 93 | +152,732 | +68,833 | 0.5268817204301075 | 0.4658811119151791 |
| PULL | pullback in an uptrend | 14 | 75 | +6,468 | +42,502 | 0.37333333333333335 | 0.062434697013693245 |
| REV | oversold reversal (RSI under 30, P01) | 8 | 69 | +186,483 | +2,353 | 0.6376811594202898 | 0.7565020058703067 |

## SP1 index line

Fri 11 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN). Book over 31 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 27 scored trade(s) (2 scored late), index +873 bp, one option lot Rs 91,990 with realistic fills

## Jobs

- autologin: ok
- dryrun_realtime: ok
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
- spreads: PROBLEM stuck: running (pid 49774) with no output for 21 h, since Thu 10 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Thu 10 Dec 20:40 Toronto); by hand only if it fails, Sun 13 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Mon 14 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '54 of 30 nightly runs; 35 clean sessions in a row (the gate needs 30 in a row)', 'D16': '48 of 30 snapshots', 'D32': '2026-12-08: knows 16 of 18, unknowns 5 of 7, why 3 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 39 of 39: FAIL; 5 of 11 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
