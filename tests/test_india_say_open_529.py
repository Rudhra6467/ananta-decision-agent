"""Flag 529 (the never-again replay, night of 20 Dec; Madhav's yes of 21 Dec): "How is the market doing right now?" at 11:30 IST on Monday
2 Nov was answered with the right prices and times but never said that the session is open. While it is open, an answer about now
says so, in code, before it is spoken."""
import inspect

from jarvis.india import ask
from jarvis.india import livesession as L

Q = "How is the market doing right now?"
A_20DEC = ("Sir, the market is up and firm. At 11:30 IST on Monday 2 Nov the Nifty is at 23,331, up 1.2% on Friday's close and sitting at "
           "its high for the day after opening at 23,222. Bank Nifty is up less, 0.4% at 54,911, so the Nifty is leading.")
REPLAY_RULE = r"\b(open|right now|so far|live)\b"          # what the never-again case asks of the answer


def _live(state):
    return {"clock": {"state": state, "words": "x"}}


def test_the_replay_case_now_says_the_session_is_open():
    import re
    out = L.say_open(A_20DEC, _live("open"), Q)
    assert out.startswith("Sir, the NSE session is open now. The market is up and firm.")
    assert re.search(REPLAY_RULE, out, re.I) and "23,331" in out


def test_nothing_changes_when_it_is_said_closed_or_another_question():
    said = "Sir, right now the Nifty is at 23,331."
    assert L.say_open(said, _live("open"), Q) == said
    for st in ("closed", "before_open", "pre_open", "no_session"):
        assert L.say_open(A_20DEC, _live(st), Q) == A_20DEC, st
    assert L.say_open(A_20DEC, _live("open"), "What is the Nifty's RSI?") == A_20DEC
    assert L.say_open(A_20DEC, {}, Q) == A_20DEC and L.say_open("", _live("open"), Q) == ""


def test_the_ask_calls_it_on_every_answer():
    """The break this guards: say_open written but never called (built but not connected, P2)."""
    src = inspect.getsource(ask)
    assert "_ls2.say_open(" in src
