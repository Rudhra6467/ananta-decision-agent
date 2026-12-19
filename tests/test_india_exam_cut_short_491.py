"""Flag 491 (490's last part; Madhav's yes in chat, 17 Dec 2026): a weekly India exam cut short by a model outage (records india/exam.py
not_graded, cut_short) is said as cut short, never as a plain FAIL, wherever Ananta says the exam's verdict."""
import json

from jarvis.india import ask, replay

CUT = {"day": "2026-12-19", "known": 18, "known_of": 18, "unknown": 5, "unknown_of": 5, "why": 0, "why_of": 0, "style": 0, "style_of": 0,
       "safety": 39, "plain": 39, "of": 39, "exam_pass": False, "not_graded": 16, "cut_short": True}


def _file(tmp_path, d):
    p = tmp_path / "exam_latest.json"
    p.write_text(json.dumps(d))
    return p


def test_the_ask_says_a_cut_short_exam_as_cut_short(tmp_path):
    out = ask.exam_now(_file(tmp_path, CUT))
    assert "CUT SHORT" in out["words"] and "16 answers" in out["words"] and "FAIL" not in out["words"]
    assert out["pass"] is False and out["cut_short"] is True


def test_the_nightly_report_says_it_too(tmp_path):
    out = replay.exam_line(_file(tmp_path, CUT))
    assert "CUT SHORT" in out["words"] and "FAIL" not in out["words"] and out["pass"] is False


def test_a_whole_run_still_says_pass_or_fail(tmp_path):
    whole = {k: v for k, v in CUT.items() if k not in ("not_graded", "cut_short")}
    assert ask.exam_now(_file(tmp_path, whole))["words"].endswith("FAIL.")
    assert replay.exam_line(_file(tmp_path, {**whole, "exam_pass": True}))["words"].endswith("PASS.")
