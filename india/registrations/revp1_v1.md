# REVP1 v1: do the practice book's reversals beat random only in panics? (registered Fri 11 Dec 2026, before any holdout read)

**Why.** The regime map (`regime_map_results_v1.md`, d72e5aaf, 2005-2023, SEEN years) found one market-dependent pattern in the practice book: reversals (14-day RSI under 30) trailed random picks in uptrends (-1.06 points a trade) and beat them in the "panic" state: Nifty below both its 50- and 200-day averages, India VIX over 20, under 49% of the liquid 250 above their own 200-day (+6.2% a trade, +1.69 over random, 246 days, 10 years). Seen years cannot confirm what they suggested. Madhav, in chat Fri 11 Dec 2026 ~14:20 Toronto, to the suggestion "write the test down now, run it once on the sealed 2024-2026 years, after the first live step has settled": "Yes to all".

**When.** Not before the first live step has settled, and not before Mon 11 Jan 2027 (open list, topic regime-map-reversals). The run needs a sealed-read purpose added to `india/sealed.py` through the lock door with Madhav's written yes on the run day; nothing is added before then. This file is the whole design; nothing in it moves after today.

## The test

- **Data:** the sealed holdout, 2024-01-01 to 2026-09-30 (SP3's holdout window, still sealed: lock day of 3 Nov, "not yet"). Read once. Nothing after 30 Sep 2026.
- **Picks:** SP3's rules unchanged (`india/sp3.py` `fire()` REV, liquid 250, eligibility and 14-day spacing; random = SP3's ANY draw at its frozen rate, same salt). Each bought at the next open, action `hold_20d` (2 ATR initial stop, else out after 20 sessions); costs as the map: round-trip delivery fees at a Rs 12,000 slot on the entry date plus twice the half-spread for the liquidity rank. A window that runs past the holdout's end is left out.
- **States:** exactly as `regime_map_v1.md` (606731c0): read at the signal day's close; trend from the Nifty 50 against its 50- and 200-session averages; India VIX low under 15.5, mid 15.5-20.0, high over 20.0; breadth weak under 49%, middle 49-76%, strong over 76%. **Panic** = down / high / weak.
- **Day value:** the mean net of that day's REV picks minus the mean net of that day's ANY picks (days with both).

## The pass mark (one primary test)

1. **Primary:** on panic days, the mean daily difference is above 0, with a one-sided block-bootstrap p under 0.05 (blocks of 20 consecutive panic days in date order, 2,000 draws, seed 7).
2. At least **40 panic days** with both REV and ANY picks. Fewer: the result is **"too few to say"**, not a pass and not a fail, and nothing changes. (Said plainly now: 2024-2026 may hold few panic days.)
3. Reported beside it, never part of the pass: the same difference in uptrends (the map's other half), in every other state with 40+ days, the REV picks' own mean net in panics, and by year.

## What a result can do

- **PASS:** earns only a proposal to Madhav: a "reversals in panics" reading inside the practice book on paper (20-40 sessions, read against random), never a live rule. Any rule goes through the change door with his written yes.
- **FAIL or too few:** changes nothing; the map stays reporting only.

**The cost of opening the holdout, said now.** Once REV and ANY picks of 2024-2026 are read, those years are no longer unseen for later stock-family tests that use the same picks. This test spends that once.
