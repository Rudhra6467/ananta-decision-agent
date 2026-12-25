"""20 Dec 2026 (flag 519): the live day's words come from the plan, so a decision is written once."""
import json

from jarvis.india import ask


def test_the_live_day_is_read_from_the_plan(tmp_path, monkeypatch):
    p = tmp_path / "plan.json"
    p.write_text(json.dumps({"live_date_words": "There is no live date yet. The next check is locked for Sun 10 Jan."}))
    assert ask.live_date_words(p).endswith("locked for Sun 10 Jan.")
    q = tmp_path / "empty.json"
    q.write_text(json.dumps({"next_read": {}}))
    assert ask.live_date_words(q) == "There is no live date on file."
    for broken in (tmp_path / "none.json", tmp_path / "half.json"):              # 565, S16: "there is no live date" was said of a plan nobody could read
        (tmp_path / "half.json").write_text('{"live_date_words": "There is no li')
        assert "could not be read" in ask.live_date_words(broken), broken
    monkeypatch.setattr(ask, "live_date_words", lambda path=None: "PLAN WORDS on his father's account.")
    g = ask.go_live_facts({}, owner=False)["decision"]                              # 565, S16: a guest at the voice is not told whose account trades
    assert "father" not in g and "PLAN WORDS" not in g and "no live date yet" in g
    d = ask.go_live_facts({})["decision"]
    assert "PLAN WORDS" in d and "early January" not in d and "written yes" in d


def test_no_aim_is_written_by_hand_any_more():
    import inspect
    src = inspect.getsource(ask.ask) + inspect.getsource(ask.go_live_facts)
    assert "early January" not in src


def test_565_the_facts_pass_on_who_is_asking():
    import inspect
    assert "go_live_facts(rm, owner)" in inspect.getsource(ask.facts)
