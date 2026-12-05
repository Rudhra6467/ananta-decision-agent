"""Flags 304 and 326 (the never-again replays of 23, 28 and 30 Nov), India Ask words, Saturday 5 Dec batch.
304: asked why it said something, the answer must read its own earlier turns (it guessed 'an older file' while both earlier answers in that
     thread gave Monday 2 Nov's figures; on 30 Nov it repeated the earlier answer and never answered 'why Friday?').
326: 'the market starts in 30-40 minutes, what are you ready for?' left out the managed book's plan for the open."""
from jarvis.india import answerguide as ag

READY = "As the Indian market is going to start in 30-40 minutes, I want to know what is that you are ready for."
WHY_FRIDAY = "So, what happened on the Monday market? Why are you still telling about the Friday? What about the Monday?"
WHY_NOT_MONDAY = "But Monday already happened in India, right? Why didn't you have that data?"


def _lines(q):
    return ag.guide(q, {})["lines"]


def test_ready_for_the_open_names_the_managed_book():
    ls = _lines(READY)
    assert ag.READY_LINE in ls
    assert "managed book's plan" in ag.READY_LINE and "never leave out the managed book" in ag.READY_LINE
    assert ag.READY_LINE in _lines("Are you ready for the open?") and ag.READY_LINE in _lines("The market opens in 20 minutes, what are you set for?")


def test_why_did_you_say_reads_the_thread_first():
    for q in (WHY_FRIDAY, WHY_NOT_MONDAY, "You said Friday's close, why?"):
        ls = _lines(q)
        assert ag.WHY_SAID_LINE in ls, q
        assert ls.index(ag.WHY_SAID_LINE) == 0                     # it leads the turn's lines
    assert "read your own earlier answers in this conversation" in ag.WHY_SAID_LINE
    assert "Never say he heard an older file" in ag.WHY_SAID_LINE and "do not repeat the earlier answer whole" in ag.WHY_SAID_LINE


def test_ordinary_questions_get_neither_line():
    for q in ("How did the Nifty close today?", "Is TCS a good buy now?", "What is waiting for me?", "Is the market open now?"):
        ls = _lines(q)
        assert ag.READY_LINE not in ls and ag.WHY_SAID_LINE not in ls, q
