"""22 Dec 2026 (flag 522, the nightly rehearsal job; flag 510's dry sessions): three blind spots found before the job was installed, each
with its case. A launchd job runs one process at a time: a night with a lot held to the next open used to poll on until 15:35 IST of the
next day, so the next night's 09:08 start would have been dropped. A night that died left nothing to read. Two starts of one night
would have shared one folder."""
import datetime as dt
import json

import rehearsal_night as R
from test_live_rehearsal_510 import IST, Clock, ReadOnlyZerodha, _decision, back  # noqa: F401  (back: the same autouse fixture)

DAY = "2026-12-22"


def _drive(tmp_path, decision, start=dt.time(9, 29), until=R.END, seen=None):
    c = Clock(dt.datetime.combine(dt.date.fromisoformat(DAY), start, tzinfo=IST))
    real = ReadOnlyZerodha(c)
    f = tmp_path / "decisions.jsonl"
    f.write_text("")
    real_sleep = c.sleep

    def sleep(s):
        real_sleep(s)
        if decision and c.now() >= dt.datetime.fromisoformat(decision["decided_at"]) and not f.read_text():
            f.write_text(json.dumps(decision) + "\n")
        p = R.REHEARSAL_ROOT / DAY / "rehearsal.json"
        if seen is not None and not seen and p.exists():
            seen.append(json.loads(p.read_text()))
    c.sleep = sleep
    return R.run(DAY, R.REHEARSAL_ROOT, real, clock=c, until=until, decisions_path=f, poll_s=5), c


def test_522_a_next_open_night_ends_after_its_exit_the_next_morning(tmp_path):
    res, c = _drive(tmp_path, _decision(exit_="NEXTOPEN"))
    end = c.now().astimezone(IST)
    assert end.date().isoformat() == "2026-12-23" and end.time() < dt.time(10, 0), end      # not 15:35 IST of the next day
    sells = [t for t in res["fills"] if t["transaction_type"] == "SELL"]
    assert len(sells) == 1 and sells[0]["fill_timestamp"].startswith("2026-12-23"), res["fills"]
    assert all(res["end"][k] for k in ("never_short", "one_lot_at_most", "no_lot_without_a_stop", "record_equals_paper_exchange")), res["end"]
    written = json.loads((R.REHEARSAL_ROOT / DAY / "rehearsal.json").read_text())
    assert written["running"] is False and written["nothing_sent_to_zerodha"]


def test_522_the_night_says_it_is_running_from_its_start(tmp_path):
    seen = []
    res, _ = _drive(tmp_path, None, start=dt.time(9, 5), until=dt.time(9, 20), seen=seen)
    assert seen and seen[0]["running"] is True and seen[0]["nothing_sent_to_zerodha"] and seen[0]["day"] == DAY, seen
    assert res["running"] is False


def test_522_a_second_start_of_the_same_night_is_refused(tmp_path):
    folder = R.REHEARSAL_ROOT / DAY
    with R.NightLock(folder) as held:
        assert held is not None
        res, _ = _drive(tmp_path, None, start=dt.time(9, 5), until=dt.time(9, 20))
    assert res == {"day": DAY, "refused": R.BUSY}
    assert not (folder / "rehearsal.json").exists()


def test_522_the_job_starts_the_night_in_its_own_session_and_returns_at_once(tmp_path, monkeypatch):
    calls = []

    class Popen:
        pid = 4242

        def __init__(self, args, **kw):
            calls.append((args, kw))
    monkeypatch.setattr(R.subprocess, "Popen", Popen)
    monkeypatch.setattr(R, "run", lambda *a, **k: (_ for _ in ()).throw(AssertionError("the job's own process ran the night")))
    out = str(tmp_path / "x")
    assert R.main(["--detach", "--day", "2026-12-23", "--out", out]) == 0
    (args, kw), = calls
    assert kw.get("start_new_session") is True and "--detach" not in args
    assert args[args.index("--day") + 1] == "2026-12-23" and args[args.index("--out") + 1] == out


def test_572_a_night_names_the_code_it_started_on_even_if_the_worktree_moves(tmp_path, monkeypatch):
    """23 Dec 2026 (flag 572): nights overlap, and the worktree may move between them; the night's file names the commit it started on."""
    calls = iter(["aaaa-the-start", "bbbb-moved-in-the-night"])
    monkeypatch.setattr(R, "_commit", lambda: next(calls, "cccc"))
    _drive(tmp_path, None, start=dt.time(9, 5), until=dt.time(9, 20))
    written = json.loads((R.REHEARSAL_ROOT / DAY / "rehearsal.json").read_text())
    assert written["commit"] == "aaaa-the-start"
