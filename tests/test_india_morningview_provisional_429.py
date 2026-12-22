"""Flag 429 (14 Dec 2026): the morning note said a same-afternoon (provisional) Nifty close as final on four mornings (the 8, 9, 10 and 11 Dec
closes), because the day plan's row for the same day never carried flag 351's mark. The mark now comes from the fresh read of that day."""
from __future__ import annotations

from india import morningview as mv
from india import technicals

PLAN = {"overnight": {"NIFTY 50": {"date": "2026-12-11", "close": 25941.95, "d1": 0.0087, "vs_sma50": 0.07, "vs_sma200": 0.08}}}


def _fresh(prov: bool):
    return lambda names: {"NIFTY 50": {"date": "2026-12-11", "close": 25941.95, "d1": 0.0087, "vs_sma50": 0.07, "vs_sma200": 0.08, "provisional": prov}}


def test_a_same_day_provisional_close_is_marked(tmp_path, monkeypatch):
    monkeypatch.setattr(mv, "_data", lambda: tmp_path)
    monkeypatch.setattr(technicals, "latest_index", _fresh(True))
    monkeypatch.setattr(technicals, "close_changes", lambda *a, **k: [])
    ov = mv.overnight(PLAN, "2026-12-14")
    assert ov["india"]["Nifty"]["provisional"] is True and ov["india"]["Nifty"]["close"] == 25941.95


def test_a_final_close_is_not_marked(tmp_path, monkeypatch):
    monkeypatch.setattr(mv, "_data", lambda: tmp_path)
    monkeypatch.setattr(technicals, "latest_index", _fresh(False))
    monkeypatch.setattr(technicals, "close_changes", lambda *a, **k: [])
    assert mv.overnight(PLAN, "2026-12-14")["india"]["Nifty"]["provisional"] is False


def test_the_number_and_its_mark_come_from_the_same_reading(tmp_path, monkeypatch):
    """22 Dec 2026 (flag 550, the breaker's C16): Zerodha's sign-in came after 20:42. The day plan had the last trades, the official closes came to file at
    21:30, and the note gave the plan's number with the file's mark: "Nifty closed at 25,446" and "The fear gauge is at 13.33", as final."""
    plan = {"overnight": {"NIFTY 50": {"date": "2026-12-22", "close": 25446.30, "d1": -0.0045, "vs_sma50": 0.031, "vs_sma200": 0.060},
                          "NIFTY BANK": {"date": "2026-12-22", "close": 62706.50, "d1": -0.0032, "vs_sma50": 0.02, "vs_sma200": 0.05},
                          "INDIA VIX": {"date": "2026-12-22", "close": 13.33, "d1": -0.02, "vs_sma50": -0.14, "vs_sma200": -0.2}}}
    fresh = {"NIFTY 50": {"date": "2026-12-22", "close": 25465.20, "d1": -0.0038, "vs_sma50": 0.032, "vs_sma200": 0.061, "provisional": False},
             "NIFTY BANK": {"date": "2026-12-22", "close": 62739.00, "d1": -0.0027, "vs_sma50": 0.021, "vs_sma200": 0.051, "provisional": False},
             "INDIA VIX": {"date": "2026-12-22", "close": 13.38, "d1": -0.018, "vs_sma50": -0.137, "vs_sma200": -0.19, "provisional": False}}
    monkeypatch.setattr(mv, "_data", lambda: tmp_path)
    monkeypatch.setattr(technicals, "latest_index", lambda names: {k: dict(v) for k, v in fresh.items()})
    monkeypatch.setattr(technicals, "close_changes", lambda *a, **k: [])
    ov = mv.overnight(plan, "2026-12-23")
    for k, name in (("NIFTY 50", "Nifty"), ("NIFTY BANK", "Bank Nifty"), ("INDIA VIX", "fear gauge")):
        got = ov["india"][name]
        assert {x: got[x] for x in fresh[k]} == fresh[k], name                  # the close, the day's move, the gaps and the mark
        assert (got["plan_close"], got["plan_date"]) == (plan["overnight"][k]["close"], "2026-12-22")
    assert "Nifty: the day plan had 25,446.30 for the 2026-12-22 close, the day's last trade; it is 25,465.20" in ov["notes"]
    # the other way round, with no official close yet: the number stays the file's own, with the mark
    fresh["NIFTY 50"].update(close=25446.30, d1=-0.0045, provisional=True)
    n = mv.overnight(plan, "2026-12-23")["india"]["Nifty"]
    assert (n["close"], n["provisional"], "plan_close" in n) == (25446.30, True, False)
