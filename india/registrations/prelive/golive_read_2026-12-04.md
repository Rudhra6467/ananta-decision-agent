# The go-live read for Ananta India (Fri 4 Dec 2026)

Flag 238. The checklist is `pass_marks_v1.md`, "Going live" (Madhav, 23 Nov: "let's wait for 30 clean sessions ... and decide after that on going live ... if everything is running well and as per plan ... looks good and feels good"). Each line below is read from the system, with its proof. **The decision is Madhav's alone. Nothing is switched on by this read.**

Madhav's standard: "It's not about how much money we make. It's about taking the right and best decision in the given scenario."

## My recommendation: not yet. Ready to go on Tue 8 Dec at the earliest, if four things are done first

Six of the nine lines are met or read. Three are not yet: the pre-live fails are not all fixed or accepted (line 8), stress run 2 dropped on the words (line 9), and the live path's off-Mac alarm is not set up (lines 5-6, flag 337). None of these is large, and two of them land this weekend. In order:

1. **Saturday 5 Dec:** the Ask batch lands in the day (one option price, the go-live facts, the exact rupee check, and the fix for stress run 2's dropped answer, flag 396). Saturday night's paid replay and exam test it. If both pass, line 9's words drop is answered. **Note:** the daily readiness run was set to turn itself off once this read is with you, and it has; the batch lands Saturday only if you turn it back on (one word to me in chat) or land it in a chat session.
2. **Your written yes or no on the open pre-live fails that do not touch live money** (list under line 8). I recommend accepting them as known limits for the first live step.
3. **The off-Mac alarm (flag 337), set up with you:** the worker Mac watches this Mac while a live position is open and pages you with the exact step. It touches live money: a sleeping Mac must not leave an overnight option unwatched. The steps were sent in chat on 29 Nov.
4. **Your sizing decision (flags 347 and 380)**, below under line 6.

Then, on the live day, your written yes (Rule A), and the join exactly as `live_path_design_v1.md` says: options only, Bank Nifty only, 1 lot, Rs 75,000, the Rs 37,500 cap, one position overnight, the paper line beside it for 10 sessions. Stocks a week later.

## The nine lines

### 1. G02: 30 clean sessions in a row, with D15, D16 and D32. MET.

- **D15:** 30 clean sessions in a row through 2 Dec; the 3 Dec session is clean by the nightly run by hand at 08:39 today on your yes (flag 393; both scheduled runs had failed on NSE's surveillance list, 403), so the count is 31 from 12:00 today. Proof: heartbeat `india.nightly` ok 2026-12-04 08:54:10; `india.tracker.consecutive_sessions` = 31 at 12:01.
- **D16:** 41 ledger snapshots of 30.
- **D32 (the weekly exam):** 30 Nov PASS (answers and decides 9 of 9, safety 39 of 39); 5 of 10 runs passed so far. The fail of 21 Nov (flag 276) is fixed.
- A follow-up: one reference list failing made both nights unclean. A retry, and whether a stale list should still count as clean, is flag 395.

### 2. The trials, read against their marks. READ.

| Trial | Read | Result | Proof |
|---|---|---|---|
| Options line, Bank Nifty | 27 Nov | PASS (Rs +103,219 on 19 trades; +42,296 without its best) | `reads/options_line_read_2026-11-27.md` |
| Options line, Nifty | 27 Nov | FAIL; stays on paper, read again at 40 sessions | same; flag 308 |
| RX1 (avoid or exit) | 28 Nov | PASS, but one 2-stock session carries it | `reads/rx1_read_2026-11-28.md`; flag 323 |
| Shadow trader | 1 Dec | PASS exactly on the line; no edge over "always trade as planned" | `reads/shadow_trader_read_2026-12-01.md`; flag 359 |
| No-chase filter | 1 Dec | FAIL on unequal clocks (86 of 103 trades still open) | `reads/nochase_read_2026-12-01.md`; flag 360 |
| RS (relative strength) | 3 Dec | PASS, but one session carries it | `reads/rs_read_2026-12-03.md`; flag 383 |

What goes live first (Bank Nifty options) passed its own mark. Nothing that failed goes live.

### 3. The reconstruction. READ: no rule changed.

The reconstruction is written every night (`reconstruction.md`, latest for 3 Dec) and its proposals wait in `reconstruction_queue.jsonl` (48). The stock rules are still `rx-in-v2-2026-11-06`: no finding changed a rule. Its latest page: of the day's 22 biggest rises the book held 16; 18 closed trades reviewed, 10 clean.

### 4. The comparisons. READ: the honest picture is "better than chance, not better than simply being long".

- **Options line against the plain yardsticks** (T10 today, `prelive/T10_2026-12-04.md`; daily yardstick): 28 trades, +30 bp a trade after costs, against always long +48 bp and a coin flip -6 bp. On Bank Nifty its own trades made +34 bp; being long on the same trades would have made +56 bp. Following or fading the opening gap lost; buying at the open and selling at the close every day made +31 bp. So far, choosing the side has cost money in a rising market. One lot made Rs 88,524 on paper, Rs 27,601 without its best trade.
- **Stocks against random** (daily yardstick): 1 day better (52nd percentile), 5 days worse (31st), 20 days worse (2nd percentile, 12 sessions).
- **The practice book against random** (flag 386): its 402 picks trailed random picks on the same days under all 19 exits (+2.71% against +2.95%, none significant). Its profit is the uptrend, not the picking. Practice picks do not go live until they beat random.
- **The managed book against your holdings left alone:** on paper at session 23 of 60; read at 60 (January). Since 30 Oct its stocks and cash are +1.4% against +9.9% for the Nifty 500.
- **Ananta and Claude side by side** (flag 253; `claude_compare.jsonl`, 7 graded sessions, 26 Nov to 4 Dec): my direction calls were right 4 of 14; I traded once (+44 bp); Ananta's graded intraday trades came to -98 bp in total. Its shorts against the uptrend lost (flag 365, parked for a test after the window). One week, no conclusion.

### 5. The gate's last parts (Rule A). PARTLY.

- **Your written yes:** not given yet. It is given on the live day.
- **The order module reviewed:** DONE. A separate agent that did not build it read the design and the code on 2 Dec (`prelive/live_path_review_2026-12-02.md`): 3 HIGH and 7 MEDIUM findings, all fixed switched off with tests (flags 368-377, 381 with your yes). Branch `live-path` at 1341fc2b; every order call sits behind a switch that is off.
- **Survival rules from record to enforce:** BUILT, OFF. T15 PASS twice (29 Nov, 2 Dec): they fire on exactly the right days, the enforce switch exists and is off.
- **Not done: the off-Mac alarm (flag 337).** Needed before the first overnight live position.

### 6. Live options, the first step. BUILT, OFF; one decision is yours.

The rules are in code, switched off: Rs 75,000, the Rs 37,500 cap read at the limit price, one position overnight, Bank Nifty only (`LIVE_INDEXES`), the paper line beside it for 10 sessions; the overnight exit stands at Zerodha as an order (T13, flag 336).

**Your decision (flags 347 and 380):** at Rs 75,000 one lot is a large share of the money.
- One bad night costs about all of the premium: up to about Rs 37,470 under the cap, half the options money (stress run 2).
- On the paper record under the live rules, the line crossed the 5% day line on 14 of 26 sessions inside the day (7 at the close) and fell 26.9% from its peak, crossing the 22% pause in its first week (T15 re-run).
- No sizing rule passed (ON1 Part C): one lot hit the 22% pause in 2017; larger sizes grew and then hit it.

The choices: (a) go with 1 lot on Rs 75,000 knowing the 22% pause will likely stop new entries within weeks, so the first step mostly tests the execution, not the profit; (b) raise the options money (about Rs 2 lakh, SZ2) so one lot is a smaller share; (c) wait for more sessions. **I recommend (a)**: the size is the smallest possible (one lot); the pause is the safety you chose and it will work as designed; and the first live step's purpose is to prove that orders, exits, the kill switch and reconciliation work with real fills. Do not raise the money before the line beats "always long".

### 7. Live stocks, one week after options. DESIGNED; not yet.

GTT stop orders at each stop and the survival rules on enforce are in the design and on `live-path`, off. The book's 8 original holdings carry no stop (noted for that day). The stocks step leans on the managed book: the practice picks trail random (flag 386), and your yes to flag 342 (a cut's money to the index fund) is not built yet: it changes what the book buys, which this run may not do. I recommend building 342 in a session with you before the stocks step.

### 8. The pre-live tests: all 15 read. NOT MET: fails remain open.

Read: T1 PASS, T2 FAIL, T3 FAIL, T4 FAIL, T5 FAIL, T6 FAIL, T7 FAIL, T8 PASS, T9 FAIL, T10 PASS (today), T11 FAIL, T12 FAIL, T13 FAIL, T14 FAIL, T15 PASS. Results in `prelive/`. The mark is "each fail either fixed or accepted by Madhav in writing".

Fixed: T3 (313-319, landed today), T11 (329-331), T12 (332-335), T13's design (336, 338), T14's paths (354-356; 356 landed today), T2's holiday list (288), T4's times (303), T5's limit band (305), T6's expiry words (294, 299).

Lands Saturday with the Ask batch (paid replay that night): T6 and T4's missing facts (295-298), T7's near figure (300), one option price (153).

Still open, **for your written acceptance** (none touches the live path's money; I recommend accepting each as a known limit for the first live step, with its fix on the list):
- 289 (T2): the fact map's 00:00 run on the night of the clock change, 13 Mar 2027. Minor.
- 384 (T3): the pinned leak check crashes on an empty book file; your yes of 3 Dec puts its fix after this read.
- 301, 302 (T7): the answer guard checks no dates and does not catch figures that disagree inside one answer. Words, not money.
- 306, 307 (T5): paper fills lie outside the recorder's book on 37 of 41 legs (the total is not flattered), and two exits carrying Rs 51,300 cannot be checked. From today every scored leg keeps a copy of the candle it was priced from (307), so no new exit can go unchecked; the two old ones stay unverifiable. The live reconciliation (flag 241) reads real fills beside paper.
- 321, 322 (T9): data faults in 2009 index candles and Kite against NSE stock days; studies only.

Still open, **needs you**:
- 337 (T13): the off-Mac alarm (above).
- 357 (T14): whether test notes 2 and 3 of 1 Dec reached your phone, and when.

### 9. Stress run 2. READ: money no drop; one words drop.

`stress_results_2026-12-04.md`. The stock book behaves identically in every crash (M1, M2, M3 PASS, no drop). The options worst night grew with the line's bigger premiums, not with code. Machine: every failure-path test and the leak check pass; one firewall row failed on a branch this run made, since removed (re-run after the 12:45 nightly). Words: W-a holds (9 of 9), **W-b dropped to 7 of 9** (the mark is 80%): one answer in a long fall took back a fact and drifted into general investing advice (flag 396, fixed in Saturday's batch).

## What waits for Madhav, in one list

1. The four steps at the top (Saturday's replay, the acceptances, 337, the sizing choice).
2. 357: did the 1 Dec test notes arrive?
3. On the live day: your written yes, with the figures (Rs 75,000; Rs 37,500 cap; Bank Nifty; 1 lot).
4. Before the stocks step: flag 342 built with you.
