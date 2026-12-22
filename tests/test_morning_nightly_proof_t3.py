"""Pre-live T3 (28 Nov 2026), flag 316: the morning summary took the nightly's own log block ("every step ok") as its proof, so a log that
said ok with nothing behind it passed (F6: the firewall result was three days old). Now a step that writes its own file must have written
it during the run. And the paper books' own faults (313-315, 317, 318) reach the summary's "Lost or empty runs"."""
import datetime as dt
import json
import os

from india import morning

TOR = morning.TOR
DUE = dt.datetime(2026, 11, 28, 2, 30, tzinfo=TOR)
BLOCK = ["{", '  "window": "2026-11-20..2026-11-27",', '  "seconds": 1000,', '  "calendar": "ok",', '  "firewall": {"a": true},',
         '  "catalog": "ok"', "}"]


def _ctx(tmp_path):
    return {"data": tmp_path, "hol": set(), "out_lines": BLOCK}


def _touch(p, when):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("x")
    t = when.timestamp()
    os.utime(p, (t, t))


def test_each_steps_own_file_written_this_run_is_proof(tmp_path):
    _touch(tmp_path / "silver/calendar/calendar.parquet", DUE + dt.timedelta(minutes=1))
    _touch(tmp_path / "manifests/firewall.json", DUE + dt.timedelta(minutes=12))
    ok, words = morning.proof(morning.PREFIX + "nightly", DUE, _ctx(tmp_path))
    assert ok and "every step ok" in words and "written this run" in words


def test_f6_a_log_that_says_ok_with_an_old_file_is_named(tmp_path):
    _touch(tmp_path / "silver/calendar/calendar.parquet", DUE + dt.timedelta(minutes=1))
    _touch(tmp_path / "manifests/firewall.json", dt.datetime(2026, 11, 25, 2, 42, tzinfo=TOR))
    ok, words = morning.proof(morning.PREFIX + "nightly", DUE, _ctx(tmp_path))
    assert ok is False and "NO PROOF: firewall said ok but manifests/firewall.json is from 25 Nov 02:42" in words


def test_a_missing_file_is_named_and_a_step_not_run_is_not_asked(tmp_path):
    _touch(tmp_path / "manifests/firewall.json", DUE + dt.timedelta(minutes=12))
    ok, words = morning.proof(morning.PREFIX + "nightly", DUE, _ctx(tmp_path))      # r2_verify is not in the block: not asked
    assert ok is False and "calendar said ok but silver/calendar/calendar.parquet is missing" in words and "r2_verify" not in words


def test_the_books_faults_reach_lost_or_empty_runs(tmp_path):
    dec = tmp_path / "paper" / "decisions"
    dec.mkdir(parents=True)
    (dec / "2026-11-26.json").write_text("")
    assert morning.book_problems(tmp_path, set()) == ["paper books: empty or unreadable: decisions/2026-11-26.json (0 bytes)"]
    (dec / "2026-11-26.json").write_text(json.dumps({"rules": {}}))
    assert morning.book_problems(tmp_path, set()) == []
