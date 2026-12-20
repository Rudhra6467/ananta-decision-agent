"""20 Dec 2026 (flag 519): the live day's words come from the plan, so a decision is written once."""
import json

from jarvis.india import ask


def test_the_live_day_is_read_from_the_plan(tmp_path, monkeypatch):
    p = tmp_path / "plan.json"
    p.write_text(json.dumps({"live_date_words": "There is no live date yet. The next check is locked for Sun 10 Jan."}))
    assert ask.live_date_words(p).endswith("locked for Sun 10 Jan.")
    assert ask.live_date_words(tmp_path / "none.json") == "There is no live date on file."
    monkeypatch.setattr(ask, "live_date_words", lambda path=None: "PLAN WORDS.")
    d = ask.go_live_facts({})["decision"]
    assert "PLAN WORDS." in d and "early January" not in d and "written yes" in d


def test_no_aim_is_written_by_hand_any_more():
    import inspect
    src = inspect.getsource(ask.ask) + inspect.getsource(ask.go_live_facts)
    assert "early January" not in src
