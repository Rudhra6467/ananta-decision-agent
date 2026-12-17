# The 30-day rehearsal again, after 449, 450 and 480, Thu 17 Dec 2026

The same thirty made-up Bank Nifty sessions as the read of 16 Dec (`rehearsal_403_2026-12-16.md`, seed 20261211), run through the live path of 17 Dec (switched off; nothing sent, no market data read). Rows: `rehearsal_2026-12-17.json`.

What changed since 16 Dec (69 PASS, 0 FAIL, 1 WATCH):
- **450:** day 20's WATCH is now a rule, and PASS: the live code itself refuses to hold overnight a contract that expires that day ("skip: the option expires today and would be held overnight").
- **449:** each next-open day now reads the live path's own watch loop (`orders.watch`, on the stand-in's bars and a made-up clock) against SP1's same-day stop (to the close), and checks that its GTT backstop is built. The index-stop days read the same loop (they had read a stand-in of it). Every watched day stops in the same minute as paper, or neither stops.
- **480:** two made-up T1515 days, apart from the thirty registered ones as the capital checks are: prepared with a backstop under the entry price, and sold at 15:15, never before (paper has no stop on a time exit).
- **Honest limit:** none of the eight next-open days crossed its 1 ATR stop (day 5, "trend down", closed near its open), so the rehearsal shows the watch handing on at the close, not stopping. The stopping case is proved by the unit test's 200 made-up sessions (101 cross: the same minute as paper every time).

| Type of day | Days | PASS | FAIL | WATCH |
|---|---|---|---|---|
| trend up | 4 | 12 | 0 | 0 |
| trend down | 4 | 12 | 0 | 0 |
| chop | 5 | 15 | 0 | 0 |
| gap up | 2 | 6 | 0 | 0 |
| gap down | 2 | 6 | 0 | 0 |
| crash | 2 | 2 | 0 | 0 |
| expiry | 3 | 10 | 0 | 0 |
| event | 2 | 6 | 0 | 0 |
| holiday | 2 | 2 | 0 | 0 |
| fault | 4 | 7 | 0 | 0 |
| **all** | 30 | 78 | 0 | 0 |


**The capital plan's rules (flag 461):** 4 PASS, 0 FAIL

- PASS C1 the whole-test stop: back to paper at the first trade that leaves Rs 40,000 or less, not before: trade 8: Rs 45848.0 left before, Rs 38112.0 after
- PASS C2 the sleeve is read from Ananta's own record, never the Zerodha cash: sleeve Rs 59528.0
- PASS C3 the one refill: only after an ordinary review, with his written yes and the change door; the high starts again; no second: refused 4 times first; second: the one refill is already on file; there is no second; sleeve Rs 84528.0, high Rs 84528.0
- PASS C4 a review is due after every 10 closed live trades: due at 9, 10 and 20 trades: [None, 10, 20]

**The time exits (flag 480):** 4 PASS, 0 FAIL

- PASS T31 (trend up) a time exit is prepared with its backstop: dry run: nothing sent; would send ['entry', 'gtt', 'exit']; trigger 72.5 for an entry near 890.33
- PASS T31 (trend up) the watch sells at 15:15 and never before: minute 360: the time exit (T1515, minute 360)
- PASS T32 (trend down) a time exit is prepared with its backstop: dry run: nothing sent; would send ['entry', 'gtt', 'exit']; trigger 79.95 for an entry near 908.26
- PASS T32 (trend down) the watch sells at 15:15 and never before: minute 360: the time exit (T1515, minute 360)
