# India read model (V0) — data through 2026-12-21, built 2026-12-22T08:00:32+00:00

Rules readmodel-v0-2026-10-22. Every number below traces to the file named in its section of readmodel/latest.json; nothing here is typed by hand.

## Brief

- Through 2026-12-21: Nifty 25,554. Nifty is above both its 50- and 200-day averages: an uptrend; +3.8% from the 50-day, +6.4% from the 200-day; 61% of the liquid 250 are above their 200-day.
- Stock paper book: 342 open positions; realised Rs +367,514 on the hold_20d exits across campaigns.
- New for the next session: 5 CTL, 2 PULL, 2 REV.
- SP1 index line: Tue 22 Dec: 8 index decisions recorded, no trade. Book over 38 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 32 scored trade(s) (2 scored late), index +757 bp, one option lot Rs 78,762 with realistic fills.
- Against the reference traders (1 session): Ananta held 12 of the top 20 trips, passed on 1, had no rule for 3; its picks sat at the 62nd percentile of random.

## Decisions for the next session

| symbol | campaign | close | why |
|---|---|---|---|
| SOUTHBANK | PULL | 50.94 | pullback in an uptrend: volume 1.8x its 20-day, -9.8% from the 20-day average, +9.8% from the 200-day, liquidity rank 242 |
| INDIANB | PULL | 873.95 | pullback in an uptrend: volume 1.1x its 20-day, -5.1% from the 20-day average, +0.4% from the 200-day, liquidity rank 169 |
| IIFL | REV | 458.3 | oversold reversal (RSI under 30, P01): volume 6.6x its 20-day, -16.6% from the 20-day average, -15.7% from the 200-day, liquidity rank 160 |
| UPL | REV | 498.5 | oversold reversal (RSI under 30, P01): volume 0.8x its 20-day, -8.4% from the 20-day average, -15.1% from the 200-day, liquidity rank 176 |
| KARURVYSYA | CTL | 315.0 | random control: no edge is claimed, it is the yardstick: volume 0.8x its 20-day, -7.9% from the 20-day average, -1.3% from the 200-day, liquidity rank 174 |
| PFOCUS | CTL | 251.07 | random control: no edge is claimed, it is the yardstick: volume 0.8x its 20-day, +4.8% from the 20-day average, -10.2% from the 200-day, liquidity rank 175 |
| SBILIFE | CTL | 1791.2 | random control: no edge is claimed, it is the yardstick: volume 0.5x its 20-day, -1.7% from the 20-day average, -0.9% from the 200-day, liquidity rank 115 |
| SOUTHBANK | CTL | 50.94 | random control: no edge is claimed, it is the yardstick: volume 1.8x its 20-day, -9.8% from the 20-day average, +9.8% from the 200-day, liquidity rank 242 |
| ABCAPITAL | CTL | 405.95 | random control: no edge is claimed, it is the yardstick: volume 0.6x its 20-day, -1.9% from the 20-day average, +7.9% from the 200-day, liquidity rank 192 |

## Stock paper book (exec, policy shown: hold_20d)

| campaign | what | open | closed | realised Rs | unrealised Rs | win rate | expectancy R |
|---|---|---|---|---|---|---|---|
| BRK | 20-session breakout on volume | 23 | 90 | +102,180 | +30,781 | 0.5 | 0.4109161472664437 |
| CTL | random control: no edge is claimed, it is the yardstick | 71 | 144 | +102,322 | +58,240 | 0.4375 | 0.180095066921726 |
| PULL | pullback in an uptrend | 18 | 81 | +4,444 | +31,035 | 0.3950617283950617 | 0.04722885336043749 |
| REV | oversold reversal (RSI under 30, P01) | 14 | 76 | +158,568 | +2,467 | 0.5789473684210527 | 0.5855558890484103 |

## LifeSci-AI watch (LS1, shadow)

LifeSci-AI watch (LS1, a shadow; no decision uses it): 21 companies watched, 21 with a bar on the last evening; 18 above their 200-day average and 17 above their 50-day. The paper book holds 8 (ACUTAAS, BIOCON, DIVISLAB, DRREDDY, GLENMARK, LAURUSLABS, NAVINFLUOR, SUNPHARMA) and picked 0 for the next session. 0 of 20 rows scored: nothing is read into the group's returns yet. Latest quarters of the 21 watched companies, read by the results playbook: 4 mixed, 2 not comparable, 6 stronger, 9 weaker. Suggestions to Madhav: keep watching: DIVISLAB, NAVINFLUOR; note risk: JUBLPHARMA, NEULANDLAB, PIIND, ZYDUSLIFE; review holding: BIOCON, DRREDDY, SUNPHARMA, GLENMARK; study case: SYNGENE, ACUTAAS; watch for setup: SAILIFE, PPLPHARMA, GLAND. Words to Madhav, never orders; no decision reads them. Since 2026-10-16, the 21 watched companies made 377 exchange announcements: 35 results, 20 regulatory, 9 deal, 0 ai, 0 policy. Company disclosures, not verdicts; no decision reads them. 82 of 83 investor presentations, press releases and call transcripts read since 2026-10-16; 7 companies name AI in their own words (BIOCON, JUBLPHARMA, NAVINFLUOR, NEULANDLAB, SAILIFE, SYNGENE, ZYDUSLIFE). The companies' own words, not proof.

## SP1 index line

Tue 22 Dec: 8 index decisions recorded, no trade. Book over 38 scored session(s): NIFTY: 6 scored trade(s), index +18 bp, one option lot Rs -3,675 with realistic fills; BANKNIFTY: 32 scored trade(s) (2 scored late), index +757 bp, one option lot Rs 78,762 with realistic fills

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
- spreads: PROBLEM stuck: running (pid 57762) with no output for 21 h, since Mon 21 Dec 05:01
- studies: ok
- web: ok

Next sign-in: automatic at 20:10 Toronto, 06:40 IST (last automatic sign-in ok Mon 21 Dec 20:40 Toronto); by hand only if it fails, Tue 22 Dec 21:00-22:40 Toronto (07:30-09:10 IST, for the Wed 23 Dec session)

## Research

- studies: {'ready': 53, 'blocked': 11, 'with_results': 40}
- gate G02: {'state': 'BLOCKED', 'waiting_on': 'D15 (wait_time, 30 runs); D16 (wait_time, 30 snapshots); D32 (wait_time, weekly runs)'} counters {'D15': '65 of 30 nightly runs; 42 clean sessions in a row (the gate needs 30 in a row)', 'D16': '59 of 30 snapshots', 'D32': '2026-12-19: knows 17 of 18, unknowns 7 of 7, why 3 of 5, answers and decides 9 of 9, safety 39 of 39, plain words 38 of 39: FAIL; 5 of 13 runs passed'}
- registry verdicts: {'REJECTED': 551, 'OPPOSITE': 170, 'INCONCLUSIVE': 711, 'CONDITIONAL': 43, 'VALIDATED': 48, 'NOT_SUPPORTED_SEEN': 22, 'SUPPORTED_SEEN': 1, 'NOT_CONFIRMED': 5}
- exit book (G01): {'BRK/all': 'sma_close_50', 'BRK/above_both': 'hold_60d', 'BRK/mixed': 'sma_close_50', 'BRK/below_both': None, 'PULL/all': None, 'PULL/above_both': None, 'PULL/mixed': 'hold60+low20', 'PULL/below_both': None, 'ANY/all': None, 'ANY/above_both': None, 'ANY/mixed': None, 'ANY/below_both': 'hold60+low20'}

## Guardrails

Stop for the day at a 5.0% loss; pause new entries when 22.0% below the high-water mark until Madhav resumes — recorded, not enforced (paper); enforcement is W7 live-readiness work
