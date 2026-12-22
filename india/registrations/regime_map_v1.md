# The regime map v1: method (flag 390), written Fri 11 Dec 2026 before any result

Plan: project doc `claude/plan-2026-12-03-trades-view-practice-book-ohl1-regime-map.md`, "The regime map" (Madhav's yes of 3 Dec, made the centre of the live-ready plan on 5 Dec). This file is committed before the map's numbers are computed. The state inputs (Nifty, India VIX, breadth) were looked at for their dates and spread only, to set the cut points below; no line's result was read for this method.

**What the map is.** For each market state, how each of our lines did against random on the same days, 2000-2023 where a line has that history. The goal is to adapt, not to predict: day-to-day direction is close to a coin flip. The map describes and never predicts. **It is reporting only:** no book, rule, size, gate or call uses it until Madhav decides any use, and any use goes through the change door with his written yes. Research years only (to 29 Dec 2023); every read is cut at 2023-12-31 at the file filter, so no 2024+ row is loaded. Nothing sealed is read; no pinned file changes.

## The market states (trend x India VIX band x breadth)

All three are read at **the last close before the line acts**: the previous session's close for the intraday lines (SP1, OHL1, which act on day T), and the signal day's close for the stock families (decided after the close of T, bought at the open of T+1). Nothing from the day being judged enters its state.

1. **Trend** (the Nifty 50, SP1's reading, as in `india/ohl1.py` `context()`): the close against its own 50- and 200-session simple averages. **Up**: above both. **Down**: below both. **Mixed**: anything else. Source `silver/kite_index/day` (NIFTY 50 from 1 Jan 2003), so the trend exists from the 200th session on (October 2003). The Nifty is used for every line, Bank Nifty's included: one map of the market, not of each index.
2. **India VIX band** (the INDIA VIX close, same file; on file from 2 Mar 2009). **Low**: under 15.5. **Mid**: 15.5 to 20.0. **High**: over 20.0. The cut points are the terciles of every VIX close 2009-2023 (15.49 and 20.06), rounded. Before 2 Mar 2009 the band is **"no VIX on file"**, kept as its own column, never filled in.
3. **Breadth** (the liquid 250: `gold/features/daily`, liq_rank 1-250, the share closing above its own 200-session average; a day needs at least 100 such names, else it has no breadth). **Weak**: under 49%. **Middle**: 49% to 76%. **Strong**: over 76%. The cut points are the terciles of the daily share over 2000-2023 (0.492 and 0.760), rounded.

27 states (3 x 3 x 3), plus the pre-2009 "no VIX" column. A day missing any input has no state and is left out (counted and said).

## The lines

Each line is measured from its own history in records. **A line with no 2000-2023 history is listed as "no history", never filled in from elsewhere.**

| Line | Its history | Years | One day's result | Random on the same days |
|---|---|---|---|---|
| **SP1, the options line: Nifty** | `gold/studies/SP1_policy_trades.parquet` (the frozen line's walk-forward trades; the abilities tests reproduced them 7 of 7 years) | 2017-2023 | mean `net_bps` of the line's trades that day (index basis points after dated futures costs) | mean `net_bps` of every candidate row in `SP1_outcomes.parquet` for that index and day (every decision point, exit and direction the line could have chosen: a uniformly random choice) |
| **SP1, the options line: Bank Nifty** | the same, Bank Nifty | 2017-2023 | the same | the same |
| **The managed book** | none found in records: the allocator twin starts 22 Oct 2026; HS1 and FP1 study parts of it, not the book | none | **no history** | - |
| **Practice book: breakouts (BRK)** | `gold/studies/SP3_candidates.parquet` + `SP3_outcomes.parquet`: the same entry rule as the practice book (20-day breakout on 1.5x volume, above the 200-day average) on the liquid 250 | 2005-2023 | mean net of that signal day's candidates, action `hold_20d` (2 ATR initial stop, else out after 20 sessions, the practice book's own stop), bought at the next open | mean net of SP3's ANY candidates of the same signal day (a seeded random draw of liquid stock-days), same action, same costs |
| **Practice book: pullbacks (PULL)** | the same files (above the 200-day, 5% or more under the 20-day average) | 2005-2023 | the same | the same |
| **Practice book: reversals (REV)** | the same files (14-day RSI under 30) | 2005-2023 | the same | the same |
| **OHL1** (Madhav's open-high / open-low) | `india/ohl1.py`, the registered chosen variant (band 0.05%, check 10:15, target 1.5R), rebuilt from the 5-minute bars | 2015-2023 | mean net of that day's trades (cost model of `india/costs.py`) | mean of each trade's yardstick: 20 random F&O stocks of the same day, same minute, direction, stop distance and target (`ohl1.yardstick`, seed 7; drawn afresh for one variant, so it is not draw-for-draw the registered run's) |

Stock-family costs: round-trip delivery fees at a Rs 12,000 slot on the entry date (`costs.cost`, as `sp3learn` does) plus twice the half-spread for the stock's liquidity rank (`costs.half_spread_bps`), the same for the line and for random. Candidates with SP3 status other than OK, and those whose window runs within 62 sessions of the data's end (SP3's `late` flag), are left out. SP1 option returns are synthetic prices, so the map uses the index basis points; said, not mixed.

## For each state and line

- **Days**: the days in that state on which the line acted and a random value exists.
- **The line**: the mean of its daily results. **Random**: the mean of the same days' random values. **Against random**: the line minus random.
- **p worse than random**: one-sided, a block bootstrap of the daily differences (blocks of 20 consecutive cell days in date order, 2,000 draws, seed 7): the share of resampled means at or above 0, read as the chance the line is not worse. **p losing**: the same on the line's own daily results.
- **Band** (fixed now):
  - **too few to say**: fewer than 40 days.
  - **pause**: against random below 0 with p worse under 0.05, or the line's own mean below 0 with p losing under 0.05.
  - **full size**: against random at or above 0 and the line's own mean above 0 (and not pause).
  - **less**: everything else.
- One row per line for all days together, beside the states.

**Read with care.** Each line has 27 states; at a 0.05 bar about 1 in 20 cells crosses by chance alone, so the results file counts how many crossed against that. 20-session holds overlap, so the stock families' days are not independent (the blocks soften this, they do not remove it). The years are SEEN: exploratory description, never confirmation.

## Also read into the map

The three abilities tests of Wed 9 Dec (`abilities_tests_results_v1.md`, flags 365, 345, 413): all three FAIL. They are cited beside the map, not recomputed. After the results, one line in `abilities_report_2026-12-05.md` says where the map is (the plan's instruction).

Code: `~/ananta_runs/regime_map/regime_map.py` (copied into records as `india/registrations/regime_map_v1.py` with the results). Results: `regime_map_results_v1.md` and `.json`.
