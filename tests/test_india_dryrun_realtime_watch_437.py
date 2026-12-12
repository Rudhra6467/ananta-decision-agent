"""10 Dec 2026, flag 437: the live dry run's real-time job (installed with Madhav on 9 Dec, flag 424) is kept on Indian time by the
schedule check and watched by the self-check, so a missed run is seen."""
import datetime as dt
import json
from zoneinfo import ZoneInfo

from jarvis.india import schedule
from jarvis.service import runcheck, runcheck_parts

LABEL = "com.ananta.india.dryrun_realtime"
TOR = ZoneInfo("America/Toronto")


def test_the_job_keeps_its_indian_times_on_session_days():
    times, days = schedule.TARGETS[LABEL]
    assert times == ["09:17", "09:32", "09:47", "10:17"] and days == schedule.WEEKDAYS
    winter = schedule.wanted(LABEL, dt.date(2026, 12, 10))
    assert {(e["Hour"], e["Minute"]) for e in winter} == {(22, 47), (23, 2), (23, 17), (23, 47)}       # EST: 10.5 h behind India
    assert {e["Weekday"] for e in winter} == {0, 1, 2, 3, 4}                                           # Sun-Thu evenings in Toronto
    summer = schedule.wanted(LABEL, dt.date(2027, 3, 17))
    assert {(e["Hour"], e["Minute"]) for e in summer} == {(23, 47), (0, 2), (0, 17), (0, 47)}          # EDT: 9.5 h behind


def test_the_self_check_names_a_session_with_no_real_time_file(tmp_path):
    part = next(p for p in runcheck_parts.PARTS if p["id"] == "india_dryrun_realtime")
    assert part["area"] == "india" and part["cadence"]["tz"] == "Asia/Kolkata" and part["job"] == LABEL
    runs = tmp_path / "ananta_runs"
    runs.mkdir()
    folder = tmp_path / "ananta_live" / "india_dryrun" / "realtime"
    folder.mkdir(parents=True)
    (folder / "dryrun_2026-12-14.json").write_text(json.dumps({"day": "2026-12-14", "decisions": [], "nothing_sent": True, "pad": "x" * 80}))
    paths = {**runcheck.default_paths(), "runs": str(runs), "india": str(tmp_path / "india")}
    now = int(dt.datetime(2026, 12, 16, 8, 0, tzinfo=TOR).timestamp())            # after Tue 15 Dec's session in India
    res = runcheck.run(paths, now=now, parts=[{**part, "since": "2026-12-14"}], hold={})
    w = res["windows"]["7d"]["by_part"]["india_dryrun_realtime"]
    # Mon 14, Tue 15 and Wed 16 Dec (09:17 IST Wed is 22:47 Toronto Tue): only Mon 14 has its file
    assert w["expected"] == 3 and w["ok"] == 1 and w["missed"] >= 1
