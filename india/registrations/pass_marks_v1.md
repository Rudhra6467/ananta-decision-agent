# India trials: pass marks (v1, written Mon 23 Nov 2026)

Madhav, 23 Nov 2026, in chat: "Yes please". He was answering flag 235: write a pass mark for each India trial before its finish day.

**Honesty note:** these marks were written after the trials' interim numbers had been shown on the trials page. Each mark is set from the trial's own registration and its random control, not from those interim numbers. A pass means "go to the next step". It never means "proven". Twenty sessions are too few to prove an edge. Nothing here changes a paper rule. These marks only say how each finish day is read.

## The options line (SP1): 20 scored sessions, read on Wed 25 Nov, each index on its own

**PASS (for a live start of 1 lot)** needs all four of these:
1. Its net rupees with realistic fills are above zero over the 20 sessions.
2. It is still above zero with its single best trade removed. A line that one trade carried has not shown it can repeat.
3. The mean net index move per trade, after costs, is above zero.
4. No stop or exit rule was broken in the record. Every trade's exit matches its registered exit (sp1_v2.json).

**FAIL** is any of the first three.

**Watch**, never a fail on its own:
- a premium above 25% of the Rs 50,000 options money (G-15/G-16 review);
- realistic fills more than Rs 500 a lot worse than the study fills.

## RX1, the avoid-or-exit trial: 20 sessions, about 27 Nov

- **History:** stocks falling 2%+ under their 200-day did -0.18% (2000-2017) and -0.12% (2018-2023) against the average liquid stock the next session.
- **PASS** needs the mean difference over 20 sessions to have the same sign as history and be at least half its size: -0.06% or lower.
- **FAIL** is a mean above zero.
- **INCONCLUSIVE** is anything in between.

## The shadow trader: 20 sealed sessions, about 27 Nov

- **PASS** needs both of these:
  1. At least 12 of its 20 stances (trade as planned, stand down, reduce risk) are right.
  2. Its right share is above the share it would get by always giving its most common stance.
- **FAIL** is otherwise.
- Its watch names are reported, never a pass mark: 20 sessions is far too few for them.

## The no-chase filter: 20 decision days, about 30 Nov

- **PASS** needs both of these over the same 20 days:
  1. The filtered books' expectancy after costs is at least their own record before the filter.
  2. It is at least the random control.
- **FAIL** is either one below.

## RS, the relative-strength trial: 20 sessions, about 2 Dec

- **PASS** needs both of these after costs:
  1. The RS picks beat the average liquid stock.
  2. They beat the random book of the same size.
- **FAIL** is otherwise.
- RS1 was INCONCLUSIVE in history, so a pass here only earns a second, registered study. It never earns a live rule.

## The managed book and your portfolio's twin: 60 sessions (Jan 2027)

- **PASS** needs the managed book's stocks and cash, options left out, to beat your holdings left as they were over the same sessions.
- The options lot is judged only by the options line above.
- The record is split at the decisions of 17 Nov (managed-v2) and 21 Nov (managed-v3). Each split is reported on its own.

## The practice book: 60 sessions

- **PASS** for a family needs both of these after costs:
  1. Its expectancy is above zero.
  2. It is above that family's random control.
- A family that fails stays on paper.

## Going live (Madhav, 23 Nov 2026)

Madhav, 23 Nov 2026, in chat: "let's wait for 30 clean sessions as mentioned and decide after that on going live ... if everything is running well and as per plan. And check the reconstruction, comparison analysis results. And if everything works good, looks good and feels good. Go live with options and stocks. Stocks - connect to zerodha and start working on them. Options - a 50000 is allocated for trading. Anytime after 30 sessions and good confidence."

The checklist for that day, all of it read from the system. This is the one page for going live; every line names its open-list item, and the open list (app `jarvis/service/openlist.py`) says what is still open. The decision itself is flag 238. How and in what order we get there: `golive_plan_v1.md`.
1. **G02:** 30 clean sessions in a row (23 on 23 Nov), with the gate's rows D15, D16 and D32 (the weekly India exam; its current fail is flag 276).
2. **The trials:** read against the marks above: the options line (flag 88, 25 Nov), RX1 (flag 271, 27 Nov), the shadow trader (flag 272, 27 Nov), the no-chase filter (flag 273, 30 Nov), RS (flag 274, 2 Dec).
3. **The reconstruction:** its findings, and whether any changed a rule.
4. **The comparisons:** the options line against the index move (flag 243, with T10's simple yardsticks); the managed book against the holdings left alone; the practice book against random; and Ananta and Claude side by side (flag 253, `claude_compare_v1.md`).
5. **The gate's last parts** (INDIA_LOCK.md Rule A; the live path is flag 239):
   - Madhav's written yes;
   - the order module reviewed;
   - the survival rules switched from record to enforce.
6. **Live options, the first step (Madhav, 25 Nov 2026: live in two steps, flag 277):** Rs 75,000 (Rs 50,000 until 25 Nov), starting with 1 lot and a premium cap, with the paper line run beside it for 10 sessions to compare fills. Bank Nifty only (Madhav, in the app, 27 Nov 2026 20:20 Toronto, flag 308): Nifty failed its 20-session read and stays on paper, unchanged, to be read again at 40 sessions; in the live path's rules as `LIVE_INDEXES` (live-path 6193eea, switched off).
   - **The cap from 25 Nov (Madhav, 25 Nov 2026, in chat: "yes to all your recommendations ... we will cap it at 75,000 for going live now", flag 269):** Rs 75,000 of options money and a 1-lot premium cap of half of it, Rs 37,500; at most one options position held overnight, as before. Why: the Rs 25,000 cap skipped the first days of each new monthly Bank Nifty contract (5 of 22 scored trades, and 25 Nov at Rs 44,806), the days go-live falls in; the Rs 37,500 cap keeps all 22 scored trades (with the one-overnight rule, 18 of 22, since it skips every Nifty trade so far: pre-live test T1), and the worst bad night stays about half the options money, the shape approved on 24 Nov. He confirms the figures in his written yes on the live day (Rule A). The 24 Nov entry below is kept as history.
   - **The cap (Madhav, 24 Nov 2026, in chat: "yes to all your recommendations", after the stress test, flag 247):** a trade whose 1-lot premium is above Rs 25,000 is skipped, and at most one options position is held overnight. Live only: the paper line stays as frozen (SP1 v2), so its record and its clock are not split. Why: in the stress test (`stress_results_2026-11-24.md`) one bad night cost about all of a trade's premium, and both indices held overnight at their largest premiums would cost Rs 51,329, more than the whole Rs 50,000. With the cap the worst night stays near half the money; an ordinary trade can still lose about 40% of it in one bad night.
7. **Live stocks, the second step, one week after options (flag 277; same yes as item 6 on the rules, flag 239):** broker-side stop orders at each stop (Zerodha GTT) so a stop does not wait for the next morning's open, and the survival rules (5% day, 22% pause) set to enforce. The book's 8 original holdings carry no stop; that is noted for the live day, not changed on paper.
8. **The pre-live tests (Madhav, 25 Nov 2026, in chat: "we have to do all of them before going live"):** all 15 tests in `prelive_tests_v1.md` read (flags 254-268), and each fail either fixed or accepted by Madhav in writing. A finding a test files is its own item (so far flag 270, the index-level stops).
9. **Stress test run 2 (Madhav, 24 Nov 2026):** after the 30th clean session, the same scenarios, seed and marks as the benchmark; no benchmark figure may drop (flag 250).

**Where each line stands (4 Dec 2026):** the go-live read `prelive/golive_read_2026-12-04.md` (flag 400): line 1 met (31 clean sessions), lines 2-4 read, 5-7 built and reviewed but not complete (the off-Mac alarm, flag 337), 8 not met (open pre-live fails, each now fixed before live on its day), 9 read (money no drop; the words drop, flag 396). Madhav, 4 Dec: live-ready first; the schedule is `claude/plan-2026-12-04-live-ready-plan.md` (records copy `liveready_plan_v1.md`), and the next read of every line is Mon 21 Dec (moved from 14 Dec by Madhav's yes of 4 Dec ~13:55). **5 Dec:** the abilities report (`abilities_report_2026-12-05.md`) adds three tests before live (flags 365, 345, 413), each with its pass mark written before it runs; a pass enters the live rules of items 6 and 7 only through the change door with Madhav's written yes (flag 414, Thu 10 Dec). **6 Dec:** line 9's answers: the Sat 5 Dec night replay graded all 45 answers (never-again 39 of 39, today 1 of 1; the regression bank 2 of 5, its three open cases now flags 420 and 421, fixed in Ask batch 2 on Sat 12 Dec); the API credit holds (flag 350 closed). Line 1's D32: the weekly exam skipped Sat 5 Dec (its clock had moved to Mondays); fixed, it runs Sat 12 Dec (flag 419, app e281894c), so the last exam on record is 30 Nov (PASS). The firewall's code scan fails since the 6 Dec night run (three readers of the live-ready plan not on its allowlist; nothing trades); waits for Madhav's yes (flag 418). Proof: `prelive/run_2026-12-06.md`. **7 Dec:** line 5's live path now tells the worker Mac when a live position is open (flag 337, landed switched off; install and drill with Madhav Tue 8 Dec) and closes the outside review's LOW finds but one (379; 426 left); line 8's T3 leak-check fail fixed through the repair door (384); line 9's words harness keeps one date (399) and the replay no longer counts an unreadable grade as a pass (397). Line 6, new finding: priced at the limit (flag 381), the Rs 37,500 cap would have skipped 7 Dec's Bank Nifty trade and 4 of the last 8 (25, 26, 27 Nov, 7 Dec); the 25 Nov sentence above ('keeps all 22 scored trades') read the quote and is corrected by flag 423, for Madhav on Thu 10 Dec. The 10-session dry run started 7 Dec in its morning-after form (`prelive/dryrun/`, 1 of 10; the real-time job is flag 424). Proof: `prelive/run_2026-12-07.md`. **8 Dec:** line 5's live path (switched off) takes a stock's exchange and product and has the survival rules' hook in its entry path, off until enforce (378, live-path 27348113), and keeps its live fills for the yardstick's live line, ready for day one (241); line 8's T5 finding is answered with a check beside every scored trade (306, `prelive/fillcheck_2026-12-08.md`: 5 of 53 fills inside the book; the paper total not flattered) and T2's clock-change finding fixed (289); line 9's words: a same-afternoon close is said to be provisional and a revised close named (351), a lost options session is its own HIGH line (286), and the go-live answer no longer calls moved work overdue (428, found by this run; never-again check Sat 12). Line 6: the dry run's session 2 of 10 (8 Dec's trade inside the cap at Rs 37,006); the real-time job is written for Madhav's sitting (`prelive/dryrun_realtime_job_424.md`). Lines 5-7's off-Mac alarm still waits for the sitting with Madhav (412). Proof: `prelive/run_2026-12-08.md`. **9 Dec:** the three abilities tests ran on 2017-2023 as registered, and **all three FAIL** (`abilities_tests_results_v1.md`): no shorts in an uptrend +0.34 bp a day on Bank Nifty (p 0.30, 4 of 7 years), the bar at c = 1.0 -2.81 bp (2 of 7), the macro stay-out -0.01 bp (3 of 7); a fail changes nothing, so items 6 and 7 keep their rules (365, 345, 413 closed; Madhav reads them Thu 10 Dec, 414). Line 6: route B, the options sleeve's own stops (40% under its high; no second entry after a first trade that lost over half its premium), built switched off in the live path in place of 5% and 22% for options (401; T15 re-run PASS, `prelive/T15_2026-12-09.md`); only a person typing at the Mac's terminal turns the live kill switch off (426, `prelive/killswitch_person_426_2026-12-09.md`). **Found, line 6, touches live money:** the dry run's session 3 (9 Dec, an ORSTOP exit) shows the live path would skip every index-stop trade, 8 of 27 Bank Nifty paper trades, because it does not know the stop level (430, Fri 11 Dec); route B's second stop has no live input yet (431, Fri 11 Dec). Line 9, what Madhav is told: asked what the tests found, Ananta gave the exam of 30 Nov (PASS) from the replay's copy instead of the exam of 8 Dec (FAIL) (432; fix ready, lands Sat 12 Dec). The weekly loss review is wired into the Friday evening run (363). Proof: `prelive/run_2026-12-09.md`. **10 Dec:** line 6, the live code run over every past Bank Nifty paper decision (434, `prelive/dryrun/backrun_2026-12-10.md`): 12 of 28 as paper; 9 could not place their exit (430, Fri 11 Dec, one in three); 4 over the cap at the limit (423, Madhav's); **new, touches live money:** 7 of the 14 D1-D3 entries priced off the decision's quote would not fill at their first minute, the book's ask 0.1-1.2% above the limit (441, Tue 15 Dec). The real-time dry run now reads the Indian date, is in the schedule check and is watched by the self-check (437). Dry run 4 of 10. OHL1, not before live, FAIL (`ohl1_results_v1.md`, 389): nothing changes. Proof: `prelive/run_2026-12-10.md`. **11 Dec:** line 6, the two live-money fixes landed on the live path, switched off (live-path 039f7a37): index-stop exits now read the stop SP1 sets and the option's delta, and the back-run over every past Bank Nifty decision reads **all nine such exits ready** (430 closed; its stops agree with the paper line's on 27 of 27 scored decisions; 17 of 29 now as paper, the rest 441's fills and 423's cap; `prelive/dryrun/backrun_2026-12-11.md`); route B's second stop is fed the day's trades (431 closed). The 30-day rehearsal is built and registered before its run (402 closed, `rehearsal_v1.md`; build check 66 PASS, 0 FAIL, 4 WATCH; the run and read Wed 16 Dec, 403). Dry run 5 of 10 (11 Dec's trade ready, inside the cap at Rs 34,968). **Found, line 6, touch live money:** the next-open trades' same-day stop is not watched live (449) and the live code has no refusal of its own for an option that expires that day (450), both Thu 17 Dec. Proof: `prelive/run_2026-12-11.md`. **12 Dec:** line 9, what Madhav is told: Ask batch 2 live since the 14:00 restart (app 042171d0): asked "what did the tests find?", Ananta now gives the exam of 8 Dec (FAIL) from its own file and the three abilities tests (432 closed, asked dry after the restart); the answer guard checks days and counts (301, 302; IA23 and a count against an earlier answer still missed, 459, Sat 19); the three open bank cases of the 5 Dec replay fixed (420, 421); the go-live answer has its never-again check (428). Line 3: a decision made too late is no longer called a trade (284). Line 6: the cap at the limit price (423) and the lock (425) wait for Madhav, Mon 14 Dec. Tonight's replay and exam test the batch. Proof: `prelive/run_2026-12-12.md`. **13 Dec:** line 9: the Sat 12 night replay passed 39 of 40 never-again cases; the one fail is an 'as if' replay of 2 Nov carrying this week's self-check facts (flag 169). Line 1's D32: **the exam did not run on Sat 12** (its clock measured hours, and the 8 Dec run had ended 3 minutes later in the evening; flag 466, fixed to whole days, app rr13). The last exam on record stays 8 Dec (FAIL); the next runs as the catch-up on Wed 16 Dec night. The firewall's code scan passes again with the read-only Duet connector named on its allowlist (flag 465, Madhav's yes in the app 13 Dec). Line 6, with Madhav in chat 13 Dec: the cap kept at the limit price, with the live day in the second half of a monthly contract (423 closed); the options line's pin renewed, so the lock guards its rules again (425); nothing adopted from the three tests (414 closed). Line 1: a surveillance list at most one session old no longer loses a clean night (427). Line 3: managed-v4, the record split at 13 Dec (342). Line 8: **T14 re-run on today's roads with Madhav holding his phone: PASS** (all three test notes arrived in about a minute; the HIGH line and the sign-in failure as time-sensitive notes by both roads; `prelive/T14_rerun_2026-12-13.md`; 357 closed). Proof: `prelive/run_2026-12-13.md`. **14 Dec:** BD1, big-day odds, ran as registered (436, `bigday_results_v1.md`): part A PASS (Bank Nifty AUC 0.82 before the open, 0.84 at 09:30; size, never direction), B1 and B2 FAIL, so nothing changes; the odds become a regime-map label after the first live step. The morning note marks a same-afternoon close as provisional (429). 357 answered by the T14 re-run of 13 Dec (PASS). Run note `prelive/run_2026-12-14.md`.

After going live: the random audit on 29 Dec (flag 275), which is India's audit; the 10 Dec outside grading (flag 90) is crypto only (flag 278).
