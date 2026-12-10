"""10 Dec 2026, flag 437: the real-time dry run reads today's Indian date, never 'the last day with a decision'. The first real-time run of
10 Dec (09:17 IST) read 9 Dec because 10 Dec's D0 decision was not on file yet."""
import datetime as dt
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _m():
    spec = importlib.util.spec_from_file_location("live_dry_run_ist_under_test", ROOT / "scripts" / "live_dry_run.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_today_is_the_indian_date_across_the_toronto_evening():
    m = _m()
    # 22:47 Toronto on Wed 9 Dec (EST, UTC-5) is 03:47 UTC on 10 Dec, which is 09:17 IST on Thu 10 Dec
    assert m.today_ist(dt.datetime(2026, 12, 10, 3, 47, tzinfo=dt.timezone.utc)) == "2026-12-10"
    assert m.today_ist(dt.datetime(2026, 12, 9, 18, 29, tzinfo=dt.timezone.utc)) == "2026-12-09"     # 23:59 IST


def test_no_day_given_and_no_decision_yet_reads_today_and_says_so(tmp_path, monkeypatch):
    m = _m()
    sp1 = tmp_path / "paper" / "sp1"
    sp1.mkdir(parents=True)
    old = {"kind": "decision", "date": "2026-12-09", "index": "BANKNIFTY", "point": "D3", "decided_at": "2026-12-09T10:15:10+05:30",
           "choice": {"action": 5, "exit": "ORSTOP", "dir": -1}}
    (sp1 / "decisions.jsonl").write_text(json.dumps(old) + "\n")
    monkeypatch.setattr(m, "today_ist", lambda now=None: "2026-12-10")
    res = m.run(None, None, use_kite=False, data=tmp_path)
    assert res["day"] == "2026-12-10" and res["decisions"] == [] and "no options decision" in res["note"]
