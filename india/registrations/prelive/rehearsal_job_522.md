# The nightly rehearsal job (flag 522), written 22 Dec 2026, not installed

Madhav's step, about 10 minutes in chat with Claude: Wed 23 Dec before 19:30 Toronto if the rehearsal mode has passed its tests by noon (it did on 22 Dec, live-path, see below), else Sun 27 Dec. Nothing is installed before he says yes in that chat.

## What it does

Every session night it runs the real runner (india/live/runner.py) through one real Indian session, on the real clock, following the paper line's own decisions as they are written (paper/sp1/decisions.jsonl). Zerodha's side is a paper exchange in memory: it keeps the orders, positions, trades and stops the runner makes and fills them against the real market of that minute, read by GET through india/kite.py (the option's book, the index's minutes) and the margin calculator. **Nothing is ever sent to Zerodha**: the order road reaches only the paper exchange, and a guard refuses any send whose Kite is not one (tests/test_live_rehearsal_510.py, with a deliberate break).

The next morning the readiness run reads the night against the paper line, step by step (510). Ten clean nights are needed before the check of 10 January; eleven fit from Thu 24 Dec to Fri 8 Jan if the job starts on Wed 23.

## The job, exactly

File `~/Library/LaunchAgents/com.ananta.india.rehearsal.plist`:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key><string>com.ananta.india.rehearsal</string>
  <key>ProgramArguments</key>
  <array>
    <string>/Users/vamsie/ananta_venvs/lake/bin/python</string>
    <string>tests/rehearsal_night.py</string>
    <string>--out</string>
    <string>/Users/vamsie/ananta_live/india_rehearsal</string>
  </array>
  <key>WorkingDirectory</key><string>/Users/vamsie/code/ananta-records-live</string>
  <key>StartCalendarInterval</key>
  <array>
    <dict><key>Weekday</key><integer>0</integer><key>Hour</key><integer>22</integer><key>Minute</key><integer>38</integer></dict>
    <dict><key>Weekday</key><integer>1</integer><key>Hour</key><integer>22</integer><key>Minute</key><integer>38</integer></dict>
    <dict><key>Weekday</key><integer>2</integer><key>Hour</key><integer>22</integer><key>Minute</key><integer>38</integer></dict>
    <dict><key>Weekday</key><integer>3</integer><key>Hour</key><integer>22</integer><key>Minute</key><integer>38</integer></dict>
    <dict><key>Weekday</key><integer>4</integer><key>Hour</key><integer>22</integer><key>Minute</key><integer>38</integer></dict>
  </array>
  <key>StandardOutPath</key><string>/Users/vamsie/ananta_runs/rehearsal/run.log</string>
  <key>StandardErrorPath</key><string>/Users/vamsie/ananta_runs/rehearsal/run.err</string>
</dict>
</plist>
```

22:38 Toronto (EST) is 09:08 IST, Sunday to Thursday evenings, so Monday to Friday in India; the job itself skips an NSE holiday (india.morning.is_session) and ends at 15:35 IST, or the next morning after a next-open exit. The schedule check (com.ananta.india.schedulecheck) moves it with the other India jobs when Toronto's clock changes in March.

It runs from `~/code/ananta-records-live`, the worktree the real-time dry run already uses, moved to the live path's newest commit only outside 22:40-23:55 Toronto.

## In the chat, with Madhav's yes

1. `mkdir -p ~/ananta_runs/rehearsal ~/ananta_live/india_rehearsal`
2. Move the worktree to the live path's newest commit (outside 22:40-23:55): `git -C ~/code/ananta-records-live fetch -q origin && git -C ~/code/ananta-records-live checkout -q --detach origin/live-path`
3. Write the file above, then check it with `plutil -lint` and `plutil -p` (never `plutil -extract ... json` without `-o -`).
4. `launchctl bootstrap gui/$(id -u) ~/Library/LaunchAgents/com.ananta.india.rehearsal.plist`, then `launchctl list | grep rehearsal`.
5. Its card in scheduled_tasks_v1.json, the plan's day and the open list (522 closed by the job's first night's file, `~/ananta_live/india_rehearsal/<day>/rehearsal.json`).

## What a rehearsal cannot show

Zerodha's own answer to a real order (accepted, rejected, the registered address, flag 540): only the live day's first small order, placed and cancelled far below the market, shows it (design part 9). Each night has a paper exchange and a live folder of its own: a lot held to the next open stays with that night's process until the morning, while live, with one folder, would refuse a second runner until the first ends; the read says so when two nights overlap. The money stops' readers are stood in, as in the storm drives (they have their own tests, 511, 401, 461).
