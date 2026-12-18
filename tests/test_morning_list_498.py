"""Flag 498, its Markets half (18 Dec 2026). Madhav: "morning view in markets tab should also be shown like coming up section. It feels more.
Watch list should only be shown completely upon clicking. We need an expansion button." Lands only after the Markets page (flag 460)."""
import json

import pytest

from jarvis import placekit as K
from jarvis.india import appmap, screenmap
from jarvis.india import places as P
from tests import test_places_india as TPI

india = TPI.india                      # the same small book the India screens' tests use


def _flat(rows):
    return [(r["title"], r.get("sub"), r.get("right")) for r in rows]


def test_the_morning_view_is_one_list_under_its_chip(india):
    secs = [p for p in P.markets()["parts"] if p.get("title") == "Morning view"]
    assert len(secs) == 1 and secs[0]["tags"] == ["view"], "only under its chip (Madhav, 12 Dec)"
    assert "style" not in secs[0], "one card with thin lines, as Coming up is drawn"
    assert secs[0]["more"]["page"]["title"] == "Morning view"
    assert _flat(secs[0]["rows"])[0] == ("US markets", "S&P 500 +0.3%", "Nasdaq +1.4%")
    assert K.problems("markets", P.markets()) == [] and screenmap.markets_problems(P.markets()) == []


@pytest.mark.parametrize("line,want", [
    ("US: S&P 500 +3.3% · Nasdaq +4.5%", [("US markets", "S&P 500 +3.3%", "Nasdaq +4.5%")]),
    ("US: S&P 500 −1.2% · Nasdaq −2.0%", [("US markets", "S&P 500 −1.2%", "Nasdaq −2.0%")]),
    ("US: S&P 500 +0.3%", [("US markets", None, "S&P 500 +0.3%")]),
    ("India VIX 14.17 (−9% vs usual)", [("Fear gauge", "9% below usual", "14.17")]),
    ("India VIX 19.80 (+12% vs usual)", [("Fear gauge", "12% above usual", "19.80")]),
    ("India VIX 15.00 (+0% vs usual)", [("Fear gauge", "About its usual", "15.00")]),
    ("Foreign institutions bought ₹1,473 cr · domestic bought ₹1,350 cr", [("Foreign investors", "Bought", "₹1,473 cr"), ("Indian institutions", "Bought", "₹1,350 cr")]),
    ("Foreign institutions sold ₹13,750 cr · domestic bought ₹5,969 cr", [("Foreign investors", "Sold", "₹13,750 cr"), ("Indian institutions", "Bought", "₹5,969 cr")]),
])
def test_one_fact_a_row(line, want):
    assert _flat(P._morning_rows(line)) == want


def test_a_line_of_another_shape_keeps_its_own_words():
    rows = P._morning_rows("The fear gauge has no reading today")
    assert len(rows) == 1 and "fear gauge" in json.dumps(rows).lower() and rows[0]["icon"] == "moon"


def test_a_watchlist_is_closed_until_it_is_tapped():
    wl = [{"id": "w1", "name": "Watchlist1", "symbols": ["IDEA", "IRFC", "MARICO", "LICI", "TATAPOWER"]}]
    parts = P.watchlist_parts(wl)
    rows = [r for p in parts if p.get("t") == "rows" for r in p["rows"]]
    assert {(r["title"], r["sub"]) for r in rows} == {("Watchlist1", "5 stocks")} and all(r["to"] == K.place("watchlist:w1") for r in rows)
    assert all("right" not in r for r in rows), "with nothing on its right the app draws the arrow"
    assert not any(s in json.dumps(parts) for s in wl[0]["symbols"])


def test_the_screen_map_and_asks_map_know_it():
    m = screenmap.load()["screens"]
    assert set(m["more"]["proof"]) == {"studies", "exams", "record"} <= set(P.PLACES)
    assert next(s for s in m["home"]["sections"] if s["id"] == "did")["look"] == "one list"
    assert next(s for s in m["markets"]["sections"] if s["id"] == "morning_view")["look"] == "one list"
    assert all(w in appmap.for_prompt() for w in ("Track record", "Proof in three"))
