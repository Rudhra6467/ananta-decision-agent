# The off-Mac alarm (flag 337): the steps for Tue 8 Dec, with Madhav at both Macs

Prepared by the readiness run on Sat 5 Dec 2026. Pre-live T13 (29 Nov) found that every alert comes from the main Mac, so a sleeping or crashed Mac cannot say that a live position is unclosed (on 26 Nov it slept 08:39-10:41 IST, across 09:15). Madhav's yes in chat, 29 Nov.

## What is built (app branch `offmac-337`, not landed; tests pass)

- **The worker Mac (collector v1.2).** It already checks Ananta's public page every minute and sends a note after 10 minutes down. New: while the live path has marked a live position open (`~/ananta_worker/live.json`), it sends an **urgent** note (top priority) after **3 minutes** down, with the exact step, again every 15 minutes, and one note when the page answers again. No live position: the old 10-minute rule, unchanged. `~/ananta_worker/live-test` sends one urgent test note.
- **The main Mac (`jarvis/service/worker.py`, `mark_live`).** Writes `live.json` on the worker over SSH: open or closed, the time, and the step in words. No figure, no key, no account detail.
- **Tests:** `tests/test_offmac_alarm_337.py` (6) and the worker's own tests (11): 17 passed.
- **Worker check, 5 Dec 09:40 Toronto (read-only):** reachable, "outside alert on", collector v1.1.

## Still to build before the live day (readiness run, Mon 7 Dec)

The live path (records `live-path`, switched off) calls `mark_live(True, step)` when a live position opens and `mark_live(False)` when it closes, with a test. Land `offmac-337` on jarvis-4 with both suites.

## With Madhav, about 15 minutes, both Macs awake and on power (proposed: Tue 8 Dec, 10:00 Toronto; India is shut and no job runs then)

1. On the main Mac, in Terminal: `bash ~/code/ananta-agent-research/worker/install_worker.sh`. It copies collector v1.2 to the worker and restarts the worker's own collector. Expect the last line to end `live watch idle · v1.2 (2026-12-05)`.
2. `ssh ananta-worker ~/ananta_worker/live-test`. Your phone should show **"Ananta LIVE: alarm test"**. Say the time it arrived.
3. The drill. Claude marks a pretend live position open with the step "DRILL: nothing to close". Then switch the main Mac's Wi-Fi off for 4 minutes. After about 3 minutes the phone should show **"Ananta LIVE: the main Mac is down with a live position open"**. Switch Wi-Fi back on: **"Ananta is reachable again"** follows within about 2 minutes. Claude marks the drill closed. Say both arrival times.
4. Claude writes the result here (`prelive/offmac_alarm_337_<date>.md`) and reads T13's alert finding again.

**Pass:** the test note and both drill notes arrive, at top priority, within the stated minutes; the status line says `live watch idle` again afterwards.
