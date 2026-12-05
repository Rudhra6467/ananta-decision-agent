"""Flag 385 (Madhav in chat, 3 Dec evening, yes): trades on the screens. Activity gets 'Open now' and a 'Practice trades' box; More gets
'Trade history' (every options and managed-book trade, newest first, All / Options / Stocks, 25 more at a time) and 'Practice trades' (the
research book's open and closed trades, 25 more at a time) with an 'Analyse them with Ananta' button. Display only."""
import json

import pytest

from jarvis import placekit as K
from jarvis.india import places as P
from jarvis.india import surfaces as IS
from jarvis.india import views


def _outcome(day, net, sym="BANKNIFTY26DEC55000PE"):
    return {"date": day, "index": "BANKNIFTY", "dir": -1, "exit": "ATRSTOP",
            "legs": {"option": {"tradingsymbol": sym, "entry_realistic": 400.0, "lot": 30, "exit": 380.0, "net_rs_realistic": net}}}


@pytest.fixture
def data(tmp_path, monkeypatch):
    led = tmp_path / "paper" / "managed"
    led.mkdir(parents=True)
    (led / "ledger.jsonl").write_text("\n".join(json.dumps(r) for r in [
        {"for_session": "2026-11-02", "symbol": "CIPLA", "side": "BUY", "qty": 6, "price": 1384.38, "value_inr": 8306, "filled": True},
        {"for_session": "2026-12-04", "symbol": "TATAPOWER", "side": "SELL", "qty": 16, "price": 326.7, "value_inr": 5227, "filled": True},
        {"for_session": "2026-12-04", "symbol": "XYZ", "side": "BUY", "qty": 1, "filled": False}]) + "\n")
    monkeypatch.setattr(IS, "DATA", tmp_path)
    outs = [_outcome(f"2026-11-{d:02d}", (-1) ** d * 100.0 * d) for d in range(3, 30)]          # 27 scored options trades
    monkeypatch.setattr(IS, "_sp1_outcomes", lambda data=None: outs)
    monkeypatch.setattr(views, "open_positions", lambda: [{"coin": "TECHM", "campaign": "CTL", "since": "2026-12-04", "pnl_pct": 0.7}])
    monkeypatch.setattr(views, "closed_trades", lambda limit=40: [{"coin": "INFY", "campaign": "BRK", "exit_date": "2026-12-03", "net_usd": -3048.16, "why": "exit: stop"}])
    monkeypatch.setattr(P, "_name", lambda s: str(s))
    return outs


def test_trade_history_lists_every_trade_newest_first_with_filters_and_25_at_a_time(data):
    pg = P.PLACES["trades"](full=True)
    assert K.problems("trades", pg) == []
    chips = next(p for p in pg["parts"] if p["t"] == "chips")
    assert [c["id"] for c in chips["items"]] == ["all", "options", "stocks"]
    rows = next(p for p in pg["parts"] if p["t"] == "rows")
    assert rows["title"] == "Newest first · 25 of 29" and len(rows["rows"]) == 25
    assert rows["rows"][0]["title"] == "Sold TATAPOWER" and rows["rows"][0]["tag"] == "stocks"       # 4 Dec, newest
    assert rows["rows"][1]["tag"] == "options" and rows["rows"][1]["right"].startswith(("+₹", "−₹"))
    more = next(p for p in pg["parts"] if p["t"] == "link")
    assert more["label"] == "4 more trades" and more["to"] == K.place("trades:50")
    pg2 = P.paged_place("trades:50")(full=True)
    assert sum(len(p.get("rows") or []) for p in pg2["parts"] if p["t"] == "rows") == 29 and not any(p["t"] == "link" for p in pg2["parts"])
    assert all("XYZ" not in r["title"] for r in next(p for p in pg2["parts"] if p["t"] == "rows")["rows"])          # an unfilled order is no trade


def test_practice_trades_open_and_closed_with_the_analyse_button(data):
    pg = P.PLACES["practice"](full=True)
    assert K.problems("practice", pg) == []
    btn = pg["parts"][0]["rows"][0]
    assert btn["title"] == "Analyse them with Ananta" and btn["to"] == K.ask(P.ANALYSE_Q)
    rows = next(p for p in pg["parts"] if p["t"] == "rows" and p["title"].startswith("1 open"))["rows"]
    assert [(r["title"], r["tag"]) for r in rows] == [("TECHM", "open"), ("INFY", "closed")]
    assert rows[1]["right"] == "−₹3,048" and "stop" in rows[1]["sub"]


def test_activity_has_open_now_and_the_practice_box(data, monkeypatch):
    monkeypatch.setattr(P, "_clk", lambda: {})
    monkeypatch.setattr(IS, "_managed", lambda: {"holdings": [{"symbol": "CIPLA", "qty": 6, "last": 1470.0, "value_inr": 8820, "pnl_pct": 6.2, "avg": 1384.38}]})
    monkeypatch.setattr(P, "_events", lambda full=True: [])
    pg = P.PLACES["activity"](full=True)
    on = next(p for p in pg["parts"] if p.get("title") == "Open now")
    assert on["tags"] == ["all", "trade"] and on["rows"][0]["title"] == "CIPLA" and on["rows"][0]["right"] == "+6.2%"
    assert "In ₹1,384" in on["rows"][0]["sub"] and "now ₹1,470" in on["rows"][0]["sub"]
    box = next(p for p in pg["parts"] if p.get("title") == "Practice trades")
    assert box["more"] == K.place("practice") and box["count"] == 2


def test_an_open_options_lot_is_in_open_now(monkeypatch):
    from jarvis.india import livesession

    lot = {"index": "BANKNIFTY", "option": "55000 PE", "option_fill": 410.0, "option_price_now": 455.5, "paper_move_inr_per_lot": 1365, "exit": "NEXTOPEN"}
    monkeypatch.setattr(livesession, "options_today", lambda clk, fetch=None: {"taken": [lot]})
    rows = P.open_now_rows(clk={"state": "closed"}, fetch=lambda *a: {}, managed={"holdings": []})
    assert rows[0]["title"] == "Bank Nifty 55000 PE" and rows[0]["right"] == "+₹1,365" and "In ₹410" in rows[0]["sub"]


def test_more_has_the_two_tiles_and_guests_get_neither_page(data):
    more = P.PLACES["more"](full=True)
    t = next(p for p in more["parts"] if p.get("t") == "tiles" and p.get("title") == "Trades")
    assert [x["to"] for x in t["items"]] == [K.place("trades"), K.place("practice")]
    assert K.problems("more", more) == []
    for n in ("trades", "practice"):
        assert P.PLACES[n](full=False)["ready"] is False and n not in P.GUEST_PLACES
    assert P.paged_place("nothing:50") is None and P.paged_place("trades:x") is None
