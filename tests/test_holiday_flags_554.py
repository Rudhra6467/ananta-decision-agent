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


def test_554_the_first_morning_view_is_never_promised_for_a_holiday(monkeypatch):
    """25 Dec 2026 (565's second Claude, S22): the first-run screen skipped weekends only."""
    from zoneinfo import ZoneInfo

    from jarvis.service import app

    monkeypatch.setattr(livesession, "_holidays", lambda: {dt.date(2026, 12, 25), dt.date(2027, 1, 26)})
    ist = ZoneInfo("Asia/Kolkata")
    for now, day in ((dt.datetime(2027, 1, 25, 20, 0, tzinfo=ist), "2027-01-27"), (dt.datetime(2026, 12, 24, 20, 0, tzinfo=ist), "2026-12-28"),
                     (dt.datetime(2026, 12, 28, 8, 0, tzinfo=ist), "2026-12-28"), (dt.datetime(2026, 12, 28, 9, 0, tzinfo=ist), "2026-12-29")):
        assert app._next_morning(now)["day"] == day, (now, day)
    assert app._next_morning(dt.datetime(2027, 1, 25, 20, 0, tzinfo=ist))["words"] == "Wednesday 27 Jan at 08:30 Indian time (Tue 10 pm Toronto)"
