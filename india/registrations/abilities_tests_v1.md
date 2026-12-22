# The three abilities tests, registered before they run (flags 365, 345, 413)

Registered Mon 7 Dec 2026 by the readiness run, **before any of the three results was computed**. Run Wed 9 Dec; read with Madhav Thu 10 Dec (flag 414). Asked for in the abilities report (`abilities_report_2026-12-05.md`, changes 1a, 1b and 4); Madhav in chat, 5 Dec ~10:00 Toronto: "Yes to all, make sure everything is integrated well, within the framework and workflow. Consistency should be maintained."

**What a result can do.** A test that passes enters the live rule only through the change door, with Madhav's written yes and the record split that day. A test that fails changes nothing. Nothing here changes SP1 today; SP1 stays frozen (`sp1_v2.json`).

## Common to all three

- **Data: research years only.** SP1's own walk-forward rows, 2017-2023 (`gold/studies/SP1_outcomes.parquet`, the fold predictions of `india/sp1.py` at the commit named in the result file), and the day states in `gold/scenario/index_states.parquet`. Nothing from 2024 on; the sealed folders are not opened (`india/sealed.py`). These years are **SEEN** (they shaped SP1, family OC), so every result here is **exploratory evidence**, never a confirmation; the holdout stays sealed.
- **The line tested:** SP1 as frozen (decision points D0-D3, the sequential rule, the planned cost), per index (Nifty, Bank Nifty) and both together. Bank Nifty is the live index, so its row decides.
- **Outcome:** daily net bps of the index per day (0 on a day with no trade), the SP1 primary measure (future proxy, dated cost table). The synthetic option return is reported beside it, exploratory only.
- **The comparison:** the same policy with the filter against without it, day by day (the filtered policy takes the next qualifying action that day if the first is filtered, exactly as `run_policy` would with the filter applied to the candidates).
- **Pass mark (all of these, written now):**
  1. The mean daily difference (filtered minus as-is) on Bank Nifty is above 0, with a one-sided block-bootstrap p-value (20-day blocks, 2,000 draws, seed 7, `sp1.boot_t`) under **0.05 / k**, Holm's correction across the three tests (the smallest p against 0.0167, then 0.025, then 0.05).
  2. The difference is above 0 in at least **5 of the 7 years** on Bank Nifty.
  3. The filtered policy's worst year and its deepest cumulative drop (in bps) are no worse than the as-is policy's.
  4. Nifty is reported beside it; a Nifty result in the other direction is said plainly and goes to Madhav with the pass.
  - Anything less is a **fail**, said as it is: the size of the difference, its p-value and the years.
- **Also reported, never part of the pass:** how many trades and trading days each filter removes, by year; the option-return version; the state-shuffle null of SP1's own report for trade frequency.

## Test 1a (flag 365): no shorts against the uptrend

- **Seen:** the options line's shorts lost on 30 Nov, 1 Dec and 2 Dec 2026 with the index about 8% over its 50-day average; 0 of 7 paper shorts won.
- **Filter:** no short (direction -1) on a day when that index's trend state is **up** (previous close above both its 50- and 200-day averages: the `trend` column, SP1's own definition).
- **Question:** does skipping those shorts help SP1 after costs?

## Test 1b (flag 345): skip trades whose predicted edge is smaller than their own error

- **Seen:** the options line took Bank Nifty trades on a predicted edge after costs smaller than its own standard error (2.6 bp with error 3.6; 3.8 with 3.7; 1.5 with 2.5). The live bar for Bank Nifty is half an error (c = 0.5, the 2023 fold's calibration); in the walk-forward years c was 1.0 to 2.5.
- **Filter:** fix the bar at **c = 1.0** (predicted net edge above its own error) against **c = 0.5** (the live bar), in every year, on the same fold predictions; both runs use fixed c, not the per-year calibration, so the comparison is the bar alone.
- **Question:** does requiring the edge to beat its error help SP1 after costs?

## Test 4 (flag 413): macro as a stay-out switch

- **Filter:** no SP1 trade on a stay-out day, defined before any outcome:
  - a scheduled RBI policy, Union Budget or election-counting session (`event_scheduled`, the sourced event registry, SP1 review fix 4);
  - a large overnight global move: the last completed US session's QQQ return of **2% or more either way** (`us_qqq_ret`);
  - an India VIX jump: the previous close's India VIX **15% or more above** the close before it.
- **Not in this test, said plainly:** US Fed and US CPI days. No sourced calendar of them is in the research data; a list from memory would not be evidence. They become their own item if Madhav wants them added from the Fed's and the BLS's published calendars.
- Each part is also reported on its own (descriptive only; the pass is on the combined switch).
- **Question:** does sitting out those days help SP1 after costs, against trading them?

## Where the results go

`india/registrations/abilities_tests_results_v1.md` (and `.json`), with the code commit, the rows read and the date; each test's item (365, 345, 413) points there, and the regime map (flag 390, Fri 11 Dec) reads them.
