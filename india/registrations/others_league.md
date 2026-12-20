# Reference traders against Ananta India (india.others, each evening after the missed-movers review)

Rules others-v1 (22 Oct 2026) in india/others.py. Every number is on live paper sessions only, after our costs, on a Rs 50,000 delivery trip.
HINDSIGHT is the ceiling (the best trips the sessions offered), RANDOM the null, MARKET buy-and-hold of the liquid universe, ANANTA its own research
picks over the same horizon. Coverage counts, among the best 20 rises per horizon, how many Ananta held (TAKEN), only the random control held (CONTROL),
a family fired but did not hold (PASSED), or nothing fired (NOT_COVERED). INFORMED hit rates score each participant's index-futures stance and that
day's change on the next session's Nifty move; Ananta's daily call is scored the same way. Ratings are decision quality, not rupees.

## League, trailing 20 review sessions (through 2026-12-19; 20 sessions)

| H | sessions | HINDSIGHT | MARKET | RANDOM (median) | ANANTA | Ananta pct vs random | TAKEN | CONTROL | PASSED | NOT_COVERED | had a rule | took |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 20 | +3.88% | -0.28% | -0.27% | -0.25% | 53% | 259 | 61 | 18 | 62 | 69% | 65% |
| 5 | 20 | +8.91% | -0.10% | -0.05% | -0.16% | 48% | 301 | 44 | 11 | 44 | 78% | 75% |
| 20 | 20 | +22.18% | +3.98% | +4.03% | +0.51% | 12% | 313 | 37 | 6 | 44 | 80% | 78% |

## History

| date | status | H1 hindsight / market / Ananta | H5 | H20 | NOT_COVERED keys | drafts |
|---|---|---|---|---|---|---|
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
| 2026-12-06 | no session (weekend) | | | | | |
| 2026-12-07 | ok | +4.76% / +0.26% / -0.02% | +8.80% / -0.14% / +0.13% | +22.09% / +2.37% / +0.62% | 4 | 0 |
| 2026-12-08 | ok | +4.87% / +0.19% / +0.22% | +8.39% / +0.36% / +0.18% | +23.43% / +3.26% / +1.52% | 5 | 1 |
| 2026-12-09 | ok | +4.58% / -0.04% / +0.24% | +9.40% / +1.29% / +1.35% | +22.12% / +2.61% / +0.56% | 1 | 0 |
| 2026-12-10 | ok | +1.87% / -1.11% / -1.15% | +8.78% / +0.25% / +0.62% | +18.20% / +0.68% / -0.86% | 3 | 0 |
| 2026-12-11 | ok | +3.11% / -0.43% / -0.51% | +7.96% / +0.20% / +0.26% | +16.00% / -0.14% / -2.01% | 3 | 0 |
| 2026-12-12 | no session (weekend) | | | | | |
| 2026-12-13 | no session (weekend) | | | | | |
| 2026-12-14 | ok | +3.71% / -0.49% / -0.62% | +7.86% / -0.51% / -0.04% | +16.77% / +0.13% / -2.04% | 2 | 4 |
| 2026-12-15 | ok | +2.59% / -0.44% / -0.45% | +7.71% / -1.05% / -0.69% | +18.78% / +0.80% / -1.22% | 6 | 0 |
| 2026-12-16 | ok | +2.31% / -1.10% / -1.11% | +6.61% / -2.12% / -2.09% | +19.35% / -0.01% / -1.10% | 6 | 1 |
| 2026-12-17 | ok | +3.78% / -0.06% / +0.07% | +6.92% / -1.12% / -1.02% | +20.25% / +1.31% / -0.13% | 6 | 2 |
| 2026-12-18 | ok | +4.86% / +0.34% / +0.51% | +7.39% / -0.49% / -0.29% | +21.12% / +0.81% / -0.74% | 4 | 0 |
| 2026-12-19 | no session (weekend) | | | | | |
