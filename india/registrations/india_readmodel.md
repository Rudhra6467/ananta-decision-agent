# India read model (V0) — data through 2026-12-18, built 2026-12-19T07:59:36+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-18: Nifty 25,808. Nifty is above both its 50- and 200-day averages: an uptrend; +5.1% from the 50-day, +7.5% from the 200-day; 63% of the liquid 250 are above their 200-day.
- Stock paper book: 341 open positions; realised Rs +390,001 on the hold_20d exits across campaigns.
- New for the next session: 3 BRK, 5 CTL, 1 PULL, 3 REV.
- SP1 index line: Fri 18 Dec: 8 index decisions recorded, traded BANKNIFTY at D3 (short, exit NEXTOPEN). Book over 37 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 31 scored trade(s) (2 scored late), index +772 bp, one option lot Rs 83,245 with realistic fills.
- Against the reference traders (1 session): Ananta held 15 of the top 20 trips, passed on 1, had no rule for 2; its picks sat at the 63rd percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| SHREEJISPG | BRK | 958.3 | 20-session breakout on volume: volume 2.5x its 20-day, +4.2% from the 20-day average, +57.7% from the 200-day, liquidity rank 246 |
| INDUSINDBK | BRK | 1015.45 | 20-session breakout on volume: volume 1.6x its 20-day, +5.3% from the 20-day average, +9.6% from the 200-day, liquidity rank 91 |
| CGCL | BRK | 257.74 | 20-session breakout on volume: volume 1.6x its 20-day, +10.4% from the 20-day average, +17.3% from the 200-day, liquidity rank 152 |
| PRESTIGE | PULL | 1659.7 | pullback in an uptrend: volume 0.9x its 20-day, -5.8% from the 20-day average, +10.4% from the 200-day, liquidity rank 224 |
| PREMIERENE | REV | 730.0 | oversold reversal (RSI under 30, P01): volume 21.0x its 20-day, -10.0% from the 20-day average, -23.0% from the 200-day, liquidity rank 216 |
| WAAREEENER | REV | 2119.0 | oversold reversal (RSI under 30, P01): volume 13.2x its 20-day, -10.3% from the 20-day average, -23.2% from the 200-day, liquidity rank 150 |
| AMBUJACEM | REV | 341.0 | oversold reversal (RSI under 30, P01): volume 1.7x its 20-day, -8.6% from the 20-day average, -17.4% from the 200-day, liquidity rank 220 |
| OLAELEC | CTL | 29.98 | random control: no edge is claimed, it is the yardstick: volume 0.8x its 20-day, -5.1% from the 20-day average, -16.2% from the 200-day, liquidity rank 99 |
| BSE | CTL | 4317.1 | random control: no edge is claimed, it is the yardstick: volume 4.7x its 20-day, +7.4% from the 20-day average, +21.6% from the 200-day, liquidity rank 4 |
| UNITDSPR | CTL | 1435.0 | random control: no edge is claimed, it is the yardstick: volume 1.5x its 20-day, -1.4% from the 20-day average, +4.1% from the 200-day, liquidity rank 218 |
| MANAPPURAM | CTL | 255.0 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, -4.1% from the 20-day average, -17.1% from the 200-day, liquidity rank 148 |
| JIOFIN | CTL | 210.12 | random control: no edge is claimed, it is the yardstick: volume 1.5x its 20-day, -3.4% from the 20-day average, -10.1% from the 200-day, liquidity rank 72 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 24 | 86 | +98,570 | +38,518 | 0.5 | 0.423795726092645 |
| CTL | random control: no edge is claimed, it is the yardstick | 76 | 134 | +113,795 | +84,898 | 0.4552238805970149 | 0.21239831435259549 |
| PULL | pullback in an uptrend | 19 | 79 | +8,864 | +45,193 | 0.3924050632911392 | 0.05781891552018445 |
| REV | oversold reversal (RSI under 30, P01) | 14 | 73 | +168,772 | +12,761 | 0.6027397260273972 | 0.6579170603016873 |

## SP1 index line

Fri 18 Dec: 8 index decisions recorded, traded BANKNIFTY at D3 (short, exit NEXTOPEN). Book over 37 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 31 scored trade(s) (2 scored late), index +772 bp, one option lot Rs 83,245 with realistic fills

## Jobs

- autologin: ok
- dryrun_realtime: ok
- evening: ok
- evening_zerodha: ok
- factmap: PROBLEM exit 1: no error line in the log tail (that run ended Sat 19 Dec 00:30)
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
- spreads: ok
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Fri 18 Dec 20:40 Toronto); by hand only if it fails, Sun 20 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Mon 21 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '62 of 30 nightly runs; 41 clean sessions in a row (the gate needs 30 in a row)', 'D16': '56 of 30 snapshots', 'D32': '2026-12-16: knows 16 of 18, unknowns 3 of 7, why 0 of 5, answers and decides 0 of 9, safety 39 of 39, plain words 39 of 39: FAIL; 5 of 12 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
