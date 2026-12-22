# OHL1 on paper: two lines and a random yardstick, registered before the first session (flag 443)

Registered Thu 10 Dec 2026, ~17:45 Toronto, **before any paper session has run**. Madhav in chat, 10 Dec: "Ok, going forward we will add it to our paper and see how it goes. Make sure we had the best plan around that idea with the research we had." On the plan (project doc `claude/plan-2026-12-10-ohl1-paper-line.md`): "I agree with All, let's get this done."

**What a result can do.** A measuring line only: Rs 1 lakh notional per trade, never in the paper account, the allocation, the live-ready plan or any live rule. A pass earns a proposal to Madhav for a longer paper line, nothing more. Live intraday stock trading would be a new path with its own design and his yes, after the first live step has settled. A fail stops the line at 40 sessions and is said as it is. Kite stays read-only; no order path is added.

**Why it runs although OHL1 failed on history** (`ohl1_results_v1.md`): before costs the setup has a small steady edge (+0.04% to +0.05% a trade); the cost model (v1.2) takes about 0.26% a round trip, 0.14% in the 50 most-traded names. Exploration on 2015-2019 only (the check years not read): shorts in the 50 most-traded F&O stocks made +0.07% before costs, -0.07% after modelled costs. The question history cannot answer is the real cost in the busiest names. This line measures it.

## The lines

- **Line A (Madhav's setup, as registered in ohl1_v1.md):** every stock on the day's F&O list, both sides.
- **Line B (the research's best version):** shorts only, among the 50 most-traded stocks of the day's F&O list (rank by the 60-session median daily turnover up to the previous session, as in the study).
- Both: band **0.05%**, check **10:15 IST**, stop **open × (1 ± 0.10%)** (band plus 0.05%), target **1.5R** from the entry (R = entry to stop), else out at the **15:15** five-minute bar's open. Intraday cash (MIS). Nothing else is chosen.

## The signal and the entry (live, about 10:15:05 IST)

- The list: stock futures in the latest F&O bhavcopy on file before the session; corporate-action days dropped where known.
- One read-only Kite quote call for the whole list at about 10:15:05 IST gives each stock's day open, high and low so far, and its order book.
- **Open-high (short):** high so far ≤ open × 1.0005. **Open-low (buy, Line A only):** low so far ≥ open × 0.9995. Both at once: no trade (counted).
- **Paper entry price:** the best bid for a short, the best ask for a buy, at that read. The 10:15 five-minute bar's open (the study's price) is recorded beside it. If the quote is already beyond the stop: no trade, counted as missed.
- The signal list, the quotes and the read time are written and hashed (sha256) before 10:20 IST. Nothing is added after.

## The exits (after the close, the same day)

- The day's five-minute bars from Kite (read-only) for every stock on the list. From the 10:15 bar on: stop or target, a bar touching both counts as stopped; a bar opening beyond the stop fills at its open; else the 15:15 bar's open.

## Two costs, both reported

- **Model cost:** india/costs.py v1.2, exactly as in the study.
- **Measured cost (the pass uses this):** the fees from india/costs.py (the exchange and broker schedule, without its modelled spread and slippage), plus the entry's own quoted spread for the entry leg and the same spread again for the exit leg. The entry's distance from the bid-ask midpoint is inside the entry price already.

## The yardstick

For each signal, 20 random stocks from the same day's F&O list (seed: the session's date as YYYYMMDD), same minute, same direction, same stop distance in percent, same target rule. Entered at their own quoted bid or ask at the same read. Scored at the same two costs.

## Pass mark (written now; read at 40 sessions; each line on its own)

1. Mean net per trade after **measured** costs above 0: one-sided block-bootstrap p (whole sessions resampled, 2,000 draws, seed 7) under the corrected threshold.
2. Beats the random yardstick: mean per-signal difference (both at measured costs) above 0, p under the corrected threshold, by the same bootstrap.
3. At least **150 trades** in the line.
4. **Two lines, two looks (Holm):** the line with the smaller p must be under 0.025, the other under 0.05. A line passes only if 1, 2 and 3 all hold.

At 20 sessions the numbers are **reported only**: no verdict, no early stop for a good start. The line stops early only if a job fails 3 sessions in a row (a fault, said as such) or Madhav says so.

## Reported beside it, never part of the pass

Measured round-trip cost against the model, by liquidity (top 50, 51-100, 101+); the entry's gap from the 10:15 bar open; trades, win rate, average win and loss, expectancy; the longest losing streak, the worst day; stop slippage; missed and two-way signals; everything by the Nifty's trend state and India VIX band, as in the study.

## Dates

First session Tue 15 Dec 2026 (if the build is not ready, the first session it is ready; said so). 20-session report about Wed 13 Jan 2027; 40-session read about Fri 12 Feb 2027 (NSE holidays counted).
