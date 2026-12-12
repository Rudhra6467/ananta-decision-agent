"""Flag 421 (replay of Sat 5 Dec night; bank cases of 7 and 8 Nov): asked several things at once (how the portfolio rates, how the
sessions went, how the ongoing work stands), the India Ask's code review answered only the portfolio part. A question with another part
now goes to the full answer, whose first rule is "answer every part of the message". Tested without the model."""
from jarvis.india import ask, askprompt

CASES = [
    "Yeah, okay Ananta. I just wanted to ask you like, you know, how about like, you know, you're managing my portfolio, right? From the "
    "past few days, how do you rate my portfolio and like, how do you rate the sessions you did and is there anything more you want to do "
    "about it? I'm not sure if you're a luxury portfolio, but I'll be right back.",
    "How Is so for your portfolio analysis, \nModifications suggestions, and those area work going on ?",
]


def test_several_parts_skip_the_portfolio_only_answer(monkeypatch):
    monkeypatch.setattr(ask.views, "allocation_plan", lambda full=True: (_ for _ in ()).throw(AssertionError("code review must not answer")))
    for t in CASES:
        assert ask.portfolio_flow(t, "owner") is None, t


def test_a_plain_portfolio_request_still_gets_the_code_review():
    for t in ("Analyze my portfolio", "Review my holdings please", "Rate my portfolio"):
        assert ask.PORT.search(t) and not ask.PORT_MORE.search(t), t


def test_the_full_answer_answers_every_part():
    assert "Answer every part of the message" in askprompt.__dict__.get("SYSTEM", "") or any(
        isinstance(v, str) and "Answer every part of the message" in v for v in vars(askprompt).values())
