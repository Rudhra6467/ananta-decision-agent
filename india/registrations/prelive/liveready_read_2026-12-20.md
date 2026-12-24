# The live-ready read for Ananta India (Sun 20 Dec 2026)

Flag 400, the second go-live read. For Madhav; the decision is his alone (flag 238). Nothing is switched on by this read. Read from the record, with each line's proof.

## The answer: not ready. No live date yet

**Four things stand in the way. The first two were found today and touch live money.**

1. **Nothing yet runs the live path (flag 510).** Entering, setting the backup stop, watching, exiting and the next morning's check are each built and tested. But no job calls them in order on a live night. The dry run, the back-run and the rehearsal only prepared orders, so they could not show this. Earlier notes called the live path built; that was too strong.
2. **The written steps for the live day would leave the money stops off (flag 511).** The 40% stop, the "no second trade after a bad first one" rule and the Rs 40,000 stop act only when a second switch is on. The steps turn that switch on with live stocks, and live stocks now wait.
3. **The exam line is not met.** The exam of 19 Dec is a FAIL: why 3 of 5, the mark is 4. Its two real misses (505, 506) land Sat 26 Dec, and that night's exam decides.
4. **The order code has had no outside review since 2 Dec (flag 514).** Ten commits have changed it since that review's fixes. Rule A asks for the review.

Two smaller faults in the same code, also found today and checked with a stand-in Zerodha:
- **512:** one missing minute of index prices stops the watch from judging the stop for the rest of the day. The backup stop at Zerodha still stands.
- **513:** when that backup stop closes a trade, Ananta counts the whole premium as lost. A true loss of about Rs 6,000 was read as Rs 27,136. It errs on the safe side, but could end the test on a false figure.

## What I recommend

| Day | What |
|---|---|
| Mon 21 Dec | Madhav's answers below. 512 and 513 fixed, switched off |
| By Thu 24 Dec | The runner built, switched off, with tests (510) |
| Sat 26, Sun 27 Dec | 505, 506, 509 land; the exam at night; read on Sunday |
| Mon 28 Dec to Fri 8 Jan | The runner's ten dry sessions in real time. Its night job is set up with Madhav |
| Mon 28 Dec | Seven pre-live tests run again (515); the five clean days read (444) |
| Wed 30 Dec | The second outside review (514) |
| Sun 10 Jan | This read again, with the live-day sheet (400) |
| From about Thu 14 Jan | A live day, only if all of it is done and Madhav says yes in writing that day |

These days are proposals. If one slips, the live day slips with it.

**The stocks (flag 462): do not sell yet.** The item is dated 4 Jan. I recommend selling only after the read of 10 Jan says ready, so that money does not sit idle for a date that may move.

## Decisions for Madhav

1. **No live date until the read of 10 Jan** (238). Recommended: yes.
2. **The money stops on from the first live order** (511). Recommended: yes.
3. **The cost rule judges the line at 30 live trades** (400). Recommended: yes, as below.
4. **Wait for five clean days in a row** of the morning note and Ananta's answers (444). Recommended: yes. None of 14-18 Dec was clean; the causes were fixed on 19 Dec. The first day that can count is Mon 21 Dec, the fifth Mon 28 Dec (no session on Christmas Day).
5. **Two test limits, accepted in writing.** Recommended: yes to both.
   - T7: the answer checker stops made-up figures and wrong days. It cannot see a wrong meaning; the weekly exam and replay do.
   - T12: two decisions came 75 seconds late on 17 Dec. The test's mark is 60 seconds; the trading limit is 180.
6. His own steps: Duet (448), and the main Mac's Wi-Fi (504).

## After how many live trades does the cost rule judge the line? Thirty

From the paper line's 31 Bank Nifty trades to 16 Dec (`prep_liveready_2026-12-19.md`):

- At 10 and 20 trades the review asks only whether live matched paper.
- At 30 trades: if the total after costs is below zero, or behind "always buy" on the same trades, it goes back to paper.
- A pass means "carry on at one lot", never "proven". Proof would take about 80 to 115 trades.
- Expect the 40% pause. It came in 60% of the made-up 30-trade runs even when the line was good. The money stops can end the test first. (Corrected 24 Dec: 60% counted a fixed Rs 30,000 under the high. By the live code's own rule, 40% of the high, it is 31%, and 79% if there is no edge; `prep_liveready_2026-12-19.md`.)

## The nine checklist lines (`../pass_marks_v1.md`)

| Line | State | Proof |
|---|---|---|
| 1. Clean sessions and the exam | **Not met.** 42 clean sessions in a row (30 needed), 57 ledger snapshots. The exam: FAIL | `../reviews/2026-12-20.md`, `exam_read_2026-12-19.md` |
| 2. The trials | Read. Bank Nifty options passed; Nifty failed and stays on paper. RX1 and RS passed on one session each; the shadow trader passed exactly on the line; no-chase failed. Second reads 28-31 Dec | `../reads/` |
| 3. The reconstruction | Read on 4 Dec: no rule changed by it | `golive_read_2026-12-04.md` |
| 4. The comparisons | Read. Better than chance, not better than simply buying | below |
| 5. Rule A | **Not met.** Madhav's yes is for the day itself; the review is out of date (514); the second switch (511) | `live_path_review_2026-12-02.md` |
| 6. Live options | **Not met.** The rules are in code, switched off; no runner (510); 512, 513 | below |
| 7. Live stocks | Waits until the options test is settled (12 Dec) | flag 277 |
| 8. The 15 pre-live tests | **Not met.** PASS: T1, T8, T10, T14, T15. Still FAIL on file: the other ten | below |
| 9. Stress run 2 | Money: no drop. Words: dropped to 7 of 9; the cause was fixed on 5 Dec (396) and not measured again. The audit of 29 Dec asks next | `../stress_results_2026-12-04.md` |

**Line 4.** The options line, both indexes: 37 trades, +21 bp a trade after costs, against +28 bp for always buying and -6 bp for a coin flip. One lot made Rs 79,570, Rs 18,647 without its best trade. Stocks over 20 days: +0.51% against +4.03% for random picks. Claude and Ananta side by side, 17 sessions (253): Claude 4 trades, -33 bp; Ananta 15 trades, -163 bp. Neither shows an edge.

**Line 8.** Nothing here is hidden by a closed flag:
- T2: FAIL only until NSE's 2027 holidays are on file (516).
- T7 and T12: run again on 19 Dec, FAIL; decision 5 above.
- T3, T4, T5, T6, T9, T11, T13: their findings are fixed, each with its own test, but the tests were never run again (515).

## The live path's own tests

| Test | Result | What it does not show |
|---|---|---|
| 30-day rehearsal (403), again 17 Dec | 78 PASS, 0 FAIL | it prepares orders and reads the watch; it does not run a night from end to end |
| Capital plan's rules (461) | 4 PASS, switched off | 511 and 513 |
| 10-session dry run (404) | PASS: 8 of 9 orders ready, none would miss its fill | whether Zerodha takes the one-minute order at 09:15 |
| Back-run, 18 Dec (434) | 29 of 33 as paper; the other four are the cap | the same |

The live-path branch still merges with today's records without a conflict. The merged code has not been tested.

## The other items due today

- **Replay of Sat 19 Dec night:** never-again 40 of 42, no failure, 2 not graded; old cases 2 of 3, 1 not graded.
- **405, the routine once live:** written (`../live_running_v1.md`).
- **209, the service freeze:** no gap in the 15-minute loop since 26 Nov. The cause was never found. Read once more Mon 28 Dec.
- **210, the Zerodha sign-in:** no failure since 18 and 19 Nov. Watched until the first live week.
- **489, the phone's link:** it did not hold. The cause is the main Mac's Wi-Fi (504), about one drop every 11 minutes.
- **The old MacBook,** which raises the alarm if the main Mac stops, was silent from about 05:17 to at least 07:50 today. It answers again (08:41). It must be steady before a live position.

## The live-day sheet

Not written: the rule was "if everything is done". It comes with the read of 10 Jan.

## The same day, afterwards: Madhav's answers, and what was fixed

His words are in `docs/INDIA_LOCK.md`, Decisions of 20 Dec. In short: the next check is **locked for Sun 10 Jan**; the money stops go on before the first live order; the cost rule at 30 live trades, five clean days, T7 and T12 accepted, and the stocks sold only after that check.

**Found while fixing 512 and 513, the most serious fault so far (518):** a sell was sent without asking whether the lot was still held. With the backup stop already fired, the live code sold the lot a second time: a naked short option. Proven with a stand-in Zerodha, fixed the same day.

| Flag | State on the live path, switched off |
|---|---|
| 511 | Fixed: a live buy is refused while the money stops are off |
| 512 | Fixed: every minute that is there is judged; a late one when it comes |
| 513 | Fixed: the backup stop's own sell closes the trade at its real result |
| 518 | Fixed: every sell asks Zerodha what is held, three tries |
| 520 | Open, with the runner: an exit that does not fill is not re-priced, and its backup stop is already gone |

Tests: `tests/test_live_path_never_twice_511_512_513_518.py`; seven deliberate breaks each turned a test red; the 30-day rehearsal again 78 PASS, 0 FAIL.

**Why the same kinds of fault keep coming back** is answered by the pattern book (`../patterns_v1.json`, flag 521) and its morning hunt.
