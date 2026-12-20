"""11 Dec 2026, flag 431: route B's second stop (no second entry on a day the first trade lost more than half its premium; Madhav, 4 Dec)
was built but never fed. The entry path now gives it the day's earlier options trades from the ledger and Zerodha's trades (GET), each open
one marked at Zerodha's last price; any doubt counts as a loss. Switched off: while ENFORCE is off nothing is read. Stand-in data."""
import json

import pytest

from india import orders
from india.live import reconcile, rules, switches


@pytest.fixture(autouse=True)
def live_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    switches.turn_off(by="Madhav")


SYM = "BANKNIFTY26DEC64300CE"


def _fill(oid, what, side, qty, price, at="2026-12-14 09:15:20", sym=SYM, point="D0"):
    return {"order_id": oid, "date": "2026-12-14", "index": "BANKNIFTY", "point": point, "tradingsymbol": sym, "what": what, "side": side,
            "qty": qty, "price": price, "at": at}


def test_closed_first_trade_counts_its_result():
    rows = reconcile.trades_today([_fill("O2", "exit", "SELL", 30, 500.0, at=""), _fill("O1", "entry", "BUY", 30, 1200.0)], "2026-12-14")
    assert rows == [{"tradingsymbol": SYM, "point": "D0", "premium_rs": 36000.0, "net_rs": -21000.0, "open": False}]


def test_open_first_trade_is_marked_at_the_last_price_or_counted_lost():
    f = [_fill("O1", "entry", "BUY", 30, 1200.0)]
    marked = reconcile.trades_today(f, "2026-12-14", [{"exchange": "NFO", "tradingsymbol": SYM, "last_price": 1100.0}])
    assert marked[0]["net_rs"] == -3000.0 and marked[0]["open"] is True
    blind = reconcile.trades_today(f, "2026-12-14", [])
    assert blind[0]["net_rs"] == -36000.0                                            # any doubt is a no


def test_order_is_by_entry_and_other_days_are_left_out():
    f = [_fill("O3", "entry", "BUY", 30, 900.0, at="2026-12-14 10:15:30", sym="BANKNIFTY26DEC64000PE", point="D3"),
         _fill("O1", "entry", "BUY", 30, 1200.0), {**_fill("O0", "entry", "BUY", 30, 50.0), "date": "2026-12-11"}]
    rows = reconcile.trades_today(f, "2026-12-14", [{"tradingsymbol": SYM, "last_price": 1300}, {"tradingsymbol": "BANKNIFTY26DEC64000PE", "last_price": 900}])
    assert [r["point"] for r in rows] == ["D0", "D3"] and rows[0]["net_rs"] == 3000.0


class _K:
    def __init__(self, trades=None, fail=False):
        self._t, self._fail = trades or [], fail

    def positions(self):
        return {"net": [{"exchange": "NFO", "tradingsymbol": SYM, "quantity": 0, "last_price": 400.0}]}

    def get(self, path, params=None, raw=False):      # 20 Dec (flag 513): the fired backstops are read beside the trades
        return []

    def trades(self):
        if self._fail:
            raise RuntimeError("read failed")
        return self._t


def _plan():
    return rules.Plan(date="2026-12-14", index="BANKNIFTY", point="D3", exit="NEXTOPEN", tradingsymbol="BANKNIFTY26DEC64000PE", lot=30, price=900.0,
                      extra={"ask_now": 900.0})


def _ledger(tmp_path):
    p = orders.ledger_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    d = {"date": "2026-12-14", "index": "BANKNIFTY", "point": "D0", "tradingsymbol": SYM}
    p.write_text("".join(json.dumps(x) + "\n" for x in (
        {"step": "after", "ok": True, "what": "entry", "answer": {"order_id": "O1"}, "decision": d},
        {"step": "after", "ok": True, "what": "exit", "answer": {"order_id": "O2"}, "decision": d})))


def test_the_entry_path_feeds_route_b_the_days_trades(tmp_path, monkeypatch):
    _ledger(tmp_path)
    seen = {}
    monkeypatch.setattr(orders, "enforce_block", lambda book="stocks", trades_today=None, path=None: seen.update(book=book, t=trades_today) or "stop here")
    trades = [{"order_id": "O1", "transaction_type": "BUY", "quantity": 30, "average_price": 1200.0, "fill_timestamp": "2026-12-14 09:15:20"},
              {"order_id": "O2", "transaction_type": "SELL", "quantity": 30, "average_price": 500.0, "fill_timestamp": "2026-12-14 11:00:00"}]
    assert orders._prepare(_K(trades), _plan(), [])[3] == "stop here"
    assert seen["book"] == "options" and seen["t"] is None                           # ENFORCE off: nothing read
    monkeypatch.setattr(switches, "ENFORCE", True)
    orders._prepare(_K(trades), _plan(), [])
    assert seen["t"] == [{"tradingsymbol": SYM, "point": "D0", "premium_rs": 36000.0, "net_rs": -21000.0, "open": False}]
    from india.live import survival
    assert survival.second_entry_blocked(seen["t"]) is True                         # lost 58% of its premium: no second entry
    orders._prepare(_K(fail=True), _plan(), [])
    assert survival.second_entry_blocked(seen["t"]) is True                         # Zerodha's trades unreadable after an entry: a no
