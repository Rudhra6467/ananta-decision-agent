"""Pre-live T3 (28 Nov 2026), flags 313, 314, 315, 317 and 318: the faults no check named, planted as T3 planted them, in a small copy of
the paper folder: an empty decision file, the options line's last row twice, a mark dated tomorrow, a session missing in the middle, and a
decision file on an NSE holiday. check_books names each by its path; a clean folder is quiet; it is not one of the checks that count
against the nightly's clean verdict (G02)."""
import datetime as dt
import json

import pytest

from india import integrity

NOW = dt.datetime(2026, 11, 28, 12, 0, tzinfo=dt.timezone.utc)
HOL = {dt.date(2026, 11, 24)}
DAYS = ["2026-11-18", "2026-11-19", "2026-11-20", "2026-11-23", "2026-11-25", "2026-11-26", "2026-11-27"]


@pytest.fixture
def paper(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path))
    p = tmp_path / "paper"
    (p / "decisions").mkdir(parents=True)
    (p / "sp1").mkdir()
    for d in DAYS:
        (p / "decisions" / f"{d}.json").write_text(json.dumps({"rules": {}, "data_through": d}))
        (p / "decisions" / f"{d}.universe.json").write_text(json.dumps({"rows": []}))
    (p / "state.json").write_text(json.dumps({"trades": {}}))
    (p / "marks.jsonl").write_text("".join(json.dumps({"at": f"{d}T02:30:12+00:00", "book": "exec"}) + "\n" for d in DAYS))
    rows = [{"kind": "trade", "index": "BANKNIFTY", "day": d, "logged_at": f"{d}T12:00:00+00:00"} for d in DAYS[-3:]]
    (p / "options_trades.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    (p / "sp1" / "outcomes.jsonl").write_text(
        json.dumps({"kind": "outcome", "date": "2026-11-26", "decision_hash": "h1", "note": "not defined"}) + "\n"
        + json.dumps({"kind": "outcome", "date": "2026-11-26", "decision_hash": "h1", "exit": "NEXTOPEN"}) + "\n")
    return p


def test_a_clean_folder_is_quiet_and_by_design_rows_are_not_repeats(paper):
    ok, words, found = integrity.check_books(now=NOW, hol=HOL)
    assert ok and "nothing to name" in words and not any(found.values())


def test_f2_an_empty_file_is_named_by_path_not_crashed_on(paper):
    (paper / "decisions" / "2026-11-26.json").write_text("")
    (paper / "sp1" / "book.json").write_text("{not json")
    ok, words, found = integrity.check_books(now=NOW, hol=HOL)
    assert not ok and "decisions/2026-11-26.json (0 bytes)" in found["empty_or_unreadable"]
    assert any(x.startswith("sp1/book.json (") for x in found["empty_or_unreadable"])


def test_f3_a_row_written_twice_and_a_decision_scored_twice(paper):
    f = paper / "options_trades.jsonl"
    f.write_text(f.read_text() + f.read_text().splitlines()[-1] + "\n")
    o = paper / "sp1" / "outcomes.jsonl"
    o.write_text(o.read_text() + json.dumps({"kind": "outcome", "date": "2026-11-26", "decision_hash": "h1", "exit": "NEXTOPEN", "x": 1}) + "\n")
    ok, words, found = integrity.check_books(now=NOW, hol=HOL)
    assert "options_trades.jsonl line 4 repeats line 3" in found["repeated_rows"]
    assert "sp1/outcomes.jsonl line 3 scores the decision of line 2 again" in found["repeated_rows"]


def test_f4_a_row_dated_tomorrow(paper):
    with (paper / "marks.jsonl").open("a") as fh:
        fh.write(json.dumps({"at": "2026-11-29T02:30:12+00:00", "book": "exec"}) + "\n")
    with (paper / "options_trades.jsonl").open("a") as fh:
        fh.write(json.dumps({"kind": "trade", "index": "NIFTY", "day": "2026-11-28"}) + "\n")      # today in India: not after now
    ok, words, found = integrity.check_books(now=NOW, hol=HOL)
    assert found["future_rows"] == ["marks.jsonl line 8 dated 2026-11-29T02:30:12+00:00"]


def test_f9_a_session_missing_in_the_middle(paper):
    (paper / "decisions" / "2026-11-19.json").unlink()
    ok, words, found = integrity.check_books(now=NOW, hol=HOL)
    assert found["missing_sessions"] == ["2026-11-19 (Thu 19 Nov): an NSE session with no stock-book decision file"]
    assert not found["not_sessions"]                                       # 24 Nov, a holiday, is not missing


def test_f10_a_holiday_written_as_a_session(paper):
    (paper / "decisions" / "2026-11-24.json").write_text(json.dumps({"rules": {}}))
    (paper / "decisions" / "2026-11-22.universe.json").write_text(json.dumps({"rows": []}))
    ok, words, found = integrity.check_books(now=NOW, hol=HOL)
    assert "decisions/2026-11-24.json (Tue 24 Nov, an NSE holiday)" in found["not_sessions"]
    assert "decisions/2026-11-22.universe.json (Sun 22 Nov)" in found["not_sessions"]


def test_it_never_counts_against_the_nightly():
    assert integrity.check_books not in integrity.CHECKS.values()
