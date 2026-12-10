# India read model (V0) — data through 2026-12-09, built 2026-12-10T07:48:15+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-09: Nifty 25,911. Nifty is above both its 50- and 200-day averages: an uptrend; +7.5% from the 50-day, +7.9% from the 200-day; 65% of the liquid 250 are above their 200-day.
- Stock paper book: 329 open positions; realised Rs +455,307 on the hold_20d exits across campaigns.
- New for the next session: 4 BRK, 5 CTL, 1 PULL.
- SP1 index line: Thu 10 Dec: 6 index decisions recorded, traded BANKNIFTY at D1 (short, exit ORSTOP). Book over 30 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 26 scored trade(s) (2 scored late), index +808 bp, one option lot Rs 86,727 with realistic fills.
- Against the reference traders (1 session): Ananta held 17 of the top 20 trips, passed on 0, had no rule for 1; its picks sat at the 78th percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| PWL | BRK | 147.16 | 20-session breakout on volume: volume 5.9x its 20-day, +8.8% from the 20-day average, +24.7% from the 200-day, liquidity rank 228 |
| NAUKRI | BRK | 1300.0 | 20-session breakout on volume: volume 3.4x its 20-day, +8.3% from the 20-day average, +15.3% from the 200-day, liquidity rank 137 |
| NYKAA | BRK | 381.4 | 20-session breakout on volume: volume 2.1x its 20-day, +5.8% from the 20-day average, +24.9% from the 200-day, liquidity rank 152 |
| BIOCON | BRK | 394.45 | 20-session breakout on volume: volume 2.0x its 20-day, +6.8% from the 20-day average, +1.1% from the 200-day, liquidity rank 188 |
| CHENNPETRO | PULL | 1235.2 | pullback in an uptrend: volume 0.4x its 20-day, -8.9% from the 20-day average, +1.4% from the 200-day, liquidity rank 102 |
| BDL | CTL | 1127.4 | random control: no edge is claimed, it is the yardstick: volume 1.4x its 20-day, +4.8% from the 20-day average, -8.9% from the 200-day, liquidity rank 197 |
| FEDERALBNK | CTL | 353.6 | random control: no edge is claimed, it is the yardstick: volume 0.7x its 20-day, -2.0% from the 20-day average, +10.1% from the 200-day, liquidity rank 96 |
| OFSS | CTL | 9800.0 | random control: no edge is claimed, it is the yardstick: volume 0.9x its 20-day, +1.1% from the 20-day average, +0.6% from the 200-day, liquidity rank 108 |
| SAGILITY | CTL | 46.93 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, +3.9% from the 20-day average, +9.9% from the 200-day, liquidity rank 238 |
| MPHASIS | CTL | 2523.9 | random control: no edge is claimed, it is the yardstick: volume 1.4x its 20-day, +3.4% from the 20-day average, +8.1% from the 200-day, liquidity rank 139 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 38 | 65 | +109,291 | +47,706 | 0.5538461538461539 | 0.6098298612532004 |
| CTL | random control: no edge is claimed, it is the yardstick | 86 | 89 | +148,384 | +116,924 | 0.5168539325842697 | 0.46407309956255316 |
| PULL | pullback in an uptrend | 14 | 74 | +10,341 | +41,605 | 0.3783783783783784 | 0.0773606711952148 |
| REV | oversold reversal (RSI under 30, P01) | 9 | 68 | +187,290 | +4,630 | 0.6470588235294118 | 0.7692140393913317 |

## SP1 index line

Thu 10 Dec: 6 index decisions recorded, traded BANKNIFTY at D1 (short, exit ORSTOP). Book over 30 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 26 scored trade(s) (2 scored late), index +808 bp, one option lot Rs 86,727 with realistic fills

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
- spreads: PROBLEM stuck: running (pid 83805) with no output for 21 h, since Wed 09 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Wed 09 Dec 20:40 Toronto); by hand only if it fails, Thu 10 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Fri 11 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '53 of 30 nightly runs; 34 clean sessions in a row (the gate needs 30 in a row)', 'D16': '47 of 30 snapshots', 'D32': '2026-12-08: knows 16 of 18, unknowns 5 of 7, why 3 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 39 of 39: FAIL; 5 of 11 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
