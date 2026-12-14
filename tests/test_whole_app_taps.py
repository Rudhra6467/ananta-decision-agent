"""The whole-app tap check (the app change checklist, point 13; Madhav, 12 Dec 2026: "We kept missing some while applying changes and it's
also getting effected after the changes every time. So let's plan on advance for these issues"). Every India place is built from fixed
inputs, and every row's, box's and header's tap is checked against the screen map (docs/knowledge/screen_map.json): no dead tap, no place
that does not exist, trade rows open their trade page, index rows and boxes open their index page, only trade pages minimise, and
placekit.problems is clean. The never-again list keeps its tests here too.

The same check runs on real data as a dry run, on the Mac only: ~/ananta_runs/markets_1219/real_taps.py (it prints counts, no figures)."""
import json
from pathlib import Path

import pytest

from jarvis import placekit as K
from jarvis.india import places as IP
from jarvis.india import screenmap as SM
from tests.test_places import _check_taps
from tests.test_places_india import HOLD, india  # noqa: F401  (the fixture: fixed inputs, no live data)

ROOT = Path(__file__).resolve().parents[1]
APP = ROOT / "jarvis" / "app" / "src"


def test_the_screen_map_is_one_file_with_every_kind_of_row():
    m = SM.load()
    assert set(m["row_kinds"]) >= {"trade", "index", "stock", "watchlist", "holding", "info"}
    assert m["minimise"]["titles"] == m["row_kinds"]["trade"]["titles"] == ["Options trade", "Trade", "Position", "Practice trade"]
    assert set(m["screens"]) >= {"markets", "home", "activity", "more", "index_page", "stock_page", "watchlist_page"}
    assert set(m["screens"]["index_page"]["places"]) <= set(IP.PLACES)


@pytest.mark.parametrize("name", sorted(IP.PLACES))
def test_every_india_place_taps_where_the_screen_map_says(india, name):
    p = IP.PLACES[name](full=True)
    assert K.problems(name, p) == []
    assert SM.problems(name, p) == []
    assert _check_taps(p, set(IP.PLACES) | {"needs", "notices", "openlist"}) == []


def test_markets_against_its_map(india):
    m = IP.markets()
    assert SM.markets_problems(m) == []


# ---------------------------------------------------------------------------------------------- the never-again list
def test_trade_rows_open_the_trade_flags_445_and_457(india):
    """Flags 445 and 457 (Madhav, 11 Dec: "When I open on any option trade in activity tab or in trades ... it is showing this page, options
    line page"): every trade row opens its own trade page, never the options line or the holdings."""
    titles = set(SM.load()["row_kinds"]["trade"]["titles"])
    for name in ("activity", "trades", "practice"):
        p = IP.PLACES[name](full=True)
        rows = [r for x in p["parts"] for r in x.get("rows") or [] if r.get("tag") == "trade"]
        for r in rows:
            assert (r.get("to") or {}).get("page", {}).get("title") in titles, (name, r.get("title"))
        assert SM.problems(name, p) == []


def test_a_trade_row_on_markets_opens_its_trade_page_too(india, monkeypatch):
    monkeypatch.setattr(IP.IS, "_option_open", lambda x, clk: True)
    lot = {"index": "BANKNIFTY", "option": "59000 PE", "option_fill": 410.0, "option_price_now": 430.0, "paper_move_inr_per_lot": 600, "lot": 30}
    sec = IP.options_live({"state": "open", "latest_session": "2026-12-14", "today_india": "2026-12-14"}, {}, ot={"day": "2026-12-14", "taken": [lot]})
    trade = [r for r in sec["rows"] if r.get("tag") == "trade"]
    assert trade and trade[0]["to"]["page"]["title"] == "Options trade" and trade[0]["to"]["page"]["sheet"] == "mini"
    assert sec["more"] == {"place": "options"}, "the line's own page is reached from its header"


def test_minimise_only_on_trade_pages(india):
    for name in sorted(IP.PLACES):
        assert not [x for x in SM.problems(name, IP.PLACES[name](full=True)) if "minimise" in x]
    body = (APP / "place.tsx").read_text().split("function PlaceSheet(", 1)[1].split("\nfunction ", 1)[0]
    assert 'const canMini = page?.sheet === "mini";' in body


def test_markets_rows_open_in_the_sheet(india):
    """Build 29 (Madhav, 10 Dec: "Options and watchlist items should also open the same way"): a Markets row that opens a place opens it in
    the sheet; the new rows (indices, watchlists, movers) are places, so they do too."""
    place = (APP / "place.tsx").read_text()
    assert 'if (data?.name === "markets") rows = (rows || []).map(rowInSheet);' in place
    m = IP.markets()
    for p in m["parts"]:
        if p.get("title") in ("Indian indices", "Watchlists", "Top movers from Ananta's scan"):
            assert all("place" in r["to"] for r in p.get("rows") or []), p.get("title")


def test_search_is_pinned_on_markets_flag_440(india):
    m = IP.markets()
    assert m["search"] == {"hint": "Search a stock or company", "list": "stocklist", "place": "stock:"}
    assert 'const pinSearch = name === "markets" && !!data?.search' in (APP / "placescreen.tsx").read_text()


def test_coming_up_is_on_markets_and_last_on_the_overview_flag_439(india, monkeypatch):
    rows = [{"date": __import__("datetime").date(2099, 1, 1), "title": "RBI rate decision", "sub": "Thu 1 Jan"}]
    monkeypatch.setattr(IP, "coming_up", lambda hs, mv, **k: rows)
    m = IP.markets()
    overview = [p.get("title") for p in m["parts"] if "all" in (p.get("tags") or [])]
    assert overview[-1] == "Coming up"
    assert SM.markets_problems(m) == []
