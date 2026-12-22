"""Pre-live T2 (flag 288, 2 Dec 2026): 26 Jan 2027 is not a session while NSE's 2027 list is not out, NSE's own list wins once it is,
and the integrity check names a holiday list that reaches less than 30 days ahead."""
import datetime as dt
import json

from india import dayplan, integrity, paths


def _write(tmp_path, monkeypatch, dates):
    monkeypatch.setattr(paths, "manifest_dir", lambda: tmp_path)
    (tmp_path / "nse_holidays.json").write_text(json.dumps({"CM": [{"tradingDate": d} for d in dates]}))


def test_republic_day_2027_is_a_holiday_until_nse_lists_2027(tmp_path, monkeypatch):
    _write(tmp_path, monkeypatch, ["24-Nov-2026", "25-Dec-2026"])
    hol = dayplan.holidays(refresh=False)
    assert dt.date(2027, 1, 26) in hol and dt.date(2026, 11, 24) in hol
    assert dayplan.next_session(dt.date(2027, 1, 26)) == dt.date(2027, 1, 27)
    _write(tmp_path, monkeypatch, ["25-Dec-2026", "15-Feb-2027"])      # NSE's 2027 list is out: its own days win
    hol = dayplan.holidays(refresh=False)
    assert dt.date(2027, 1, 26) not in hol and dt.date(2027, 2, 15) in hol


def test_runway_under_30_days_is_named(tmp_path, monkeypatch):
    _write(tmp_path, monkeypatch, ["24-Nov-2026", "25-Dec-2026"])
    assert dayplan.holiday_runway(dt.date(2026, 12, 2)) == 29
    assert dayplan.holiday_runway(dt.date(2026, 11, 1)) == 60
    monkeypatch.setattr(dayplan, "ist_today", lambda: dt.date(2026, 12, 2))
    ok, words, nums = integrity.check_holiday_runway()
    assert not ok and words.startswith("HIGH") and "2027-01-26" in words and nums["days_ahead"] == 29
    monkeypatch.setattr(dayplan, "ist_today", lambda: dt.date(2026, 11, 1))
    assert integrity.check_holiday_runway()[0]


def test_the_2026_list_stands_after_nse_turns_to_2027(tmp_path, monkeypatch):
    """19 Dec 2026 (flag 501): NSE's list holds one year; 25 Dec 2026 must not become a session the day it turns."""
    _write(tmp_path, monkeypatch, ["15-Feb-2027"])
    (tmp_path / "nse_holidays_2026.json").write_text(json.dumps({"CM": [{"tradingDate": "25-Dec-2026"}]}))
    hol = dayplan.holidays(refresh=False)
    assert dt.date(2026, 12, 25) in hol and dt.date(2027, 2, 15) in hol and dt.date(2027, 1, 26) not in hol
