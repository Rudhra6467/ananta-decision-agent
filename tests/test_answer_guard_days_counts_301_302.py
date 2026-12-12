"""Flags 301 and 302 (pre-live T7, 27 Nov, records india/registrations/prelive/T7_2026-11-27.md): the India answer guard checked no dates
or days (IA28: the options review on Thu 26 Nov, it was Wed 25 Nov; IA23: Wednesday's picks put on Monday night), and did not catch a count
said two ways or a stated count against the items listed. Tested without the model."""
import datetime as dt

from jarvis.india import numcheck

TODAY = dt.date(2026, 11, 27)
FACTS = {"options_review": {"day": "2026-11-25"}, "picks": {"for_session": "2026-11-25"}, "clock": {"next_session": "2026-11-30"}}


def test_weekday_that_does_not_match_the_date():
    p = numcheck.check_days("The options review was on Thu 25 Nov.", FACTS, today=TODAY)
    assert p and "is a Wednesday" in p[0]


def test_ia28_a_date_not_in_the_facts():
    p = numcheck.check_days("The options review was on Thu 26 Nov.", FACTS, today=TODAY)
    assert p and "not in the facts" in p[0]
    assert numcheck.figures(p) == ["Thu 26 Nov"]


def test_right_days_pass():
    assert numcheck.check_days("The review was on Wed 25 Nov; the next session is Mon 30 Nov.", FACTS, today=TODAY) == []
    assert numcheck.check_days("Today, Fri 27 Nov, the market is shut for you.", FACTS, today=TODAY) == []


def test_next_year_days_in_december():
    facts = {"events": [{"day": "2027-01-26", "what": "US Fed"}]}
    assert numcheck.check_days("The Fed meets on Tue 26 Jan.", facts, today=dt.date(2026, 12, 12)) == []


def test_stated_count_against_its_list():
    p = numcheck.check_counts("3 drafts: momentum, the gap study.")
    assert p and "does not match the 2 listed" in p[0]
    assert numcheck.check_counts("Two drafts: momentum and the gap study.") == []


def test_one_count_said_two_ways():
    p = numcheck.check_counts("37 before-live items are open. Of those, 35 before-live items have a day.")
    assert p and "said two ways" in p[0]


def test_dates_with_a_colon_are_not_counts():
    assert numcheck.check_counts("Sat 12 Dec: the replay, the exam and the restart.") == []
