# Reference traders against Ananta India (india.others, each evening after the missed-movers review)

Rules others-v1 (22 Oct 2026) in india/others.py. Every number is on live paper sessions only, after our costs, on a Rs 50,000 delivery trip.
HINDSIGHT is the ceiling (the best trips the sessions offered), RANDOM the null, MARKET buy-and-hold of the liquid universe, ANANTA its own research
picks over the same horizon. Coverage counts, among the best 20 rises per horizon, how many Ananta held (TAKEN), only the random control held (CONTROL),
a family fired but did not hold (PASSED), or nothing fired (NOT_COVERED). INFORMED hit rates score each participant's index-futures stance and that
day's change on the next session's Nifty move; Ananta's daily call is scored the same way. Ratings are decision quality, not rupees.

## League, trailing 20 review sessions (through 2026-12-05; 20 sessions)

| H | sessions | HINDSIGHT | MARKET | RANDOM (median) | ANANTA | Ananta pct vs random | TAKEN | CONTROL | PASSED | NOT_COVERED | had a rule | took |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 20 | +4.21% | -0.17% | -0.16% | -0.16% | 52% | 251 | 38 | 41 | 70 | 73% | 63% |
| 5 | 20 | +10.83% | +1.20% | +1.27% | +0.55% | 35% | 293 | 24 | 10 | 73 | 76% | 73% |
| 20 | 13 | +23.85% | +6.28% | +6.31% | +0.87% | 4% | 184 | 25 | 2 | 49 | 72% | 71% |

## History

| date | status | H1 hindsight / market / Ananta | H5 | H20 | NOT_COVERED keys | drafts |
|---|---|---|---|---|---|---|
| 2026-11-06 | ok | +3.76% / -0.61% / -1.13% | +16.22% / +5.22% / +2.47% |  | 4 | 2 |
| 2026-11-07 | no session (weekend) | | | | | |
| 2026-11-08 | no session (weekend) | | | | | |
| 2026-11-09 | ok | +5.45% / +0.46% / +0.63% | +15.05% / +4.62% / +2.85% |  | 3 | 0 |
| 2026-11-10 | no session (NSE holiday) | | | | | |
| 2026-11-11 | ok | +5.61% / +0.77% / +0.89% | +14.97% / +4.76% / +3.09% |  | 2 | 0 |
| 2026-11-12 | ok | +5.18% / +0.40% / +0.74% | +14.46% / +3.62% / +1.96% |  | 4 | 2 |
| 2026-11-13 | ok | +3.60% / -0.75% / -0.53% | +11.10% / +1.74% / +0.98% |  | 3 | 0 |
| 2026-11-14 | no session (weekend) | | | | | |
| 2026-11-15 | no session (weekend) | | | | | |
| 2026-11-16 | ok | +2.72% / -1.02% / -1.18% | +10.95% / +1.22% / +2.06% |  | 4 | 0 |
| 2026-11-17 | ok | +3.30% / -0.33% / -0.40% | +9.24% / +0.39% / +1.15% | +20.96% / +3.66% /  | 4 | 0 |
| 2026-11-18 | ok | +2.31% / -1.32% / -1.36% | +6.44% / -1.68% / -0.81% | +20.54% / +3.61% / -3.24% | 5 | 2 |
| 2026-11-19 | ok | +4.86% / +0.72% / +0.62% | +6.71% / -1.26% / -1.55% | +23.10% / +6.64% / -1.81% | 5 | 1 |
| 2026-11-20 | ok | +3.53% / -0.21% / -0.64% | +8.17% / -0.73% / -1.90% | +23.69% / +7.57% / -0.36% | 4 | 0 |
| 2026-11-21 | no session (weekend) | | | | | |
| 2026-11-22 | no session (weekend) | | | | | |
| 2026-11-23 | ok | +2.63% / -1.40% / -1.19% | +6.98% / -1.09% / -1.27% | +26.76% / +8.96% / +2.69% | 6 | 2 |
| 2026-11-24 | no session (NSE holiday) | | | | | |
| 2026-11-25 | ok | +3.75% / -0.10% / -0.33% | +6.68% / -0.87% / -1.36% | +25.57% / +8.01% / +1.67% | 4 | 0 |
| 2026-11-26 | ok | +4.62% / +0.01% / +0.09% | +8.72% / +0.50% / -0.16% | +23.71% / +6.93% / +0.39% | 5 | 0 |
| 2026-11-27 | ok | +4.11% / -0.14% / +0.16% | +8.05% / -0.43% / -1.20% | +22.97% / +6.82% / +0.64% | 4 | 0 |
| 2026-11-28 | no session (weekend) | | | | | |
| 2026-11-29 | no session (weekend) | | | | | |
| 2026-11-30 | ok | +6.27% / +0.78% / +0.88% | +10.62% / +0.57% / -0.44% | +24.33% / +6.86% / +0.32% | 5 | 2 |
| 2026-12-01 | ok | +5.53% / -0.27% / -0.14% | +12.85% / +1.66% / +1.02% | +26.05% / +8.26% / +2.47% | 3 | 1 |
| 2026-12-02 | ok | +2.21% / -1.04% / -1.00% | +13.07% / +0.69% / +1.49% | +25.02% / +5.94% / +2.85% | 4 | 0 |
| 2026-12-03 | ok | +4.14% / -0.06% / +0.04% | +12.36% / +0.64% / +1.18% | +23.67% / +5.13% / +2.95% | 3 | 3 |
| 2026-12-04 | ok | +4.44% / -0.38% / -0.08% | +10.81% / +0.33% / +1.08% | +23.67% / +3.22% / +1.91% | 2 | 0 |
| 2026-12-05 | no session (weekend) | | | | | |
