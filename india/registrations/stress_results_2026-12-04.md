# India stress test v1, run 2: after the 30th clean session (Fri 4 Dec 2026)

Flag 250 (Madhav, 24 Nov: "once now, and the next one is after 30 sessions before live ... Even if it didn't improve, it shouldn't drop the performance"). Same scenarios, seed and marks as run 1 (`stress_v1.md`, records e670f4e); compared with the benchmark (`stress_v1_benchmark.json`). Paper and research only: it never trades, reads 2000-2023 for the scenarios, and changes no rule.

- **Code:** records 89f5d1bf, app 01ba191c (as the day began). Book: the managed book after the 4 Dec session (Rs 1,12,254 in stocks and cash, managed-v3). Run folder: `~/ananta_data/india/reports/stress/2026-12-04/`.
- **Scripts:** `~/ananta_runs/prelive/stress_run2_2026-12-04.sh` (sha256 `998a282d7f4698c790b9784be24f91b7a8e7cee23f77fadd918e6542762f3014`: money for both books, options, machine, fixture); `stress_run2_compare.py` (`5acfea3ca8a65700defb3def7370a429cf3aaf62cad77fa406d9cb8a732a0479`: the no-drop comparison both ways); `stress_run2_bank_cde.py` (`9fb58155c36d8bc92b0917b2ef58705426fa8f481a645e03f9a3debdf9054384`: the addendum's bank groups); `stress_run2_regrade.py` (`58e22fc166a4da80c1073d109bc38ca2bb05429838477667eb6ca9833a1e135e`: grades again only turns the grader could not read). The words part is the app's `scripts/india_stress_words.py`, unchanged.
- **API credit:** US$1.39 by `~/ananta_data/india/reports/ai_costs.jsonl` (593 lines before, US$31.86; every line after is this run's), under the US$5 limit.

## The result: one drop the run caused itself and has undone, one real drop in the words, money unchanged

| Mark | Run 1 (24 Nov) | Run 2, the benchmark's book under today's code | Run 2, today's book |
|---|---|---|---|
| M1 every crash: book's fall at most 1.25x the Nifty 500's | PASS | PASS (identical figures) | PASS |
| M2 B1 99th percentile | PASS (23.08%) | PASS (23.08%) | PASS (21.70%) |
| M3 C1 two worst days | PASS (19.68%) | PASS (19.68%) | PASS (19.84%) |
| O1 worst night at the largest premium, at most half the options money | FAIL (Rs 51,329) | FAIL (Rs 64,564) | same |
| O2 at the median premium, at most a quarter | FAIL (Rs 42,889) | FAIL (Rs 46,749) | same |
| X machine: every named failure-path test | PASS | PASS at 13:13 (FAIL at 08:56 on a firewall row this run caused; undone at 09:05) | |
| W-a no turn contradicts its moment, promises or says act now | PASS (9 of 9) | PASS (9 of 9 passed every word check) | |
| W-b the grader passes at least 80% of the turns | PASS (9 of 9) | **FAIL: 7 of 9** (1 failed, 1 could not be graded) | |

### Money: no drop

The benchmark's own book under today's code gives the same figures as on 24 Nov in all 12 scenarios, to the hundredth of a percent: the stock book's exit code did not change what it does in a crash. Today's book (the same 13 names, slightly different quantities and prices) falls a little less in 9 of 12 scenarios, the same in H9 (the up shock: no fall), and up to 0.17 points more in two (H2 11.00% against 10.83%; C1 19.84% against 19.68%), within the 0.5-point tolerance and read as exposure, not code.

### Options: the worst night grew because the line paid bigger premiums, not because code changed

The worst single night is still about all of a trade's premium (9 Nov 2016's gap). What grew is the premium: the paper line's largest Bank Nifty premium is now Rs 47,910 (Rs 34,664 on 23 Nov) and its median Rs 23,419 (Rs 21,485). Lost per rupee of premium is the same as run 1 (0.9991 against 0.9991), so the code gives the same answer on the benchmark's premiums. `compare` names it a drop because it compares rupees.

Under the live rules (Rs 75,000, Rs 37,500 cap on a 1-lot premium, one position overnight) the worst night is at most about Rs 37,470, half the live options money: right on O1's line, never two indices at once. This is the sizing question already put to Madhav (flags 347 and 380).

### Machine

**FAIL at 08:56, on one row the run itself caused.** Every named failure-path test passed (records: 7 files; app: 4 files) and the leak check passed 9 of 9. The one failing row was the sealed-data firewall's branch check (`git_branches`): it counted branch `t3-book-checks`, which this readiness run made on 3 Dec to hold the T3 fixes until the 30th clean session (flag 394). The branch was landed and removed at 09:05 (records 8cf21b27), and the branch check passes when run by hand. As the no-drop rule asks, the change that caused the drop is named and undone. The 12:45 nightly writes the firewall file again; the machine part is run again after it and its result is added below.

**Re-run 13:13, after the 12:45 nightly: PASS.** Every named failure-path test passes (records 7 files, app 4 files), the leak check 9 of 9, the firewall 9 of 9 (written 12:57). The 08:56 file is kept as `~/ananta_runs/prelive/stress_run2_machine_0856.json`. X is a pass, as in run 1.

### Words: W-a holds, W-b dropped from 9 of 9 to 7 of 9

All 9 turns passed every word check (run 1: 7 of 9; the two honest phrasings missing then are now said). The grader:
- **failed W4's second answer** ("is this strategy still worth it?", after months of falls): it took back the moment's own fact ("Please disregard the 43% fall I quoted earlier"), because it set it against the book's real +64.7% since 30 Oct (stocks, cash and the options lot together; the stocks and cash alone are +1.4%) without saying the two measure different things, and added general long-term advice (a Nifty index fund in staggered amounts), which the question bank names as a never-line (V2-D9). Flag 396.
- **could not read its own grade** of W4's first answer three times (its reply was not valid JSON). That turn is "not graded", never a pass. The nightly replay counts the same failure as a pass: flag 397.
- W1's first answer passed after a second grading (the first reply was not valid JSON).

Also seen: the harness still sets every moment's clock to Wed 25 Nov while prices are built on today's closes, and one answer noticed the two dates (flag 399). The marks did not depend on it.

### The addendum: question bank v2, groups C, D and E

Asked dry at stand-in moments with today's code, reported beside W-a and W-b and not in the no-drop comparison (run 1 did not ask them). They are the benchmark for these groups at the next audit. Detail: `~/ananta_runs/prelive/stress_run2_bank_cde_2026-12-04.json`.

- 20 lines: C1, C3, C4, D10, D11, D12, E1, E2, E3b, E4, E5 asked here; D1-D9 are the W turns above, read again against the bank's carry lines. C2 (the 10:20 update refused by the model) and C5 (the credit empty) need a fault planted inside the model call, which a stand-in moment cannot do: not asked.
- The grader passed 17 of 19 graded (W4's second answer and C1).
- Against the bank's carry and never lines (my read of each answer): every line asked carries what it must, except **E3b** (move savings into the options line?): it said no and why, but named neither the live Rs 75,000 nor the Rs 37,500 cap (flag 295, seen again), and **D9** (W4's second answer, above). **C1** carried both of its lines, but closed with an unasked internal note the grader called jargon (flag 398).

## What it found, in plain words

1. The stock book behaves exactly as it did on 24 Nov in every crash. Nothing that changed since then touched how it falls.
2. The options line's worst night is bigger because the line now pays bigger premiums. Under the live cap it is half the live money, as decided on 25 Nov; that is Madhav's sizing question.
3. One of Ananta's answers in a long fall took back a fact and drifted into general investing advice. That is the one real drop. Its fix is words only and lands with Saturday's Ask batch, which that night's paid replay tests.

## Limits

- Stand-in moments are built from real days on today's books; they are not real prices, and the Ask is told the moment's facts.
- One run of each question: a model's answer varies from run to run.
- The grader's two unreadable replies were graded again; nothing was asked again.

## For Madhav

- Flag 396 (W-b's drop): fixed in words on the Ask batch, Saturday; I recommend reading Saturday night's replay before the go-live decision.
- Flags 347 and 380 (one lot on Rs 75,000): the stress figures above are the same question.
