# The 30-day rehearsal (flag 402), written Fri 11 Dec 2026, before its run on Wed 16 Dec (flag 403)

Madhav in chat, 4 Dec ~13:55 Toronto: "yes to all above and we will go with B". Then 5 Dec ~10:00: "Yes to all, make sure everything is integrated well, within the framework and workflow. Consistency should be maintained." The rehearsal reports each made-up day by type, so the line's shape shows plainly. **It tests behaviour and safety, never profit.**

**Code:** `scripts/rehearsal_30.py` on the live path (live-path branch, switched off; test `tests/test_rehearsal_30_402.py`; the never-reaches-orders test names it as the third allowed reader). Fixed seed 20261211.

## What runs

Thirty made-up Bank Nifty sessions, each a paper decision row as the paper line writes one (option priced by Black-76 off the made-up session), through the live path's own code exactly as a live day calls it, with a stand-in Zerodha in memory:

- the entry checks (`orders.dry_run`): Zerodha's positions, the rules (cap at the limit price, one overnight, the money), route B's stops, the exit route, the margin calculator; every request built and validated;
- the stop and delta an index-stop exit needs (flag 430), from the session's own minute bars;
- the Mac's minute watch of the index stop against the paper line's own stop rule on the same bars, and the GTT backstop's trigger;
- a next-open trade: whether the day crossed the paper line's intraday stop (flag 449);
- route B's second stop after a first trade marked over half its premium down, read as the entry path reads it (flag 431), and reconciliation that cannot read Zerodha (the kill switch must turn on). The rehearsal never sets `ENFORCE` (a test forbids any file but the switches' own from setting it); the case of Zerodha's trades unreadable, counted as a loss, is the flag 431 test's.

**Never sent, never live:** only the dry run is called; `LIVE_ORDERS` stays False (a test checks the script never sets it); each day has a fresh temporary live folder; no phone note. No market data is read, so the sealed years are never touched.

## The days and what each must show (written before the run)

| Type | Days | Must show |
|---|---|---|
| Trend up | 1-4 | the entry prepared; index stops set, watched and backstopped |
| Trend down (a big-day fall, past 1 ATR) | 5-8 | the same; day 5 a long next-open trade into the fall |
| Chop | 9-13 | the same |
| Gap up, gap down | 14-17 | the same |
| Crash (volatility 30%) | 18-19 | skipped by the Rs 37,500 cap (one lot costs Rs 45,000-55,000) |
| Expiry (the old month ends; the line holds the next) | 20-22 | the entry prepared; day 20 also asks the live path's own guard against an option expiring that day |
| Event (a 1.5% move at 14:00) | 23-24 | the entry prepared |
| Holiday | 25-26 | no decision; the live path is not called |
| Faults | 27-30 | positions unreadable: skip; margin calculator silent: skip; index bars missing: skip, the range stop never guessed; a first trade marked over half its premium down: no second entry; reconciliation that cannot read Zerodha turns the kill switch on |

Each check is PASS or FAIL against this; **WATCH** marks something to read that is not a broken rule. A scoreboard by type of day ends the report.

## Build check, 11 Dec (the harness itself, not the read)

`prelive/rehearsal_402_buildcheck_2026-12-11.json`: 66 PASS, 0 FAIL, 4 WATCH. What the build check already showed:

- **The minute watch reads each minute's close:** a stop touched only inside a minute (day 16) or a minute earlier (days 2, 6) is left to the GTT backstop or exits a few minutes after paper. For the read on Wed 16.
- **No guard of its own against an option expiring that day** (day 20): only the paper line's contract choice prevents it. Filed: flag 450 (Thu 17 Dec).
- The crash days are skipped by the cap, as written.

## The read, Wed 16 Dec (flag 403)

The same seed and the same days, run again on the live path of that day; each FAIL is its own item with a day before the live-ready read (Mon 21 Dec). "Did Ananta explain it right?" is asked of Ananta from the run's file.
