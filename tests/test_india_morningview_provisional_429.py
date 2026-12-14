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


def test_the_words_say_provisional():
    import inspect
    src = inspect.getsource(mv)
    assert "flag 429" in src and 'have["provisional"]' in src
