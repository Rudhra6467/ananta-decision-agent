"""22 Dec 2026, flag 522: the rehearsal night's job (installed with Madhav's yes in chat that day) is kept on Indian time by the schedule check
and watched by the self-check, so a night that never started is seen. Found before the install: its own description said the schedule check
would move it in March, and neither check knew it."""
import datetime as dt
import json
from zoneinfo import ZoneInfo

from jarvis.india import schedule
from jarvis.service import runcheck, runcheck_parts

LABEL = "com.ananta.india.rehearsal"
TOR = ZoneInfo("America/Toronto")


def test_522_the_job_keeps_its_indian_time_on_session_days():
    times, days = schedule.TARGETS[LABEL]
    assert times == ["09:08"] and days == schedule.WEEKDAYS
    winter = schedule.wanted(LABEL, dt.date(2026, 12, 22))
    assert {(e["Hour"], e["Minute"]) for e in winter} == {(22, 38)}                  # EST: 09:08 IST is 22:38 the evening before
    assert {e["Weekday"] for e in winter} == {0, 1, 2, 3, 4}                         # Sun-Thu evenings in Toronto, Mon-Fri in India
    summer = schedule.wanted(LABEL, dt.date(2027, 3, 17))
    assert {(e["Hour"], e["Minute"]) for e in summer} == {(23, 38)}                  # EDT: one hour later on the Mac's clock


def test_522_the_self_check_names_a_session_with_no_rehearsal_file(tmp_path):
    part = next(p for p in runcheck_parts.PARTS if p["id"] == "india_rehearsal")
    assert part["area"] == "india" and part["cadence"]["tz"] == "Asia/Kolkata" and part["job"] == LABEL
    runs = tmp_path / "ananta_runs"
    runs.mkdir()
    night = tmp_path / "ananta_live" / "india_rehearsal" / "2026-12-23"
    night.mkdir(parents=True)
    (night / "rehearsal.json").write_text(json.dumps({"day": "2026-12-23", "running": True, "started_at": "2026-12-23T03:38:00+00:00",
                                                      "commit": "x" * 40, "nothing_sent_to_zerodha": True}, indent=1) + "\n")
    paths = {**runcheck.default_paths(), "runs": str(runs), "india": str(tmp_path / "india")}
    now = int(dt.datetime(2026, 12, 24, 8, 0, tzinfo=TOR).timestamp())            # Thu 24 Dec morning in Toronto
    res = runcheck.run(paths, now=now, parts=[part], hold={})
    w = res["windows"]["7d"]["by_part"]["india_rehearsal"]
    # Wed 23 (09:08 IST is 22:38 Toronto on Tue 22) has its file; Thu 24 (22:38 Toronto on Wed 23) has none
    assert w["expected"] == 2 and w["ok"] == 1 and w["missed"] >= 1
