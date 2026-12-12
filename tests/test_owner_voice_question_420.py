"""Flag 420 (replay of Sat 5 Dec night; bank case first seen 31 Oct): Madhav asked whether Ananta could remember his voice and say who
it is talking to; the India Ask read "you asked if you are talking to a grader" as the grader introducing itself, greeted him as
'grader' and did not answer. A reported question is now not an introduction, so his question reaches the answer as his own.
Tested without the model (the T6 way): who-is-speaking is decided in code before any answer is written."""
from jarvis.india import speaker

BANK = ("Yeah Ananta, open it. But in the meanwhile, I have already done an exercise there, like only one exercise. But like couldn't "
        "you remind, like remember my voice and say who you are talking to. Last time you asked me, like when you are not talking to me, "
        "you asked if you are talking to a grader, outside grader or vamsi. That's why I was asking, just inquiring about this question.")


def test_reported_question_is_not_an_introduction(tmp_path, monkeypatch):
    monkeypatch.setattr(speaker, "ASK_DIR", tmp_path)
    r = speaker.route(None, BANK)
    assert r is None or r.get("kind") != "handover"


def test_real_introductions_still_count(tmp_path, monkeypatch):
    monkeypatch.setattr(speaker, "ASK_DIR", tmp_path)
    for t in ("Hello, I'm the grader. How is the book doing?", "No, you're talking to the greater.", "Grader here: how is the book doing?"):
        r = speaker.route(None, t)
        assert r and r["kind"] == "handover" and "grader" in r["person"]["name"].lower(), t


def test_asking_whether_is_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(speaker, "ASK_DIR", tmp_path)
    for t in ("Why did you ask whether you are talking to the grader?", "Yesterday you were wondering if it's the grader. It was me."):
        r = speaker.route(None, t)
        assert r is None or r.get("kind") != "handover", t
