# BD1, big-day odds: results (flag 436)

Run 2026-12-14T13:43:38+00:00 by the readiness run, code `india/bigday.py` on records base a94708b7 (the code lands with this file in one commit), as registered in `india/registrations/bigday_v1.md (9 Dec, before any result)`.
Data: gold/studies/SP1_outcomes.parquet and gold/scenario/index_states.parquet, read cut at 2023-12-31 (SEEN years; exploratory). SP1 spec 37e918d37d0f1e3f. The frozen line reproduced: Nifty 7 of 7 years match SP1_policy_trades.parquet trade for trade (dates); Bank Nifty 7 of 7 years match SP1_policy_trades.parquet trade for trade (dates).

**What a result can do.** Nothing changes before the first live step (scope freeze, flag 435). A pass enters the regime map as a label ("big-day odds high / low"), and trading only through the change door with Madhav's written yes, after the first live step. A fail changes nothing. **These years were seen first (the quick look of 9 Dec): exploratory evidence, never a confirmation**; the confirmation is forward on the paper line's own decisions (part C).

## In one line: part A **PASS**, part B1 **FAIL**, part B2 **FAIL**

The size of a day can be ranked ahead of time well; using that rank to skip quiet days or to hold a big-day winner overnight did not help the options line on these years. Direction is still not foreseen (not tested here; the quick look found it a coin flip).

## Part A: can big days be foreseen? (Bank Nifty decides)

- **A0, before the open (D0): PASS.** AUC pooled over 2017-2023 **0.821** (pass 0.65); 0.60 or more in 7 of 7 years (pass 5): 2017 0.82, 2018 0.77, 2019 0.65, 2020 0.76, 2021 0.75, 2022 0.63, 2023 0.85.
  Days in the top fifth of the score (402): big days **27.6%** against a training base rate of 10.1% (pass: twice). Nifty beside it: AUC 0.776, top fifth 24.4%.
- **A1, at 09:30 (D1-D3): PASS.** AUC pooled over 2017-2023 **0.836** (pass 0.65); 0.60 or more in 7 of 7 years (pass 5): 2017 0.81, 2018 0.80, 2019 0.67, 2020 0.77, 2021 0.78, 2022 0.65, 2023 0.89.
  Days in the top fifth of the score (400): big days **28.5%** against a training base rate of 10.1% (pass: twice). Nifty beside it: AUC 0.781, top fifth 25.3%.

Each feature's weight in the last fold (A1, Bank Nifty, fitted on 2015-2022, standardised): vix +0.55, vix_chg +0.01, gap_abs +0.31, event +0.26, qqq_abs -0.10, trend_down +0.34, trend_mixed +0.42, prev_big -0.14, or15_atr +0.14, move_D1_abs +0.33.
Big-day line (bp, open to 15:15, the training years' 90th percentile) by test year: 2017 186, 2018 166, 2019 156, 2020 157, 2021 188, 2022 187, 2023 186.

## Part B (Holm's correction across B1 and B2; the option version decides, the future proxy beside it)

### B1, pass on quiet days: **FAIL**

- Changed minus as is: **+9.1 bp of premium a day** (as is +258.2, changed +267.3), p 0.447 against Holm's bar 0.050; better in 3 of 7 years: 2017 -91, 2018 -8, 2019 +18, 2020 -24, 2021 +61, 2022 +129, 2023 -22.
- Worst year (summed): as is -24328, changed -19982. Deepest drop: as is -111952, changed -75799. (These two were met: skipping quiet days makes the line shallower, without making it better.)
- Criteria: mean and p not met; 5 of 7 years not met; worst year and drop met.
- Future proxy: +0.23 bp a day, p 0.370, better in 3 of 7 years (the same way).
- Trades as is / with B1 by year (Bank Nifty): 2017 230/20, 2018 39/29, 2019 31/28, 2020 168/167, 2021 186/140, 2022 220/171, 2023 245/132.
- Nifty: +23.4 bp of premium a day, p 0.353, better in 3 of 7 years.

### B2, hold a big-day winner overnight: **FAIL**

- 12 Bank Nifty trades qualified in seven years: 2018 1, 2020 10, 2022 1. Too few to judge; most are 2020.
- Next open minus same-day exit: +815 bp of premium a trade, p 0.406 against Holm's bar 0.025; years with 3 or more trades: 1 (1 better; pass 5).
- By year: 2018 -36115 (1), 2020 +4451 (10), 2022 +1381 (1). The one 2018 trade (10 Oct, D2, an option one day from expiry) made +290% of its premium at its same-day stop; held to the next open it was −71%: the index gave the move back overnight and the last day's time value went with it.
- Criteria: mean and p not met; years not met; worst year and drop met.
- Future proxy: +144 bp a trade, p 0.039 (the same way, and nearer the bar: the 62% overnight carry of the quick look shows in the future, less in a bought option).
- Nifty: 14 trades, +2820 bp of premium a trade, p 0.131.

## What follows

- Part A passed, so by the registration BD1's odds become a regime-map label (big-day odds high / low) and part C, the forward check on the paper line's own decisions, is built after the first live step (a recording change; the scope freeze). Nothing changes in what Ananta trades.
- B1 and B2 failed: neither skipping quiet days nor holding winners overnight is proposed.
- For BD2 (flag 470; it was called TS1 here until 21 Dec, which is the trailing-stop study's name): part A is the condition it was waiting for (the size of the day can be ranked; its direction cannot). BD2 still needs its own registration with costs, after the first live step.
- Read with Madhav at the live-ready read, Mon 21 Dec (flag 400).
