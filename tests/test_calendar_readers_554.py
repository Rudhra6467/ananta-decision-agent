"""Flag 554 (21 Dec 2026, the root-cause review): 31 files decide for themselves whether a day is a session. The option recorder took an NSE
holiday for one (it recorded a shut market on 10 and 24 Nov), and movernews read its own list, without Republic Day 2027, that forgets
25 Dec 2026 once NSE's list turns to 2027. Both read the one calendar now, and the morning hunt drives the readers ten days ahead."""
import datetime as dt
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import calendar_readers as C  # noqa: E402
from india import dayplan, movernews, spreads  # noqa: E402

HOL = {dt.date(2026, 12, 25), dt.date(2027, 1, 26)}


def test_554_the_recorder_and_movernews_know_friday_and_republic_day(monkeypatch):
    monkeypatch.setattr(dayplan, "holidays", lambda refresh=True: set(HOL))
    assert not spreads._is_session(dt.date(2026, 12, 25)) and spreads._is_session(dt.date(2026, 12, 24))
    assert movernews.previous_session(dt.date(2026, 12, 28)) == dt.date(2026, 12, 24)
    assert movernews.previous_session(dt.date(2027, 1, 27)) == dt.date(2027, 1, 25)


def test_554_the_hunt_finds_a_reader_with_its_own_calendar(monkeypatch):
    from india import morning
    monkeypatch.setattr(dayplan, "holidays", lambda refresh=True: set(HOL))
    monkeypatch.setattr(morning, "_holidays", lambda: set(HOL))
    assert C.disagreements(dt.date(2026, 12, 21))[0] == []
    assert C.disagreements(dt.date(2027, 1, 20))[0] == []
    # its past case: movernews's own list, without Republic Day 2027
    monkeypatch.setattr(movernews, "_holidays", lambda: {dt.date(2026, 12, 25)})
    bad, n = C.disagreements(dt.date(2027, 1, 20))
    assert n == 3 and len(bad) == 1 and "movernews" in bad[0] and "Tue 26 Jan 2027 for a session" in bad[0]


def test_554_a_reader_that_cannot_answer_is_said(monkeypatch):
    from india import morning
    monkeypatch.setattr(morning, "_holidays", lambda: set(HOL))
    monkeypatch.setattr(spreads, "_is_session", lambda d: 1 / 0)
    bad, _ = C.disagreements(dt.date(2026, 12, 21), days=1)
    assert bad and "could not say" in bad[0]


def test_554_the_morning_hunt_drives_them():
    import inspect

    import pattern_check as P
    assert '"P9:readers": calendar_readers(day)' in inspect.getsource(P.look)
