"""Flag 289 (pre-live T2, 26 Nov; fixed 8 Dec 2026): the schedule check sets each job's Toronto time for the offset in force at that time's
next run, so the fact map's 00:05 IST run keeps Indian time across Toronto's clock change of Sunday 14 March 2027."""
from __future__ import annotations

import datetime as dt
from zoneinfo import ZoneInfo

from jarvis.india import schedule as S

TOR = ZoneInfo("America/Toronto")


def test_the_check_of_saturday_13_march_sets_the_next_00_05_ist_for_summer_time():
    sat_check = dt.datetime(2027, 3, 13, 18, 0, tzinfo=TOR)          # the 18:00 schedule check, winter time
    got = S.wanted("com.ananta.india.factmap", now=sat_check)
    # 00:05 IST Mon 15 Mar is 14:35 Toronto summer time (the old way set 13:35: 23:05 IST Sunday); 11:00 IST Sun 14 Mar is 00:30 Toronto,
    # still winter time (the change is at 02:00); 16:10 IST Sun 14 Mar is 06:40 Toronto summer time.
    assert {"Hour": 14, "Minute": 35} in got
    assert {"Hour": 0, "Minute": 30} in got
    assert {"Hour": 6, "Minute": 40} in got


def test_an_ordinary_day_is_unchanged():
    now = dt.datetime(2026, 12, 8, 18, 0, tzinfo=TOR)
    assert sorted(S.wanted("com.ananta.india.factmap", now=now), key=lambda e: (e["Hour"], e["Minute"])) == \
        sorted(S.wanted("com.ananta.india.factmap", dt.date(2026, 12, 9)), key=lambda e: (e["Hour"], e["Minute"]))
    assert S._norm(S.wanted("com.ananta.india.postclose", now=now)) == S._norm(S.wanted("com.ananta.india.postclose", dt.date(2026, 12, 9)))


def test_weekday_jobs_on_the_sunday_of_the_change_take_the_new_offset():
    sun_morning = dt.datetime(2027, 3, 14, 3, 30, tzinfo=TOR)        # the 03:30 check, just after the change
    post = S._norm(S.wanted("com.ananta.india.postclose", now=sun_morning))
    assert all(e["Hour"] == 6 and e["Minute"] == 20 for e in post)    # 15:50 IST = 06:20 Toronto summer time, Mon-Fri
    assert sorted(e["Weekday"] for e in post) == [1, 2, 3, 4, 5]
