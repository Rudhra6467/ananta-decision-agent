"""Live path, the outside review of 2 Dec 2026 (records india/registrations/prelive/live_path_review_2026-12-02.md): the reviewer's
three HIGH scenarios, each as a test. H1 (flag 368): reconciliation sees a short, an excess and a GTT left after a failed delete.
H2 (flag 369): a send whose answer is lost is settled by reading Zerodha; a step is never sent twice for one decision; an unsettled
send turns the kill switch on. H3 (flag 370): the 09:20 re-price never sells again when the AMO filled first. Nothing reaches the network."""
import datetime as dt
import json

import pytest

from india import orders
from india.live import reconcile, rules, switches
from india.live.rules import Plan
from live_fakes import FakeKite, sent_by_us

SYM = "BANKNIFTY26DEC63400CE"
BN = Plan("2026-12-07", "BANKNIFTY", "D0", "NEXTOPEN", SYM, 30, 1000.0, extra={"delta": 0.5, "index_entry": 63400.0, "intraday_stop": 62200.0})   # 17 Dec (flag 449)
STOP = Plan("2026-12-07", "BANKNIFTY", "D1", "ATRSTOP", SYM, 30, 1000.0,
            extra={"delta": 0.5, "index_entry": 63400.0, "index_stop": 63000.0})


@pytest.fixture(autouse=True)
def live_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    switches.turn_off(by="Madhav")


@pytest.fixture
def switched_on(monkeypatch):
    """Only for testing what would be sent: the master switch patched on, a fake Kite."""
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(orders, "_stops_on", lambda: True)          # 20 Dec (flag 511): a live buy needs the money stops on


ENTRY = {"step": "after", "what": "entry", "ok": True, "qty": 30, "answer": {"order_id": "O1"}, "decision": {"tradingsymbol": SYM}}
GTT = {"step": "after", "what": "gtt", "ok": True, "answer": {"trigger_id": 901}, "decision": {"tradingsymbol": SYM}}
EXIT = {"step": "after", "what": "exit", "ok": True, "qty": 30, "answer": {"order_id": "O3"}, "decision": {"tradingsymbol": SYM}}


# ---------------------------------------------------------------- H1
def test_h1_failed_delete_then_gtt_fires_short_is_seen():
    """The reviewer's scenario: exit sent, the GTT delete fails (a 'before' line, an 'after' not ok), the GTT later sells 30 not held."""
    led = [ENTRY, GTT, EXIT, {"step": "before", "what": "gtt_delete", "path": "/gtt/triggers/901"},
           {"step": "after", "what": "gtt_delete", "ok": False, "path": "/gtt/triggers/901"}]
    trades = [{"order_id": "O1", "tradingsymbol": SYM}, {"order_id": "O3", "tradingsymbol": SYM}]
    # before it fires: the GTT is still active while nothing is held
    d = reconcile.differences(led, trades, {"net": [{"tradingsymbol": SYM, "quantity": 0}]},
                              [{"id": 901, "status": "active", "condition": {"tradingsymbol": SYM}}])
    assert any("no long is held" in x for x in d)
    # after it fires: a short
    d = reconcile.differences(led, trades + [{"order_id": "G7", "tradingsymbol": SYM}],
                              {"net": [{"tradingsymbol": SYM, "quantity": -30}]}, [])
    assert any("short position" in x for x in d)


def test_h1_more_than_bought_is_seen_and_a_clean_book_is_quiet():
    gt = [{"id": 901, "status": "active", "condition": {"tradingsymbol": SYM}}]
    tr = [{"order_id": "O1", "tradingsymbol": SYM}]
    assert reconcile.differences([ENTRY, GTT], tr, {"net": [{"tradingsymbol": SYM, "quantity": 30}]}, gt) == []
    d = reconcile.differences([ENTRY, GTT], tr, {"net": [{"tradingsymbol": SYM, "quantity": 60}]}, gt)
    assert any("more than the ledger bought" in x for x in d)


def test_h1_the_ledger_lines_carry_path_and_quantity(switched_on):
    k = FakeKite()
    orders.enter(k, BN, [])
    after = [r for r in orders.read_ledger() if r["step"] == "after"][0]
    assert after["path"] == "/orders/regular" and after["qty"] == 30


# ---------------------------------------------------------------- H2
def test_h2_each_order_carries_its_decision_tag(switched_on):
    k = FakeKite()
    orders.enter(k, BN, [])
    tag = k.sent[0][2]["tag"]
    assert tag == orders.order_tag("entry", BN) == "an261207BAD0EN" and len(tag) <= 20 and tag.isalnum()


def test_h2_lost_answer_is_settled_as_placed_and_never_sent_twice(switched_on):
    k = FakeKite(lose_answers=1)
    out = orders.enter(k, BN, [])
    assert out["done"] and out["order_id"] == "O1"          # found at Zerodha by its tag
    assert "/orders" in k.gets
    again = orders.enter(k, BN, [])                         # the evening job run twice
    assert not again["done"] and "never twice" in again["why"] and len(k.sent) == 1
    assert not switches.kill_on()


def test_h2_lost_gtt_answer_is_settled_and_no_exit_follows(switched_on):
    k = FakeKite(lose_answers=1)
    out = orders.after_fill(k, STOP, 1000.0)
    assert out["done"] and out["trigger_id"] == 901 and len(k.sent) == 1


def test_h2_two_amo_sells_for_one_decision_are_refused(switched_on):
    k = FakeKite(held=30)
    assert orders.exit_next_open(k, BN, 1100.0, dt.time(16, 0))["done"]
    second = orders.exit_next_open(k, BN, 1100.0, dt.time(16, 5))
    assert not second["done"] and len(k.sent) == 1


def test_h2_unsettled_send_turns_the_kill_switch_on_and_gives_the_step(switched_on):
    k = FakeKite(lose_answers=1)
    k.reads_fail = True                                     # Zerodha cannot be read to settle it
    bn = Plan(**{**BN.__dict__, "extra": {**BN.extra, "ask_now": 1000.0}})   # 15 Dec (478): the ask read before the reads fail
    out = orders.enter(k, bn, [])
    assert not out["done"] and "unknown" in out["why"] and "Open Kite, Orders" in out["alert"]
    assert switches.kill_on()
    led = orders.read_ledger()
    assert any(r.get("unknown") for r in led if r["step"] == "after")
    k.reads_fail = False
    switches.turn_off(by="Madhav")
    assert "never twice" in orders.enter(k, bn, [])["why"] and len(k.sent) == 1


def test_h2_a_definite_failure_may_be_tried_again(switched_on):
    k = FakeKite(fail_sends=1)                              # HTTP 500, and Zerodha's orders show nothing with the tag
    assert not orders.enter(k, BN, [])["done"]
    assert orders.enter(k, BN, [])["done"] and len(k.sent) == 2


# ---------------------------------------------------------------- H3
def test_h3_amo_filled_before_the_cancel_is_never_sold_again(switched_on):
    k = FakeKite()
    sent_by_us(order_ids=["A1"])
    k._history["A1"] = [{"status": "OPEN", "filled_quantity": 0}, {"status": "COMPLETE", "filled_quantity": 30}]
    out = orders.morning_check(k, BN, "A1", filled=False, t_ist=dt.time(9, 20), new_ref=980.0)
    assert out["done"] and "filled before the cancel" in out["why"]
    assert [m for m, *_ in k.sent] == ["DELETE"]           # the cancel only; no second sell


def test_h3_half_filled_or_pending_means_no_resell_and_a_step(switched_on):
    k = FakeKite()
    sent_by_us(order_ids=["A1"])
    k._history["A1"] = [{"status": "CANCELLED", "filled_quantity": 10}]
    out = orders.morning_check(k, BN, "A1", filled=False, t_ist=dt.time(9, 20), new_ref=980.0)
    assert not out["done"] and "units still held" in out["alert"] and len(k.sent) == 1
    k2 = FakeKite()
    k2._history["A1"] = [{"status": "CANCEL PENDING", "filled_quantity": 0}]
    assert not orders.morning_check(k2, BN, "A1", filled=False, t_ist=dt.time(9, 20), new_ref=980.0)["done"] and len(k2.sent) == 1


def test_h3_cancelled_with_nothing_filled_is_repriced_once(switched_on):
    k = FakeKite(held=30)
    sent_by_us(order_ids=["A1"])
    k._history["A1"] = [{"status": "CANCELLED", "filled_quantity": 0}]
    out = orders.morning_check(k, BN, "A1", filled=False, t_ist=dt.time(9, 20), new_ref=980.0)
    assert out["done"] and [m for m, *_ in k.sent] == ["DELETE", "POST"] and "/orders/A1" in k.gets


def test_switched_off_the_settling_reads_never_run():
    k = FakeKite(lose_answers=1)
    assert not orders.enter(k, BN, [])["done"] and k.sent == [] and "/orders" not in k.gets
    json.dumps(orders.read_ledger())


# ---------------------------------------------------------------- MEDIUM, fixed the same day
def test_m2_a_rejected_entry_is_a_failure_and_may_be_tried_again(switched_on):
    k = FakeKite()
    k._history["O1"] = [{"status": "REJECTED", "filled_quantity": 0}]
    out = orders.enter(k, BN, [])
    assert not out["done"] and "rejected" in out["why"] and switches.fails() == 1
    assert orders.enter(k, BN, [])["done"] and len(k.sent) == 2         # the rejected order did not happen: the step is free again


def test_m2_a_rejected_exit_keeps_the_backstop_and_gives_the_step(switched_on):
    k = FakeKite(held=30)
    k._history["O1"] = [{"status": "REJECTED", "filled_quantity": 0}]
    out = orders.exit_now(k, STOP, 1000.0, "index stop", trigger_id=905)
    assert not out["done"] and "Positions, exit" in out["alert"] and not out["backstop"]["done"]
    assert [m for m, *_ in k.sent] == ["POST"]                            # no GTT delete after a rejected exit
    k2 = FakeKite(held=30)
    k2._history["O1"] = [{"status": "REJECTED", "filled_quantity": 0}]
    other = Plan(**{**BN.__dict__, "point": "D3"})
    assert "after-market order" in orders.exit_next_open(k2, other, 1000.0, dt.time(16, 0))["alert"]


def test_m3_ttl_expired_entry_needs_no_cancel_and_a_part_fill_is_said(switched_on):
    k = FakeKite()
    k._history["O1"] = [{"status": "CANCELLED", "filled_quantity": 0}]
    assert orders.cancel_if_unfilled(k, BN, "O1", 0.0, False, now=61.0)["done"] and k.sent == []
    assert orders.read_ledger()[-1]["what"] == "not_filled_live"
    k._history["O1"] = [{"status": "CANCELLED", "filled_quantity": 10}]
    out = orders.cancel_if_unfilled(k, BN, "O1", 0.0, False, now=61.0)
    assert out["part_filled"] == 10 and "10 units" in out["alert"] and k.sent == []
    k._history["O1"] = [{"status": "COMPLETE", "filled_quantity": 30}]
    assert orders.cancel_if_unfilled(k, BN, "O1", 0.0, False, now=61.0).get("filled") and k.sent == []


def test_m3_a_failed_cancel_gives_the_step(switched_on):
    k = FakeKite(fail_sends=1)
    k._history["O1"] = [{"status": "OPEN", "filled_quantity": 0}]
    out = orders.cancel_if_unfilled(k, BN, "O1", 0.0, False, now=61.0)
    assert not out["done"] and "cancel the open buy" in out["alert"]


def test_m4_a_turn_on_in_between_is_never_overwritten():
    switches.turn_off(by="Madhav")
    switches.note_failure("first")                                       # one failure, the switch still off
    switches.turn_on("reconciliation found a difference")                # written in between by someone else
    switches.note_success()                                              # used to write the old 'off' state back
    assert switches.kill_on() and "reconciliation" in switches.kill_state()["why"]
    switches.turn_off(by="Madhav")
    assert switches.fails() == 0


def test_m6_the_margin_calculator_sees_the_limit_price(switched_on):
    k = FakeKite()
    orders.enter(k, BN, [])
    assert k.calc[0][0]["price"] == orders.limit_price("BUY", BN.price) == 1005.10


# ---------------------------------------------------------------- Madhav's yes in chat, 2 Dec ('Yes to all', flag 381)
def test_381_1_a_sell_of_what_is_held_passes_the_kill_switch_nothing_else(switched_on):
    switches.turn_on("a false alarm")
    k = FakeKite()
    k._positions = {"net": [{"tradingsymbol": SYM, "quantity": 30}]}
    out = orders.exit_now(k, BN, 1000.0, "index stop")
    assert out["done"] and k.sent[0][0] == "POST" and k.sent[0][1].endswith("/orders/regular")
    assert any(r.get("reduce_only") for r in orders.read_ledger() if r["step"] == "after")
    assert "kill switch is on" in orders.enter(FakeKite(), Plan(**{**BN.__dict__, "point": "D1"}), [])["why"]    # never an entry
    k2 = FakeKite()
    k2._positions = {"net": [{"tradingsymbol": SYM, "quantity": 10}]}                                         # holds less than a lot
    assert not orders.exit_now(k2, Plan(**{**BN.__dict__, "point": "D2"}), 1000.0, "stop")["done"] and k2.sent == []
    k3 = FakeKite()
    k3.positions = lambda: (_ for _ in ()).throw(ConnectionError("down"))                                   # unreadable: no pass
    assert not orders.exit_now(k3, Plan(**{**BN.__dict__, "point": "D3"}), 1000.0, "stop")["done"] and k3.sent == []


def test_381_1_master_switch_off_still_refuses_a_reducing_sell():
    switches.turn_on("test")
    k = FakeKite()
    k._positions = {"net": [{"tradingsymbol": SYM, "quantity": 30}]}
    assert not orders.exit_now(k, BN, 1000.0, "stop")["done"] and k.sent == []


def test_381_2_the_cap_is_read_at_the_limit_price(switched_on):
    k = FakeKite()
    at_cap = Plan(**{**BN.__dict__, "price": 1250.0})                     # 1250 x 30 = 37,500 at the quote; the limit 1256.35 is 37,690.50
    k.ask = 1250.0                                                        # 15 Dec (478): the book's ask is the reference
    assert orders.enter(k, at_cap, [])["why"] == rules.SKIP_CAP and k.sent == [] and k.calc == []
    under = Plan(**{**BN.__dict__, "price": 1240.0})                      # limit 1246.30 x 30 = 37,389: under the cap
    k.ask = 1240.0
    assert orders.enter(k, under, [])["done"]
