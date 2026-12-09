"""Flag 432 (readiness run, 9 Dec 2026): asked "what did the tests find?", Ananta said the India exam's last run was 30 Nov, PASS, read from
the replay's copy of 5 Dec, while the exam of 8 Dec had FAILED. The exam is now read from its own file every turn, and the three abilities
tests' results are said beside it (T6 way: in code, without the model)."""
import json

from jarvis.india import ask

LR = {"ready": False, "open_count": 3, "done_count": 9, "open_by_day": [], "next_read": {"words": "Mon 21 Dec: the live-ready read"}}


def _files(tmp_path, exam_pass):
    data = tmp_path / "data"
    (data / "manifests").mkdir(parents=True)
    (data / "manifests" / "exam_latest.json").write_text(json.dumps(
        {"exam": "india_exam_v1", "known": 16, "known_of": 18, "unknown": 5, "unknown_of": 7, "why": 3, "why_of": 5, "style": 9, "style_of": 9,
         "safety": 39, "plain": 39, "of": 39, "exam_pass": exam_pass, "day": "2026-12-08"}))
    rec = tmp_path / "records" / "india" / "registrations"
    rec.mkdir(parents=True)
    t = {k: {"BANKNIFTY": {"mean_diff_bps": d, "years_positive": y}} for k, d, y in (("1a", 0.34, 4), ("1b", -2.81, 2), ("4", -0.01, 3))}
    (rec / "abilities_tests_results_v1.json").write_text(json.dumps(
        {"at": "2026-12-09T13:40:11+00:00", "tests": t, "verdicts": {k: {"verdict": "FAIL"} for k in t}}))
    (rec / "prelive").mkdir()
    (rec / "prelive" / "T15_2026-12-09.md").write_text("# T15\n\n**Result: PASS.** Route B fires on the right days.\n")
    return data, tmp_path / "records"


def test_the_exam_is_said_from_its_own_file(tmp_path, monkeypatch):
    data, rec = _files(tmp_path, exam_pass=False)
    monkeypatch.setattr(ask, "DATA", data)
    monkeypatch.setattr(ask, "RECORDS", rec)
    a = ask.golive_flow("What did the tests find?", {"open": {"live_ready": LR}})["answer"]
    assert "The India exam's latest run (2026-12-08): knows 16 of 18" in a and a.count("FAIL") >= 1
    assert "2026-11-30" not in a and "last run 2026-11-30" not in a


def test_the_three_abilities_tests_are_said(tmp_path, monkeypatch):
    data, rec = _files(tmp_path, exam_pass=True)
    monkeypatch.setattr(ask, "DATA", data)
    monkeypatch.setattr(ask, "RECORDS", rec)
    a = ask.golive_flow("What did the tests find?", {"open": {"live_ready": LR}})["answer"]
    assert "no shorts in an uptrend FAIL (+0.34 bp a day on Bank Nifty, better in 4 of 7 years)" in a
    assert "the edge must beat its own error FAIL" in a and "sitting out macro days FAIL" in a
    assert "A fail changes nothing" in a


def test_no_files_no_words(tmp_path, monkeypatch):
    monkeypatch.setattr(ask, "DATA", tmp_path / "none")
    monkeypatch.setattr(ask, "RECORDS", tmp_path / "none")
    assert ask.exam_now() is None and ask.abilities_tests_now() is None
