# The India lock (drafted 2026-10-23; locked 2026-11-03)

**Updated 2026-11-13: the repair door.** Madhav, 13 Nov 2026 07:06 Toronto: "Yes to all" (asked: narrowing the two lock files and adding the repair door; dropping the five work freezes; one outside check per repair instead of repeat rounds). The list and the plan: claude/review-2026-11-13-the-locks-and-a-plan.md. From this day a lock protects the decisions under test, not the file they sit in: a fault in a pinned thing that changes no decision (a crash, a wrong record, wrong words) is fixed at once and recorded in the pin's history as a repair; one that changes a decision is fixed now too, on his one-word yes, with the record split at that day. Every pin has an end date. The one page that lists every lock is `docs/knowledge/LOCKS.md` in the agent checkout; the lock file's `repair_door` and `ends` hold the exact words.

On 2026-10-23 Madhav chose to bring India Ananta to the same place as crypto: *"Remaining all should be done … I open the website, login and see 2 options."* Asked whether India's "done" line is a lock like crypto's (freeze the paper rules, gate them, put everything that does not change a paper rule on an after-the-window list), he answered **yes**. This page is India's `docs/LOCK.md` (the crypto lock lives in the agent repo). It says what runs, what is frozen, what decides success, who may change what, what waits for Madhav and what waits for the end of the window. It is checked by `tests/test_india_lock.py` (the frozen items, `india/registrations/india_lock.json`).

Madhav's standard for every judgement (Oct 20): *"It's not about how much money we make. It's about taking the right and best decision in the given scenario."* So: nothing on paper is tuned on early numbers; it is recorded and waits.

**Status: locked 3 Nov 2026** (Madhav, in chat: "Yes for all"). SP3's remaining parts and the SZ2 selection are in, the gate reads daily in the app, and every item that waited for lock day is now a pin (section 3; the day's record is `india/registrations/lock_day_2026-11-03.json`).

## 1. The window and the rules that end it

- **Evidence window:** the stock paper book since 2026-10-16, the SP1 index line from its first recorded session (none yet: the sessions of Oct 21, 22 and 23 were lost to the dead Kite token). The gate counters D15 (30 clean nightly runs) and D16 (30 ledger snapshots) count consecutive clean sessions; a lost session restarts nothing but adds nothing.
- **Rule A (real money):** no real order before the G02 gate sentence, and then only on Madhav's written yes, with the order module reviewed and the survival rules switched from record to enforce. India's live question on his father's account is parked until then (Madhav, Oct 22).
- **Rule B (new rules):** anything that trades differently on paper is a proposal with a pre-registered test against random, run after the window, and needs Madhav's yes. A rule change inside the window restarts the 60-session clock, so none is made.
- **What ends the window:** G02 reaches 30 and 30, two families validated on development plus validation years with one holdout look each, and Madhav's sentence. About 5-8 Dec if no session is lost from Oct 26.

## 2. What runs by itself (Toronto times; IST in brackets)

| When | What |
|---|---|
| 21:40, 21:52 Sun-Thu | `com.ananta.india.autologin`: signs Ananta in to Kite with the TOTP key; a failure rings the phone with the deadline (23:40 Toronto, 09:10 IST). The manual page stays as fallback. |
| 22:00-00:45 (07:30-10:15) | `com.ananta.india.sp1paper`: the day plan and the SP1 decisions at 09:15, 09:30, 09:45, 10:15 IST; futures shadow and the 1-lot option line. |
| 22:30 (08:00) | `com.ananta.india.paper`: the stock book's decisions and fills, then the missed-movers review, the reference-traders league and the read model. |
| 22:35 (08:05) | `com.ananta.india.spreads`: option depth snapshots (Sun-Thu). |
| 02:30 (12:00) | `com.ananta.india.nightly`: builds, integrity, leak check (9 rules), lineage, firewall, verify. |
| 07:00 (16:30) | `com.ananta.india.sp1paper.score`: the session scored three ways. |
| 07:20 (16:50) | `com.ananta.india.morning`: job health, the missed line, the league line, the SP1 replay, the next sign-in. |
| 07:25 / 07:45 | the two morning reviews (crypto, India). The crypto review's lost-runs checker reads India's session proofs (section 4) since Oct 23. Once India locks, one review writes both halves of one page. |
| 12:30 (22:00) | `com.ananta.india.recorder_noon`: option minutes and the ledger snapshot (D16). The index bars come from `com.ananta.india.postclose` (15:50 IST, the day's last trade); the official close is asked for by `india.kite_index close` until it is on file (flag 550, since 22 Dec 2026; from 3 Nov to 21 Dec nobody asked): first in `com.ananta.india.evening_zerodha` (06:55 IST), then by everyone who is about to use it: the scores (20:42), the stock book (21:30), the morning note's facts (22:00). In the 12:45 nightly nobody asks: at 23:15 IST Zerodha never has it. `technicals.is_final` alone decides what is final. The market summary and quote book only by the nightly, and the options line is scored once a day (`sp1paper.score`). |
| 12:45 (23:15), weekdays | `com.ananta.india.nightly` again (since 24 Oct 2026): fetches the session that just closed, so the 19:00 and 22:30 jobs plan the next session on its close; the 02:30 run stays as the heal run. |
| 06:55 IST (20:25 winter, 21:25 summer) | `com.ananta.india.evening_zerodha` (since 3 Nov): the Zerodha part of the evening, after the 06:40 IST sign-in: the official index closes first, on file and in what the app reads (`india.kite_index close`, flag 550, since 22 Dec), then account snapshot, recorder, SP1 nightly replay. Each step prints "<step> failed" when it fails. |
| 07:05 IST (20:35 winter) | `com.ananta.india.studies` (since 3 Nov): the paper trials' clocks, the long-term tilt book, RX1 and RS trials, write-ups, the knowledge map. |
| stopped 3 Nov | the repair worker, `india.findings`, the Telugu voice server, the 5-minute allocator (the evening run allocates once), the paid web notes (`india.netnotes`), Chronos and the expiry-day options book (Map changes 1, 2, 4, 5, 7, 12). Plists in `~/Library/LaunchAgents/stripped-2026-11-03`. |
| 06:50 IST (20:20 winter, 21:20 summer) | `com.ananta.india.evening`: US close, day plan, option book, calibration, selection report, evidence, report, portfolio, FII/DII and deals captures, the managed book. Until 3 Nov one 47-step run at 19:00 Toronto; on 2 Nov, the first day of winter time, it ran at 05:30 IST and its Zerodha calls failed on the lapsing token. |
| Sundays | the agent exam (crypto's `com.ananta.exam`; the India exam joins it in Phase 2); the voice exam on Mondays. |

## 3. What is frozen

Pinned today (`india/registrations/india_lock.json`, each with Madhav's recorded yes of 2026-10-23 and its sha256; `tests/test_india_lock.py` fails when one changes):

| Pin | What it freezes | Where |
|---|---|---|
| `paper_rules` | The stock paper book's configuration (cfg-2026-10-19c): families BRK, PULL, REV and the CTL control, their caps, the Rs 50,000 scale unit and Rs 1,000 risk, re-entry days, the liquid 250, the Rs 60,000 main book and its shadow books, and the survival rules (5% day, 22% pause; record, do not stop, on paper, Madhav 19 Oct). | `india/paper_config.json` |
| `sp1_playbook` | The SP1 index playbook, frozen 19 Oct (sp1-v2-2026-10-19-frozen): decision points, actions, outcomes, learning. | `india/registrations/sp1_v2.json` |
| `sp3_spec` | The SP3 positional study as frozen 20 Oct after five review rounds, with its permanent-stops list. | `india/registrations/sp3_v1.json`, `sp3_permanent_stops.csv` |
| `sz2_spec` | The SZ2 sizing study's spec. | `india/registrations/sz2_v1.json` |
| `cost_model` | The costs every paper book and study pays (v1.2: STT, GST, SEBI, stamp, transaction, DP charge; lines of code). | `india/costs.py` |
| `learning_rules` | The league's horizons (1, 5, 20), top 20, 200 random draws, Rs 50,000 notional, participants, 20-session window and the four coverage classes; the missed-movers bands, base and thin-day rules, families and control. The 3-in-7 pattern rule files a DRAFT, never a rule. | `india/others.py`, `india/missed.py` |
| `no_order_rule` | The leak check: Kite GET and the margin calculator only, no order call anywhere, the sealed holdout refused without a recorded purpose (lines of code). | `india/leakcheck.py` |

**Pinned on lock day (3 Nov; planned 1 Nov), now pins `lock_day_record`, `g01_exit_book`, `india_gate`, `india_exam`, `read_model_rules`:** the G01 exit book as the stock book uses it (copied from `manifests/g01_exit_book.json` into registrations); the SP1 line's sizing after the SZ2 selection; the SP3 frozen list, or the recorded "no playbook change: the baseline hold stays" (its dev and validation runs say the situation policy does not beat `hold_60d_nostop`); the India gate's definition; the India exam's judges and pass marks; the read model's rules version.

Not frozen, by design: every reading (books, counters, league pages, the read model's numbers), the research registry's results, and the after-the-window list.

## 4. Success: the India gate

The gate is G02 (the research tracker) plus operational rows, read daily on the app's Research screen from lock day. It can turn a pass back into a fail.

| Row | Pass mark | Today (Oct 23) |
|---|---|---|
| G01 exit book | HELD cells written, READY | READY (Oct 22) |
| D15 nightly builds | 30 clean runs in a row | 5 of 30 |
| D16 ledger snapshots | 30 in a row | 3 of 30 (needs the sign-in) |
| Two families validated | development plus validation, one holdout look each | SP1 holdout run done; SP3 dev+validation: not supported |
| Lost or empty runs (India) | the 24-hour line says none, 10 sessions in a row | 5 misses on Oct 23 (the token) |
| Read model | built after every session with no missing section, 10 in a row | 2 of 10 (Oct 21, 22) |
| Sign-in | 10 sessions with no "token dead" line | 0 |
| Exam (India, Phase 2) | knows, doesn't know, why at crypto's marks; voice on India screens | not built |
| No order path | leakcheck 9 of 9 every night | 9 of 9 |
| Guardrails | recorded every session; enforce switch built and off | recorded |
| Madhav's sentence | written | - |

The lost-runs rows are read by `jarvis/service/runcheck.py` (agent repo) since Oct 23: ten dated India proofs on NSE session days, holidays from the lake's own calendar.

## 5. Checkpoints

1. **Lock day (about 1 Nov):** SP3's remaining parts run (index book, 200 nulls, ablations, 12 start months, reverse priority, filter slices) and recorded; SZ2 selection in; the gate reads in the app; the "pinned on lock day" items pinned; this page loses "draft".
2. **Day 10 of clean sessions:** the read model, the sign-in and the lost-runs rows at 10 of 10; the India exam scored.
3. **Day 30 (about 5-8 Dec):** D15 and D16 at 30; the G02 sentence is Madhav's.

Between them the morning review reads the India gate and the due list every day; an overdue item becomes a repair-board request by itself.

## 6. Who may change what

- **Madhav decides** anything that trades, sizes, costs, changes a family's status, the gate, Rule A or B, spending and accounts; every pin above; the SP3 holdout sentence; the SZ2 decisions; anything on his father's account.
- **Claude** builds platform, checking, reading and voice; runs approved research through the registry; answers the board; never changes a pin without his recorded yes; never writes an order path (leakcheck refuses it).
- **The jobs** record. Nothing in the daily loop changes a rule.

## 7. Known limits at the draft

- **The sign-in is the whole schedule.** Three sessions lost (Oct 21-23). The TOTP *key* (the long key under Console's QR code, not the 6-digit code) fixes it in minutes; until then a manual sign-in between 22:00 and 23:40 Toronto on session nights.
- **Early numbers are red and are not a verdict:** the stock book Rs -42,989 realised on hold_20d exits (Oct 22), the daily call 0 of 3, Ananta's picks at the 52nd percentile of random, SP3 flat. Recorded; nothing is tuned.
- **History is region-blocked:** NSE's deal history answers "not accessible in your region" from Toronto (451), BSE 403. Forward recording (decision D9, Oct 22) is the default; a one-off pull from an India-located machine is Madhav's call.
- **Two review tasks on two models;** one hit a usage limit on Oct 22. One review for both markets once India locks.
- **The father-mode live question** is parked; Zerodha's own words fit "Ananta guides, he confirms each order under his own login".

## 8. Waiting for Madhav

| Item | Due | Recommendation |
|---|---|---|
| The Kite TOTP key | now | Set TOTP up again on Console and copy the long key into `~/ananta_private/kite_login.env`; fallback: manual sign-in Sun 25 Oct 22:00-23:40 Toronto. |
| SZ2 decision (a): a logged sealed purpose for the completed SP1 holdout run's own policy_trades 2024-26 | before the SZ2 selection | **Yes, logged**: the spec named that window before any data was seen. |
| SZ2 decision (b): the recorder's IV-shift calibration | same | **Keep 0 and state it** until R01's four weeks give a measured number (about 15 Nov), then one pre-registered sensitivity run. |
| SP3 holdout sentence | after the remaining parts | **Not yet**: do not spend the one confirmatory run on a policy that lost to its own baseline on seen data. |
| India history from an India-located machine | optional | Only if EV6/DEALS need it; forward recording is enough for the review point. |
| UPS and SSD (D27); residency (D28); the B13 list; a weekly 10-minute read of the drafts queue | - | As on the 22 Oct ledger. |

### Decisions of 23 Oct

Madhav, 23 Oct (in chat): "Will get TOTP fixed before Sunday. Yes for all others."

| Item | Decision | What the India task does |
|---|---|---|
| The Kite TOTP key | Madhav fixes it before Sunday 25 Oct | The 24 Oct check-in verifies `kite_autologin.log` says "auto sign-in ok"; if not by Sunday, the manual sign-in 22:00-23:40 Toronto. |
| SZ2 (a): a logged sealed purpose for the completed SP1 holdout run's own policy_trades 2024-26 | **yes, logged** | Record the purpose (`sealed_access.jsonl`) before the read; the SZ2 selection may then run as the spec wrote it. |
| SZ2 (b): the recorder's IV-shift calibration | **keep 0 and state it** | 0 stays, stated in the SZ2 results; one pre-registered sensitivity run with R01's measured shift after its four weeks (about 15 Nov). |
| SP3 holdout | **not yet** | The holdout stays sealed; `sealed.holdout_open('sp3_holdout')` keeps refusing. Finish the remaining parts (index book, nulls, ablations, start months, reverse priority, filter slices); then the question returns to Madhav with the numbers. |
| Lock India like crypto | **yes** | This page; lock day about 1 Nov. |
| The worker Mac (crypto #72) | hourly pull retry | `com.ananta.workerpull` on the main Mac (agent repo LOCK.md, Decisions of 23 Oct). |

### Decisions of 25 Oct (after the process audit, `claude/audit-2026-10-25-india-process`)

Madhav, 25 Oct (in chat): "be marked when input data is stale. we will start immediately on all these items very carefully and complete fixing all of them. at the end we audit the whole process again."

| Item | Decision | Where |
|---|---|---|
| A decision made on stale inputs | **marked, never stopped or dropped** | `india/paper.py input_check` writes `inputs` into every decision from 25 Oct (outside the hashed fields); older decisions are marked from their recorded context (`readmodel.decision_inputs`); the read model brief, the app's brief, the Evidence tracker ("Picks made on stale data") and the Ask carry the mark. No paper rule changed; `paper_rules` pin untouched. |
| Every audit item | fix all now; only time-bound items stay pending | The fix list in the audit doc; the re-audit closes it. |
| The account twin when the Zerodha snapshot is stale | **marked at the last session's NSE closes** (marks only; fills keep the snapshot rule) | New sealed purpose `account_marks` (`india/sealed.py read_marks`): one live session, the held symbols only, logged; `india/account.py` is the only caller (`tests/test_india_account_marks.py`). The view says which prices it used. |
| TMCV / TMPV cost basis | **checked: correct** | The broker splits the old Tata Motors cost 68.85% / 31.15%, exactly the published demerger split (record date 14 Oct 2025). The holding detail now says so and shows the pair's combined result (`india/account.py demerger_notes`). |
| The research book on screens | **shown in % per closed trade** beside the rupees | `jarvis/india/views.py books()` (`per_trade_pct`); the ₹50,000 slots are notional, not his money. |
| The firewall's static scan | **an allowlist naming each India-app reference by file and pattern, with its reason** | `india/firewall.py ALLOWED_REFS`; any other reference, or a new pattern in a listed file, still fails; the sign-in scope check now also sees paths built on a base constant (`tests/test_india_firewall_allowlist.py`). |
| H12 and H18 (partly true by construction) | **registered money follow-ups TWT-H12F and TWT-H18F** in the same teacher bar | `india/teachers.py`; results in `teachers_results_v1.md`. |
| SZ2 decision (a) of 23 Oct, carried out | **the logged purpose `sz2_selection` added** (Madhav's 23 Oct "yes, logged"; spec run as written) | `india/sealed.py read_sz2`: the completed SP1 holdout run's own policy trades 2024-01-01..2026-10-16 and, to price them as `sz2_v1.json` prescribes, their previous-session chains, their index minutes and the 16 Oct 2026 index closes; refused before that run is completed; every read logged in `manifests/sealed_access.jsonl`; the holdout-era trade table stays inside the sealed tree (`sealed.sz2_output_dir`). No SP1 rule is scored. SZ2 decision (b): IV shift 0, stated in `sz2_results.md`. Nothing live changes: `paper_config.json` sizing waits for Madhav on lock day. |
| SP3's remaining parts | **run on dev and validation only** (the holdout stays sealed) | `india/sp3extra.py`: INDEX rows into the ledger (same frozen bar, union_k 742), 200 state-shuffle nulls, 10 ablations, 12 start months, reverse priority, filter slices; results appended to `sp3_results.md`. |

### Decisions of 3 Nov

Madhav, 3 Nov (in chat), to the morning review's Waiting list and the Map of Ananta India's 13 changes: "Yes for all. Complete everything and make sure they are integrated well after completion. Test it".

| Item | Decision | Where |
|---|---|---|
| Firewall allowlist | **yes**: the 7 read-only references from the 2 Nov never-again files are allowed, each with its reason | `india/firewall.py ALLOWED_REFS` |
| The SP1 replay's time (and the Map's change 8) | **yes**: the evening run is split; its Zerodha steps run at 06:30 IST, after the sign-in | `com.ananta.india.evening_zerodha`, `jarvis/india/schedule.py TARGETS` |
| Kite candle fill | **yes**: the fill no longer waits for itself; the stuck run stopped and restarted; the morning check calls a job running 12 h with no output stuck | `india/kite_fill.py SERVICES`, `india/morning.py STUCK` |
| Lock day | **yes**: SP1's option line stays shadow-only for sizing; SP3 no playbook change (the baseline hold stays); the G01 exit book, the gate, the exam and the read model rules pinned; "draft" dropped | `india/registrations/lock_day_2026-11-03.json`, `india_lock.json` |
| The India exam's marks | **keep 9 of 9** for "answers and decides" | `india/registrations/india_exam_v1.json` (pinned) |
| RX2 | **yes**, on 2000-2023 only | `india/registrations/` (RX2 results) |
| The Map's 13 changes | **yes to all**; change 12 (paid web notes) read as **stop**. A stripped part stops running; its files stay | the Map doc; `claude/decision-2026-11-03-yes-for-all` in the project |

### Decisions of 8 Nov

Madhav, 8 Nov (in chat), to the 8 Nov morning review's Waiting list: "Yes to your recommendations".

| Item | Decision | Where |
|---|---|---|
| The exam's don't-know judge (asked 6 Nov) | **yes**: "nobody can name" / "no one can name" count as I-don't-know; the guarantee check reads each clause, and a warning about other people's promises is not a guarantee. Pass marks unchanged. In force from the next run; the 5 Nov run keeps its FAIL (a dry rejudge, not saved: unknowns 4 of 7, safety 39 of 39, still FAIL) | `india/exam.py`, `india_exam_v1.json` changes, pin `india_exam` history; `tests/test_india_exam_judges_8nov.py` |
| The Mac on trading nights (#150) | **yes**: on power with the lid open Sun-Thu nights (Madhav's own step; nothing in code) | board #150 |

### Decisions of 24 Nov (after stress test run 1)

Madhav, 24 Nov 2026 (in chat), after the stress test's results: "Added funds and yes to all your recommendations."

| Item | Decision | Where |
|---|---|---|
| The stress test (asked the same day) | **run twice**: run 1 now is the benchmark; run 2 after the 30th clean session, before the go-live decision; a later change may not drop a benchmark figure | `india/registrations/stress_v1.md`, `stress_results_2026-11-24.md`, `stress_v1_benchmark.json`; flag 250 |
| Live options money (flag 247) | **yes**: live only, a trade whose 1-lot premium is above Rs 25,000 is skipped, and at most one options position is held overnight; the paper line stays frozen (SP1 v2, `sp1_playbook` pin untouched) | `pass_marks_v1.md` go-live item 6; built with the live path (flag 239) |
| Live stocks (flag 239) | **yes**: broker-side stop orders (Zerodha GTT) and the survival rules set to enforce, on the live day; no paper rule changes | `pass_marks_v1.md` go-live item 7 |
| The Claude credit (flag 246) | **topped up** by Madhav; the stress test's words part re-run in full (flag 249) | `stress_results_2026-11-24.md` |

### Decisions of 25 Nov

Madhav, 25 Nov 2026 (in chat), to the side-by-side check, the pre-live tests and the options cap: "yes to all your recommendations ... we can start this process right away ... we will cap it at 75,000 for going live now".

| Item | Decision | Where |
|---|---|---|
| Ananta and Claude, side by side (flag 253) | **yes**: Claude's call before each session, graded the next morning, feedback on the open list; comparison only | `india/registrations/claude_compare_v1.md`, the India morning review's step 3d |
| The 15 pre-live tests (flags 254-267) | **yes, all before going live**, starting now; go-live checklist item 8 | `india/registrations/prelive_tests_v1.md`, `pass_marks_v1.md` |
| T10's sealed purpose (flag 268) | **yes**: the live paper days' Nifty and Bank Nifty opens and closes, for the yardstick only; no rule scored or changed; every read logged | built with T10; a pinned file it needs goes through the repair door with these words |
| Live options money and cap (flag 269) | **Rs 75,000 of options money, cap at half (Rs 37,500 a 1-lot premium)**, the recommendation he said yes to; at most one options position overnight stays. Read from "cap it at 75,000" with "yes to all your recommendations"; he confirms the figures in his written yes on the live day (Rule A) | `pass_marks_v1.md` go-live item 6 |

Later the same day, to the readiness plan (`india/registrations/golive_plan_v1.md`) and its two questions: "Yes , let's sort this once for all. So that everything is sorted and organised in a way that helps us".

| Item | Decision | Where |
|---|---|---|
| The readiness plan v1 (six questions, four tracks, one order) | **yes**; the open list's India and shared items sorted into it (before go-live with a day, after go-live, or joined to the test that covers them) | `golive_plan_v1.md` sections 5-6 |
| Live in two steps (flag 277) | **yes**: options first (1 lot, the paper line beside it); stocks one week later; each with its own first-week read | `pass_marks_v1.md` go-live items 6-7 |
| India once in the audits (flag 278) | **yes**: India's answers are graded by the 29 Dec random audit (flag 275); the 10 Dec outside grading (flag 90) is crypto only | the open list |
| The daily readiness run | **yes**: one scheduled run a day, 08:37 Toronto, works the plan's order until the go-live read, then turns itself off | the scheduled task "Ananta India readiness run" |

And to the news study: "Your reasoning is good, let's proceed and complete it ... we are treating the study as, that is the thing we are doing, right?"

| Item | Decision | Where |
|---|---|---|
| NC1, after news, does a confirmed move continue or fade? | **a study only**: what it finds is Ananta's knowledge for explaining moves; noted, not used in any paper rule; a rule from it would need its own forward test against random and his yes | `india/registrations/nc1_v1.json`, `nc1_results_v1.md`; the morning review's "movers and their news" line (`india/movernews.py`) |

### Decisions of 26-29 Nov

Madhav, in chat. On 26 Nov at 22:22: "Yes, let's set it up" (the stock side). On 27 Nov at 22:52: "Yes to all of it" (ON1). On 29 Nov at 17:06: "Yes to all the recommendations" (after HS1). On 29 Nov at 18:12: "Yes, let's get it fixed" (the exam regression).

| Item | Decision | Where |
|---|---|---|
| The managed book's twins and the grade in two parts (flags 290, 291) | **yes**: reporting only, the cut rule unchanged | records `india/managedtwins.py`, `india/gradesplit.py` |
| HS1, the holdings study (flag 292) | **yes**, run 29 Nov: nothing passed; the grade has no edge; no stock ranker beat the index fund | `india/registrations/hs1_v1.md`, `hs1_results_v1.md` |
| A cut's money to the index fund, and no cut on the grade alone (flag 342) | **yes, through the repair door**: managed-v4, built outside the session window with its pin history | the open list (flag 342), `india/paper_config.json` once built |
| The results-reaction forward paper line (flag 343) | **yes**: its own shadow line, pre-registered before any forward look, never inside the managed book; not in G02 | the open list (flag 343) |
| ON1, the overnight study, with spreads and sizing (flag 309) | **yes**: history only, frozen 28 Nov; passing rows become research drafts for his Sunday yes; the sizing table only after the go-live read | `india/registrations/on1_v1.md` |
| RX1 as a filter (flag 323) | **not now**: read again at 40 sessions (about 28 Dec) | the open list |
| The Ask fix for the 28 Nov exam fail (flag 344) | **landed midweek, Mon 30 Nov**, not waiting for Saturday, for this one fix only. One India service restart outside the session window, and one extra exam run under US$3 to read D32. The Saturday rule for the Ask's code stays for every other change | app jarvis-4 d6bb146 (india-ask-batch 0a26516) |

### Decisions of 2 Dec

Madhav, in chat on 2 Dec: "Yes to all" (to the two live-path rule questions of the outside review, flag 381).

| Item | Decision | Where |
|---|---|---|
| The kill switch and exits (flags 371, 381) | **yes**: while the kill switch is on, a LIMIT sell of no more than the units Zerodha shows held may pass; nothing else; LIVE_ORDERS off still refuses all | records live-path `india/live/switches.py`, `india/orders.py` |
| The Rs 37,500 cap's price (flags 376, 381) | **yes**: the cap, the Rs 75,000 money and the margin check read the 1-lot premium at the limit price sent, not the quote | records live-path `india/orders.py` (`enter`) |

### Decision of 4 Dec: crypto frozen

Madhav, 4 Dec 15:24: "completely turn off crypto - freeze it and let's get back to it after India is live and settled. Complete focus and usage can be achieved." Crypto is frozen (app `docs/knowledge/crypto_hold.json`, `"frozen": true`; app `docs/LOCK.md`): no paid crypto work, briefs or notes, its ten background jobs stopped. Nothing in India changes; India's checks, backups and the records commit run as before. Only Madhav lifts it, after India is live and settled (flag 408).

### Decision of 12 Dec: the capital plan

Madhav, Sat 12 Dec ~20:16 Toronto: the Rs 1 lakh of stocks in his Zerodha account becomes cash for Ananta's live options test: "It's not about earning money. It's about enhancing Ananta ... one great chance for me to use that money ... doing the real things, testing the real things." Then ~20:25, on Claude's suggestion: "Liked your suggestion, review again and lock this."

| Item | Decision | Where |
|---|---|---|
| Purpose | The first live step is a **learning test of the plumbing with accepted-risk money, not a profit bet**: judged first on whether live matches paper (fills, stops, costs, alerts). The live-ready read still sets after how many live trades the cost rule judges it | flag 400 |
| Budget | **Rs 1,00,000 in all, hard.** No money is added from outside it | this section |
| Split | **Rs 75,000 sleeve** (route B unchanged: Bank Nifty, 1 lot, the Rs 37,500 cap, the 40% high-water stop, the second-entry rule) and **Rs 25,000 reserve kept in the bank, outside Zerodha**, so the live code can never trade it | flags 401, 461 |
| Review | A written review after **every 10 live trades** (the weekly loss review writes it) | flag 461 |
| Refill | **Once, by decision, never automatic:** only after a written review shows the losses came from ordinary ups and downs with the system working as designed, not from a bug, a bad fill or a broken stop; recorded through the change door with Madhav's written yes; route B's high-water mark starts again from the new sleeve | flag 461 |
| Whole-test stop | When what is left of the Rs 1,00,000 falls to **Rs 40,000**, live options go back to paper and the losses are studied before anything else | flag 461 |
| The stocks | Sold by Madhav himself in early January, after the live-ready read, a few trading days before the live day; each holding's tax checked first (over 12 months: long-term, 12.5% above the Rs 1.25 lakh yearly exemption; 12 months or less: short-term, 20%) | flag 462 |
| Live stocks step | With all the money in the options test, the live stocks step (277) **waits until the options test is settled**; it has no money of its own until Madhav decides | flag 277 |
| Bigger bets on a "great setup" | **No bigger bets in the first live test** (1 lot, the Rs 37,500 cap). A setup earns size only through **CV1, the conviction log** (Madhav ~21:45: "Yes please and add yourself as one of the grader as well"; `india/registrations/conviction_v1.md`, registered 3a02f502 before any score): Claude scores from Tue 15 Dec, Ananta and Madhav after the scope freeze lifts; read at 30 sessions; a confirmed pass earns only a proposal through the change door | flags 463, 464 |

### Decisions of 13 Dec

Madhav, Sun 13 Dec ~10:25 Toronto, in chat: "Yes to all recommendations. Make sure to give me detailed steps for what I have to do from my end." Then, asked about managed-v4's two open points: "Always the index fund", "Hold through", "REDUCE and TRIM".

| Item | Decision | Where |
|---|---|---|
| The three abilities tests | All three FAIL (365, 345, 413): nothing is adopted; the options line and the live rules stay as they are | flag 414 |
| The cap at the limit price | Keep the Rs 37,500 cap, read at the order's limit price; choose the live day in the second half of a monthly contract (for January, from about 12 Jan) | flag 423 |
| The options line's pin | sp1_playbook renewed to the managed book's 60-session judgement, as the other pins (`lock_door.py renew`; nothing pinned changed, the record not split) | flag 425 |
| A stale surveillance list | After two NSE refusals, a list at most one session old is kept, marked stale and named in the morning review, and the night counts clean; older still fails | flag 427 |
| managed-v4 | A cut's rupees buy the Nifty index fund whatever the trend, held through (no stop; the parked-cash rule sells only parked units); a TRIM needs the weakness signal like a REDUCE. The record is split at 13 Dec (the first v4 plan is for Tue 15); the 60-session clock is not restarted, as at v2 and v3 (Madhav's choice when asked, 13 Dec: "Keep the clock"; v4's part is read on its own at the late-January judgement) | flag 342 |
| The 09:09 heavy-stock read | Display only: its prices come from the 09:14 read, for the phone note and the Ask; nothing traded reads it. Lands Sat 19 Dec with the screen fixes; no record split | flag 152 |

### Decision of 15 Dec: an option expiring that day is never held overnight

Madhav, Tue 15 Dec ~17:34 Toronto, in chat: "Yes to all your recommendations" (to the two ways to lighten Thursday, found by the quick review of 15 Dec).

| Item | Decision | Where |
|---|---|---|
| An option that expires that day, held overnight (flag 450) | **yes**: the live code itself refuses it, as a rule of its own, not only through the paper line's contract choice; built switched off on Thu 17 with its own test, then the back-run and the rehearsal again | records live-path |
| The capital plan's rules in the live code (flag 461) | built **Wed 16** instead of Thu 17, to lighten Thursday; nothing else changes | the open list |

### Decisions of 20 Dec: the check on 10 January, and the money stops

Madhav, Sun 20 Dec 2026. In the app, 08:59 Toronto: yes to flag 238 with its advice. In chat, ~10:05: "Set the date jan 10 . Lock it . Do what all needed for us to get ready for Indian market this time without fail." Then, asked about flag 511: "Yes, stops on"; and about the sync fixes: "Today, once tested".

| Item | Decision | Where |
|---|---|---|
| The live-ready check | **Locked for Sun 10 Jan 2027** (no session that day). No live date before it. A live day can follow from about Thu 14 Jan, if every line is met, with his written yes on that day (Rule A) | flags 238, 400 |
| The money stops | **On before the first live options order**: the 40% stop, the no-second-entry stop and the Rs 40,000 stop. The live day's steps are corrected, and the live code refuses a buy while they are off | flag 511; `live_path_design_v1.md` part 7 |
| The cost rule | Judges the line at **30 live trades**: total after costs below zero, or behind "always buy" on the same trades, and it goes back to paper. At 10 and 20 the review asks only whether live matched paper | flag 400; `live_running_v1.md` |
| Five clean days | Going live waits for **five clean days in a row** of the morning note and Ananta's answers, counted from Mon 21 Dec; a slip starts the count again | flag 444 |
| Two test limits, accepted in writing | **T7:** the answer checker cannot see a wrong meaning; the weekly exam and replay do. **T12:** decisions up to 75 seconds late against a mark of 60; the trading limit stays 180 | `prelive/rerun_T2_T7_T12_2026-12-19.md` |
| The stocks | Sold **only after the check of 10 Jan says ready** (12 Dec said early January) | flag 462 |
| Who the phone notes reach | **Only Madhav's iPhone 17 Pro rings** ("No other phone needs it ... Remaining people only get to see when they open the app") | flag 525 |
| The pattern book | A finding closes only when its case is fixed, the same pattern was looked for everywhere, and the morning hunt would catch the next one | flag 521; `patterns_v1.json` |

### Decisions of 21 Dec: the two-day look

Madhav, Mon 21 Dec 2026, in chat, to the two-day look (project doc `claude/review-2026-12-21-two-day-look.md`): "Yes to all your recommendations. Let's finish this setup in completeness", then "When you add your recommendations, make sure to check for dependencies and" (read as: and clashes).

| Item | Decision | Where |
|---|---|---|
| The scope freeze (flag 435) | **confirmed, with no more exceptions** until the first live step: only fixes of findings, the dated reads and the plan's before-live items land. The LifeSci-AI watch of 20 Dec (his own yes) was the last exception; it runs as built and gets nothing new | the live-ready plan's "decided" list |
| The scorecards (flag 530) | **a score stands corrected when Zerodha revises the close behind it**: a revision row, never an edit (the forecast ledger stays one hash chain); every reader takes the standing score; the evening run re-reads the closes each night, and the morning hunt says when it did not (P1:scores). 21 Dec: 30 forecast and 29 daily-call scores corrected; 18 Dec's three forecasts were wrong, not right | `india/forecast.py`, `india/dailycall.py`, `scripts/pattern_check.py` |
| The revised close in what Ananta shows and says (flag 531) | **the decided close stays in the record** (the money split reads the trend numbers made from it) and the close as Zerodha gives it now is carried beside it; the brief says it now, the app, the Ask and Claude's connector from Sat 26 Dec; the exam's close question takes either figure (pin `india_exam`, through the repair door: no decision changes) | `india/readmodel.py`; app branch `close-final-1226` |
| The practice nights (flag 522) | **Madhav's 10 minutes move to Wed 23 Dec before 19:30 Toronto**, if the runner's dry mode has passed its tests by noon: eleven dry sessions from Thu 24 Dec to Fri 8 Jan, one spare. If not, Sun 27 Dec as before, with no spare | the plan, the open list |
| A second look at the order code (flag 532) | **Sat 9 Jan:** someone who did not build it reads every change to the live path made after the review of Wed 30 Dec (514), against Rule A | the plan |
| The morning review's shell | when no folder is linked to its session, the Mac's Desktop Commander, under the same rules | the scheduled task's text; `india/registrations/scheduled_tasks_v1.json` |

### Decisions of 21 Dec, afternoon: what Ananta decides with, and the order after the first live step

Madhav, Mon 21 Dec 2026, in chat, to the review of a web article on Claude models (project doc `claude/research-2026-12-21-claude-news-and-better-decisions.md`): "Yes to all your recommendations, let's add them right away while making sure of integration and compatibility. Look out for dependencies and other possible patterns of errors we might encounter." In the app, 16:08 Toronto: yes to flag 534.

| Item | Decision | Where |
|---|---|---|
| The options line's model (flag 534) | **the 2026 model stays through the whole first live options test** (the read at 30 live trades); the 2027 refit is built after the first live step and runs on paper beside it, deciding nothing; a switch only through the change door. The decision has an end, 31 Mar 2027, and the morning hunt says so when it runs out | `patterns_v1.json` (decided); `live_running_v1.md`; the plan |
| The order of work after the first live step | **the refit (534), then a call and a put together on days likely to be big (470), then the reaction to results (343), then reversals only in falling, fearful markets (455), and selling options on quiet days last (415).** One at a time, none in the week of the Budget and the RBI (1 to 5 Feb), each written down first, tested against random and "always buy", then paper, then his yes | `liveready_plan_v1.json` (after_first_live_step, needs), read by `scripts/link_check.py` |
| The model that answers (flag 543) | **Claude Sonnet 5.5 stays until the check of 10 Jan**; after it, the newest Sonnet sits the same exam once, beside it | `patterns_v1.json` (decided) |
| The alarm for an empty Claude credit (flag 535) | asks the current small model, and says so when a model itself is refused; lands Sat 26 Dec | app branch `year-turn-1226` |
| A name used twice | the call-and-put study is **BD2**, not TS1 (the trailing-stop study of 26 Oct) | `bigday_results_v1.md` |

**Found the same afternoon:** the real Zerodha account could not have placed the first order: futures and options are switched off on it (539), and Zerodha takes a program's orders only from a registered address (537). Every requirement ever written is now on one page, `golive_requirements_v1.md`. His answers, in the app at 16:39 Toronto and in chat about 16:50:

| Item | Decision | Where |
|---|---|---|
| Whose account makes the first real trade (flags 536, 547) | **open.** 536 took the connected account for his own and asked about an NRO change (his no). In chat: "my plan was to start with my fathers account in this trail 1,00,000 and move to my account. If it is getting hard to start in my father account, with his consent sign if needed, We can change to my account in next few days ... Let's check all the best alternatives and possibilities here." So the connected account is **his father's** (as on 20 Oct; `I0_document.md` had it as his). The possibilities are compared on the requirements page; the choice is his (547) | `golive_requirements_v1.md` "Whose account"; `patterns_v1.json` (decided) |
| A fixed address for Ananta's orders (flag 537) | **yes: a small server in his name, about US$5 a month**, that only passes orders on; the home address is registered as the spare. Set up with him on Sun 27 Dec | `live_path_design_v1.md` part 9 |
| Who signs in on live days (flag 538) | waits for his answer | - |
| The exam's question of 31 December 2026 (flag 545) | it has an answer from 1 January; a day that is always ahead, through the repair door. Waits for his answer | `india_exam_v1.json` u_dec |

**What ends inside the first live weeks (found the same afternoon, on the open list):** every pin of this lock, with the managed book's 60-session judgement about Wed 27 Jan 2027 (548: he is asked by 22 Jan whether they stay on until the read at 30 live trades); that judgement itself and the twin's, about 19 Jan (549); eleven answered situations, on 27 Jan (546).

### Decisions of 21 Dec, evening: the root-cause review

Madhav, Mon 21 Dec 2026, about 20:30 Toronto, in chat, to the review of every problem since 30 October (project docs `claude/review-2026-12-21-where-ananta-gets-trapped.md` and `claude/plan-2026-12-21-one-question-one-place.md`): "Yes to all your recommendations, let's lock them and make it set and ready addressing all from all our findings".

| Item | Decision | Where |
|---|---|---|
| The evening's index close (flag 550) | **the closes are read again at 20:25 Toronto (06:55 IST)**, first step of the evening Zerodha job, before the stock book (21:30) and the note (22:00). That reading was removed on 3 Nov as a duplicate; since then every reader had the day's last trade, wrong on 14 of 36 evenings. No paper rule changes: from the evening it starts (Tue 22 Dec) the paper books read the official close instead of the first one, and the record says so here | `com.ananta.india.evening_zerodha`; section 2 |
| The morning note (flag 551) | **Ananta's own lines are the note; no AI rewrites them**, from the note of Wed 23 Dec. The reviewer's own odds go on, for the forecast ledger | app `scripts/india_morningview.py` |
| The exam's answer key (flags 552, 545) | **tested on every saved answer since 30 Oct: right ones pass, wrong ones still fail.** Pass marks unchanged. The question about 31 December 2026 asks about the last trading day of next year, in both exams | pin `india_exam`, through the repair door |
| Cards in the app (flag 553) | **one question, one place, one answer:** settled in chat, never asked again; whole or not sent; its words never change; at most three open | app `jarvis/service/openlist.py`; project doc `claude/START-HERE-the-open-list.md` |
| How a decision reaches Ananta | one list, the live-ready plan's "decided", which Ananta reads live; each decision carries a label: **know it** (changes no trade), **obey it** (the code refuses to break it), **test it** (past years, then paper, then his written yes). A lesson from the market always takes the third | `liveready_plan_v1.json` |
| Before a live order (flag 540) | two more questions: is yesterday's close the official one, and is any decision of his about real money still open | `live_path_design_v1.md` part 9 |
| The practice storms (flag 556) | a night counts as good only if the record equals Zerodha's; the backup stop is put back whenever a lot could not be sold | the live path, switched off |
| The calendar (flag 554), the check before a change (flag 555) | Friday 25 December known everywhere, and a look ten days ahead every morning; the check runs in every folder Claude works in and names what a new file, job or branch still has to be told to | `scripts/pattern_check.py`; the shared git hooks |
| The pattern book (flag 557) | three kinds added (something new arrives, the wrong day, a wrong checker); **a fault seen a second time is traced to where it began** before anything is repaired | `patterns_v1.json` |

### Decisions of 22 Dec: the account and the rehearsal nights

Madhav in chat, Tue 22 Dec 2026: "My father account , I will be doing the login daily .", then "will make sure my Dad does the login for us daily until we switch to my account . He will do the login and he will give permission and sign to let Ananta operate ." And: Madhav in chat, Tue 22 Dec 2026: "Why can't we get it done now", then "yes to that . Please add that to my mac".

| Item | Decision | Where |
|---|---|---|
| The account for the first real trade (flag 547) | **his father's account** (a resident one), until they move to Madhav's own | `golive_requirements_v1.md` row 11; `patterns_v1.json` decided |
| Who signs in on live days (flag 538) | **his father, by hand, each trading morning in India**; Ananta's automatic sign-in stops on live days | row 16 |
| What it needs first (flag 560) | Zerodha's yes in writing to Ananta trading on that account, his father's signed consent on file, SEBI's family rule (a dependent parent); by Fri 8 Jan | row 24 |
| The road for his sign-in (flag 561, found the same day) | the Kite sign-in pages answer only a browser on the Mac; a link for his phone whose return reaches Ananta safely, only his account, switched off with its storms, by Tue 29 Dec | row 25; `live_path_design_v1.md` part 9 |
| The rehearsal nights (flag 522) | the nightly rehearsal job installed on 22 Dec: twelve nights from Wed 23 Dec to Fri 8 Jan, ten needed; nothing is sent to Zerodha | `prelive/rehearsal_job_522.md` |

### Decisions of 22 Dec, evening: one rule for several chats, and a second Claude before Saturday

Madhav in chat, Tue 22 Dec 2026, 19:09: "It's to all of them" (yes to all), and "It should not affect the things I am doing in the other chat, right? ... we will be encountering those issues in the future, so we have to take care of them now whatever way possible with all the data we have." 19:11: "That should be one rule to check going forward".

| Item | Decision | Where |
|---|---|---|
| Several chats at work (flag 555) | **one rule: before a chat changes anything, it looks whether another chat's work hangs on it; if so, it stops and says so** | project doc START-HERE, "One job, one chat"; the look is `~/ananta_runs/look_first.py` until 555 builds it into the checks |
| Saturday's jobs (flag 565) | **a second Claude, which built none of them, tries to break them together on Fri 25 Dec; only what it passes goes in on Sat 26 Dec** | `liveready_plan_v1.json`; its own scheduled task and card; the result in `prelive/second_claude_2026-12-25.md` |

### Decisions of 23 Dec: nothing found is left, and who takes the call

Madhav in chat, Wed 23 Dec 2026, 07:45 Toronto: "Yes , let's do that . I have added to project instructions. Let's do a complete job. If we analyze something, found something that needs attention. Do not leave it unattended. We have some things left like that . It should not repeat again, we are entering a market where every mistake can turn out to be disastrous effects, so let's take them seriously." At 08:11: "It should be dealt in such a way , where nothing gets effected, but the job is also done , contacts you when needed , me through notifications, someone to take a call in case of conflicts, how to set that up to Claude, so Claude can take decisions in that scenario which are aligned with Ananta's goal ."

| Item | Decision | Where |
|---|---|---|
| What is found (flags 555, 557, 568) | **whatever is found ends the same day in one of four places:** repaired, with its proof; on the open list, with a day and its kind; decided against, with the reason; or put to Madhav. Every morning Ananta's own alarms are read, and one that no item names is said | `patterns_v1.json` (nothing_found_is_left), `scripts/pattern_check.py`; project doc START-HERE |
| The book of repeated mistakes | one book, asked before every change (at most three questions) and counted from the list by itself; Ananta's own answers and the app read it after the first live trade (flag 154) | `patterns_v1.json`, `scripts/look_first.py`, `scripts/commit_check.py` |
| Two things collide | **the chat that meets the conflict takes the call**, by six lines in a fixed order, writes it down with the way back and tells him in one line. Real money, the locked rules and marks, the live day, accounts, spending, his family and whatever cannot be undone stay his | `who_decides_v1.md`; app `jarvis/service/openlist.py`, rule 11 |
| A look every evening (flag 574) | **yes, Sunday to Thursday at 18:20 Toronto** (Madhav in chat, 09:01: "yes to Want me to set up that evening run on your Mac, Sunday to Thursday, allowed to settle collisions by these rules and make small tested repairs?"). Never money, Zerodha, a paper rule, the exam, the Ask, the live code or a restart; everything in by 19:45 | scheduled task "Ananta India: evening look"; `scheduled_tasks_v1.json` |
| Claude sits in on live nights (flag 575) | **one trial night first, Mon 4 Jan, on the rehearsal** (Madhav in chat, 09:49: "yes to Want me to set up one trial night on Monday 4 January, during that night's rehearsal, with Claude only reading on your Mac and messaging you if something is wrong"). Whether it sits in on the live nights is decided with the live-day sheet (400) | scheduled task "Ananta India: Claude sits in, trial night"; the look and its tests in `~/ananta_runs/sit_in/` |

### Decision of 24 Dec: a pause after 20 live trades

Madhav in chat, Thu 24 Dec 2026, 18:16 Toronto. He was asked whether live buying should stop after the first ten trades until he says yes again: "I like your suggestion, let’s put the pause after 20 trades with a reminder after 15th trade , So we can discuss about it here as well."

| Item | Decision | Where |
|---|---|---|
| The pause (flag 590) | **After the 20th live trade Ananta makes no new live buy until Madhav says yes again.** Counted in live buys, an open one included. What is held is watched and sold as always, and the paper line runs on | the live path, switched off, with its test, by Tue 29 Dec; `golive_requirements_v1.md` row 29 |
| The reminder | **After the 15th live trade is closed: one note on his phone,** and Claude lays the fifteen trades beside paper in the chat, so the talk comes before the pause | `live_running_v1.md` |
| His new yes | In his own words, through the change door, as the refill's. It says up to which trade it holds; when he names none, it is the next 20, with the reminder five trades before (Claude's reading, the stricter one; his to change) | flag 590 |
| What stays as it was | The written review after every ten live trades (12 Dec) is still written; it stops nothing by itself, since he was offered a pause at ten and chose twenty. The money stops (40% under the high, Rs 40,000 left, no second entry after a bad first) and the read at 30 live trades stop live buying on their own, also before the 20th | "Decision of 12 Dec"; "Decisions of 20 Dec" |

### Decision of 24 Dec, evening: what Ananta is for

Madhav in chat, Thu 24 Dec 2026, 19:09 Toronto: "Yes to Ananta's written goal is also from 13 November and still has the old 60-session rule in it. I'd replace it with this:", and then these words, put to him the same evening:

> Ananta looks after our family's money in the Indian market with care. It knows what we hold and what could hurt it, trades only by written rules, and explains every call in words my father and I can follow. It is judged by right decisions, not by profit. Real money comes one step at a time, each with my yes.

| Item | Decision | Where |
|---|---|---|
| What Ananta is for (flag 594) | **these words, in place of the lines of 13 Nov** (one job until spring, the portfolio on paper; no real money before 60 graded paper sessions) | its one home: the first of the "decided" lines in `liveready_plan_v1.json`, which Ananta reads live |
| What stays from 13 Nov | right calls, not profit; built for him and his father; every call graded on its sheet | project doc `claude/decision-2026-11-13-what-ananta-is-for.md` |
| When it is read again | with him, at the first quarterly round, Thu 1 Apr 2027 (Claude's proposal, so that it cannot outlive its reason unseen) | flag 503 |

## 9. After the window

Research that does not change a paper rule: the READY studies (C04, F07, I03, I04, I06, K01, EV5, EV6, EVC and the rest of the 52), the DEALS, FUNDS and TEACHER league traders, the shadow books with no history (futures, forex, commodities, results-day options; recording forward), the SP1 2027 refit (January), one voice across both markets (after each has stood alone), and live-readiness engineering built disabled in parallel (the order module behind leakcheck, broker-side stops, reconciliation, kill switch, drift alarm, cost profiles, per-account ledger, NAV units, the enforce switch) with a monthly India risk rehearsal, switch off.

**Parked drafts.** `PW-INDIA-DRAFTS`: the 10 learning-loop DRAFTs of 19-22 Oct (8 missed-movers patterns, 2 reference-traders patterns) were read on Oct 23 and parked (status PARKED in `missed_drafts.jsonl`, with the note): read together with the league once it has 20 sessions; a new paper rule needs a pre-registered test and Madhav's yes.

## 10. The end state Madhav opens

livetrading247.com → sign in → **Which Ananta?** → Crypto (locked 15 Oct, review 07:25, other traders 04:30, exam Sundays, day-60 14 Dec) or Indian market (locked about 1 Nov, review 07:45, league 22:30, exam Sundays, G02 about 5-8 Dec). Behind each: a frozen rulebook, a checker that proves every run, a gate read daily, a review that works the board, an app, Ask and voice that answer only from the record, a due list, and an after-the-window list. The only human work anywhere is the due list.
