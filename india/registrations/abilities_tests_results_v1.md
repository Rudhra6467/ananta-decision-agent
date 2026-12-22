# The three abilities tests: results (flags 365, 345, 413)

Run 2026-12-09T13:41:16+00:00 by the readiness run, code `india/abilities_tests.py` on records base b3ce22d4 (the code lands with this file in one commit), as registered in `india/registrations/abilities_tests_v1.md` (7 Dec, before any result).
Data: gold/studies/SP1_outcomes.parquet and gold/scenario/index_states.parquet, 2017-2023 only (SEEN; exploratory). SP1 spec 37e918d37d0f1e3f. Reproduction of the frozen line: NIFTY 7 of 7 years match SP1_policy_trades.parquet trade for trade (dates); BANKNIFTY 7 of 7 years match SP1_policy_trades.parquet trade for trade (dates).

**What a result can do.** A pass enters the live rule only through the change door with Madhav's written yes and the record split that day (read with him Thu 10 Dec, flag 414). A fail changes nothing. These years are SEEN: exploratory evidence, never a confirmation.

p-value: one-sided, from `sp1.boot_t`'s block-bootstrap t (20-day blocks, 2,000 draws, seed 7) read against the normal tail; Holm's bars across the three tests.

## Test 1a (flag 365): no shorts against the uptrend: **FAIL**

- Bank Nifty (decides): filtered minus as-is **+0.34 bp a day** (as-is +1.81, filtered +2.15), p 0.3006 against Holm's bar 0.0167; positive in 4 of 7 years.
- Worst year (bp, summed): as-is -883, filtered -563. Deepest drop: as-is -1621, filtered -1636.
- By year (bp a day): 2017 +1.30, 2018 -0.28, 2019 +1.13, 2020 -0.61, 2021 -2.41, 2022 +1.08, 2023 +2.17.
- Trades as-is / filtered by year: 2017 230/38, 2018 39/23, 2019 31/26, 2020 168/148, 2021 186/116, 2022 220/161, 2023 245/207.
- Criteria: mean and p not met; 5 of 7 years not met; worst year and drop not met.
- Nifty beside it: -1.43 bp a day, p 0.9394, positive in 2 of 7 years (the other direction, said plainly).
- Option-return version (exploratory, bp of premium a day): Bank Nifty +23.0, Nifty -245.4.

## Test 1b (flag 345): the bar at c = 1.0 against c = 0.5: **FAIL**

- Bank Nifty (decides): filtered minus as-is **-2.81 bp a day** (as-is +5.16, filtered +2.34), p 0.8925 against Holm's bar 0.0500; positive in 2 of 7 years.
- Worst year (bp, summed): as-is -765, filtered -1126. Deepest drop: as-is -2310, filtered -3550.
- By year (bp a day): 2017 -1.97, 2018 -5.20, 2019 -5.78, 2020 -12.07, 2021 +10.41, 2022 -5.61, 2023 +0.66.
- Trades as-is / filtered by year: 2017 246/246, 2018 245/241, 2019 244/235, 2020 250/250, 2021 246/246, 2022 246/246, 2023 245/245.
- Criteria: mean and p not met; 5 of 7 years not met; worst year and drop not met.
- Nifty beside it: +1.06 bp a day, p 0.1312, positive in 4 of 7 years.
- Option-return version (exploratory, bp of premium a day): Bank Nifty -215.3, Nifty +24.7.

## Test 4 (flag 413): macro as a stay-out switch: **FAIL**

- Bank Nifty (decides): filtered minus as-is **-0.01 bp a day** (as-is +1.81, filtered +1.80), p 0.5034 against Holm's bar 0.0250; positive in 3 of 7 years.
- Worst year (bp, summed): as-is -883, filtered -730. Deepest drop: as-is -1621, filtered -1602.
- By year (bp a day): 2017 +0.62, 2018 -0.59, 2019 -0.46, 2020 -1.81, 2021 +0.37, 2022 -0.91, 2023 +2.75.
- Trades as-is / filtered by year: 2017 230/217, 2018 39/26, 2019 31/27, 2020 168/122, 2021 186/158, 2022 220/139, 2023 245/214.
- Criteria: mean and p not met; 5 of 7 years not met; worst year and drop met.
- Nifty beside it: -0.15 bp a day, p 0.5751, positive in 3 of 7 years (the other direction, said plainly).
- Option-return version (exploratory, bp of premium a day): Bank Nifty -23.2, Nifty -39.9.

## Test 4's parts on their own (descriptive only; the pass is on the combined switch)

- scheduled RBI / Budget / counting day: 44 Bank Nifty days 2017-2023; filtered minus as-is +0.36 bp a day (p 0.104), positive in 4 of 7 years.
- QQQ moved 2% or more overnight: 236 Bank Nifty days 2017-2023; filtered minus as-is -0.13 bp a day (p 0.563), positive in 4 of 7 years.
- India VIX up 15% or more: 23 Bank Nifty days 2017-2023; filtered minus as-is -0.01 bp a day (p 0.506), positive in 3 of 7 years.

Not in test 4, said plainly: US Fed and US CPI days (no sourced calendar in the research data).

Where this goes: flags 365, 345 and 413 point here; Thu 10 Dec with Madhav (flag 414); the regime map (flag 390, Fri 11 Dec) reads it.

## In plain words, for Madhav (Thu 10 Dec)

- None of the three filters made the Bank Nifty line better on the 2017-2023 history, so none of them is proposed for the live rules. The options line stays as it is.
- Skipping shorts in an uptrend helped a little on average (+0.34 bp a day) but not reliably (4 of 7 years), and it hurt Nifty. Raising the bar to "edge above its own error" made things worse (-2.81 bp a day). Sitting out RBI, Budget, big-US-move and VIX-jump days made no difference.
- The losses seen in November (shorts against the uptrend, thin edges) are real, but on 7 years of history they are not something these simple filters fix. The regime map (Fri 11 Dec) reads these results next.
