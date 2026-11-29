"""Flag 332 (pre-live T12, 29 Nov 2026; Madhav's yes in chat): the Mac on battery in the India session window is a HIGH India line."""
import time

from jarvis import selfcheck

BATT = "Now drawing from 'Battery Power'\n -InternalBattery-0 (id=1234)\t41%; discharging; 3:10 remaining present: true\n"
AC = "Now drawing from 'AC Power'\n -InternalBattery-0 (id=1234)\t100%; charged; 0:00 remaining present: true\n"


def _at(monkeypatch, stamp: str):
    st = time.strptime(stamp, "%Y-%m-%d %H:%M")          # a Toronto wall-clock time, weekday from the date
    monkeypatch.setattr(selfcheck.time, "localtime", lambda t=None: st)
    return 0.0


def test_battery_in_the_window_is_high(monkeypatch):
    now = _at(monkeypatch, "2026-11-25 22:00")             # Wed evening: the Thu 26 Nov session is ahead (the night it slept)
    items = selfcheck._power(now, BATT)
    assert len(items) == 1 and items[0]["severity"] == "high" and items[0]["market"] == "india"
    assert "41%" in items[0]["what"] and "plug the charger in" in items[0]["what"]
    now = _at(monkeypatch, "2026-11-26 01:30")             # Thu small hours: the session is under way
    assert selfcheck._power(now, BATT)[0]["severity"] == "high"


def test_battery_outside_the_window_is_low_and_the_charger_says_nothing(monkeypatch):
    for stamp in ("2026-11-27 21:00", "2026-11-28 22:00", "2026-11-26 12:00"):   # Fri and Sat evenings (no session next), Thu midday
        assert selfcheck._power(_at(monkeypatch, stamp), BATT)[0]["severity"] == "low"
    assert selfcheck._power(_at(monkeypatch, "2026-11-25 22:00"), AC) == []
    assert selfcheck._power(_at(monkeypatch, "2026-11-29 20:00"), BATT)[0]["severity"] == "high"   # Sunday evening: Monday's session


def test_listed_among_the_checks():
    assert ("power", "the Mac is on its charger") in selfcheck.CHECKS and selfcheck.SOURCE_CHECK["Mac power"] == "power"
