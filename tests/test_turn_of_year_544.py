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


def test_544_the_change_book_takes_a_line_of_any_year():
    src = (ROOT / "tests" / "test_changebook.py").read_text()
    assert r're.fullmatch(r"20\d\d-' in src and 'r"2026-' not in src
