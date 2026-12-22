# The paper fills beside the recorder's book (flag 306), first read, Tue 8 Dec 2026

From pre-live T5 (27 Nov, `T5_2026-11-27.md`): the options line's paper fills (the minute candle's first trade, as the rule says) lie outside the recorder's bid and ask at that minute, so no single fill is a price the book offered. Madhav, 4 Dec: live-ready first; fixed before live. The fix, as first answered on 27 Nov: keep the rule as frozen, and put the book's price beside each scored trade as a check only.

## What is built (records c4cf6972, Change-book: 2026-12-08)

- `india/fillcheck.py`: for each scored option trade, the recorder's best ask at the entry minute (the buy) and best bid at the exit minute (the sell), the same minutes T5 read (the decision's fill bar; the exit minute, or 09:16 the next session for an overnight exit), and the trade's result at those prices. Written to `manifests/sp1_fillcheck.json` after the 07:00 score (`india.sp1paper score`). It changes no fill, score, rule or screen (not a third price on the screens, flag 153).
- Test: `tests/test_india_fillcheck_306.py` (2), on a toy book with known best prices.

## First read (29 scored trades to 7 Dec)

- **5 of 53** fill legs with a book lie inside the bid and ask of their minute (T5: 4 of 41).
- Entries against the book's ask: median +0.58%, from −4.52% to +5.42%. Exits against the book's bid: median −0.33%, from −9.59% to +6.07%.
- **24 trades** have a book at both ends: the paper made **Rs −9,284** gross; bought at the ask and sold at the bid they would have made **Rs −1,845**. So the paper total is not flattered (as T5 found), but single trades can be: 7 Dec, Rs 3,330 on paper against Rs 2,398 at the book (the 09:16 candle opened at 1,189 while the book asked 1,245).
- The trades that made most of the line's result (20 Nov and other trend days) have no book at one end, so they cannot be checked.

## What it is for

Once live, the reconciliation reads the live fills beside this check and the paper fill, so each live trade is compared with a price the book really offered. The 10-session dry run (flag 404) reads the 09:15 ask the same way.

Flag 306 is closed by this file and the commit above.
