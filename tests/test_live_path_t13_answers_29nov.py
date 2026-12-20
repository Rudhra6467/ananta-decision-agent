"""29 Nov 2026: the live path after pre-live T13 and flag 305's measure (Madhav's yes in chat, flags 338 and 340). Fake Kite only."""
import datetime as dt
import json

import pytest

from india import orders
from india.live import switches
from india.live.rules import Plan
from live_fakes import FakeKite, sent_by_us

BN = Plan("2026-12-07", "BANKNIFTY", "D0", "NEXTOPEN", "BANKNIFTY26DEC63400CE", 30, 1000.0, extra={"delta": 0.5, "index_entry": 63400.0, "intraday_stop": 62200.0})   # 17 Dec (flag 449)
STOP = Plan("2026-12-07", "BANKNIFTY", "D1", "ATRSTOP", "BANKNIFTY26DEC63400CE", 30, 1000.0,
            extra={"delta": 0.5, "index_entry": 63400.0, "index_stop": 63000.0})


@pytest.fixture(autouse=True)
def live_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))


@pytest.fixture
def switched_on(monkeypatch):
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(orders, "_stops_on", lambda: True)          # 20 Dec (flag 511): a live buy needs the money stops on
    switches.turn_off(by="Madhav")


def test_the_next_open_amo_is_priced_to_fill_on_a_gap_down(switched_on):
    assert orders.amo_sell_price(1000.0) == 700.0 and orders.amo_sell_price(0.10) == 0.05
    k = FakeKite(held=30)
    assert orders.exit_next_open(k, BN, 1000.0, dt.time(16, 0))["done"]
    method, url, data = k.sent[0]
    assert url.endswith("/orders/amo") and data["transaction_type"] == "SELL" and data["price"] == 700.0
    assert orders.exit_request(BN, 1000.0)["data"]["price"] == 994.90          # an exit now keeps its narrow band


def test_an_exit_deletes_the_backstop_so_it_cannot_sell_twice(switched_on):
    k = FakeKite(held=30)
    sent_by_us(trigger_ids=[905])
    out = orders.exit_now(k, STOP, 1000.0, "the Mac saw the index stop", trigger_id=905)
    assert out["done"] and out["backstop"]["done"]
    assert [(m, u.rsplit("/", 1)[-1]) for m, u, _ in k.sent] == [("POST", "regular"), ("DELETE", "905")]
    k2 = FakeKite(held=30)
    k2.fail_sends = 0
    other = Plan(**{**STOP.__dict__, "point": "D2"})       # 2 Dec (review H2): a second exit for the same decision is refused, so another one
    out2 = orders.exit_now(k2, other, 1000.0, "time exit")                      # no backstop known: nothing else is sent
    assert out2["done"] and "backstop" not in out2 and len(k2.sent) == 1


def test_a_failed_backstop_delete_tells_madhav_and_the_exit_stands(switched_on, monkeypatch):
    k = FakeKite(held=30)
    k._gtts = [{"id": 905, "status": "active", "condition": {"tradingsymbol": STOP.tradingsymbol}}]   # 2 Dec (H2): still live, so truly failed
    real = orders._http

    def flaky(kite, req):
        if req["what"] == "gtt_delete":
            raise RuntimeError("HTTP 500")
        return real(kite, req)
    monkeypatch.setattr(orders, "_http", flaky)
    out = orders.exit_now(k, STOP, 1000.0, "index stop", trigger_id=905)
    assert out["done"] and not out["backstop"]["done"] and "GTT, delete the trigger on BANKNIFTY26DEC63400CE" in out["backstop"]["alert"]


def test_the_amo_deadline_alerts_from_18_00_ist_until_the_window_shuts():
    assert orders.amo_deadline(BN, False, dt.time(17, 59))["alert"] is None
    assert "not at Zerodha yet" in orders.amo_deadline(BN, False, dt.time(18, 0))["alert"]
    assert orders.amo_deadline(BN, False, dt.time(2, 0))["alert"]              # the small hours before the open still count
    assert orders.amo_deadline(BN, True, dt.time(20, 0))["alert"] is None
    assert orders.amo_deadline(BN, False, dt.time(9, 30))["alert"] is None     # the window has shut; the morning check takes over


def test_the_morning_check_says_when_no_reprice_was_tried(switched_on):
    out = orders.morning_check(FakeKite(), BN, "A1", filled=False, t_ist=dt.time(9, 21))
    assert out["why"] == "not filled, and no new price to re-price with" and "alert" in out


def test_a_0915_entry_is_priced_off_the_0915_ask(switched_on):
    d0 = Plan("2026-12-07", "BANKNIFTY", "D0", "NEXTOPEN", "BANKNIFTY26DEC63400CE", 30, 1000.0, extra={"ask_0915": 1060.0, **{"delta": 0.5, "index_entry": 63400.0, "intraday_stop": 62200.0}})
    r = orders.entry_reference(d0)
    assert r.price == 1060.0 and r.extra["decision_quote"] == 1000.0
    assert orders.entry_request(r)["data"]["price"] == 1065.40                  # 1060 + 0.5% (1065.30) + 2 ticks, on the step
    d1 = Plan("2026-12-07", "BANKNIFTY", "D1", "NEXTOPEN", "BANKNIFTY26DEC63400CE", 30, 1000.0, extra={"ask_0915": 1060.0, **{"delta": 0.5, "index_entry": 63400.0, "intraday_stop": 62200.0}})
    assert orders.entry_reference(d1) is d1 and orders.entry_reference(BN) is BN
    k = FakeKite()
    assert orders.enter(k, d0, [])["done"]
    assert k.sent[-1][2]["price"] == 1065.40
    over = Plan("2026-12-07", "BANKNIFTY", "D0", "NEXTOPEN", "BANKNIFTY26DEC63400CE", 30, 1200.0, extra={"ask_0915": 1300.0, **{"delta": 0.5, "index_entry": 63400.0, "intraday_stop": 62200.0}})
    k2 = FakeKite()
    assert not orders.enter(k2, over, [])["done"] and k2.sent == []          # the cap sees the 09:15 ask: Rs 39,000 is over Rs 37,500
