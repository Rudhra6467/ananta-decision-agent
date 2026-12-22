# The no-chase filter, at 20 decision days: read on Tue 1 Dec 2026

Flag 273, go-live checklist item 2 (`pass_marks_v1.md`). Read-only; nothing here changes a paper rule.

- **Script:** `~/ananta_runs/prelive/reads_nochase.py`, sha256 `07a3c058de7be1f8e810a830908e8559ba8cbe884fe1c12ea2c478e37f8e6830`. Output: `~/ananta_runs/prelive/reads_nochase.out`.
- **Method, written in the script before any figure was printed:**
  - The filtered books are breakouts, pullbacks and reversals (BRK, PULL, REV). The random control is CTL: a seeded random draw of liquid stocks, which the filter does not touch.
  - "Before" means the 9 decision days of 16-29 Oct. "Under" means the 20 decision days of 30 Oct-30 Nov.
  - The measure is the book's own exit, a 20-session hold, after costs. Closed trades count at their net result. Open trades count at their last close, less their own round-trip cost.
- **Check that the filter was on:** it refused 60 candidates on the 20 days and none before them.

## The mark (copied unchanged from pass_marks_v1.md)

> - **PASS** needs both of these over the same 20 days:
>   1. The filtered books' expectancy after costs is at least their own record before the filter.
>   2. It is at least the random control.
> - **FAIL** is either one below.

## Result: FAIL on its mark

| 20-session hold, after costs | trades | still open | per trade |
|---|---|---|---|
| Filtered books, before | 136 | 3 | **+3.17%** |
| Filtered books, under the filter | 103 | 86 | **+2.75%** |
| Random control, under the filter | 95 | 79 | +1.64% |

- Part 1 fails: +2.75% is below +3.17%.
- Part 2 passes: +2.75% is above the random control's +1.64%.

## What the mark does not ask, and matters

- **Unequal clocks.** The "before" trades have run their full 20 sessions. 86 of the 103 "under" trades are still open, part way through. The 30 Nov decision's trades have not entered yet.
- **The gap is noise-sized.** The difference is 0.42 points, against a standard error of about 1 point on each side.
- **A fixed 5-session clock gives the other answer.** On the 5-session exit, where every trade is closed:
  - the filtered books made **+1.83%** under the filter, against **-0.06%** before;
  - the random control made +0.42%.
  - This is shown, not the verdict; the verdict stays FAIL.
- **Before the filter, the books lagged random.** They made +3.17% against +6.26%. Under the filter they lead random on both clocks.
- **Book by book (20-session hold):**
  - breakouts: +4.49% before, +3.22% under;
  - pullbacks: -0.15% before, +1.75% under;
  - reversals: +5.76% before, +2.42% under.
  - Each book has too few trades to read alone.

## What follows

**Recommended:** keep the filter exactly as it is. It is a paper rule since 30 Oct, and taking it off in the go-live week would change trading behaviour. The FAIL rests on comparing a finished period with an unfinished one. Read it again on the 20-session hold when the under-filter trades have closed, about 30 Dec, the day after the random audit. This is the stock book's filter, so it bears on the stocks step, not the options step. Put to Madhav as a YOU item.
