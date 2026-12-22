# The nightly rehearsal job (flag 522): installed Tue 22 Dec 2026, 16:43 Toronto

Madhav in chat, Tue 22 Dec 2026: "Why can't we get it done now", then "yes to that . Please add that to my mac". It was due as his 10-minute step on Wed 23 Dec; with his yes it went in a day early, so **twelve rehearsal nights fit, Wed 23 Dec to Fri 8 Jan, ten needed** before the check of 10 January (two spare). 522 closes by the first night's file, `~/ananta_live/india_rehearsal/2026-12-23/rehearsal.json`.

## What it does

Every session night it runs the real runner (india/live/runner.py) through one real Indian session, on the real clock, following the paper line's own decisions as they are written (paper/sp1/decisions.jsonl). Zerodha's side is a paper exchange in memory: it keeps the orders, positions, trades and stops the runner makes and fills them against the real market of that minute, read by GET through india/kite.py (the option's book, the index's minutes) and the margin calculator. **Nothing is ever sent to Zerodha**: the order road reaches only the paper exchange, and a guard refuses any send whose Kite is not one (tests/test_live_rehearsal_510.py, with a deliberate break).

The next morning the readiness run reads the night against the paper line, step by step (510).

## Found before the install, and fixed (live-path 32bf4e65 and 19d1e363; app branch rehearsal-checks-1222)

Read against how launchd and Kite really behave, before anything was installed. Each fix has its case as a test and a deliberate break that turned it red.

1. **The live path ran 27 November's copy of the shared India code.** It had branched from records then and had none of the 236 records commits since, so the rehearsal and the real-time dry run would have taken Tue 26 Jan 2027 for a session, and Fri 25 Dec too once NSE's list turns to 2027 (fixed in records on 2 and 19 Dec, flags 288, 501). Records merged into the live path, no conflict (32bf4e65); the join of part 7 merges the same code anyway.
2. **A night that holds a lot to the next open blocked the next night.** It polled on until 15:35 IST of the next day, and launchd runs one process per job, so the next night's 09:08 start would have been dropped (19 of 29 Bank Nifty decisions are next-open). Now a night ends once its own day has passed and its decisions are done, and the job starts each night with `--detach`, in a session of its own; one process per night (a lock in the night's folder).
3. **A Kite client kept past 6 am IST used the token it was made with**, so at 09:15 IST every read was refused and a new sign-in forced. It now takes a newer live token stored since, before each read and before a send (india/kite.py `fresh()`, india/orders.py `_http`). The leak check still reads "GET plus the margin calculator only". This also matters live (561: his father's sign-in by hand writes the same file).
4. **Neither check knew the job.** This page said the schedule check would move it in March; it did not know it, and the self-check would not have seen a night that never started. Now: the schedule check's TARGETS (09:08 IST, Mon-Fri in India) and the self-check's part `india_rehearsal` (app); the night's file says `"running": true` from its start; and the morning hunt names a night that died (scripts/pattern_check.py P6: still "running", and no process holds its lock).

The storm drives again on 19d1e363: 2,240 nights, 0 failed, counted strictly. A holiday night was run once by hand from the job's own folder, both ways (with and without `--detach`): "not a session", nothing sent; the two scratch folders were removed.

## The job, as installed

`~/Library/LaunchAgents/com.ananta.india.rehearsal.plist`, its times written from the schedule check's own TARGETS, checked with `plutil -lint` and `plutil -p`, loaded with `launchctl bootstrap gui/<uid>`:

- ProgramArguments: `~/ananta_venvs/lake/bin/python tests/rehearsal_night.py --detach --out ~/ananta_live/india_rehearsal`
- WorkingDirectory: `~/code/ananta-records-live` (the real-time dry run's worktree, moved to live-path 19d1e363 at 16:42, outside 22:40-23:55)
- StartCalendarInterval: Weekday 0 to 4 at 22:38 Toronto (09:08 IST, Monday to Friday in India); an NSE holiday is skipped by the night itself
- AbandonProcessGroup: true; logs `~/ananta_runs/rehearsal/run.log` and `run.err`

## What a rehearsal cannot show

Zerodha's own answer to a real order (accepted, rejected, the registered address, flag 540): only the live day's first small order, placed and cancelled far below the market, shows it (design part 9). Each night has a paper exchange and a live folder of its own: a lot held to the next open stays with that night's process until the morning, while live, with one folder, would refuse a second runner until the first ends; the read says so when two nights overlap. The money stops' readers are stood in, as in the storm drives (they have their own tests, 511, 401, 461). The rehearsal reads with the morning's automatic sign-in; the sign-in by hand on live days has its own road to build (561).
