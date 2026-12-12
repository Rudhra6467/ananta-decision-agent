"""10 Dec 2026 (Madhav, 09:00 photos): a trade row in More -> Trade history or Activity -> Trades opens that trade's own page, not the
Options place; Activity's Trades chip carries a sub-filter by trade type and every trade row says its kind."""
from jarvis import placekit as K
from jarvis.india import places as P

OPT = {"date": "2026-12-08", "index": "BANKNIFTY", "exit": "ATRSTOP",
       "legs": {"option": {"net_rs_realistic": -1520.0, "tradingsymbol": "BANKNIFTY26DEC59000PE", "entry_realistic": 410.0, "exit": 360.0, "lot": 30}}}
LEDGER = {"for_session": "2026-12-08", "symbol": "CIPLA", "side": "BUY", "filled": True, "qty": 3, "price": 1500.0, "value_inr": 4500.0,
          "cost_inr": 12.0, "why": "a test buy", "stop": 1300.0}


def test_option_trade_page_is_the_trade_page():
    pg = P.option_trade_page(OPT)
    assert pg["title"] == "Options trade"
    assert K.problems("page", pg) == []


def test_managed_trade_page_is_the_trade_page():
    pg = P.managed_trade_page(LEDGER)
    assert pg["title"] == "Trade"
    assert K.problems("page", pg) == []


def test_trade_history_rows_open_a_page(monkeypatch):
    monkeypatch.setattr(P.IS, "_sp1_outcomes", lambda: [OPT])
    monkeypatch.setattr(P.IS, "_safe", lambda f, *a, **k: f(*a, **k))
    monkeypatch.setattr(P, "_jsonl", lambda path: [LEDGER] if "ledger" in str(path) else [])
    ev = P._history(True)
    assert len(ev) == 2
    for _d, _o, r in ev:
        assert "page" in (r.get("to") or {}), r
        assert r.get("kind") in ("options", "stocks")
    assert {r["to"]["page"]["title"] for _d, _o, r in ev} == {"Options trade", "Trade"}


def test_activity_trades_has_a_type_sub_filter():
    assert [c["id"] for c in P.TRADE_KINDS] == ["all", "options", "stocks", "practice"]
    act = P.activity(True)
    chips = act["parts"][0]
    assert chips["t"] == "chips" and chips["sub"]["trade"] == P.TRADE_KINDS


def test_practice_row_opens_its_page():
    r = P._practice_row("closed", {"coin": "BTC", "exit_date": "2026-12-01", "net_usd": 12.5, "why": "exit: stop", "campaign": None})
    assert r["kind"] == "practice" and r["to"]["page"]["title"] == "Practice trade"
    assert K.problems("page", r["to"]["page"]) == []
