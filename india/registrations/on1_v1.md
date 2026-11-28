# ON1: the overnight bet, which way to express a view, and how many lots as the money grows (design, frozen 28 Nov 2026, before any run or outcome)

Madhav, 27 Nov 2026, 22:47 Toronto: "Ananta buys bank nifty on days starting. It's like taking a bet on our prediction ... How about applying the same thing to nifty? And also other available trading options? ... data and analytics may help us to understand it better." Then 22:49: "Yes, also when we predict it to go down, why aren't we looking at sell options?"

**A study, never a trading rule by itself.** It reads history only (2000-2023 for the index and stock bars; the sealed years are never touched) and the recorder's real option prices since 26 Oct for calibration. Nothing in the options line (SP1 v2, frozen), the live path, the caps, any pin or the go-live plan changes because of it. A new instrument or a new way of trading needs its own registered forward test on paper and Madhav's written yes.

## Why this study

- SP1 found India's index pattern (drift down in the session, gains overnight), chosen by situation: +3.8 / +2.7 bp a day on Nifty / Bank Nifty in 2018-2023, about +4 bp a day on both in the sealed 2024-Oct 2026 years, Bank Nifty negative in 2026. Not confirmed at the strict bar.
- Paper since 26 Oct (read 27 Nov): Bank Nifty 19 trades Rs +103,219 (Rs -8,975 without the best trade and the two exits that cannot be checked); Nifty 4 trades, FAIL without its best. Always long beat choosing a side (+55.4 against +41.5 bp a trade); the 3 down calls (bought puts) all lost.
- Stress test v1: one bad overnight gap costs about the whole premium (about Rs 21,500 at the median).
- When the line expects a fall it buys an at-the-money put. It has never sold an option. Bought options lose to time decay (SP1's synthetic book: the median trade lost 11% of premium, 38% won); a seller earns that decay but carries the gap risk and needs far more margin.

## Part A: does the overnight gain hold, and where?

- **Instruments:** Nifty, Bank Nifty, Fin Nifty and Midcap Nifty where the lake has their index bars, and the 100 most-traded F&O stocks (point in time, delisted included).
- **What is measured:** close (15:25) to next open, and the 09:15 entry to next open the line uses, minus the same day's open to close; per instrument, per year, and in the allocator's three market states (above both averages, between, below both); the worst 1% of nights and the largest single gap.
- **Splits:** 2005-2014 to look, 2015-2023 to check. One look at the check years.
- **Passes:** the overnight leg is above costs in both periods and in at least two of the three market states, at the ledger's bar for its family. Stocks are read as a group and by sector, never stock by stock (too many looks).

## Part B: which way to express a view?

For the same entries and exits as the options line (its own decisions replayed on history, unchanged), each view expressed five ways, 1 lot, real lot sizes by date:
1. buy the at-the-money call or put (today's line);
2. a debit spread: buy at-the-money, sell one further out (cheaper, capped gain);
3. a credit spread: for an up view sell an at-the-money put and buy one further down; for a down view sell an at-the-money call and buy one further up (earns the decay, loss capped by the bought leg);
4. sell the at-the-money option alone (naked), measured only to show the risk, never a candidate;
5. the index future, for reference.

- **Prices:** Black-76 with each day's implied volatility (not held constant), the volatility after a fall raised as the recorder shows it; calibrated against the recorder's real bid and ask since 26 Oct, with the gap between model and real reported. Costs from the dated cost table, plus the spread on every leg.
- **Margin:** each way's margin read from Kite's margin calculator for today's contracts (a read, no order), against the Rs 75,000 options money and the Rs 37,500 cap.
- **Passes:** a way of expressing the view beats buying the option outright after costs in both periods and in at least two of the three market states; its worst night stays inside the 5% day limit of the book; and its margin fits the Rs 75,000. Naked selling is reported and never passes.

## Part C: how many lots, as the money grows or shrinks?

Madhav, 27 Nov 2026, 22:56 Toronto: "What about position sizing when we are making money. Why take small trades when we made 1,00,000. How to keep updating this position sizing based on the capital we have and market conditions like how an institution trader would do."

- **What is sized:** the options line's own decisions replayed on history (the same as Part B), expressed both as a bought option and as Part B's best spread. The money starts at Rs 75,000. Every rupee won or lost stays in the options money, and the next trade is sized from the money as it then stands.
- **The sizing rules compared, fixed now:**
  1. one lot always (today's line);
  2. a fixed share of the options money in premium (10%, 15%, 20%);
  3. fixed risk: lots chosen so that the trade's loss on a bad gap night (the 99th-percentile overnight move from Part A, through the option model) is at most 2% or 5% of the options money;
  4. rule 3, made smaller when India VIX is above its ten-week average (volatility targeting);
  5. rule 3 with a drawdown brake: half size at 10% under the peak, nothing at the 22% pause;
  6. a quarter and a half of Kelly, from the edge estimated on earlier years only and shrunk toward zero by its own standard error.
- **Always:** whole lots only, never more than the margin the money allows (Kite's margin calculator for today's lot sizes), the 5% day limit and the 22% pause applied. A rule that wants less than one lot does not trade.
- **Path risk:** each rule also runs on 1,000 reshuffled orders of the same trades, reporting the median end and the worst 5% of paths.
- **Passes:** a rule beats one lot always on growth per unit of its deepest fall, in both periods; it never reaches the 22% pause in the real order; its worst 5% of reshuffled paths stays above half the starting money. If more than one passes, the simplest one is proposed.
- **The answer it gives:** a sizing table, lots by options money and by market state, that steps up slowly after gains and steps down fast after losses. It is proposed to Madhav for the live line only after the go-live read and his written yes.

## What it never does

- No trade, rule, pin, gate, book, cap or live-path change. No API credit. Runs only 08:30-19:30 Toronto, outside the sign-in, session and nightly windows, with a capped temp folder outside the repos.
- Results go to records india/registrations/on1_results_v1.md with the ledger rows.
- **What a passing row becomes (Madhav, 27 Nov 22:59: "we can test it on past data and add it to our watchlist (scans), which are waiting to get approved to paper"):** each passing row is filed as one of India's research drafts, which ask for Madhav's yes on Sundays. With his yes it runs as its own shadow paper line, beside the options line and never inside it. It is written before the open, scored nightly, and it does not count toward G02 or change the frozen line, the caps or the live path. It reaches real money only through its own paper record, its own pass marks and his written yes. The sizing table from Part C is proposed for the live line only after the go-live read.

## Frozen

Madhav said yes in chat on Fri 27 Nov 2026: 22:52 Toronto "Yes to all of it" (Parts A and B); Part C was added at his request at 22:56 ("What about position sizing when we are making money ... like how an institution trader would do") and the passing-rows path at 22:59. Frozen unchanged from the draft except this title; nothing has been run. Any change after this line is a new version (on1_v2.md), never an edit.
