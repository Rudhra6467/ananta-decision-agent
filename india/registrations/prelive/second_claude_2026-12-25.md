# The second Claude and Saturday's 15 jobs, Fri 25 Dec 2026 (565)

For the landing of Sat 26 Dec. A Claude that built none of them tried them in four rounds, all put together in a trial copy: 62 weak spots, and what is left stands below. The commits below, together on app 214c0634: 2,632 tests pass, 7 are red (6 for the folder, 1 crypto test for the hour, red in today's code too).

| Flag | Result | Grade | Branch, last commit |
|---|---|---|---|
| 505, 506, 519 | GO IN | A, A, A | india-ask-1226, e0e3f5d9 |
| 529 | GO IN | B | the same |
| 523 | GO IN | B | connector-523-1226, e147d6f2 |
| 531 | GO IN | A | close-final-1226, 9a4064ef |
| 564 | GO IN | B | close-one-1226, b756e035 |
| 533 | GO IN | B | words-fit-1221, 7e42897d |
| 535, 544 | GO IN | A, B | year-turn-1226, ec7e2429 (545's app copy too) |
| 553 | GO IN | B | cards-whole-1226, 3760bc82 |
| 554 | GO IN | B | holiday-1226, badbe01c |
| 563 | GO IN | B | crypto-parked-1226, 8d9db5d0 |
| 582 | GO IN for flag 582 | A | sheet-back-1226, 10ff1d80 |
| 559 | GO IN, but it stays OPEN: the rule is not on his screens yet | F | times-1226, 9cff3f52 |

KEEP OUT: none. 523's last repair hid a full disk and a broken backup from Claude, so it is out again and the code is the one round 3 passed. After round 4 only that and some words changed.

## At the landing

1. Merge in this order: india-ask, connector-523, close-final, close-one, words-fit, year-turn, cards-whole, holiday, crypto-parked, times, sheet-back. Only `docs/knowledge/changes.jsonl` conflicts: while a merge stands, `python3 ~/ananta_runs/breaker_1225/tools/book_union.py <repo>`, then commit. By hand, old versions of lines come back.
2. The change book needs a line of 26 Dec, or its test is red.
3. 519, 523, 553, 554, 563 and 564 close themselves as their lines land, before the restart. Look at them again after it.
4. Yours to mend: 564's line of 24 Dec says "beside the day's last trade"; it is Zerodha's own figure now.
5. After the restart set the lines to `live`, with real commit ids; else Activity says "not switched on yet" (601).
6. Build 32 carries 582 and 564's part (`place.tsx`). Build 31 works with the new service (tried).

## Left, on the open list

- **600** (2 Jan): worse than today, but rare. If he answers a card made from his own note and adds to that note within 45 minutes, the addition is refused.
- **601** (2 Jan): point 5, for all older lines.
- **602**: small places where a change does not belong to the price above it. **603**: gaps in the list's own rules. **604** (16 Jan): the holiday check is half blind. **605**: a missed run, made up since, is still named. **606**: the crypto test, red from 7 pm to 1 am.
- **559**: 16 times on his screens keep their old clocks.

Decided against: teaching the two word rules (529, 544) every odd wording. Plain questions are right.

The run stood still from 15:38 to 18:13; Madhav then wrote "Let's continue what we started here", so it passed 17:30. Reports: `~/ananta_runs/breaker_1225/out/`.
