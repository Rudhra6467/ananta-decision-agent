"""20 Dec 2026 (the live-ready read; Madhav in chat: "Yes, stops on" and "attack it before it attacks us"). Four faults found by reading the
finished live path again, each with its scenario here. All switched off: LIVE_ORDERS stays False in code; only these tests switch it on in memory.

511  a live buy is refused while the money stops (ENFORCE) are off;
512  a minute missing from Kite's candles no longer stops the watch from judging the rest of the day;
513  a trade closed by its own backstop at Zerodha is closed in Ananta's record, at its real result;
518  a sell goes only for units Zerodha shows held now, so a backstop that has fired can never be followed by a second sell (a naked short)."""
import datetime as dt

import pytest

from india import orders
from india.live import capital, reconcile, rules, switches
from live_fakes import FakeKite, sent_by_us

SYM = "BANKNIFTY26DEC63400CE"
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
DEC = {"date": "2026-12-18", "index": "BANKNIFTY", "point": "D1", "tradingsymbol": SYM}


def _plan(exit_="NEXTOPEN", **extra):
    return rules.Plan(date="2026-12-18", index="BANKNIFTY", point="D1", exit=exit_, tradingsymbol=SYM, lot=30, price=900.0, expiry="2026-12-29",
                      extra={"index_stop": 63000.0, "intraday_stop": 62400.0, "index_entry": 63400.0, "delta": 0.5, "ask_now": 900.0, **extra})


@pytest.fixture(autouse=True)
def live(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(orders, "HELD_PAUSE_S", 0)
    switches.turn_off(by="Madhav")


def _sells(k):
    return [s for s in k.sent if s[2] and s[2].get("transaction_type") == "SELL"]


# ---------------------------------------------------------------- 511
def test_511_no_live_buy_while_the_money_stops_are_off(monkeypatch):
    assert switches.ENFORCE is False
    k = FakeKite()
    out = orders.enter(k, _plan(), [])
    assert not out["done"] and "money stops are off" in out["why"] and k.sent == []
    assert orders.read_ledger()[-1]["sent"] is False
    monkeypatch.setattr(switches, "ENFORCE", True)
    monkeypatch.setattr(orders, "enforce_block", lambda **kw: None)
    assert orders.enter(k, _plan(), [])["done"] and len(k.sent) == 1


def test_511_a_sell_of_what_is_held_still_goes_with_the_stops_off():
    k = FakeKite(held=30)
    assert orders.exit_now(k, _plan(), 900.0, "stop")["done"] and len(_sells(k)) == 1


# ---------------------------------------------------------------- 518
@pytest.mark.parametrize("held", [0, 10, -30])
def test_518_a_lot_the_backstop_already_sold_is_never_sold_again(held):
    for step in (lambda k: orders.exit_now(k, _plan(), 700.0, "the watch saw the stop"), lambda k: orders.exit_next_open(k, _plan(), 700.0, dt.time(16, 0))):
        k = FakeKite(held=held) if held else FakeKite()
        out = step(k)
        assert not out["done"] and _sells(k) == [] and out["closed"] and "alert" not in out, "nothing held: no sell, and no step telling Madhav to sell"


def test_518_its_old_backstop_is_cleared_when_the_lot_is_already_gone():
    sent_by_us(trigger_ids=[77])
    k = FakeKite()
    out = orders.exit_now(k, _plan(), 700.0, "time", trigger_id=77)
    assert out["backstop"]["done"] and [m for m, u, _ in k.sent] == ["DELETE"]


def test_518_what_cannot_be_read_is_asked_three_times_then_given_to_madhav():
    k, asked = FakeKite(held=30), []

    def down():
        asked.append(1)
        raise ConnectionError("no answer")
    k.positions = down
    out = orders.exit_now(k, _plan(), 700.0, "stop")
    assert not out["done"] and len(asked) == 3 and _sells(k) == [] and "exit " + SYM in out["alert"]
    k2 = FakeKite(held=30)
    real, n = k2.positions, []
    k2.positions = lambda: (n.append(1), (_ for _ in ()).throw(ConnectionError("blink")))[1] if len(n) < 1 else real()
    assert orders.exit_now(k2, _plan(), 700.0, "stop")["done"], "one blink of the line does not stop an exit"


# ---------------------------------------------------------------- 512
class Bars:
    def __init__(self, missing=(), touch=40, late=None):
        self.missing, self.touch, self.late, self.looks = set(missing), touch, late, 0

    def historical(self, *a):
        self.looks += 1
        gone = self.missing if self.late is None or self.looks < self.late else set()
        t0 = dt.datetime(2026, 12, 18, 9, 15)
        return [[(t0 + dt.timedelta(minutes=m)).strftime("%Y-%m-%dT%H:%M:%S+0530"), 63400.0, 63450.0, 62000.0 if m == self.touch else 63300.0, 63400.0, 0]
                for m in range(375) if m not in gone]


def _watch(bars, exit_="ATRSTOP"):
    t = {"m": 15}

    def now():
        t["m"] += 1
        return dt.datetime(2026, 12, 18, 9, 15, 30, tzinfo=IST) + dt.timedelta(minutes=t["m"])
    return orders.watch(bars, _plan(exit_), now=now, sleep=lambda s: None, max_polls=500, dry=True)


@pytest.mark.parametrize("missing", [(), (25,), (16, 25, 39), range(20, 39)])
def test_512_a_missing_minute_never_blinds_the_rest_of_the_day(missing):
    out = _watch(Bars(missing))
    assert out["minute"] == 40 and "touched" in out["why"]


def test_512_a_minute_that_comes_late_is_still_judged():
    out = _watch(Bars(missing=(40,), touch=40, late=30))                       # its own touch minute is missing, and comes a few looks later
    assert out["minute"] == 40 and "touched" in out["why"]


def test_512_one_gap_is_not_called_blind_and_a_long_one_is_said_once():
    assert _watch(Bars((25,), touch=None))["alerts"] == []
    assert len(_watch(Bars(range(20, 60), touch=None))["alerts"]) == 1


# ---------------------------------------------------------------- 513
LEDGER = [{"step": "after", "ok": True, "what": "entry", "qty": 30, "answer": {"order_id": "A1"}, "decision": DEC},
          {"step": "after", "ok": True, "what": "gtt", "answer": {"trigger_id": 7}, "decision": DEC}]
TRADES = [{"order_id": "A1", "tradingsymbol": SYM, "transaction_type": "BUY", "quantity": 30, "average_price": 900.0, "fill_timestamp": "2026-12-18 09:30:05"},
          {"order_id": "G9", "tradingsymbol": SYM, "transaction_type": "SELL", "quantity": 30, "average_price": 700.0, "fill_timestamp": "2026-12-18 10:30:05"}]


def _gtt(id_=7, status="triggered", order="G9"):
    return {"id": id_, "status": status, "condition": {"tradingsymbol": SYM}, "orders": [{"result": {"order_result": {"status": "success", "order_id": order}}}]}


def test_513_a_trade_its_backstop_closed_is_closed_at_its_real_result():
    f = reconcile.fills(LEDGER, TRADES, [_gtt()])
    assert [(x["what"], x["side"]) for x in f] == [("entry", "BUY"), ("backstop", "SELL")]
    t = capital.live_trades(f, [])
    assert len(t) == 1 and not t[0]["open"] and t[0]["net_rs"] == -6000.0 - capital.FEE_RS_PER_TRADE
    assert reconcile.trades_today(f, "2026-12-18")[0]["net_rs"] == -6000.0
    assert reconcile.differences(LEDGER, TRADES, {"net": []}, [_gtt()], []) == [], "our own backstop is not an unknown trade"


def test_513_only_our_own_fired_backstop_counts():
    for g in (_gtt(id_=8), _gtt(status="active"), _gtt(order="")):
        assert reconcile.fired(LEDGER, [g]) == {}
        assert any("did not send" in x for x in reconcile.differences(LEDGER, TRADES, {"net": []}, [g], []))


def test_the_master_switch_is_off_in_code():
    src = open(switches.__file__).read()
    assert "\nLIVE_ORDERS = False\n" in src and "\nENFORCE = False\n" in src
