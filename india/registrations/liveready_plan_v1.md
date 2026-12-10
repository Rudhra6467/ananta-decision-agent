# The live-ready plan for Ananta India (records copy)

This is the records copy of the project doc `claude/plan-2026-12-04-live-ready-plan.md` (Madhav's yes in chat, 4 Dec 2026). Its machine-readable form, which Ananta's Ask reads for "are we ready to go live?" and "what is left?", is `liveready_plan_v1.json` beside it; the open list says, live, which of its items are still open. The readiness run (08:37 daily) keeps all three in step the same day a day or an item moves.

Madhav in chat, 4 Dec ~13:35 Toronto: "it's not about going live right away. It's about making the system live ready. That is the most important thing for us ... until these things are done, we can't go live ... all these things should be planned and done."

## The rule

- **Live-ready means every before-live item below is done** (fixed, tested, landed and live after a restart), not accepted as a limit.
- Then the **live-ready read** (Mon 21 Dec, flag 400) checks every line again, and Madhav decides the day. Nothing switches on before his written yes (Rule A).
- **Decided:** options first (Bank Nifty, 1 lot, Rs 75,000, the Rs 37,500 cap, one position overnight). **Route B** (4 Dec): the Rs 75,000 is an accepted-risk sleeve with its own stops: no new entry once the sleeve is 40% under its high-water mark, no second entry on a day the first trade lost more than half its premium (flag 401, confirmed 4 Dec, built switched off Wed 9 Dec). Stocks keep 5% and 22%, a week after options. **Scope freeze** (Madhav's yes, 9 Dec): from Sat 19 Dec until the first live step, only fixes of findings and the dated reads land; anything new waits (flag 435).
- **No live date yet:** first live money is aimed at early January, after the holiday weeks. Go-live follows readiness, not the calendar.

## Before live, by day

| Day | What | Flags |
|---|---|---|
| Sat 5 Dec (by 13:30, restart 14:00) | Ask batch 1; the morning note's room; the trade screens; phone notes, service side | 153, 168, 295-298, 300, 304, 326, 396, 341, 385, 391; restart 279 |
| Sun 6 Dec | Read the replay and exam; the API credit; tidy the stale crypto items | 350, 407 |
| Mon 7 Dec | Done: off-Mac alarm landed switched off (install with Madhav Tue 8); replay grader; stress clock; US-holiday mark; NSE retry; leak check (repair door); bar revision; live-path LOW finds (all but 426); **three abilities tests and OHL1 registered**; dry run started (morning-after, 1 of 10). Found: the cap would skip 4 of the last 8 Bank Nifty trades (423). Moved to Tue 8: 351, 392 | 337, 397, 399, 328, 395, 384, 367, 379, 365, 345, 413, 388, 404; found 423, 426 |
| Tue 8 Dec | Done: the provisional close said, a revised close named (351); the paper fills beside the recorder's book, a check only (306, `prelive/fillcheck_2026-12-08.md`); the self-check names a lost session (286); the clock-change fact map (289); the live order code takes a stock's exchange and product, and the survival hook in the entry path, switched off (378); the live yardstick ready for day one (241); dry run 2 of 10; the dry run's real-time job written for the sitting (`prelive/dryrun_realtime_job_424.md`). Found and fixed: asked what is left, Ananta called Monday's finished work overdue (428; never-again check Sat 12). Moved: the off-Mac alarm sitting, the dry run's night job and the 1 Dec arrival times to Wed 9 unless done with Madhav today; app build 26 to Mon 14 | 241, 306, 378, 286, 289, 351; found 428 |
| Wed 9 Dec | Done: **the three abilities tests ran (2017-2023): all three FAIL, so nothing changes** (`abilities_tests_results_v1.md`); route B's stops built switched off, T15 re-run PASS (`prelive/T15_2026-12-09.md`); only a person typing at the Mac turns the live kill switch off (`prelive/killswitch_person_426_2026-12-09.md`); the weekly loss review wired into the Friday evening run; dry run 3 of 10. **Found:** the live path would skip every index-stop trade (430); route B's second stop has no live input (431). With Madhav at the Macs: the off-Mac alarm drill PASS, the dry run's real-time job installed. Moved: the data marks to Tue 15 | 365, 345, 413, 401, 426, 363; found 430, 431 |
| Thu 10 Dec, with Madhav | **App build 26 uploaded to TestFlight at 05:28, right after the session (Madhav, 10 Dec): tapped notes open their page, the Notifications box, Open and Later, time-sensitive, the new icon, search pinned on Markets, full-height stock pages.** The 1 Dec arrival times; Managed-v4; the options line's 09:09 prices from the 09:14 read; OHL1 run; **what the three tests found: a pass enters the live rule only through the change door with his written yes and the record split, a fail changes nothing**; **the cap at the limit price (423)**; the options line's lock (425); the stale watch list (427); the live code run over every past Bank Nifty paper decision, to find any other gap like 430 (434, the readiness run) | 392, 440, 357, 342, 152, 389, 414, 423, 425, 427, 434 |
| Fri 11 Dec | **First the two live-money fixes: the live path reads each index-stop decision's stop and delta (430); route B's second stop reads the day's first live trade (431).** Then the 30-day rehearsal built, with a scoreboard by type of day, ready for Wed 16. **Moved from Thu 10 Dec, with Madhav:** 357, 414, 423, 425, 427, 342, 152 (`prelive/prep_342_152_2026-12-10.md`) | 430, 431, 402, 357, 414, 423, 425, 427, 342, 152 |
| Sat 12 Dec (by 13:30, restart 14:00) | Ask batch 2; the never-again check for the go-live answer (428); the tests answer reads the exam from its own file and says the abilities tests (432); two app tests pointed at their own fact-map folder (433); Notices in two tabs (438) and Coming up on Markets (439), live with the restart | 301, 302, 284, 364, 398, 232, 234, 146, 147, 420, 421, 428, 432, 433, 438, 439 |
| Mon 14 Dec | **The regime map (moved from Fri 11) with BD1, big-day odds, registered 9 Dec before it runs (`bigday_v1.md`); research only, nothing changes before the first live step**; App build 26 to TestFlight (moved from Tue 8; does not touch live money) | 390, 436 |
| Tue 15 Dec | The research data marks (moved from Wed 9; research only): the 2009 Bank Nifty gaps skipped by every study reader; the Kite-against-NSE days listed; which results held on a later look. **And the live entry price for D1-D3 decisions (441, touches live money; found 10 Dec by the back-run, `prelive/dryrun/backrun_2026-12-10.md`): on 7 of 14 the book's ask sat above the live limit at the decision minute; read the TTL minute, then the choice goes to Madhav** | 321, 322, 320, 441 |
| Wed 16 Dec | The 30-day rehearsal run and read | 403 |
| Fri 18 Dec | The 10-session live dry run read | 404 |
| Sat 19 Dec | The scope freeze begins: until the first live step, only fixes of findings and the dated reads land | 435 |
| Mon 21 Dec | **The live-ready read**, to Madhav; the running rhythm; **it answers in writing whether the first live step is a plumbing test with accepted-risk money or a profit bet, and after how many live trades the cost rule judges it** | 400, 238, 253, 405 |
| Early January, Madhav's day | Live options; the live-day sheet | 239 |
| A week after | Live stocks | 277 |
| Watch until the first live week | The 18 Nov sign-in failure | 210 |

## Abilities (5 Dec)

`abilities_report_2026-12-05.md`: strong at running, safety and honesty; thin at choosing the trade (the options line's paper profit came from three trend days, it trails "always long", its shorts won 0 of 7 against the uptrend, it lost on every near-flat day); missing a quiet-day tool, and macro does not call direction. Madhav's yes the same day to four changes: the three tests before live (365, 345, 413, adopted only on Thu 10 Dec with his written yes, 414), the regime map as the centre (390), the rehearsal's scoreboard by type of day (402), and the quiet-day tool after the first live step (415).

## Not before live

Studies on their dates (OHL1 388, 389; the quiet-day tool study 415; the trials at 40 sessions 323, 359, 360, 383; the random audit 275; the finish line 128; pullbacks 387; SF1 166); the watch made better (406, from 11 Jan); the 14 Dec batch (96, 131, 154, 155, 169, 172, 194, 195, 198, 199, 204, 240, 242); the results-reaction paper line (343); parked on purpose (64, 77; 345 and 365 were brought forward as tests on 5 Dec).
