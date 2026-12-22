# OHL1: Madhav's open-high / open-low setup, registered before it runs (flag 388; run and read flag 389)

Registered Mon 7 Dec 2026 by the readiness run, **before any outcome was computed**. Run Thu 10 Dec as a background job in Toronto daytime; result `india/registrations/ohl1_results_v1.md` (and `.json`). Madhav in chat, 3 Dec ~20:15 Toronto: "My yes to everything. Plan and schedule everything including the last ones."

**What a result can do.** A pass earns a 20-40 session **paper** line, never a live rule. A fail changes nothing and is said as it is. OHL1 is not before live.

## The setup, as Madhav described it

- **Stocks:** F&O stocks only, point-in-time: a stock counts on a day only if it is in that day's F&O file (`silver/fo_bhavcopy`, stock futures); corporate-action days dropped (`gold/ca_flags`).
- **Open-high (short):** the first 5-minute bar's high is within the **band** of the day's open (high ≤ open × (1 + band)), and the session's high so far is still within it at the **check time**. **Open-low (buy):** the mirror (low ≥ open × (1 − band)).
- **Entry:** at the open of the bar that starts at the check time (10:05 or 10:15 IST). Short the open-highs, buy the open-lows.
- **Stop:** just beyond the open: open × (1 + band + 0.05%) for a short, open × (1 − band − 0.05%) for a buy. A bar that opens beyond the stop fills at its open (the gap is the slippage).
- **Target:** a fixed move from entry: 0.5%, 0.75%, 1%, 1R or 1.5R (R = entry to stop). Else out at the 15:15 bar's open.
- **A 5-minute bar that touches both stop and target counts as stopped.**
- **The grid (30 variants):** band 0.05%, 0.1%, 0.2% × check time 10:05, 10:15 × the five targets.

## Data: research years only

5-minute bars `silver/kite_5m` (kite_close and its open, high, low), **2015-2023**; the 2024+ holdout is untouched and the sealed folders are not opened. A stock-day needs bars from 09:15 to 15:15. Coverage by year (stocks per year) is written in the result first.

## Costs

`india/costs.py` cost model v1.2, intraday equity (MIS), the year's rates (`round_trip("intraday", ..., year=...)`), its half-spread by turnover rank and its slippage on entries and stops. One position of Rs 1 lakh notional per signal for the per-trade figures; results also in percent.

## The yardstick

For every signal, a **random F&O stock** from the same day's F&O list, entered at the same minute in the same direction with the same stop distance (in percent) and target rule (seed 7; 20 draws per signal, averaged).

## Build, then check (the variant is chosen once)

- **Build years 2015-2019:** the one variant with the highest mean net return per trade, among variants with at least 300 trades, is chosen. Nothing else is chosen from the data.
- **Check years 2020-2023:** only that variant is scored.

## Pass mark (all of these, on the check years, written now)

1. Mean net return per trade after costs above 0, one-sided block-bootstrap p-value (day clusters, 2,000 draws, seed 7) under 0.05.
2. It beats the random F&O yardstick: the mean per-signal difference above 0, p under 0.05 by the same bootstrap.
3. Positive in at least **3 of the 4 check years**.
4. At least 200 trades in the check years.

## Reported beside it, never part of the pass

Win rate, average win and loss after costs, expectancy, the longest losing streak, the worst day and month, stop slippage, all 30 variants on the build years (so the choice is visible), and every figure by regime (SP1's trend state for the Nifty: up, down, mixed) and India VIX band (the training terciles). And, for Madhav's question, the sizing the numbers could carry inside the survival rules (a 5% day line, a 22% pause): how many positions of what size would have crossed the 5% line on the worst day. That is a description, not a rule.

## Limits, said now

5-minute bars cannot tell where inside a bar the open-high first broke, so the band test uses each bar's high and low; the stop-and-target rule is the cautious reading. Shorting a cash stock intraday is assumed possible (MIS); a stock in its F&O ban period is kept (a ban stops new F&O positions, not intraday cash trades), and the count of such days is reported.
