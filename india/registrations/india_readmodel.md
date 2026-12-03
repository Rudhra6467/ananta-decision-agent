# India read model (V0) — data through 2026-12-02, built 2026-12-03T07:47:49+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-02: Nifty 25,670. Nifty is above both its 50- and 200-day averages: an uptrend; +7.6% from the 50-day, +6.9% from the 200-day; 61% of the liquid 250 are above their 200-day.
- Stock paper book: 300 open positions; realised Rs +264,317 on the hold_20d exits across campaigns.
- New for the next session: 2 BRK, 5 CTL, 1 REV.
- SP1 index line: Thu 3 Dec: 8 index decisions recorded, no trade. Book over 25 scored session(s): NIFTY: 5 scored trade(s), index +56 bp, one option lot Rs 1,620 with realistic fills; BANKNIFTY: 23 scored trade(s) (2 scored late), index +790 bp, one option lot Rs 86,903 with realistic fills.
- Against the reference traders (1 session): Ananta held 13 of the top 20 trips, passed on 1, had no rule for 4; its picks sat at the 56th percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| GESHIP | BRK | 1662.2 | 20-session breakout on volume: volume 1.7x its 20-day, +8.8% from the 20-day average, +15.2% from the 200-day, liquidity rank 182 |
| AEGISLOG | BRK | 1344.8 | 20-session breakout on volume: volume 1.7x its 20-day, +10.3% from the 20-day average, +29.9% from the 200-day, liquidity rank 174 |
| CGCL | REV | 215.68 | oversold reversal (RSI under 30, P01): volume 0.7x its 20-day, -8.9% from the 20-day average, -0.2% from the 200-day, liquidity rank 142 |
| APLAPOLLO | CTL | 1620.0 | random control: no edge is claimed, it is the yardstick: volume 4.2x its 20-day, -17.8% from the 20-day average, -19.3% from the 200-day, liquidity rank 157 |
| ONGC | CTL | 221.0 | random control: no edge is claimed, it is the yardstick: volume 0.8x its 20-day, -2.4% from the 20-day average, -12.6% from the 200-day, liquidity rank 80 |
| FINCABLES | CTL | 1222.0 | random control: no edge is claimed, it is the yardstick: volume 0.3x its 20-day, +1.9% from the 20-day average, +11.4% from the 200-day, liquidity rank 225 |
| LAURUSLABS | CTL | 2571.4 | random control: no edge is claimed, it is the yardstick: volume 0.6x its 20-day, +7.1% from the 20-day average, +61.3% from the 200-day, liquidity rank 34 |
| ANANTRAJ | CTL | 451.3 | random control: no edge is claimed, it is the yardstick: volume 0.6x its 20-day, -1.0% from the 20-day average, -15.6% from the 200-day, liquidity rank 232 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 53 | 38 | +27,678 | +104,878 | 0.42105263157894735 | 0.35867409174830683 |
| CTL | random control: no edge is claimed, it is the yardstick | 84 | 66 | +79,164 | +142,445 | 0.45454545454545453 | 0.3262827977353323 |
| PULL | pullback in an uptrend | 23 | 63 | -8,089 | +35,616 | 0.36507936507936506 | 0.047055019601214984 |
| REV | oversold reversal (RSI under 30, P01) | 12 | 63 | +165,564 | +16,148 | 0.6349206349206349 | 0.7622724876885825 |

## SP1 index line

Thu 3 Dec: 8 index decisions recorded, no trade. Book over 25 scored session(s): NIFTY: 5 scored trade(s), index +56 bp, one option lot Rs 1,620 with realistic fills; BANKNIFTY: 23 scored trade(s) (2 scored late), index +790 bp, one option lot Rs 86,903 with realistic fills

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
- spreads: PROBLEM stuck: running (pid 14395) with no output for 21 h, since Wed 02 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Wed 02 Dec 20:25 Toronto); by hand only if it fails, Thu 03 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Fri 04 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '46 of 30 nightly runs; 29 clean sessions in a row (the gate needs 30 in a row)', 'D16': '40 of 30 snapshots', 'D32': '2026-11-30: knows 17 of 18, unknowns 6 of 7, why 4 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 38 of 39: PASS; 5 of 10 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
