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
    assert out == "The NSE session is open now. " + A_20DEC                  # the answer behind it word for word (565, S4)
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


# ---------------------------------------------------------------- 25 Dec 2026, what the second Claude found (565, S4)
def test_only_a_question_about_the_market_now_gets_it():
    ans = "Sir, the Nifty is at 25,311, up 0.1%."
    for q in (Q, "Where is the Nifty?", "What is the Nifty at?", "How's the market?", "What's happening in the market?", "Is Bank Nifty up?", "How is the Nifty doing today?",
              "Hey Ananta, how are the markets right now?"):
        assert L.say_open(ans, _live("open"), q) == "The NSE session is open now. " + ans, q
    for q in ("Is crypto frozen right now?", "Is any real money being traded now?", "Should I sell Jio Financial now?", "What is delta, now?", "Why did the Nifty fall on 18 December?",
              "What is the Nifty's RSI right now?", "Where will the Nifty close?", "How did the Nifty close yesterday?", "What did you decide for the market tomorrow?", "How is TCS doing now?"):
        assert L.say_open(ans, _live("open"), q) == ans, q


def test_his_yes_and_no_stay():
    """"No, Sir, everything is on paper." was written as "Sir, the NSE session is open now. Everything is on paper."."""
    out = L.say_open("No, Sir, the market is down 0.4%.", _live("open"), "Is the market up?")
    assert out == "The NSE session is open now. No, Sir, the market is down 0.4%."
    assert L.say_open(out, _live("open"), "Is the market up?") == out                    # said once
    assert L.say_open("Sir, the session is still open. The Nifty is flat.", _live("open"), Q).startswith("Sir, the session")


def _voice(monkeypatch, question, answer, state="open", not_spoken=None):
    """The whole road with a made-up Claude: (what is written, what is spoken). not_spoken: a sentence today's check keeps from being said aloud."""
    import json
    spoken = []

    def fake(system, hist, user, *a, **k):
        raw = json.dumps({"answer": answer})
        if callable(k.get("on_text")):
            for i in range(0, len(raw), 7):
                k["on_text"](raw[i:i + 7])
        return raw, {"model": "made-up", "in": 1, "out": 1}
    monkeypatch.setattr(ask, "_call", fake)
    monkeypatch.setattr(ask, "facts", lambda owner=False: {"data_through": "2026-12-24", "today_live": {"clock": {"state": state, "latest_session": "2026-12-28"}, "words": "x"}})
    monkeypatch.setattr(ask, "live_sentence", lambda s, live, f, q: None if not_spoken and not_spoken in s else s)
    monkeypatch.setattr(ask, "DRY_RUN", True, raising=False)
    r = ask.ask("owner", question, voice=True, speak_live=spoken.append)
    return r["answer"], " ".join(spoken)


def test_the_voice_says_it_first_and_the_screen_says_the_same(monkeypatch):
    written, spoken = _voice(monkeypatch, Q, "Sir, the Nifty is up a little. Bank Nifty is flat.")
    assert spoken.startswith("The NSE session is open now. Sir, the Nifty is up a little.") and written.startswith("The NSE session is open now. Sir, the Nifty")
    written, spoken = _voice(monkeypatch, "Is crypto frozen right now?", "Yes, Sir, crypto is frozen since 5 December.")
    assert "NSE session" not in spoken + written and written.startswith("Yes, Sir")
    written, spoken = _voice(monkeypatch, Q, "Sir, the Nifty closed a little higher.", state="closed")
    assert "NSE session is open" not in spoken + written


def test_what_was_said_aloud_is_written_too_and_once(monkeypatch):
    """The voice left the first sentence out (today's check held it), so it said "The NSE session is open now."; the screen has to say the same."""
    written, spoken = _voice(monkeypatch, Q, "So far the Nifty is up 3%. Sir, Bank Nifty is flat.", not_spoken="So far")
    assert spoken.startswith("The NSE session is open now. Sir, Bank Nifty is flat.") and written.startswith("The NSE session is open now. ")
    said = "The NSE session is open now. The Nifty is flat."
    assert L.say_open(said, _live("open"), Q, spoken=True) == said


def test_the_guard_against_an_open_that_is_not_so_still_stands():
    """565: the first repair of this flag gave its own words the name of the guard's (SAYS_OPEN), and "Monday's session is happening in India" passed after the close."""
    assert L.SAYS_OPEN.search("Yes, sir, Monday's session is happening in India") and not L.SAYS_OPEN.search("So far the Nifty is up")
    src = inspect.getsource(L)
    assert src.count("\nSAYS_OPEN = ") == 1


# ---------------------------------------------------------------- 25 Dec 2026, the second Claude's round 2 (565, S31)
def test_another_market_never_gets_indias_open():
    """"Is the TSX market open now?" was answered "The NSE session is open now. No, Sir, the Toronto market is closed until 9:30 am."."""
    for q in ("Is the TSX market open now?", "Is the US market open now?", "How is the bond market doing right now?", "What is the market cap of TCS now?", "What is the market share of Jio now?", "What is my market exposure now?",
              "How are the Asian markets doing today?", "How is the gold market right now?", "Is the S&P index up?", "How is the crypto market right now?"):
        assert L.open_lead(q, _live("open")) is None, q
    for q in ("What is the VIX now?", "Tell us how the market is doing now", "How is the fear gauge doing?", "How is the Indian market doing right now?"):
        assert L.open_lead(q, _live("open")) == L.OPEN_WORDS, q


def test_it_is_said_before_the_first_sentence_only(monkeypatch):
    written, spoken = _voice(monkeypatch, Q, "Sir, the Nifty is up a little. Bank Nifty is flat. The fear gauge is calm.")
    assert spoken.count("NSE session is open now") == 1 and written.count("NSE session is open now") == 1
    assert L.says_open("So far the Nifty is up 0.2%.") and L.open_lead(Q, _live("open")) and L.say_open("So far the Nifty is up 0.2%.", _live("open"), Q) == "So far the Nifty is up 0.2%."


def test_which_market_is_asked_about_not_which_words_are_beside_it():
    """Round 3, S43: "Is the market falling because of oil today?" had lost the sentence, and "How is the Hong Kong market now?" had it."""
    for q in ("Is the market falling because of oil today?", "Is the Nifty falling because of the US today?", "How is the market now, and the dollar?", "How is the market reacting to the world news now?",
              "How is the market today, Tuesday?", "What is the market doing on this Tuesday?", "How is the market now compared to last week?", "Is the market closed now?", "How is the stock market in India right now?",
              "What did gold do to the market today?", "Is the Nifty above its support now?", "How is the Nifty now, and what is its RSI?", "Market now?", "Why is the market up today after the Fed?"):
        assert L.open_lead(q, _live("open")) == L.OPEN_WORDS, q
    for q in ("How is the Hong Kong market now?", "How are the German markets now?", "how are us markets doing now", "Is the U.S. market open now?", "Is the US stock market open now?", "How is the housing market now?",
              "What is the market price of Reliance now?", "What does the index fund cost now?", "How many sessions has the index options line recorded so far?", "What is the GIFT Nifty at now?",
              "Is the market for gold open now?", "Is the market in Toronto open now?", "What is the VIX in the US now?", "Is an index put cheap at the moment?", "Which index do you use now?", "Is the market open on Monday?"):
        assert L.open_lead(q, _live("open")) is None, q
