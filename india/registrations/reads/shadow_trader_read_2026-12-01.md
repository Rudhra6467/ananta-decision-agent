# The shadow trader, at 20 sealed sessions: read on Tue 1 Dec 2026

Flag 272, go-live checklist item 2 (`pass_marks_v1.md`). Read-only; nothing here changes a paper rule.

- **Script:** `~/ananta_runs/prelive/reads_shadow.py`, sha256 `3dc7dff068db27263ff406e3b9807a10f0ba622e5b7b7494443aae96e4d87b59`. Output: `~/ananta_runs/prelive/reads_shadow.out`.
- **Read from:** the 20 session files in `~/ananta_data/india/paper/shadow/` (30 Oct to 30 Nov). Each is re-checked: a real session, sealed before its 09:15 IST deadline, and its hash matches its plan. No problem found.
- **One score computed here:** 30 Nov's stance is not stored yet (the scorer runs tonight). It was computed with the scorer's own function (`shadow._book_day`): the book made +0.59% that day.

## The mark (copied unchanged from pass_marks_v1.md)

> - **PASS** needs both of these:
>   1. At least 12 of its 20 stances (trade as planned, stand down, reduce risk) are right.
>   2. Its right share is above the share it would get by always giving its most common stance.
> - **FAIL** is otherwise.
> - Its watch names are reported, never a pass mark: 20 sessions is far too few for them.

## Result: PASS on its mark, exactly on the line

- **Right on 12 of 20** (60%). Stances: 11 stand down, 6 trade as planned, 3 reduce risk.
- Its most common stance is "stand down". Always saying that would be right on **8 of 20** (40%). 60% is above 40%.

## What the mark does not ask, and matters

- **It is no better than never stepping in.** Always saying "trade as planned" would also be right on **12 of 20**. The shadow did not beat doing nothing.
- It was wrong on 6 of its first 8 sessions (mostly "stand down" on up days). It was right on 10 of its last 12. That could be learning or luck; 20 days cannot tell.
- 12 of 20 rests on 30 Nov, a day scored here before the scorer stores it. One more wrong day would have made it a FAIL.
- **Watch names (reported only):** the next day, its index calls went the right way 12 of 36 times (all 21 sealed sessions, from the summary file).

## What follows

The shadow trader is a reference voice and changes no trade, so nothing switches on or off. **Recommended:** keep it recording as it is. Read it again at 40 sessions, against "always trade as planned" as well as its own mark. Do not give its stance any weight on the live day. Put to Madhav as a YOU item.
