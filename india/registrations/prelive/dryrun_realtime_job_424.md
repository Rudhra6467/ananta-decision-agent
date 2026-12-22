# The dry run's real-time job (flag 424): ready for Madhav's sitting

Madhav said yes in the app (Mon 7 Dec, 6:06 pm Toronto) to adding it with him at the Macs, about 5 minutes after the off-Mac alarm (flag 412). The readiness run may not add a launchd job, so it is written here, tested by hand, and installed only with him.

## What it does

The same script as the morning-after form (`scripts/live_dry_run.py` on the live-path branch), run for the session in progress a minute after each decision point's fill bar: 09:17, 09:32, 09:47 and 10:17 IST. At that moment it reads the recorder's book of the minute and asks Zerodha (GET and the margin calculator only, through `india/kite.py`) what a real entry would meet: positions, the margin then, the cap at the limit price, the exit route. **Nothing is ever sent**: `orders.dry_run` never calls `send()`, and `LIVE_ORDERS` is False in code. The result goes to the dry-run folder (`~/ananta_live/india_dryrun/realtime/dryrun_<day>.json`, rewritten at each time), never the live folder; the morning readiness run copies the last one into `prelive/dryrun/` beside the morning-after file.

## The job (Toronto winter times; Sunday to Thursday evenings, the Indian Monday to Friday)

`~/Library/LaunchAgents/com.ananta.india.dryrun_realtime.plist`:

- ProgramArguments: `/Users/vamsie/ananta_venvs/lake/bin/python`, `scripts/live_dry_run.py`, `--out`, `/Users/vamsie/ananta_live/india_dryrun/realtime`
- WorkingDirectory: `/Users/vamsie/code/ananta-records-live` (the live-path worktree)
- StartCalendarInterval: Weekday 0-4 at 22:47, 23:02, 23:17 and 23:47 (= 09:17, 09:32, 09:47, 10:17 IST)
- StandardOutPath / StandardErrorPath: `~/ananta_runs/dryrun_realtime/run.log` and `run.err`

With it, in the same sitting: add `"com.ananta.india.dryrun_realtime": (["09:17", "09:32", "09:47", "10:17"], WEEKDAYS)` to `jarvis/india/schedule.TARGETS` so the schedule check keeps it on Indian time (the clock-change fix of flag 289 applies to it too), with a test, and a runcheck part (severity low) so a missed run is seen.

## Checked before the sitting (8 Dec)

- The script ran for 7 and 8 Dec (morning-after) with the Kite reads and wrote one line per decision: 8 Dec's Bank Nifty trade would be within the cap (Rs 37,006 at the limit), Nifty stays on paper. Nothing sent (`nothing_sent: true`).
- The live-path suite passes (1046, the known worktree-path test apart).

## If Madhav says no or not yet

The morning-after form carries on each morning (2 of 10 so far), and the dry run's read on Fri 18 Dec says what only the real-time form could see: Zerodha's own answer at 09:15 (the margin then, a 1-minute order's acceptance).
