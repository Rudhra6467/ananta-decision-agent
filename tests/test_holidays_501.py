"""Flag 501 (19 Dec 2026, pre-live T2 run again): the app's calendar knows 26 Jan 2027 before NSE lists 2027, NSE's own list wins once it is out,
and 25 Dec 2026 stays a holiday after NSE's list turns to 2027."""
import datetime as dt
import json
import os

from jarvis.india import answerguide as A, livesession as L
from jarvis.service import runcheck as R

TOR = L.ZoneInfo("America/Toronto")


def _lists(tmp_path, monkeypatch, now, old=("24-Nov-2026", "25-Dec-2026")):
    m = tmp_path / "manifests"
    m.mkdir(exist_ok=True)
    for name, days in (("nse_holidays.json", now), ("nse_holidays_2026.json", old)):
        (m / name).write_text(json.dumps({"CM": [{"tradingDate": d, "description": "Listed"} for d in days]}))
    monkeypatch.setattr(A, "DATA", tmp_path)
    monkeypatch.setattr(L, "DATA", tmp_path)
    return tmp_path


def test_republic_day_is_not_a_session_before_nse_lists_2027(tmp_path, monkeypatch):
    d = _lists(tmp_path, monkeypatch, ("25-Dec-2026",))
    assert A.next_session_after("2027-01-25") == dt.date(2027, 1, 27)
    clk = L.clock(None, dt.datetime(2027, 1, 25, 22, 45, tzinfo=TOR))          # 26 Jan, 09:15 in India
    assert clk["today_is_session"] is False and clk["next_session"] == "2027-01-27" and clk["latest_session"] == "2027-01-25"
    assert "Republic Day" in L.holidays_ahead({"today_india": "2027-01-12"})["words"]
    assert "2027-01-26" in R.holidays({"india": str(d)})


def test_nse_s_own_list_wins_once_it_is_out_and_2026_is_kept(tmp_path, monkeypatch):
    d = _lists(tmp_path, monkeypatch, ("25-Dec-2026",))
    assert "2027-02-15" not in R.holidays({"india": str(d)})
    f = tmp_path / "manifests" / "nse_holidays.json"                            # only NSE's daily list changes
    f.write_text(json.dumps({"CM": [{"tradingDate": "15-Feb-2027", "description": "Listed"}]}))
    os.utime(f, ns=(f.stat().st_atime_ns, f.stat().st_mtime_ns + 10**9))
    hol = A._holidays()
    assert dt.date(2027, 2, 15) in hol and dt.date(2027, 1, 26) not in hol
    assert dt.date(2026, 12, 25) in hol and A.next_session_after("2026-12-24") == dt.date(2026, 12, 28)
    assert {"2027-02-15", "2026-12-25"} <= R.holidays({"india": str(d)})       # the new list is seen without a restart


def test_no_list_on_file_is_still_said(tmp_path, monkeypatch):
    monkeypatch.setattr(A, "DATA", tmp_path)
    monkeypatch.setattr(L, "DATA", tmp_path)
    assert A._holidays() == set() and "could not be read" in L.holidays_ahead({"today_india": "2027-01-12"})["words"]
