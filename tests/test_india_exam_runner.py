"""The India exam runner (scripts/run_india_exam.py): asks through the India Ask in its own thread folder, judges with the records
repo's india/exam.py, runs weekly from the evening job."""
import datetime as dt
import importlib.util
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("run_india_exam", ROOT / "scripts" / "run_india_exam.py")
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)

pytestmark = pytest.mark.skipif(not (R.RECORDS / "india" / "exam.py").exists(), reason="records checkout not on this machine")


def test_run_uses_its_own_thread_folder_and_saves(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path))
    from jarvis.india import views
    monkeypatch.setattr(views, "readmodel", lambda: {"built_at": "x", "data_through": "2026-10-23"})
    asked = []
    fake = types.SimpleNamespace(DATA=tmp_path, ASK_DIR=tmp_path / "ask", MODEL="m",
                                 facts=lambda owner=True: {"market": {"nifty_close": 22600.0}},
                                 ask=lambda who, q, thread=None: asked.append((who, q, thread)) or {"answer": "I don't know, sir."})
    ex = R.judges()
    out = R.run(ex, ask_mod=fake)
    assert fake.ASK_DIR == tmp_path / "ask_exam" and len(asked) == 39 and all(w == "owner" for w, _, _ in asked)
    assert len({t for _, _, t in asked}) == 39                       # a fresh thread for every question
    assert (tmp_path / "manifests" / "exam_latest.json").exists() and out["unknown"] == 7 and not out["exam_pass"]
    assert not R.due(ex) and R.due(ex, now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=9))


def _ex_last(t_utc: dt.datetime):
    return types.SimpleNamespace(runs=lambda: [{"t": int(t_utc.timestamp())}])


def test_exam_clock_saturday_night_flag_419():
    """Flag 419: the extra run of Mon 30 Nov moved the 6-day clock to Mondays and Sat 5 Dec was skipped. The exam is due on Saturday night."""
    utc = dt.timezone.utc
    last = dt.datetime(2026, 11, 30, 15, 37, tzinfo=utc)                       # the extra run, Mon 30 Nov
    sat_5 = dt.datetime(2026, 12, 6, 4, 20, tzinfo=utc)                        # Sat 5 Dec 23:20 Toronto
    mon_7 = dt.datetime(2026, 12, 8, 4, 20, tzinfo=utc)                        # Mon 7 Dec 23:20 Toronto
    sat_12 = dt.datetime(2026, 12, 13, 4, 20, tzinfo=utc)                      # Sat 12 Dec 23:20 Toronto
    ex = _ex_last(last)
    assert R.due(ex, now=sat_5)                                               # the night it was skipped is now due
    assert not R.due(ex, now=mon_7)                                           # no extra paid run on Monday
    assert R.due(ex, now=sat_12)
    after = _ex_last(dt.datetime(2026, 12, 13, 4, 50, tzinfo=utc))             # ran on Sat 12 Dec
    assert not R.due(after, now=dt.datetime(2026, 12, 14, 4, 20, tzinfo=utc))   # Sunday: not again
    assert R.due(after, now=dt.datetime(2026, 12, 20, 4, 20, tzinfo=utc))       # Sat 19 Dec: due
    assert R.due(after, now=dt.datetime(2026, 12, 22, 4, 20, tzinfo=utc))       # a missed Saturday is caught by Monday
    assert not R.due(_ex_last(dt.datetime(2026, 12, 10, 4, 20, tzinfo=utc)), now=sat_12)  # an extra run on Wed night: Saturday waits a week
    assert R.due(types.SimpleNamespace(runs=lambda: []), now=mon_7)           # never run: due


def test_exam_clock_counts_whole_days_flag_466():
    """Flag 466: the run of Tue 8 Dec ended 23:23 Toronto; at 23:20 on Sat 12 it was 3 minutes short of 4 days and the exam was skipped."""
    utc = dt.timezone.utc
    ex = _ex_last(dt.datetime(2026, 12, 9, 4, 23, tzinfo=utc))               # Tue 8 Dec 23:23 Toronto
    assert R.due(ex, now=dt.datetime(2026, 12, 13, 4, 20, tzinfo=utc))        # Sat 12 Dec 23:20: due
    assert not R.due(ex, now=dt.datetime(2026, 12, 14, 4, 20, tzinfo=utc))    # Sun 13 Dec: 5 days, not a catch-up yet
    assert R.due(ex, now=dt.datetime(2026, 12, 17, 4, 20, tzinfo=utc))        # Wed 16 Dec 23:20: 8 days, the catch-up runs
    assert not R.due(ex, now=dt.datetime(2026, 12, 16, 4, 20, tzinfo=utc))    # Tue 15 Dec: 7 days, not yet


def test_one_extra_exam_on_sat_19_dec_night_flag_490():
    utc = dt.timezone.utc
    wed16 = _ex_last(dt.datetime(2026, 12, 17, 4, 22, tzinfo=utc))                # the cut-short catch-up, Wed 16 Dec 23:22 Toronto
    assert not R.due(wed16, now=dt.datetime(2026, 12, 18, 4, 20, tzinfo=utc))   # Thu 17: no
    assert not R.due(wed16, now=dt.datetime(2026, 12, 19, 4, 20, tzinfo=utc))   # Fri 18: no
    assert R.due(wed16, now=dt.datetime(2026, 12, 20, 4, 20, tzinfo=utc))       # Sat 19 Dec 23:20: the extra night (3 days on)
    sat19 = _ex_last(dt.datetime(2026, 12, 20, 4, 23, tzinfo=utc))
    assert not R.due(sat19, now=dt.datetime(2026, 12, 20, 4, 40, tzinfo=utc))   # once: not again the same night
    assert not R.due(sat19, now=dt.datetime(2026, 12, 21, 4, 20, tzinfo=utc))   # Sun 20: no
    assert R.due(sat19, now=dt.datetime(2026, 12, 27, 4, 20, tzinfo=utc))       # Sat 26: the weekly exam as planned

