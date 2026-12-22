"""22 Dec 2026 (flag 556; Madhav's yes of 21 Dec: "In the practice storms, count a night as good only if Ananta's record equals Zerodha's,
and put the backup stop back whenever a lot could not be sold"). Switched off: LIVE_ORDERS is on in memory only, against the stand-in.

Found by the storm drives of 21 Dec counted strictly (scratch storms_strict2): 31 of 2,240 nights ended with Madhav paged and the lot held
with no stop at Zerodha (its backstop deleted when the exit was sent, or fired with its own sell resting, and then the exit ended unfilled).
The committed check let them pass because a page had gone."""
import datetime as dt

import pytest

import storm_drives as S
from india import orders
from india.live import reconcile, runner, switches
from live_zerodha import IST, SYM, Clock, Zerodha


@pytest.fixture(autouse=True)
def back(monkeypatch, tmp_path):
    for mod, name in ((S.switches, "LIVE_ORDERS"), (S.switches, "ENFORCE"), (S.orders, "enforce_block"), (S.orders, "capital_money"),
                      (S.orders, "HELD_PAUSE_S"), (S.orders, "ASK_POLL_S"), (S.orders, "_watch"), (S.switches, "_tell_phone"),
                      (S.switches, "PRESENCE"), (S.orders, "PAUSE"), (S.runner, "keep_stopped")):
        monkeypatch.setattr(mod, name, getattr(mod, name))
    monkeypatch.setenv("INDIA_LIVE_DIR", "unused")
    monkeypatch.setenv("INDIA_DATA_DIR", "unused")
    S.drive_all(seeds=0, only=[])                           # the drives' in-memory switches and stand-ins
    S._fresh(tmp_path)


# the nights that failed counted strictly before the fix (signin_dies alone and in pairs; seeds as drive_all numbers them at 5 seeds)
BEFORE = [(["signin_dies"], 55000), (["asleep_30", "signin_dies"], 180000), (["lose_answer", "signin_dies"], 330000),
          (["no_fill", "signin_dies"], 461001), (["no_fill", "signin_dies"], 464004)]


def _troubles(names):
    by = {t.__name__: t for t in S.TROUBLES}
    return [by[n] for n in names]


@pytest.mark.parametrize("names,seed", BEFORE)
def test_556_the_nights_that_failed_strictly_now_keep_all_four_truths(names, seed, tmp_path):
    d = S.night(_troubles(names), seed)
    assert d["ok"], d["bad"]


def test_556_deliberate_break_without_the_stop_put_back_a_night_fails(monkeypatch, tmp_path):
    """The break: the runner no longer puts a stop back. The same nights turn red (the third truth or the record)."""
    monkeypatch.setattr(runner, "keep_stopped", lambda *a, **k: None)
    bad = []
    for names, seed in BEFORE:
        S._fresh(tmp_path)
        bad += S.night(_troubles(names), seed)["bad"]
    assert bad, "with the stop never put back, no night failed: the drives would not catch this fault"


def test_556_a_page_no_longer_lets_a_difference_pass():
    z = Zerodha(S.DAY, lambda m: 63400.0, S.NXT)
    orders._ledger({"step": "after", "ok": True, "what": "entry", "qty": 30, "answer": {"order_id": "Z9"},
                    "decision": {"tradingsymbol": SYM}})
    z.trade_rows.append({"order_id": "X1", "tradingsymbol": SYM, "transaction_type": "BUY", "quantity": 30, "average_price": 900.0})
    assert any("differs" in b for b in S.truths(z, ["a page"])), "a difference with a page passed"


def _held_lot(z, c):
    p = S.plan("T1515")
    runner.night(z, S.DAY, [(S.ist_at(15), p)], clock=c, page=lambda t: None)
    return p


def _stand_in(t_min=16):
    z = Zerodha(S.DAY, lambda m: 63400.0, S.NXT)
    c = Clock(S.ist_at(t_min), z)
    z.tick(c.now())
    return z, c


def test_556_backstop_again_puts_one_stop_back_on_a_whole_lot_with_none():
    z, c = _stand_in()
    p = S.plan("T1515")
    z.pos, z.max_held = 30, 30                                 # a lot held, nothing at Zerodha guarding it
    orders._ledger({"step": "after", "ok": True, "what": "entry", "qty": 30, "answer": {"order_id": "Z0"}, "decision": orders._ref(p)})
    out = orders.backstop_again(z, p)
    assert out.get("again") and out["trigger_id"] in z.gtt and z.gtt[out["trigger_id"]]["status"] == "active"
    assert out["trigger"] < z.option(c.now())
    again = orders.backstop_again(z, p)                       # asked again: the stop stands, nothing more is sent
    assert again.get("covered") and sum(1 for g in z.gtt.values() if g["status"] == "active") == 1
    assert reconcile.unguarded(orders.read_ledger(), z.positions(), z.get("/gtt/triggers"), z.orders()) == []


def test_556_backstop_again_passes_the_kill_switch_as_an_exit_does():
    z, c = _stand_in()
    p = S.plan("T1515")
    z.pos, z.max_held = 30, 30
    orders._ledger({"step": "after", "ok": True, "what": "entry", "qty": 30, "answer": {"order_id": "Z0"}, "decision": orders._ref(p)})
    switches.turn_on("a test: the kill switch on")
    out = orders.backstop_again(z, p)
    assert out.get("again"), out


def test_556_no_stop_beside_a_working_sell_and_none_for_part_of_a_lot():
    z, c = _stand_in()
    p = S.plan("T1515")
    z.pos, z.max_held = 30, 30
    z._new_order({"transaction_type": "SELL", "quantity": 30, "price": 2000.0, "tradingsymbol": SYM}, c.now(), "regular")
    assert orders.backstop_again(z, p).get("covered", "").startswith("a sell") and not z.gtt
    z.book.clear()
    z.pos = 15
    out = orders.backstop_again(z, p)
    assert not out["done"] and "15 units" in out["alert"] and not z.gtt


def test_556_a_backstop_of_ours_left_on_a_lot_no_longer_held_goes():
    z, c = _stand_in()
    p = S.plan("T1515")
    z.pos, z.max_held = 30, 30
    orders._ledger({"step": "after", "ok": True, "what": "entry", "qty": 30, "answer": {"order_id": "Z0"}, "decision": orders._ref(p)})
    tid = orders.backstop_again(z, p)["trigger_id"]
    z.pos = 0                                                  # Madhav sold it by hand
    out = orders.backstop_again(z, p)
    assert out["held"] == 0 and z.gtt[tid]["status"] == "deleted"


def test_556_a_fired_backstop_is_not_missing_but_a_lot_without_a_stop_is_said():
    led = [{"step": "after", "ok": True, "what": "entry", "qty": 30, "answer": {"order_id": "E1"}, "decision": {"tradingsymbol": SYM}},
           {"step": "after", "ok": True, "what": "gtt", "answer": {"trigger_id": 7}, "decision": {"tradingsymbol": SYM}}]
    gtts = [{"id": 7, "status": "triggered", "orders": [{"result": {"order_result": {"order_id": "G1"}}}]}]
    trades = [{"order_id": "E1", "tradingsymbol": SYM, "transaction_type": "BUY", "quantity": 30, "average_price": 900}]
    pos = {"net": [{"tradingsymbol": SYM, "quantity": 30}]}
    book = [{"order_id": "G1", "tradingsymbol": SYM, "transaction_type": "SELL", "quantity": 30, "filled_quantity": 0, "status": "CANCELLED"}]
    assert not any("missing" in d for d in reconcile.differences(led, trades, pos, gtts, book))
    naked = reconcile.unguarded(led, pos, gtts, book)
    assert naked and "no stop at Zerodha" in naked[0]
    book[0]["status"] = "OPEN"                                 # its own sell still working: guarded
    assert reconcile.unguarded(led, pos, gtts, book) == []


def test_556_the_stand_in_ends_a_day_order_at_the_close_as_zerodha_does():
    z, c = _stand_in()
    oid = z._new_order({"transaction_type": "SELL", "quantity": 30, "price": 5000.0, "tradingsymbol": SYM}, c.now(), "regular")
    z.tick(dt.datetime.combine(dt.date.fromisoformat(S.DAY), dt.time(15, 31), tzinfo=IST))
    assert z.book[oid]["status"] == "CANCELLED"


def test_556_madhav_is_told_each_thing_once_across_starts():
    z, c = _stand_in()
    pages = []
    p = S.plan("T1515")
    switches.turn_on("a test")
    runner.night(z, S.DAY, [(S.ist_at(15), p)], clock=c, page=pages.append)
    runner.night(z, S.DAY, [(S.ist_at(15), p)], clock=c, page=pages.append)
    assert len(pages) == len(set(pages)) == 1, pages
