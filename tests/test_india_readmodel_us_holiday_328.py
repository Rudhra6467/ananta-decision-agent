"""7 Dec 2026, flag 328: Fri 27 Nov's options plan row (written before flag 293's fix) marks the US close stale, though the US market was
shut on Thu 26 Nov for Thanksgiving; the read model repeated that mark. Its words now re-check it against the US holiday list, reading the
US date the plan used from the day's plan file; the hash-chained row is never changed. A genuinely stale US close stays marked."""
from __future__ import annotations

import json

from india import readmodel


def _setup(tmp_path, monkeypatch, day, us_date, plan_file=True):
    d = tmp_path / "paper" / "sp1"
    (d / "plans").mkdir(parents=True)
    rows = [{"kind": "plan", "date": day, "stale": {"us_qqq": True, "participant_oi": False, "cm_bhavcopy": False}},
            {"kind": "decision", "date": day, "index": "NIFTY", "point": "D0", "choice": {}}]
    (d / "decisions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    if plan_file:
        (d / "plans" / f"{day}.json").write_text(json.dumps({"overnight": {"NIFTY": {"us_qqq_date": us_date}}}))
    monkeypatch.setattr(readmodel.paths, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(readmodel, "_options_capital", lambda: 75000)


def test_the_thanksgiving_mark_is_not_repeated(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, "2026-11-27", "2026-11-25")
    s = readmodel.sp1("2026-11-27")
    assert s["inputs"]["marked"] is False and "US close" not in s["words"]
    raw = json.loads((tmp_path / "paper" / "sp1" / "decisions.jsonl").read_text().splitlines()[0])
    assert raw["stale"]["us_qqq"] is True                       # the recorded row is untouched


def test_a_really_stale_us_close_stays_marked(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, "2026-12-04", "2026-12-02")    # Thu 3 Dec was a US session: Wed's close is stale
    s = readmodel.sp1("2026-12-04")
    assert s["inputs"]["marked"] is True and "the US close (QQQ)" in s["words"]


def test_without_the_plan_file_the_mark_stays_as_recorded(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, "2026-11-27", "2026-11-25", plan_file=False)
    assert readmodel.sp1("2026-11-27")["inputs"]["marked"] is True
