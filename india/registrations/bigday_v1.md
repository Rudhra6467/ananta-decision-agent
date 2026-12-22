# BD1: big-day odds, registered before it runs (flag 436, part of the regime map, flag 390)

Registered Wed 9 Dec 2026 by Claude, **before the test below is computed**. Run Mon 14 Dec with the regime map; read with Madhav at the live-ready read (Mon 21 Dec, flag 400).

Madhav in chat, 9 Dec ~10:45 Toronto, asking: "Is there a way to find these heavy return trades setups? Like when to expect? When to risk it? What actually causing these big moves? ... Is there any variable that even tells us when to exit? ... We can risk if we can try find any setups atleast, isn't it worth it?" Then, ~11:00: "Yes please add and make sure everything is organised and optimised well."

**What a result can do.** Nothing changes before the first live step (the scope freeze from Sat 19 Dec, flag 435). A pass enters the regime map as a state label ("big-day odds high / low"). It changes what Ananta trades only through the change door, with Madhav's written yes and the record split that day, after the first live step. A fail changes nothing.

## Said first: what was already looked at

On 9 Dec, before this page, a quick descriptive look ran on the same years (`~/ananta_runs/prelive/bigdays_look_1209.py` sha256 530ce21a…2c04, and `bigdays_look_1209b.py` 8ba2004a…7e2d). It showed that big Bank Nifty days (the top 10%, 1.82% or more from the open to 15:15) come more often with India VIX above 20 (27% of days), a scheduled RBI, Budget or election-results day (25%), an opening gap over 0.7% (23%), a move over 0.5% by 09:30 (23%), a downtrend (21%) and the day after a big day (22%), against 10% on all days. The direction at 09:30 carried on to 15:15 on 50% of days. After a big up day, the move continued overnight on 62% of days (+39 bp on average) and faded the next day (−22 bp).

So the features below were chosen **after** seeing their association on these years. Every result here is **exploratory evidence on SEEN years**, never a confirmation. The confirmation is forward, on the paper line's own decisions (part C).

## Data and the line tested

- Research years only: `gold/studies/SP1_outcomes.parquet` and `gold/scenario/index_states.parquet`, 2015-2023. Nothing from 2024 on; the sealed folders are not opened (`india/sealed.py`).
- Bank Nifty decides; Nifty is reported beside it.
- The line: SP1 as frozen (decision points D0-D3, the sequential rule, each fold's own c from `manifests/sp1_results.json`), reproduced trade for trade first, as in the abilities tests.
- Walk-forward by year, 2017-2023: everything in a test year (thresholds, model fits, cut-offs) is fitted on the years before it only (2015 to the year before).

## Part A: can big days be foreseen?

- **The big day:** the open-to-15:15 move (SP1's D0, T1515, long, gross bps), in absolute size, at or above the 90th percentile of the training years.
- **Score A0, before the open (for D0 decisions):** a logistic regression on India VIX at the last close, the VIX change at the last close, the opening gap's size, a scheduled event (`event_scheduled`), the last US session's QQQ move's size, the trend state (down, mixed, up as two indicators) and whether the previous session was a big day. Features standardised on the training years; ridge 1.0; numpy, fixed iterations.
- **Score A1, at 09:30 (for D1-D3 decisions):** A0's features plus the first 15 minutes' range against the ATR (`or15_atr`) and the size of the move by 09:30 (`move_D1`).
- **Pass (both scores, on Bank Nifty):** the area under the ROC curve (AUC, how well the score ranks big days above the rest) is 0.65 or more on the pooled test years and 0.60 or more in at least 5 of the 7 years; and the test days in the top fifth of the score have a big-day share of at least twice the training base rate.
- No direction is predicted here. The 50% carry-on seen above says direction is not in these features.

## Part B: does it help the options line? (two tests, Holm's correction across them)

Outcome per day: the synthetic option return of SP1's trade (bps of premium, IV held constant: the line buys options, and quiet days cost it decay, which the future proxy does not see); the future-proxy net bps beside it. 0 on a day with no trade.

- **B1, pass on quiet days:** SP1 trades only when the decision point's score (A0 at D0, A1 at D1-D3) is above the 40th percentile of the training years' scores; otherwise it passes. Compared day by day with SP1 as is.
- **B2, hold a winner overnight on a big up day:** an SP1 long trade with a same-day exit (T1130, T1515, ORSTOP, ATRSTOP, TRAIL) that is in profit at its own exit, on a day already a big up day by 15:15, is instead held to the next open: its result is the same date, point and direction's NEXTOPEN outcome (with that exit's own stop and costs). Compared trade by trade with the same-day exit. Shorts and losing trades are unchanged.
- **Pass (each):** the mean difference is above 0 with a one-sided block-bootstrap p-value (`sp1.boot_t`: 20-day blocks for B1, per-trade for B2; 2,000 draws, seed 7; the normal tail) under Holm's bar (the smaller p against 0.025, the other against 0.05); better in at least 5 of the 7 years (for B2: of the years with 3 or more qualifying trades); and the worst year and deepest drop no worse than as is. The future-proxy version is reported beside it; if it goes the other way, that is said plainly.
- **Also reported, never part of the pass:** trades and days removed or held, by year; Nifty; each feature's own weight.

## Part C: the forward check (after the first live step)

The paper line's decision rows already record every input above, since 26 Oct 2026 (`paper/sp1/decisions.jsonl`, `state`). If A passes, the frozen A0 and A1 are written beside each paper decision going forward and read against the paper line's own scored outcomes at 40 sessions. This is a recording change, so it is built after the first live step (the scope freeze), as its own item.

## Where the results go

`india/registrations/bigday_results_v1.md` and `.json`, with the code commit, the rows read and the date. Flag 436 points there; the regime map (flag 390, run the same day) reads it as one of its states.
