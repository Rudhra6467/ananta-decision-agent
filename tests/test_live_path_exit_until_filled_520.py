"""21 Dec 2026 (flag 520; live_path_design_v1.md part 8, step 4). A live exit that does not fill at once is lowered until it sells: the same
order changed in place (PUT), never a second order; a part fill keeps the same order working; not filled in a minute pages Madhav once; never
under its floor; a lot already gone is never sold again. All switched off: LIVE_ORDERS is False in code; only these tests switch it on in memory."""
import pytest

from india import orders
from india.live import rules, switches
from live_fakes import FakeKite, sent_by_us

SYM = "BANKNIFTY26DEC63400CE"


def _plan():
    return rules.Plan(date="2026-12-18", index="BANKNIFTY", point="D1", exit="ATRSTOP", tradingsymbol=SYM, lot=30, price=900.0,
                      expiry="2026-12-29", extra={"index_stop": 63000.0, "index_entry": 63400.0, "delta": 0.5})


@pytest.fixture(autouse=True)
def live(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(orders, "HELD_PAUSE_S", 0)
    monkeypatch.setattr(orders, "_watch", lambda is_open, plan: "watch stand-in")
    switches.turn_off(by="Madhav")


class Book(FakeKite):
    """The exit order O1 at Zerodha: its states, one per look, then the last one again; the bid at each look."""

    def __init__(self, states, bids=None, held=30):
        super().__init__(held=held)
        self.states, self.bids, self.looks = list(states), list(bids or []), 0
        self._history["O1"] = None

    def get(self, path, params=None, raw=False):
        if path == "/orders/O1":
            self.gets.append(path)
            st = self.states[min(self.looks, len(self.states) - 1)]
            self.looks += 1
            status, filled = (st if isinstance(st, tuple) else (st, 0))
            last_put = [d for m, u, d in self.sent if m == "PUT"]
            return [{"status": status, "filled_quantity": filled, "price": (last_put[-1]["price"] if last_put else 900.0)}]
        if path == "/quote":
            self.gets.append(path)
            b = self.bids.pop(0) if self.bids else None
            key = (params or {}).get("i")
            return {key: {"depth": {"buy": [{"price": b, "quantity": 30}] if b else [], "sell": []}}}
        return super().get(path, params, raw)


class Clock:
    def __init__(self):
        self.t = 0.0

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += s


def _run(k, clock, **kw):
    sent_by_us(order_ids=["O1"])
    orders._ledger({"step": "after", "ok": True, "sent": True, "what": "exit", "answer": {"order_id": "O1"},
                    "decision": orders._ref(_plan())})
    kw.setdefault("give_up_s", 600)                          # a break that stops the lowering fails here instead of hanging
    return orders.exit_until_filled(k, _plan(), "O1", 900.0, now=clock.now, sleep=clock.sleep, **kw)


def _puts(k):
    return [d for m, u, d in k.sent if m == "PUT"]


def test_520_the_same_order_is_lowered_until_it_sells():
    k, c = Book(["OPEN", "OPEN", "OPEN", "COMPLETE"], bids=[880.0, 860.0, 850.0]), Clock()
    out = _run(k, c)
    assert out["done"] and out["filled"] and out["modifies"] == 3
    prices = [d["price"] for d in _puts(k)]
    assert prices == sorted(prices, reverse=True) and len(set(prices)) == 3 and prices[-1] < 900.0
    assert all(u.endswith("/orders/regular/O1") for m, u, d in k.sent if m == "PUT")
    assert [s for s in k.sent if s[0] == "POST"] == [], "never a second order"


def test_520_the_price_is_never_raised_on_a_later_look():
    k, c = Book(["OPEN", "OPEN", "COMPLETE"], bids=[950.0, 950.0]), Clock()
    sent_by_us(order_ids=["O1"])
    orders._ledger({"step": "after", "ok": True, "sent": True, "what": "exit", "answer": {"order_id": "O1"}, "decision": orders._ref(_plan())})
    orders.exit_until_filled(k, _plan(), "O1", 900.0, now=c.now, sleep=c.sleep, give_up_s=600, price_now=700.0)
    assert all(d["price"] < 700.0 for d in _puts(k))


def test_520_each_look_lowers_by_at_least_two_steps_even_when_the_bid_does_not_move():
    k, c = Book(["OPEN", "OPEN", "COMPLETE"], bids=[950.0, 950.0]), Clock()
    _run(k, c)
    assert [d["price"] for d in _puts(k)] == [899.9, 899.8]


def test_520_a_part_fill_keeps_the_same_order_working_for_the_rest():
    k, c = Book([("OPEN", 15), ("OPEN", 15), "COMPLETE"], bids=[880.0, 870.0], held=15), Clock()
    out = _run(k, c)
    assert out["done"] and out["modifies"] == 2
    before = [r for r in orders.read_ledger() if r.get("step") == "before" and r.get("what") == "modify"]
    assert {r["qty"] for r in before} == {15}, "the held check asks only for the units still to sell"


def test_520_not_filled_in_a_minute_pages_madhav_once_and_goes_on():
    k, c = Book(["OPEN"] * 9 + ["COMPLETE"], bids=[890.0 - 5 * i for i in range(9)]), Clock()
    out = _run(k, c)
    pages = [a for a in out["alerts"] if "has not filled" in a]
    assert out["done"] and len(pages) == 1 and "Open Kite" in pages[0]


def test_520_a_crash_is_followed_down_until_it_sells_and_said_once():
    k, c = Book(["OPEN"] * 6 + ["COMPLETE"], bids=[100.0] * 6), Clock()
    out = _run(k, c)
    assert out["done"] and min(d["price"] for d in _puts(k)) < 900.0 * (1 - orders.EXIT_FLOOR_PCT), "the design: lowered until it sells"
    assert sum("more than 30% under" in a for a in out["alerts"]) == 1


def test_520_a_lot_its_backstop_already_sold_is_never_sold_again():
    k, c = Book(["OPEN", "OPEN"], bids=[880.0], held=0), Clock()
    out = _run(k, c)
    assert out["done"] and out["closed"] and _puts(k) == []


def test_520_an_exit_zerodha_cancelled_with_units_held_gives_madhav_the_step():
    k, c = Book([("CANCELLED", 10)], held=20), Clock()
    out = _run(k, c)
    assert not out["done"] and "20 units" in out["alert"] and k.sent == []
    k2, c2 = Book([("CANCELLED", 0)], held=0), Clock()
    assert _run(k2, c2)["closed"]


def test_520_only_an_exit_this_ledger_sent_is_repriced():
    k = Book(["OPEN"], bids=[880.0])
    with pytest.raises(orders.Refused):
        orders.send(k, orders.reprice_request(_plan(), "Z9", 880.0, 30), _plan(), "test")
    assert k.sent == []


def test_520_put_is_only_a_reprice_and_a_reprice_only_a_put():
    bad = {**orders.exit_request(_plan(), 900.0), "method": "PUT"}
    with pytest.raises(orders.Refused):
        orders.validate(bad, _plan())
    req = orders.reprice_request(_plan(), "O1", 880.0, 30)
    with pytest.raises(orders.Refused):
        orders.validate({**req, "method": "POST"}, _plan())
    orders.validate(req, _plan())


def test_520_a_lost_answer_on_a_reprice_is_settled_by_reading_the_order():
    k, c = Book(["OPEN", "OPEN", "COMPLETE"], bids=[880.0, 870.0]), Clock()
    k.lose_answers = 1
    out = _run(k, c)
    assert out["done"] and not switches.kill_on()
