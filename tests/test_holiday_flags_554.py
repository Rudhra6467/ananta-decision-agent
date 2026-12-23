"""Flag 554 (21 Dec 2026): the flags under an India answer counted missing sessions by the weekday alone, so from Sat 26 to Mon 28 Dec
Friday's holiday would have been said as a session not in the data yet. They count by the one calendar now."""
import datetime as dt

from jarvis.india import livesession, views


def _rm(through):
    return {"data_through": through, "built_at": dt.datetime.now(dt.timezone.utc).isoformat(), "missing": [],
            "market": {}, "call": {}, "jobs": {"jobs": []}}


def test_554_friday_25_december_is_not_a_missing_session(monkeypatch):
    monkeypatch.setattr(livesession, "_holidays", lambda: {dt.date(2026, 12, 25)})
    monkeypatch.setattr(views, "readmodel", lambda: _rm("2026-12-24"))
    for day in (dt.date(2026, 12, 26), dt.date(2026, 12, 27), dt.date(2026, 12, 28)):
        words = " ".join(views.ask_flags(today=day)["flags"])
        assert "not in it yet" not in words, (day, words)
    words = " ".join(views.ask_flags(today=dt.date(2026, 12, 29))["flags"])     # Monday 28 is a session; on Tuesday it is missing
    assert "1 session since then is not in it yet" in words, words


def test_554_a_weekday_without_a_holiday_still_counts(monkeypatch):
    monkeypatch.setattr(livesession, "_holidays", lambda: set())
    monkeypatch.setattr(views, "readmodel", lambda: _rm("2026-12-24"))
    words = " ".join(views.ask_flags(today=dt.date(2026, 12, 28))["flags"])
    assert "1 session since then is not in it yet" in words, words
