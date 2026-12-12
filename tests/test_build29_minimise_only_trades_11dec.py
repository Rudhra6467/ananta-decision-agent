"""11 Dec 2026, build 29 (Madhav, Thu 10 Dec ~19:25, two photos: "Options and watchlist items should also open the same way, but doesn't
need minimise, when dragged down, it closes. Not everything needs that action right?" and Activity's held stock opening "Your Zerodha
holdings"): only a trade's own page can be minimised; every other sheet closes when dragged down; Markets' Options box and watchlist rows
open in the sheet; a held stock in Activity opens its trade details; the options line's own trade rows open their page."""
from pathlib import Path

from jarvis import placekit as K
from jarvis.india import places as P

APP = Path(__file__).resolve().parents[1] / "jarvis" / "app"
PLACE = (APP / "src" / "place.tsx").read_text()
BODY = PLACE.split("function PlaceSheet(", 1)[1].split("\nfunction ", 1)[0]

OPT = {"date": "2026-12-08", "index": "BANKNIFTY", "exit": "ATRSTOP",
       "legs": {"option": {"net_rs_realistic": -1520.0, "tradingsymbol": "BANKNIFTY26DEC59000PE", "entry_realistic": 410.0, "exit": 360.0, "lot": 30}}}
LEDGER = {"for_session": "2026-12-08", "symbol": "CIPLA", "side": "BUY", "filled": True, "qty": 3, "price": 1500.0, "value_inr": 4500.0}


def test_minimise_is_only_for_a_trade_page():
    assert 'const canMini = page?.sheet === "mini";' in BODY
    assert "if (cm) {" in BODY and "const stops = [0, b, 1];" in BODY, "a trade's page: full, 78% or minimised"
    assert "{canMini ? (" in BODY, "the minimise button only on a trade's page"
    assert "else if (canMini) settle(1); else dismiss(0);" in BODY, "a pull down past the top: minimise a trade's page, close the rest"


def test_every_other_sheet_closes_when_dragged_down():
    assert "if (past > bigPx * 0.22 || (g.vy > 0.75 && past > 0) || (g.vy > 1.4 && g.dy > 40)) { keep.current.dismiss(v); return; }" in BODY
    assert "keep.current.settle(Math.abs(aim) < Math.abs(aim - b) ? 0 : b, v);" in BODY, "otherwise full or 78%, never the bar"


def test_markets_rows_open_in_the_sheet():
    assert 'const rowInSheet = (r: any) => (r && r.to && r.to.place && !r.to.as ? { ...r, to: { ...r.to, as: "sheet", full: true } } : r);' in PLACE
    assert 'if (data?.name === "markets") rows = (rows || []).map(rowInSheet);' in PLACE


def test_trade_pages_are_marked_mini_and_others_not():
    assert P.option_trade_page(OPT)["sheet"] == "mini"
    assert P.managed_trade_page(LEDGER)["sheet"] == "mini"
    assert P.practice_trade_page("closed", {"coin": "BTC", "exit_date": "2026-12-01", "net_usd": 1.0})["sheet"] == "mini"
    assert "sheet" not in K.page("Options", [K.line("x")], ask_q="q"), "a plain page is not minimised"


def test_a_held_stock_opens_its_trade_details(monkeypatch):
    monkeypatch.setattr(P, "_jsonl", lambda path: [LEDGER] if "ledger" in str(path) else [])
    pg = P.position_page({"symbol": "CIPLA", "qty": 3, "last": 1550.0, "value_inr": 4650.0, "pnl_pct": 3.3}, 1500.0)
    assert pg["title"] == "Position" and pg["sheet"] == "mini"
    kv = next(x for x in pg["parts"] if x.get("t") == "kv")
    assert len(kv["rows"]) == 6, "shares, in, now, value, result, held since"
    its = next(x for x in pg["parts"] if x.get("t") == "rows" and x.get("title") == "Its trades")
    assert its["rows"][0]["to"]["page"]["title"] == "Trade", "each buy or sell opens its own Trade page"
    assert K.problems("page", pg) == []


def test_the_options_lines_own_trade_rows_open_their_page():
    row = P._with_page(OPT)
    assert row["to"]["page"]["title"] == "Options trade"


def test_words_on_the_screen_count_the_first_chip_only():
    pl = {"parts": [K.chips([{"id": "all", "label": "All"}, {"id": "b", "label": "B"}]),
                    {**K.rows("A", [K.row("one two three")]), "tags": ["all"]},
                    {**K.rows("B", [K.row("four five six seven")]), "tags": ["b"]}]}
    assert K.words_shown(pl) < K.words_on(pl)
