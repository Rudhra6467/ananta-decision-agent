# CV1: the conviction log (registered 12 Dec 2026, before any score is written)

Madhav, Sat 12 Dec ~20:25 Toronto, asking whether Ananta should bet bigger on a day when "everything is syncing together, linking together ... we know this is a proper setup". Claude recommended no bigger bets in the first live test, and a conviction log written before the open and scored later, so that such a setup can earn a size rule by evidence. Madhav, ~21:45: "Yes please and add yourself as one of the grader as well."

## What is written, and when

- **For every NSE session** (the lake's own calendar; holidays are not sessions), each scorer writes, **before 09:15 IST**:
  - `conviction`: 1 to 5, how strongly the facts on file line up for a Bank Nifty options trade that day (1 = nothing lines up, 3 = ordinary, 5 = everything lines up);
  - `side`: up, down or none (the move the scorer would trade; 5 needs a side);
  - `why`: one or two sentences naming the facts used, all on file before 09:15 IST.
- **The seal:** the commit time of the row. A row committed after 09:15 IST of its session is void and never scored.
- **Scorers:**
  - **Claude**, in the morning review's "call" row (step 3d, `claude_compare.jsonl`, fields `conviction`, `conviction_side`, `conviction_why`). From the call for the session of **Tue 15 Dec 2026** (the call for Mon 14 Dec was sealed on 11 Dec and is not touched). Claude's conviction carries on past the live-ready read, until this log is read.
  - **Ananta**, from its own morning view, and **Madhav**, from the app or chat: these need code, so they are built after the scope freeze lifts (after the first live step; open list). Until then only Claude scores.
- Facts allowed: the same as the call (SP1 decision rows, the morning view, the kite closes, the one calendar, the fear gauge, breadth). Never the sealed folders, never 2024+ research data, never docs/library.

## How it is scored (the next morning's grade row)

- `cv_move_bp`: Bank Nifty from the 09:15 IST open to the 15:15 IST price, in basis points, signed by `side` (none scores the absolute move against the median absolute move of the last 60 sessions, as a big-day check).
- `cv_line_bp`: the options line's own Bank Nifty trade that session (paper), in bp after cost, if it traded; "no trade" otherwise.
- Both are written beside the conviction, and never change the conviction.

## The pass mark (written now, not moved later)

Read for each scorer once it has **30 scored sessions** (Claude: about late January 2027), and again at 60:

1. High days (conviction 4-5) number **at least 8**.
2. The mean signed move on high days beats low days (1-3) by **at least 25 bp**, with a one-sided permutation test, **p < 0.05** (10,000 shuffles, the seed printed).
3. On the sessions the options line traded, its mean result on high days beats low days (same test, reported; required only if there are at least 8 high-day trades).

Every look is counted. A first read that passes is confirmed by the next 30 sessions before anything is proposed.

## What a result can do

- **Pass, confirmed:** a proposal only, through the change door with Madhav's written yes: for example full size on high days and passing on low days. Never above the Rs 37,500 cap, route B, or the 12 Dec capital plan during the first live test.
- **Fail:** nothing changes; the log keeps running as a record of how good each scorer's feeling is.
- It never feeds a trade, a size, a rule, the gate or G02 before then.
