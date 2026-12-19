"""12 Dec 2026, flag 457 (a fix; Madhav, 11 Dec ~18:55, two photos): tapping an options trade in Activity or Trade history opened the
options line page, and a stock trade "Your Zerodha holdings": "how can I know about the trade then?". The cause was the service: since
5 Dec (flag 385, 933b3dde) Open now and Trade history rows pointed at the Options place and the holdings place. Every trade row now opens
that trade's own page, and a record whose page cannot be built opens a small trade page with Ask, never a line or holdings page. The app
draws whatever "to" the row carries, so these also check that the app never rewrites a trade row's page."""
from pathlib import Path

from jarvis import placekit as K
from jarvis.india import places as P

APP_PLACE = (Path(__file__).resolve().parents[1] / "jarvis" / "app" / "src" / "place.tsx").read_text()
LINE_PLACES = {"options", "holdings", "options_pnl", "stocks", "stocks_pnl"}

OPT = {"date": "2026-12-08", "index": "BANKNIFTY", "exit": "ATRSTOP", "dir": -1,
       "legs": {"option": {"net_rs_realistic": -1520.0, "tradingsymbol": "BANKNIFTY26DEC59000PE", "entry_realistic": 410.0, "exit": 360.0, "lot": 30}}}
LEDGER = {"for_session": "2026-12-08", "symbol": "CIPLA", "side": "BUY", "filled": True, "qty": 3, "price": 1500.0, "value_inr": 4500.0,
          "cost_inr": 12.0, "why": "a test buy", "stop": 1300.0}


def _is_trade_page(to) -> bool:
    return isinstance(to, dict) and "page" in to and to["page"].get("title") in ("Options trade", "Trade", "Position", "Practice trade")


def _no_line_place(to):
    assert not (isinstance(to, dict) and str(to.get("place", "")).split(":")[0] in LINE_PLACES), to


def _fake_books(monkeypatch, opt=OPT, led=LEDGER):
    monkeypatch.setattr(P.IS, "_sp1_outcomes", lambda: [opt])
    monkeypatch.setattr(P.IS, "_safe", lambda f, *a, **k: f(*a, **k))
    monkeypatch.setattr(P, "_jsonl", lambda path: [led] if "ledger" in str(path) else [])


def test_trade_history_rows_open_the_trade_not_the_line(monkeypatch):
    _fake_books(monkeypatch)
    ev = P._history(True)
    assert len(ev) == 2
    for _d, _o, r in ev:
        _no_line_place(r.get("to"))
        assert _is_trade_page(r.get("to")), r
        assert r["to"]["page"].get("sheet") == "mini"


def test_a_broken_record_still_opens_a_trade_page(monkeypatch):
    _fake_books(monkeypatch)

    def boom(_r):
        raise ValueError("odd record")

    monkeypatch.setattr(P, "option_trade_page", boom)
    monkeypatch.setattr(P, "managed_trade_page", boom)
    for _d, _o, r in P._history(True):
        _no_line_place(r.get("to"))
        pg = r["to"]["page"]
        assert pg["title"] == "Trade" and pg.get("sheet") == "mini"
        assert K.problems("page", pg) == []
        assert any(p.get("t") == "rows" for p in pg["parts"]), "an Ask action is on it"


def test_open_now_stock_opens_its_trade_details(monkeypatch):
    monkeypatch.setattr(P, "_jsonl", lambda path: [LEDGER] if "ledger" in str(path) else [])
    rows = P.open_now_rows(clk={}, managed={"holdings": [{"symbol": "CIPLA", "qty": 3, "avg": 1500.0, "last": 1550.0, "value_inr": 4650.0, "pnl_pct": 3.3}]})
    stock = [r for r in rows if r.get("kind") == "stocks"]
    assert len(stock) == 1
    _no_line_place(stock[0]["to"])
    assert stock[0]["to"]["page"]["title"] == "Position"
    its = [p for p in stock[0]["to"]["page"]["parts"] if p.get("t") == "rows" and p.get("title") == "Its trades"][0]
    assert its["rows"][0]["to"]["page"]["title"] == "Trade", "each buy or sell opens its own Trade page"


def test_open_now_stock_fallback_is_a_trade_page(monkeypatch):
    def boom(*_a, **_k):
        raise ValueError("odd record")

    monkeypatch.setattr(P, "position_page", boom)
    rows = P.open_now_rows(clk={}, managed={"holdings": [{"symbol": "CIPLA", "qty": 3, "value_inr": 4650.0}]})
    _no_line_place(rows[0]["to"])
    assert rows[0]["to"]["page"]["title"] == "Trade"


def test_activity_dated_rows_open_the_trade(monkeypatch):
    import datetime as dt
    today = dt.date.today().isoformat()
    _fake_books(monkeypatch, opt={**OPT, "date": today}, led={**LEDGER, "for_session": today})
    rows = [r for _d, _o, r in P._events(True) if r.get("kind") in ("options", "stocks")]
    assert {r["kind"] for r in rows} == {"options", "stocks"}
    for r in rows:
        _no_line_place(r.get("to"))
        assert _is_trade_page(r.get("to")), r


def test_the_line_pages_stay_reachable_from_their_own_pages():
    pg = P.option_trade_page(OPT)
    acts = [p for p in pg["parts"] if p.get("t") == "rows" and p.get("title") == "Want to know more?"][0]["rows"]
    assert any((a.get("to") or {}).get("place") == "options" for a in acts), "All options trades, from the trade's own page"
    assert "options" in P.PLACES and "holdings" in P.PLACES


def test_the_app_follows_a_trade_rows_page_and_never_rewrites_it():
    assert 'if (to.page && to.as !== "screen") { openSheet({ page: to.page, key: `p${nextId++}` }); return; }' in APP_PLACE
    assert "onPress={() => go(r.to)}" in APP_PLACE, "a row's tap is the row's own 'to'"
    # the one rewrite of a row's target (Markets, 11 Dec) touches only a place, never a page
    assert "const rowInSheet = (r: any) => (r && r.to && r.to.place && !r.to.as ?" in APP_PLACE
    assert 'if (data?.name === "markets") rows = (rows || []).map(rowInSheet);' in APP_PLACE
