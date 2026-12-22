"""13 Dec 2026, flag 427 (Madhav in chat, 13 Dec ~10:25 Toronto: 'Yes to all recommendations'; his yes of 7 Dec stands): after two NSE
refusals the surveillance step keeps the last list if it is at most one session old, marks it stale, and the night stays clean; the
morning review names it. Older than one session, or none on file, still fails the step. No network."""
import datetime as dt
import json
import zoneinfo

import pytest

from india import morning, surveil

TUE, MON, SUN, FRI = (dt.date(2026, 12, 15), dt.date(2026, 12, 14), dt.date(2026, 12, 13), dt.date(2026, 12, 11))


def _setup(tmp_path, monkeypatch, files, refuse=True):
    bronze = tmp_path / "bronze" / "surveillance"
    bronze.mkdir(parents=True)
    for d in files:
        for k in ("asm", "gsm"):
            (bronze / f"{d.isoformat()}_{k}.json").write_text(json.dumps({"x": {"data": [1, 2, 3]}}))
    monkeypatch.setattr(surveil.paths, "bronze", lambda name: tmp_path / "bronze" / name)
    monkeypatch.setattr(surveil.paths, "manifest_dir", lambda: tmp_path / "manifests")

    def get(u, *a, **k):
        if refuse:
            raise RuntimeError("HTTP 403")
        return {"x": {"data": [1]}}
    monkeypatch.setattr(surveil, "_get", get)
    return bronze


def test_a_fresh_list_is_written_and_nothing_is_stale(tmp_path, monkeypatch):
    bronze = _setup(tmp_path, monkeypatch, [MON], refuse=False)
    out = surveil.snapshot(TUE, holidays=set())
    assert out == {"asm": 1, "gsm": 1} and (bronze / "2026-12-15_asm.json").exists()
    assert json.loads((tmp_path / "manifests" / "surveillance_stale.json").read_text()) == {"date": "2026-12-15", "stale": {}}


def test_two_refusals_keep_a_list_one_session_old_marked_stale(tmp_path, monkeypatch):
    bronze = _setup(tmp_path, monkeypatch, [SUN, MON])
    out = surveil.snapshot(TUE, holidays=set())
    assert out["asm"] == 3 and out["gsm"] == 3 and "kept the ASM list of 2026-12-14" in out["stale"] and "refused twice" in out["stale"]
    assert not (bronze / "2026-12-15_asm.json").exists()               # no snapshot is invented for a day it was not taken
    st = json.loads((tmp_path / "manifests" / "surveillance_stale.json").read_text())
    assert set(st["stale"]) == {"asm", "gsm"} and st["date"] == "2026-12-15"


def test_on_a_monday_the_weekend_list_counts_as_one_session_old(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [SUN])
    assert "2026-12-13" in surveil.snapshot(MON, holidays=set())["stale"]


def test_older_than_one_session_or_none_on_file_still_fails(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [FRI, SUN])                           # Tue's floor is Mon 14: Sun's list is older than that
    with pytest.raises(RuntimeError, match="403"):
        surveil.snapshot(TUE, holidays=set())


def test_no_list_at_all_still_fails(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [])
    with pytest.raises(RuntimeError, match="403"):
        surveil.snapshot(TUE, holidays=set())


def test_a_holiday_moves_the_floor_back(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, [FRI])
    assert "2026-12-11" in surveil.snapshot(TUE, holidays={MON})["stale"]   # Mon a holiday: Fri is the session before Tue


def test_the_morning_review_names_a_stale_list_and_counts_the_night_clean(tmp_path):
    tor = zoneinfo.ZoneInfo("America/Toronto")
    due = dt.datetime(2026, 12, 15, 2, 30, tzinfo=tor)
    blk = {"window": "a..b", "seconds": 9, "surveillance": [{"asm": 3, "gsm": 3, "stale": "NSE refused twice (RuntimeError); kept the ASM list of 2026-12-14, at most one session old"}, {"rows": 6}]}
    lines = json.dumps(blk, indent=1).splitlines()
    ok, words = morning.proof(morning.PREFIX + "nightly", due, {"data": tmp_path, "hol": set(), "out_lines": lines})
    assert "STALE surveillance list" in words and "2026-12-14" in words and "FAILED" not in words
