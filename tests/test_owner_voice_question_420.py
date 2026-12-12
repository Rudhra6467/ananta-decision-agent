"""Flag 420 (replay of Sat 5 Dec night; bank case first seen 31 Oct): Madhav asked whether Ananta could remember his voice and say who
it is talking to; the India Ask read "you asked if you are talking to a grader" as the grader introducing itself, greeted him as
'grader' and did not answer. Now a reported question is not an introduction, and the signed-in owner is answered as Madhav."""
import pytest

from jarvis.india import ask, speaker

BANK = ("Yeah Ananta, open it. But in the meanwhile, I have already done an exercise there, like only one exercise. But like couldn't "
        "you remind, like remember my voice and say who you are talking to. Last time you asked me, like when you are not talking to me, "
        "you asked if you are talking to a grader, outside grader or vamsi. That's why I was asking, just inquiring about this question.")


@pytest.fixture
def scratch(tmp_path, monkeypatch):
    monkeypatch.setattr(ask, "ASK_DIR", tmp_path / "ask")
    monkeypatch.setattr(speaker, "ASK_DIR", tmp_path / "ask")
    monkeypatch.setattr(ask, "DATA", tmp_path)
    monkeypatch.setattr(ask, "DRY_RUN", True)
    return tmp_path


def test_reported_question_is_not_an_introduction():
    assert speaker.route(None, BANK) is None or speaker.route(None, BANK).get("kind") != "handover"
    assert speaker.route(None, "Hello, I'm the grader. How is the book doing?")["kind"] == "handover"


def test_owner_is_greeted_by_name_and_answered(scratch):
    r = ask.ask("owner", BANK, thread="v420")
    a = r["answer"]
    assert "grader," not in a.lower().split("?")[0] and not a.startswith("Hello, grader")
    assert "Madhav" in a and "voice" in a
    assert speaker.current("v420") is None


def test_voice_matched_says_so():
    assert "matched your saved voice print" in ask.voice_who_words("madhav", True)
    assert "typed" in ask.voice_who_words("unknown", False)
