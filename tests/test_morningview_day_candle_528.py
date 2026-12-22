"""Flag 528 (21 Dec 2026; Madhav in chat: 'Yes to all, we will use that and do that'). Monday's morning note said Friday's Nifty closed at
25,808 (the last trade, fetched that afternoon) and set the day's label from it, while the options line, reading Zerodha's day candle at
07:31 IST, used 25,728.55. The note and its label now use the same close as the options line, and say when the daily file differed."""
from __future__ import annotations

import json

from india import morningview as mv
from india import technicals

PLAN = {"overnight": {"NIFTY 50": {"date": "2026-12-18", "close": 25808.10, "d1": 0.0058, "vs_sma50": 0.053, "vs_sma200": 0.075}}}
SP1 = {"made_at": "2026-12-21T07:31:10+05:30", "overnight": {
    "NIFTY": {"prev_date": "2026-12-18", "prev_close": 25728.55, "sma50": 24504.0, "sma200": 24012.7},
    "BANKNIFTY": {"prev_date": "2026-12-18", "prev_close": 63909.60}}}


def _world(tmp_path, monkeypatch, sp1=SP1, fresh_close=25808.10):
    monkeypatch.setattr(mv, "_data", lambda: tmp_path)
    monkeypatch.setattr(technicals, "latest_index", lambda names: {"NIFTY 50": {"date": "2026-12-18", "close": fresh_close, "d1": 0.0058,
                                                                              "vs_sma50": 0.053, "vs_sma200": 0.075, "provisional": True}})
    monkeypatch.setattr(technicals, "close_changes", lambda *a, **k: [])
    if sp1 is not None:
        (tmp_path / "paper" / "sp1" / "plans").mkdir(parents=True)
        (tmp_path / "paper" / "sp1" / "plans" / "2026-12-21.json").write_text(json.dumps(sp1))


def test_528_the_note_uses_the_close_the_options_line_used(tmp_path, monkeypatch):
    _world(tmp_path, monkeypatch)
    n = mv.overnight(PLAN, "2026-12-21")["india"]["Nifty"]
    assert n["close"] == 25728.55 and n["file_close"] == 25808.10 and n["provisional"] is False
    prev2 = 25808.10 / 1.0058
    assert abs(n["d1"] - (25728.55 / prev2 - 1)) < 1e-9 and n["d1"] < 0.0058
    ov = mv.overnight(PLAN, "2026-12-21")
    assert any("25,808.10" in x and "25,728.55" in x for x in ov["notes"])


def test_an_official_close_on_file_is_never_replaced_by_an_older_reading(tmp_path, monkeypatch):
    """22 Dec 2026 (flag 550, the breaker's C19): the options line read the last trade at 07:31 in India, the official close came to file at 08:00, and the note
    gave the line's older number, as final."""
    late = {"made_at": "2026-12-23T07:31:10+05:30", "overnight": {"NIFTY": {"prev_date": "2026-12-22", "prev_close": 25446.30}, "BANKNIFTY": {"prev_date": "2026-12-22", "prev_close": 62706.50}}}
    _world(tmp_path, monkeypatch, sp1=None)
    (tmp_path / "paper" / "sp1" / "plans").mkdir(parents=True)
    (tmp_path / "paper" / "sp1" / "plans" / "2026-12-23.json").write_text(json.dumps(late))
    row = {"date": "2026-12-22", "d1": -0.0038, "vs_sma50": 0.032, "vs_sma200": 0.061, "provisional": False}
    monkeypatch.setattr(technicals, "latest_index", lambda names: {"NIFTY 50": {**row, "close": 25465.20}, "NIFTY BANK": {**row, "close": 62739.00}})
    ov = mv.overnight({"overnight": {}}, "2026-12-23")
    assert [(ov["india"][n]["close"], ov["india"][n]["provisional"]) for n in ("Nifty", "Bank Nifty")] == [(25465.20, False), (62739.00, False)]
    assert "Nifty: the options line read 25,446.30 at 2026-12-23T07:31:10+05:30, before the official 2026-12-22 close of 25,465.20 was on file" in ov["notes"]


def test_528_the_day_label_is_set_from_the_same_close(tmp_path, monkeypatch):
    _world(tmp_path, monkeypatch)
    monkeypatch.setattr(mv, "live_expiries", lambda s: {"today": [], "next": None})
    st = mv.setup("2026-12-21", PLAN, {"market": {"nifty_close": 25808.10}})
    assert st["nifty_prev_close"] == 25728.55


def test_528_without_the_options_line_s_reading_nothing_changes(tmp_path, monkeypatch):
    _world(tmp_path, monkeypatch, sp1=None)
    n = mv.overnight(PLAN, "2026-12-21")["india"]["Nifty"]
    assert n["close"] == 25808.10 and n["provisional"] is True and "file_close" not in n


def test_528_a_reading_for_another_day_is_not_used(tmp_path, monkeypatch):
    other = {"made_at": "x", "overnight": {"NIFTY": {"prev_date": "2026-12-17", "prev_close": 25660.25}}}
    _world(tmp_path, monkeypatch, sp1=other)
    assert mv.overnight(PLAN, "2026-12-21")["india"]["Nifty"]["close"] == 25808.10
