"""7 Dec 2026, flag 397 (stress run 2, 4 Dec): the nightly replay's grader counted a reply it could not read as a pass that no report
showed (a quoted problem text broke the JSON). Now such a turn is NOT GRADED, in the counts and in the words; broken JSON that still says
"pass" keeps its grade; and a not-graded turn never moves a regression-bank item towards 'fixed'. No model is called."""
import json

from jarvis.india import ask, replay, surfaces


def _reply(text):
    return lambda url, headers, body: {"content": [{"type": "text", "text": text}], "usage": {}}


def test_the_saved_broken_reply_keeps_its_fail(monkeypatch):
    monkeypatch.setattr(ask, "_load_env_key", lambda: "test")
    broken = '{"pass": false, "problems": [{"code": "WRONG_FACT", "why": "it says "traded" on a day it did not"}]}'
    g = replay.judge([], {"text": "q", "answer": "a"}, post=_reply(broken))
    assert g["pass"] is False and g["problems"][0]["code"] == "WRONG_FACT" and not g.get("judge_error") and g["read_leniently"]


def test_an_unreadable_or_gradeless_reply_is_not_graded_never_a_silent_pass(monkeypatch):
    monkeypatch.setattr(ask, "_load_env_key", lambda: "test")
    for text in ("I think it is fine.", '{"problems": []}', '{"pass": "maybe", "problems": [}'):
        g = replay.judge([], {"text": "q", "answer": "a"}, post=_reply(text))
        assert g.get("judge_error"), text
    g = replay.judge([], {"text": "q", "answer": "a"}, post=_reply('{"pass": true, "problems": []}'))
    assert g == {"pass": True, "problems": []}


def _setup(tmp_path, monkeypatch):
    real = tmp_path / "real"
    real.mkdir()
    (real / "abc123.jsonl").write_text("\n".join(json.dumps(r) for r in (
        {"id": "u1", "role": "user", "text": "Up or down tomorrow?", "t": 9e9 - 10},
        {"id": "a1", "role": "assistant", "answer": "Flat."})) + "\n")
    monkeypatch.setattr(ask, "ASK_DIR", real)
    monkeypatch.setattr(replay, "OUT", tmp_path / "out")
    monkeypatch.setattr(replay, "BANK", tmp_path / "out" / "bank.jsonl")
    monkeypatch.setattr(replay.time, "time", lambda: 9e9)
    monkeypatch.setattr(replay, "exam_line", lambda: {"words": ""})
    monkeypatch.setattr(ask, "ask", lambda who, text, thread=None, **k: {"answer": "Flat, sir.", "thread": thread})
    from jarvis.india import neveragain
    monkeypatch.setattr(neveragain, "run", lambda *a, **k: [])


def test_the_counts_and_the_words_say_not_graded(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(replay, "judge", lambda h, t, post=None: {"pass": True, "problems": [], "judge_error": "the grader's reply could not be read"})
    s = replay.run(hours=1)
    assert s["today_turns"] == 1 and s["today_failed"] == 0 and s["today_not_graded"] == 1 and s["not_graded"] == 1
    assert "0 of 1 passed, 1 not graded of today's answers" in s["words"]
    rep = json.loads((tmp_path / "out" / "latest.json").read_text())
    assert rep["results"][0]["judge_error"]
    pts = surfaces.exam_explain(s, {})["points"]
    assert any("0 of 1 of the recent answers passed" in p and "1 not graded" in p for p in pts)


def test_a_not_graded_night_never_moves_a_bank_item_to_fixed(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch)
    monkeypatch.setattr(replay, "judge", lambda h, t, post=None: {"pass": False, "problems": [{"code": "PART_MISSED", "why": "x"}]})
    replay.run(hours=1)
    assert replay.bank()[0]["status"] == "open"
    monkeypatch.setattr(replay, "judge", lambda h, t, post=None: {"pass": True, "problems": [], "judge_error": "no grade in the grader's reply"})
    for _ in range(4):
        replay.run(hours=0.0001)
    b = replay.bank()[0]
    assert b["status"] == "open" and b.get("passes_in_a_row", 0) == 0
