# HS1 results: what tells a holding will lag, and what should replace a cut (research years, after costs where said)

Frozen design: `hs1_v1.md` (sha256 a92000f567ae...). Code: `india/hs1.py`, `india/hs1_run.py`. Ledger study HS1, family holdings_lag, union k 26, bar z 3.102. Look 2005-2014, check 2015-2023. Generated 2026-11-29T17:38:28+00:00.

## In plain words

Written after the run, from the tables below. The run took about two minutes on 29 Nov 2026 (12:36-12:38 Toronto) and covered 55,500 stock-months, 1,537 stocks and 76 quarter-ends.

- **Nothing passes the frozen mark.** No measure of Part A and no ranker of Part B is VALIDATED (bar z 3.10 in both periods).
- **The grade's outlook part has no edge.** Its strongest fifth beat its weakest by +0.8% (look) and +0.3% (check) over 60 sessions, with t under 0.5. This agrees with the 17 Nov cut study: the grade is not a reason to cut. On history the full grade ranks exactly as this part, because cost and size are per-account.
- **The one promising sign is the results reaction: CONDITIONAL, not passed.** Stocks whose latest results day went well beat those whose results day went badly by +3.1% (look, t 2.46, only 16 quarters, from 2010) and +1.9% (check, t 3.48) over 60 sessions. It was positive in all three market states (+3.5% above both, +0.8% between, +0.8% below both). This is NC1's finding again, now over 60 sessions. It earns a forward test, not a rule.
- **Trend and strength measures work only in uptrends.** Strength against the market (rs120), the close against its 200-day and the distance from the one-year high each gave about +4.6 to +5.0% in an uptrend (Nifty above both averages). They gave -1.5 to -4.4% between and below. They pay in a rally and turn against you in a fall, which is why none passes. It also explains why "weak against the market" looks right in a month like November.
- **Industry-relative strength:** it reads only stocks in today's Nifty 500 (about half the rows), and it was negative in the look years.
- **No stock ranker beat the index fund as a replacement.** Each pick was held 60 sessions with the 7% stop and costs taken.
  - Today's ranker (calm plus strength): -1.4% / -0.5% a trade against the Nifty 50 fund. The 7% stop was hit on 36 of 70 trades.
  - Strength only: -0.7% / +0.5%, stopped 47 of 70.
  - Calm only: +1.5% / -1.9%, stopped 28 of 70.
  - None is near the bar.
  - The best Part A ranker was not run, because no Part A measure passed.
- **What it means for the managed book (for Madhav's decision, nothing changed here):**
  - The index fund is the honest default replacement for a cut.
  - The grade should not decide cuts on its own.
  - The results reaction is the one measure worth a paper forward test.

## Part A: strongest fifth minus weakest fifth, beyond the Nifty 500 (expect +)

60-session rows decide (quarter-ends, windows never overlap); 20-session rows are reported (month-ends). On history the full grade ranks exactly as its outlook part, so the outlook row is also the full-grade control.

| measure | horizon | look mean | look t | check mean | check t | above both | between | below both | verdict | passes the mark |
|---|---|---|---|---|---|---|---|---|---|---|
| outlook | 20 | +0.30% | +0.52 | +0.11% | +0.26 | +0.47% | +0.52% | -1.30% | REJECTED | - |
| outlook | 60 | +0.82% | +0.45 | +0.29% | +0.22 | +2.21% | -2.06% | +0.16% | REJECTED | no |
| rs60 | 20 | +0.68% | +1.00 | +0.58% | +1.29 | +1.45% | +0.54% | -2.33% | REJECTED | - |
| rs60 | 60 | +0.25% | +0.11 | +1.07% | +0.78 | +3.48% | -2.53% | -3.06% | REJECTED | no |
| rs120 | 20 | +0.24% | +0.34 | +0.87% | +1.78 | +1.18% | +0.39% | -1.59% | REJECTED | - |
| rs120 | 60 | +0.12% | +0.04 | +2.34% | +1.53 | +4.78% | -2.42% | -4.42% | REJECTED | no |
| ind60 | 20 | -0.34% | -0.70 | +0.04% | +0.11 | +0.50% | -0.18% | -2.62% | REJECTED | - |
| ind60 | 60 | -2.18% | -1.39 | +0.16% | +0.16 | +0.64% | -2.42% | -4.42% | REJECTED | no |
| ind120 | 20 | -0.42% | -0.82 | +0.29% | +0.82 | +0.37% | -0.04% | -1.82% | REJECTED | - |
| ind120 | 60 | -1.34% | -0.56 | +1.10% | +1.04 | +2.89% | -4.29% | -2.49% | REJECTED | no |
| offhigh | 20 | +0.47% | +0.50 | +0.76% | +1.26 | +0.95% | +0.79% | -0.98% | REJECTED | - |
| offhigh | 60 | +0.89% | +0.26 | +1.76% | +0.92 | +4.62% | -3.08% | -2.20% | REJECTED | no |
| d50 | 20 | +0.54% | +0.77 | +0.09% | +0.19 | +1.08% | +0.55% | -2.96% | REJECTED | - |
| d50 | 60 | +2.05% | +1.02 | -0.78% | -0.56 | +2.98% | -1.52% | -3.26% | REJECTED | no |
| d200 | 20 | +0.26% | +0.30 | +0.94% | +1.76 | +1.17% | +0.19% | -0.96% | REJECTED | - |
| d200 | 60 | +0.38% | +0.11 | +2.38% | +1.45 | +4.97% | -3.83% | -1.45% | REJECTED | no |
| calm | 20 | +0.33% | +0.41 | +0.24% | +0.42 | +0.05% | +1.25% | -0.41% | REJECTED | - |
| calm | 60 | +0.39% | +0.14 | +0.71% | +0.37 | +2.61% | -1.42% | -2.95% | REJECTED | no |
| results | 20 | +0.48% | +1.23 | +0.63% | +2.61 | +0.73% | +0.55% | +0.09% | REJECTED | - |
| results | 60 | +3.06% | +2.46 | +1.85% | +3.48 | +3.51% | +0.79% | +0.79% | CONDITIONAL | no |
| random | 20 | -0.24% | -1.11 | -0.12% | -0.63 | -0.06% | -0.76% | +0.31% | REJECTED | - |
| random | 60 | +1.16% | +1.70 | +0.18% | +0.22 | +1.28% | -0.22% | +0.43% | INCONCLUSIVE | no |

## Part B: the replacement rankers against the index fund (60 sessions, 7% stop, costs taken)

| ranker | trades | stopped | mean trade | mean index | look excess | look t | check excess | check t | above both | between | below both | verdict | passes |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| current | 70 | 36 | +1.22% | +2.17% | -1.43% | -0.67 | -0.46% | -0.25 | -2.34% | +1.51% | -0.93% | REJECTED | no |
| strength | 70 | 47 | +1.47% | +1.57% | -0.69% | -0.31 | +0.50% | +0.14 | +0.73% | -2.47% | +2.11% | REJECTED | no |
| calm | 69 | 28 | +3.34% | +3.57% | +1.49% | +0.50 | -1.89% | -1.63 | +1.21% | -2.10% | -1.69% | REJECTED | no |
| bestA | - | - | - | - | - | - | - | - | - | - | - | NOT RUN (no Part A measure passed) | no |

Part A measures that pass: none. Best: none.

Nothing here changes a rule, book, pin or gate. A passing row becomes an India research draft for Madhav's Sunday yes; a change to the managed book's cut or replacement rules needs its own written yes through the repair door.
