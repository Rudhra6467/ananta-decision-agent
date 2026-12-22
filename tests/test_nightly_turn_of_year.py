"""21 Dec 2026, the sweep for the turn of the year (Madhav: "Look out for dependencies and other possible patterns of errors we might
encounter"). The nightly asks NSE again for the last eight days, so a missed night heals, but it rebuilt this calendar year only: a file of
Thu 31 Dec that came late would have been fetched by the heal run of Fri 1 Jan 02:30 and never built."""
import datetime as dt

import pytest

from india import actions, backfill, catalog, delivery, nightly, paths, silver

D = dt.date


@pytest.mark.parametrize("today, end, years", [
    (D(2026, 12, 21), D(2026, 12, 21), [2026]),            # tonight: this year alone, as before
    (D(2026, 12, 31), D(2026, 12, 31), [2026]),            # Thu 31 Dec, the 12:45 run
    (D(2027, 1, 1), D(2026, 12, 31), [2026, 2027]),        # Fri 1 Jan, the 02:30 heal run: December is healed, an empty 2027 is no fault
    (D(2027, 1, 4), D(2027, 1, 4), [2026, 2027]),
    (D(2027, 1, 9), D(2027, 1, 8), [2026, 2027]),
    (D(2027, 1, 11), D(2027, 1, 10), [2027])])             # the window has left December: one year again
def test_the_years_a_run_builds(today, end, years):
    assert nightly.build_years(today, end) == years


@pytest.fixture()
def night(monkeypatch, tmp_path):
    """The whole nightly with every step stood in for, so what is asked of each builder can be read."""
    asked = {"cm": [], "delivery": [], "fo": [], "greeks": [], "actions": [], "flows": []}
    beats = []
    from india import firewall, flows
    monkeypatch.setattr(paths, "ensure", lambda: None)
    monkeypatch.setattr(backfill, "run", lambda *a, **k: {"files": 1})
    monkeypatch.setattr(actions, "fetch", lambda ys: asked["actions"].extend(ys))
    for f in ("build_a", "build_b", "build_factors"):
        monkeypatch.setattr(actions, f, lambda: {})
    monkeypatch.setattr(silver, "build_cm_year", lambda y: asked["cm"].append(y) or {"year": y, "rows": 0 if y == 2027 else 9})
    monkeypatch.setattr(delivery, "build_year", lambda y: asked["delivery"].append(y) or {"year": y, "rows": 0})
    monkeypatch.setattr(silver, "build_calendar", lambda: {"days": 1})
    monkeypatch.setattr(catalog, "build", lambda: {})
    monkeypatch.setattr(catalog, "heartbeat", lambda job, ok, note: beats.append(ok))
    monkeypatch.setattr(nightly, "_fo_year", lambda y: asked["fo"].append(y) or {"rows": 0})
    monkeypatch.setattr(nightly, "_greeks_year", lambda y: asked["greeks"].append(y) or {"rows": 0})
    monkeypatch.setattr(flows, "fetch", lambda y: asked["flows"].append(y))
    monkeypatch.setattr(flows, "build", lambda: {})
    monkeypatch.setattr(firewall, "run", lambda: {"_at": "x"})
    for f in ("_company_list", "_kite_index_silver", "_fundamentals", "_board_meetings", "_results_html", "_managed_mark", "_pr_silver", "_surveil",
              "_data_gaps"):
        monkeypatch.setattr(nightly, f, lambda: {})
    monkeypatch.setattr(nightly, "_results_integrated", lambda since: {})

    def at(now):
        class Day(dt.date):
            @classmethod
            def today(cls):
                return cls(now.year, now.month, now.day)

        class Clock(dt.datetime):
            @classmethod
            def now(cls, tz=None):
                return now.astimezone(tz) if tz else now.replace(tzinfo=None)
        monkeypatch.setattr(nightly.dt, "date", Day)
        monkeypatch.setattr(nightly.dt, "datetime", Clock)
        return nightly.run(sync=False), asked, beats
    return at


TOR = dt.timezone(dt.timedelta(hours=-5))


def test_the_heal_run_of_1_january_builds_december_too_and_stays_clean(night):
    out, asked, beats = night(dt.datetime(2027, 1, 1, 2, 30, tzinfo=TOR))
    assert out["window"] == "2026-12-23..2026-12-31"
    assert all(asked[k] == [2026, 2027] for k in ("cm", "delivery", "fo", "greeks", "actions")), asked
    assert asked["flows"] == [2026], "participant open interest: from 2026 on, days on file skipped"
    assert out["silver_cm"] == {2026: {"year": 2026, "rows": 9}, 2027: {"year": 2027, "rows": 0}}
    assert beats == [True], "an empty new year is no failed night: the run of clean nights goes on"


def test_any_other_night_is_as_it_was(night):
    out, asked, beats = night(dt.datetime(2026, 12, 22, 2, 30, tzinfo=TOR))
    assert all(asked[k] == [2026] for k in ("cm", "delivery", "fo", "greeks", "actions", "flows")), asked
    assert out["silver_cm"] == {"year": 2026, "rows": 9} and beats == [True], "the result keeps its old shape"
