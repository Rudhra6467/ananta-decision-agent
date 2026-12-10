# OHL1 results: Madhav's open-high / open-low setup (flag 389), 2026-12-10

Run exactly as registered on 7 Dec (`india/registrations/ohl1_v1.md`) before any outcome was computed; research years 2015-2023 only, cost model v1.2. **What a result can do:** a pass earns a 20-40 session paper line, never a live rule; a fail changes nothing.

## Verdict: **FAIL**

The one variant chosen on the build years 2015-2019 (highest mean net per trade with at least 300 trades): **band 0.05% | 10:15 | target 1.5R**.

| Pass mark (check years 2020-2023) | Result |
|---|---|
| 1. Mean net per trade above 0, p under 0.05 | -0.213% a trade, p 1.0: no |
| 2. Beats 20 random F&O stocks, p under 0.05 | +0.009% a trade over random (-0.223%), p 0.1099: no |
| 3. Positive in 3 of 4 years | 2020 -0.150%, 2021 -0.188%, 2022 -0.223%, 2023 -0.267%: no |
| 4. At least 200 trades | 32189: yes |

## Beside it (never part of the pass)

- Win rate 40%; average win 0.964%, average loss -0.993% (after costs); stopped 30%, target 17%, the rest out at 15:15.
- Longest losing streak 32 trades; worst day 2022-01-28 (Rs -117,986 on 71 positions of Rs 1 lakh); worst month 2023-01 (Rs -591,619).
- Stop slippage: -0.0002% on average, worst -0.214%.
- Shorts 18757, buys 13432.
- Sizing (a description, not a rule): taking every signal of the worst day with equal positions, each could be at most 4.2% of the book to stay inside the 5% day line.

By the Nifty's trend state (SP1's reading):

| Trend | Trades | Mean net | Win rate |
|---|---|---|---|
| down | 5103 | -0.141% | 43% |
| mixed | 8403 | -0.237% | 40% |
| up | 18683 | -0.223% | 39% |

By India VIX band (build-year terciles [14.0, 16.37]):

| VIX | Trades | Mean net | Win rate |
|---|---|---|---|
| high | 17567 | -0.170% | 42% |
| low | 9872 | -0.232% | 38% |
| mid | 4750 | -0.337% | 35% |

## All 30 variants on the build years (so the choice is visible)

| Variant | Trades | Mean net | Random |
|---|---|---|---|
| band 0.05% | 10:05 | target 0.50% | 40605 | -0.283% | -0.2663% |
| band 0.05% | 10:05 | target 0.75% | 40605 | -0.2694% | -0.2512% |
| band 0.05% | 10:05 | target 1.00% | 40605 | -0.2593% | -0.2376% |
| band 0.05% | 10:05 | target 1R | 40605 | -0.2439% | -0.2285% |
| band 0.05% | 10:05 | target 1.5R | 40605 | -0.2226% | -0.2119% |
| band 0.05% | 10:15 | target 0.50% | 39010 | -0.2867% | -0.2682% |
| band 0.05% | 10:15 | target 0.75% | 39010 | -0.2695% | -0.2495% |
| band 0.05% | 10:15 | target 1.00% | 39010 | -0.258% | -0.238% |
| band 0.05% | 10:15 | target 1R | 39010 | -0.2375% | -0.2226% |
| band 0.05% | 10:15 | target 1.5R | 39010 | -0.2207% | -0.2098% |
| band 0.10% | 10:05 | target 0.50% | 49873 | -0.2877% | -0.2687% |
| band 0.10% | 10:05 | target 0.75% | 49873 | -0.2758% | -0.2536% |
| band 0.10% | 10:05 | target 1.00% | 49873 | -0.2669% | -0.2411% |
| band 0.10% | 10:05 | target 1R | 49873 | -0.2497% | -0.2324% |
| band 0.10% | 10:05 | target 1.5R | 49873 | -0.231% | -0.2151% |
| band 0.10% | 10:15 | target 0.50% | 47880 | -0.2904% | -0.2682% |
| band 0.10% | 10:15 | target 0.75% | 47880 | -0.2751% | -0.2544% |
| band 0.10% | 10:15 | target 1.00% | 47880 | -0.2646% | -0.2417% |
| band 0.10% | 10:15 | target 1R | 47880 | -0.2418% | -0.2285% |
| band 0.10% | 10:15 | target 1.5R | 47880 | -0.228% | -0.2102% |
| band 0.20% | 10:05 | target 0.50% | 70620 | -0.2908% | -0.2707% |
| band 0.20% | 10:05 | target 0.75% | 70620 | -0.2808% | -0.2567% |
| band 0.20% | 10:05 | target 1.00% | 70620 | -0.2722% | -0.2446% |
| band 0.20% | 10:05 | target 1R | 70620 | -0.254% | -0.2363% |
| band 0.20% | 10:05 | target 1.5R | 70620 | -0.2381% | -0.2205% |
| band 0.20% | 10:15 | target 0.50% | 67756 | -0.2922% | -0.2695% |
| band 0.20% | 10:15 | target 0.75% | 67756 | -0.28% | -0.2545% |
| band 0.20% | 10:15 | target 1.00% | 67756 | -0.2699% | -0.2432% |
| band 0.20% | 10:15 | target 1R | 67756 | -0.2473% | -0.2314% |
| band 0.20% | 10:15 | target 1.5R | 67756 | -0.2363% | -0.2163% |

## Data and limits

Coverage (F&O stocks with 5-minute bars, after corporate-action days are dropped): 2015 127 stocks, 27027 stock-days; 2016 136 stocks, 32517 stock-days; 2017 165 stocks, 38076 stock-days; 2018 165 stocks, 39680 stock-days; 2019 161 stocks, 35237 stock-days; 2020 132 stocks, 30940 stock-days; 2021 178 stocks, 36135 stock-days; 2022 183 stocks, 44295 stock-days; 2023 180 stocks, 43101 stock-days.
Stock-days open-high and open-low at once (not traded): 2890 across all variants. F&O ban days: not counted: no F&O ban list is on file for 2015-2023.
5-minute bars cannot tell where in a bar a level first broke: a bar touching stop and target counts as stopped (the cautious reading). Shorting cash intraday (MIS) is assumed possible. Costs are india/costs.py estimates (spread and slippage are not observed).

## The catches the plan names (added Thu 10 Dec evening; a description of the chosen variant only, the verdict above unchanged)

Same trades as above (band 0.05% | 10:15 | target 1.5R), split further. Gross is before costs. Made by `~/ananta_runs/ohl1_catches.py` and `ohl1_gaps.py`; numbers in `ohl1_catches_v1.json`.

| Period | Trades | Gross a trade | Costs a trade | Net a trade | Win rate before costs |
|---|---|---|---|---|---|
| Build 2015-2019 | 39010 | +0.037% | 0.257% | -0.221% | 46% |
| Check 2020-2023 | 32189 | +0.054% | 0.267% | -0.213% | 47% |

1. **Costs against small targets.** The setup does have a small edge before costs (about +0.04% to +0.05% a trade, positive in 8 of 9 years). The modelled round trip costs about 0.26%, five times that edge. Even at the plan's own low guess of 0.1% a round trip, the net would be about -0.05% a trade. Costs are the main reason it fails. Better targets don't fix it: all 30 variants lost on the build years.
2. **A well-known screen.** The edge before costs did not clearly shrink over time (2015 +0.07%, 2020 +0.11%, 2023 +0.01%). The 2023 figure is the lowest, but one year is not a trend. It was never large enough to pay the costs.
3. **Trend days against sideways days.** Each day is graded by the Nifty's own close against its open, which is known only after the close, so this can never be a signal. On the top third of days (Nifty move 0.64% or more): before costs +0.20% a trade, after costs -0.07%. On the bottom third (0.29% or less): -0.04% before costs, -0.30% after. Only shorts on trend days covered costs: +0.02% a trade on 2020-2023 and -0.01% on 2015-2019. You cannot know such a day at 10:15.
4. **Shorts in an uptrend.** Here the shorts are the better side, not the worse one (unlike the options line, flag 365). With the Nifty above both its averages, shorts made +0.105% before costs (-0.163% after) on the check years. Buys made -0.039% (-0.306% after). The buys from open-lows are the weak half in every trend state except a downtrend.

**This task's wording of the pass mark.** This run's instructions asked for positive results after costs and better than random in both periods, corrected for the 30 looks. The registration of 7 Dec puts the test on the check years only, with one variant chosen on the build years. The registration stands as written. The answer is the same either way: all 30 variants lost after costs on the build years, and all 30 did worse than the random yardstick there. FAIL holds under both wordings.

**Leverage.** The worst day alone would limit each position to 4.2% of the book. That day had 71 signals, so taking them all means about 3 times the book in total. The losing streak (32 trades × 0.99% average loss ≈ 32% of one position) would allow up to about 69% of the book per position before the 22% pause. The worst day is the tighter limit. But with a negative result after costs, no position size helps. The leverage this study supports is **none**.

**Data gaps (filed on the open list as ohl1-data-gaps).** F&O stock-days with five-minute bars: 2015 72%, 2016 77%, 2017 77%, 2018 78%, 2019 83%, 2020 88%, 2021 90%, 2022 91%, 2023 94% (about 83% overall). The first 21 sessions of 2015 (from 1 Jan) have no five-minute bars at all. The missing stocks are probably mostly those later removed from F&O or renamed, so the tested set leans toward survivors. Nothing was filled in from other data. No F&O ban list is on file. The edge before costs is small and steady across years with very different coverage, so the gap is unlikely to hide a pass.
