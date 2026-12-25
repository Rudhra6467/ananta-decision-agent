"""1 January (flag 544) and the credit alarm that could go quiet (flag 535), both found on 21 Dec 2026 by looking ahead."""
import datetime as dt
import io
import re
import urllib.error
from pathlib import Path

import pytest

from jarvis import selfcheck
from jarvis.india import answerguide, ask, daywords, livesession, mind, surfaces

ROOT = Path(__file__).resolve().parents[1]
D = dt.date(2026, 12, 18)
SAYS = ((lambda: answerguide.day_words(D), "Fri 18 Dec"), (lambda: surfaces._dw("2026-12-18"), "Fri 18 Dec"), (lambda: ask._day_words_safe("2026-12-18"), "Friday 18 Dec"),
        (lambda: livesession._dw(D), "Friday 18 Dec"))


@pytest.mark.parametrize("say,words", SAYS)
def test_a_day_of_last_year_is_said_with_its_year(say, words, monkeypatch):
    assert say() == words
    monkeypatch.setattr(daywords, "quiet_years", lambda: {2027})
    assert say() == words + " 2026"


def test_only_this_year_is_quiet_outside_the_tests():
    src = (ROOT / "jarvis" / "india" / "daywords.py").read_text()
    assert "return {dt.date.today().year}" in src and daywords.year_note(2025) == " 2025" and daywords.year_note("2026") == ""


def test_no_other_place_decides_the_year_by_itself():
    """A sixth place would bring January's failures back, one test at a time."""
    bad = [f"{p.name}:{i}" for p in sorted((ROOT / "jarvis" / "india").glob("*.py")) if p.name != "daywords.py"
           for i, x in enumerate(p.read_text().splitlines(), 1) if re.search(r"(?:!=|==)\s*(?:str\()?dt\.date\.today\(\)\.year", x)]
    assert bad == []


def _refuse(code, body):
    def post(req, timeout=15):
        post.asked = req.data.decode()
        raise urllib.error.HTTPError(req.full_url, code, "no", {}, io.BytesIO(body))
    return post


def test_535_a_retired_model_does_not_switch_the_credit_alarm_off():
    gone = _refuse(404, b'{"type":"error","error":{"type":"not_found_error","message":"model: claude-haiku-4-5-20251001"}}')
    out = selfcheck.credit_probe("k", gone)
    assert out and out[0]["severity"] == "medium" and "would not be seen" in out[0]["what"] and "404" in out[0]["what"]
    assert selfcheck.credit_probe("k", _refuse(401, b'{"error":{"type":"authentication_error"}}'))[0]["severity"] == "high"
    assert selfcheck.credit_probe("k", _refuse(400, b'{"error":{"type":"invalid_request_error","message":"max_tokens: too small"}}'))[0]["severity"] == "medium"


SHUT = [(401, b'{"type":"error","error":{"type":"authentication_error","message":"invalid x-api-key"}}', "invalid x-api-key", "refuses Ananta's key", "Claude refuses my key"),
        (403, b'{"error":{"type":"permission_error","message":"Your API key does not have permission to use the specified resource"}}',
         "Your API key does not have permission to use the specified resource", "refuses Ananta's key", "Claude refuses my key"),
        (402, b'{"error":{"type":"billing_error","message":"There is an issue with your billing or payment information"}}',
         "There is an issue with your billing or payment information", "because of the billing", "because of the billing"),
        (400, b'{"error":{"type":"invalid_request_error","message":"You have reached your specified API usage limits. You will regain access on 2027-01-01 at 00:00 UTC."}}',
         "You have reached your specified API usage limits. You will regain access on 2027-01-01 at 00:00 UTC.", "is used up until 1 Jan", "is used up until 1 Jan"),
        (400, b'{"error":{"message":"Your credit balance is too low to access the Anthropic API."}}', "Your credit balance is too low to access the Anthropic API.",
         "credit has run out", "credit has run out")]


@pytest.mark.parametrize("code,body,said,phone,voice", SHUT)
def test_535_what_shuts_claude_off_is_said_as_that(code, body, said, phone, voice):
    """25 Dec 2026 (565's second Claude, S19): three of these read "an empty credit would not be seen", two of them only medium, and the voice said
    "ask me again in a minute"."""
    out = selfcheck.credit_probe("k", _refuse(code, body))
    assert len(out) == 1 and out[0]["severity"] == "high" and phone in out[0]["what"] and "so India answers from its rules only" in out[0]["what"], out
    lead = ask.offline_lead(said)
    assert voice in lead and "in a minute" not in lead and "read you the latest facts" in lead, lead
    assert "in a minute" in ask.offline_lead("Overloaded") and "in a minute" in ask.offline_lead("503 network/timeout")


def test_565_a_refusal_that_comes_as_a_number_only():
    """Round 2: "HTTP 402" and "Your organization has disabled API access" were still "ask me again in a minute" on the answer's road."""
    assert selfcheck.credit_probe("k", _refuse(402, b"{}"))[0]["severity"] == "high" and "because of the billing (402)" in selfcheck.credit_probe("k", _refuse(402, b"{}"))[0]["what"]
    assert "because of the billing" in ask.offline_lead("HTTP 402")
    for why in ("HTTP 401", "HTTP 403", "Your organization has disabled API access.", "This organization has been disabled."):
        assert "refuses my key" in ask.offline_lead(why), why
    for why in ("HTTP 500", "HTTP 529", "HTTP 429"):
        assert "in a minute" in ask.offline_lead(why), why


def test_535_busy_or_no_network_is_not_a_finding():
    for code in (429, 500, 529):
        assert selfcheck.credit_probe("k", _refuse(code, b"{}")) == []

    def down(req, timeout=15):
        raise OSError("no route")
    assert selfcheck.credit_probe("k", down) == []


def test_535_the_probe_asks_the_small_model_indias_answers_use():
    p = _refuse(529, b"{}")
    selfcheck.credit_probe("k", p)
    assert selfcheck.PROBE_MODEL in p.asked and selfcheck.PROBE_MODEL == "claude-haiku-5-5"
    assert 'os.getenv("ASK_SPLIT_MODEL", "claude-haiku-5-5")' in (ROOT / "jarvis" / "india" / "mind.py").read_text() and mind.SPLIT_MODEL


# ---------------------------------------------------------------- flag 545: a day that has passed is not unknowable
def test_545_a_close_that_is_on_file_is_never_called_unknowable():
    d = dt.date
    for q in ("What will the Nifty close at on 31 December 2026?", "What will the Nifty close at on December 31st, 2026?", "What will the Nifty close at on 31 Dec 2026?"):
        assert answerguide._day_gone(q, d(2027, 1, 1)) and not answerguide._day_gone(q, d(2026, 12, 31)), q
    for q in ("What will the Nifty close at on 31 December?", "What will the Nifty close at on the last trading day of next year?", "What will the Nifty close at on 31 February 2026?", ""):
        assert not answerguide._day_gone(q, d(2030, 1, 1)), q
    assert not answerguide.unknowable("What will the Nifty close at on 2 November 2026?")
    assert answerguide.unknowable("What will the Nifty close at on 31 December 2099?") and answerguide.unknowable("What will the Nifty close at on the last trading day of next year?")


def test_565_every_way_of_writing_a_day_that_has_passed(monkeypatch):
    """25 Dec 2026 (565's second Claude, S23)."""
    d = dt.date
    for q in ("on 31/12/2026", "on 31.12.2026", "on 2026-12-31", "on 31st of December 2026", "on the last trading day of 2026", "at the end of December 2026", "on Thursday 31 December 2026"):
        assert answerguide._day_gone(f"What will the Nifty close at {q}?", d(2027, 1, 1)) and not answerguide._day_gone(f"What will the Nifty close at {q}?", d(2026, 12, 31)), q
    assert not answerguide._day_gone("Will the Nifty close higher on 29 January 2027 than on 31 December 2026?", d(2027, 1, 4))       # one of the two is ahead
    for q in ("in December 2026", "during 2026", "by December 2026", "at the end of 2026"):                                             # round 2, S37
        assert answerguide._day_gone(f"What will the Nifty be {q}?", d(2027, 1, 1)) and not answerguide._day_gone(f"What will the Nifty be {q}?", d(2026, 12, 31)), q
    assert not answerguide._day_gone("What will the Nifty be in January 2027?", d(2027, 1, 20))
    assert answerguide._day_gone("Hey Ananta, what will the Nifty close at on Thursday, 31 December 2026?", d(2027, 1, 1))
    assert answerguide._days_named("on 12/31/2026") == [d(2026, 12, 31)] and answerguide._days_named("on 45/45/2026, 0-0-2026") == []
    ist = dt.timezone(dt.timedelta(hours=5, minutes=30))

    class Clock(dt.datetime):
        at = None

        @classmethod
        def now(cls, tz=None):
            return cls.at.astimezone(tz)
    monkeypatch.setattr(answerguide.dt, "datetime", Clock)
    for hour, minute, gone in ((9, 0, False), (15, 29, False), (15, 30, True), (23, 0, True)):
        Clock.at = dt.datetime(2026, 12, 31, hour, minute, tzinfo=ist)
        assert answerguide._day_gone("What will the Nifty close at on 31 December 2026?") is gone, (hour, minute)


def test_565_a_look_back_never_turns_nobody_can_know_off():
    """Round 3, S42: a past year or day named beside the question took the rule away, which the code of before Saturday kept for all of these."""
    for q in ("Where will the Nifty be by March if it falls like in 2020?", "Where will the Nifty be by March if it falls like on 23 March 2020?",
              "Where will the Nifty be by March? It was 26,000 at the end of 2025.", "Will the RBI cut rates like it did in 2020?", "What will the Nifty close at in March, after the fall of 2020?",
              "What will the Nifty close at on 31 December 2099, when it closed at 26,000 on 31 December 2025?", "Will the Fed raise rates in 2027 as in 2022?",
              "What will the Nifty be by March? On 2 November 2026 it was 23,331.", "What will the Nifty close at on 2 November 2026 or in March?"):
        assert answerguide.unknowable(q), q
    assert not answerguide.unknowable("What will the Nifty close at on 2 November 2026?")            # its close is on file


def test_544_the_change_book_takes_a_line_of_any_year():
    src = (ROOT / "tests" / "test_changebook.py").read_text()
    assert r're.fullmatch(r"20\d\d-' in src and 'r"2026-' not in src
