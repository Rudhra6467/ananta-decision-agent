"""7 Dec 2026, flag 384 (pre-live T3 F2, 28 Nov): the leak check's fill_after_signal crashed (JSONDecodeError) on an empty decision file
without naming it. Now it names the file and fails, as before; readable files are still checked. Repair door: no decision changes."""
import json

from india import leakcheck


def _book(tmp_path, monkeypatch, decision_text):
    paper = tmp_path / "paper"
    (paper / "decisions").mkdir(parents=True)
    st = {"trades": {"t1": {"id": "t1", "signal_date": "2026-11-25", "entry_date": "2026-11-26"}},
          "decisions": {"2026-11-25": {"filled_on": "2026-11-26"}, "2026-11-26": {"filled_on": "2026-11-27"}}}
    (paper / "state.json").write_text(json.dumps(st))
    (paper / "decisions" / "2026-11-25.json").write_text(json.dumps({"decided_at": "2026-11-25T13:00:00"}))
    (paper / "decisions" / "2026-11-26.json").write_text(decision_text)
    monkeypatch.setattr(leakcheck.paths, "data_dir", lambda: tmp_path)
    return paper


def test_an_empty_decision_file_is_named_not_a_crash(tmp_path, monkeypatch):
    _book(tmp_path, monkeypatch, "")
    ok, words = leakcheck.check_fill_after_signal()
    assert ok is False and "2026-11-26.json (empty)" in words and "unreadable book file" in words


def test_a_clean_book_still_passes(tmp_path, monkeypatch):
    _book(tmp_path, monkeypatch, json.dumps({"decided_at": "2026-11-26T13:00:00"}))
    ok, words = leakcheck.check_fill_after_signal()
    assert ok is True and "unreadable" not in words


def test_a_late_decision_is_still_caught_beside_an_empty_one(tmp_path, monkeypatch):
    paper = _book(tmp_path, monkeypatch, "")
    (paper / "decisions" / "2026-11-25.json").write_text(json.dumps({"decided_at": "2026-11-26T04:00:00"}))
    ok, words = leakcheck.check_fill_after_signal()
    assert ok is False and "1 decisions written after the fill session opened" in words and "(empty)" in words


def test_an_empty_state_file_is_named(tmp_path, monkeypatch):
    paper = _book(tmp_path, monkeypatch, "{}")
    (paper / "state.json").write_text("")
    ok, words = leakcheck.check_fill_after_signal()
    assert ok is False and "state.json (empty)" in words
