# India read model (V0) — data through 2026-12-14, built 2026-12-15T07:59:46+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-14: Nifty 25,886. Nifty is above both its 50- and 200-day averages: an uptrend; +6.5% from the 50-day, +7.8% from the 200-day; 63% of the liquid 250 are above their 200-day.
- Stock paper book: 332 open positions; realised Rs +434,259 on the hold_20d exits across campaigns.
- New for the next session: 2 BRK, 5 CTL, 2 PULL, 2 REV.
- SP1 index line: Tue 15 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN). Book over 33 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 29 scored trade(s) (2 scored late), index +1037 bp, one option lot Rs 107,084 with realistic fills.
- Against the reference traders (1 session): Ananta held 12 of the top 20 trips, passed on 1, had no rule for 1; its picks sat at the 34th percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| SUNPHARMA | BRK | 1991.0 | 20-session breakout on volume: volume 2.6x its 20-day, +4.4% from the 20-day average, +8.3% from the 200-day, liquidity rank 50 |
| NEULANDLAB | BRK | 23110.0 | 20-session breakout on volume: volume 2.6x its 20-day, +7.5% from the 20-day average, +25.0% from the 200-day, liquidity rank 203 |
| PAYTM | PULL | 1653.5 | pullback in an uptrend: volume 1.2x its 20-day, -6.3% from the 20-day average, +18.9% from the 200-day, liquidity rank 19 |
| LICHSGFIN | PULL | 568.05 | pullback in an uptrend: volume 0.5x its 20-day, -5.2% from the 20-day average, +5.0% from the 200-day, liquidity rank 145 |
| RRKABEL | REV | 1609.9 | oversold reversal (RSI under 30, P01): volume 0.6x its 20-day, -8.5% from the 20-day average, -22.9% from the 200-day, liquidity rank 226 |
| MRPL | REV | 152.55 | oversold reversal (RSI under 30, P01): volume 0.9x its 20-day, -8.2% from the 20-day average, -10.5% from the 200-day, liquidity rank 201 |
| COFORGE | CTL | 2286.5 | random control: no edge is claimed, it is the yardstick: volume 0.4x its 20-day, +7.5% from the 20-day average, +41.8% from the 200-day, liquidity rank 24 |
| PAYTM | CTL | 1653.5 | random control: no edge is claimed, it is the yardstick: volume 1.2x its 20-day, -6.3% from the 20-day average, +18.9% from the 200-day, liquidity rank 19 |
| RRKABEL | CTL | 1609.9 | random control: no edge is claimed, it is the yardstick: volume 0.6x its 20-day, -8.5% from the 20-day average, -22.9% from the 200-day, liquidity rank 226 |
| KOTAKBANK | CTL | 522.4 | random control: no edge is claimed, it is the yardstick: volume 0.6x its 20-day, +2.1% from the 20-day average, +26.8% from the 200-day, liquidity rank 10 |
| SHRIRAMFIN | CTL | 898.0 | random control: no edge is claimed, it is the yardstick: volume 0.8x its 20-day, -4.4% from the 20-day average, -9.5% from the 200-day, liquidity rank 21 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 28 | 79 | +115,110 | +6,540 | 0.5316455696202531 | 0.5281420783498081 |
| CTL | random control: no edge is claimed, it is the yardstick | 80 | 110 | +137,057 | +70,602 | 0.5 | 0.34367970170621126 |
| PULL | pullback in an uptrend | 13 | 77 | +4,301 | +35,887 | 0.37662337662337664 | 0.049651609084054575 |
| REV | oversold reversal (RSI under 30, P01) | 10 | 71 | +177,791 | +7,525 | 0.6197183098591549 | 0.7057899003625016 |

## SP1 index line

Tue 15 Dec: 5 index decisions recorded, traded BANKNIFTY at D0 (long, exit NEXTOPEN). Book over 33 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 29 scored trade(s) (2 scored late), index +1037 bp, one option lot Rs 107,084 with realistic fills

## Jobs

- autologin: ok
- dryrun_realtime: ok
- evening: ok
- evening_zerodha: ok
- factmap: PROBLEM exit 1: no error line in the log tail (that run ended Tue 15 Dec 00:30)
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
- spreads: PROBLEM stuck: running (pid 68037) with no output for 21 h, since Mon 14 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Mon 14 Dec 20:40 Toronto); by hand only if it fails, Tue 15 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Wed 16 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '58 of 30 nightly runs; 37 clean sessions in a row (the gate needs 30 in a row)', 'D16': '52 of 30 snapshots', 'D32': '2026-12-08: knows 16 of 18, unknowns 5 of 7, why 3 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 39 of 39: FAIL; 5 of 11 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
