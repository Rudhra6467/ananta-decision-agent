"""Flag 422 (7 Dec 2026): the 10:20 update said '0 cuts and 0 buys at the open, each buy replacing a cut ()'.
With nothing in the plan it now says plainly there are no cuts or buys, with no empty brackets."""
from jarvis.india import livesession

CLK = {"state": "open", "latest_session": "2026-12-07", "latest_session_words": "Mon 7 Dec"}


def _no_fetch(*a, **k):
    raise AssertionError("no quotes are needed for an empty plan")


def test_empty_plan_says_no_cuts_or_buys():
    out = livesession.managed_today(CLK, {"for_session": "2026-12-07", "buys": [], "cuts": []}, fetch=_no_fetch)
    assert "no cuts and no buys" in out["words"]
    assert "()" not in out["words"] and "0 cuts" not in out["words"]


def test_cuts_without_pairs_have_no_empty_brackets(monkeypatch):
    monkeypatch.setattr(livesession, "quotes", lambda syms, fetch=None: {"rows": {}})
    out = livesession.managed_today(CLK, {"for_session": "2026-12-07", "buys": [], "cuts": [{"symbol": "ABC"}]})
    assert "1 cuts and 0 buys" in out["words"] and "()" not in out["words"]
