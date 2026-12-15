"""Flags 441 and 478 (15 Dec 2026; Madhav in chat: "I will go with your recommendations", choice B): every live entry is priced off the
book's ask read when the order is about to be sent; an empty book is read again for up to a minute, then the entry is skipped; a book that
cannot be read is a skip, never a blind price. Nothing reaches the network."""
import pytest

from india import orders
from india.live import rules
from india.live.rules import Plan
from live_fakes import FakeKite

D1 = Plan("2026-10-28", "BANKNIFTY", "D1", "ORSTOP", "BANKNIFTY26NOV53700PE", 30, 839.6)
D0 = Plan("2026-11-05", "BANKNIFTY", "D0", "NEXTOPEN", "BANKNIFTY26NOV57100PE", 30, 770.75)


@pytest.fixture(autouse=True)
def _live_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))


def test_a_late_entry_is_priced_off_the_ask_not_the_decisions_quote():
    p = orders.entry_reference(Plan(**{**D1.__dict__, "extra": {"ask_now": 856.45}}))
    assert p.price == 856.45 and p.extra["decision_quote"] == 839.6
    assert orders.entry_request(p)["data"]["price"] == orders.limit_price("BUY", 856.45) == 860.85   # 28 Oct: 843.90 at the quote missed


def test_prepare_reads_the_book_when_no_ask_is_given():
    k = FakeKite()
    k.ask = 856.45
    plan, route, need, why = orders._prepare(k, Plan(**{**D1.__dict__, "extra": {"or_range": [53600.0, 54000.0], "delta": 0.5,
                                                                                    "index_entry": 53900.0, "index_stop": 54000.0}}), [])
    assert "/quote" in k.gets
    assert plan.price == 856.45 and plan.extra["decision_quote"] == 839.6


def test_an_empty_book_is_read_again_for_a_minute_then_skipped():
    k = FakeKite()
    k.ask = None
    naps = []
    ask, why = orders.book_ask(k, D0, sleep=naps.append)
    assert ask is None and why == orders.SKIP_NO_ASK
    assert sum(naps) == orders.ASK_WAIT_S and k.gets.count("/quote") == orders.ASK_WAIT_S // orders.ASK_POLL_S + 1


def test_the_first_ask_inside_the_minute_is_taken():
    k = FakeKite()
    k.ask = None
    naps = []

    def nap(s):
        naps.append(s)
        if len(naps) == 7:                                  # 5 Nov: no asks at 09:15:07, the first at 09:16:07 (801.10)
            k.ask = 801.10
    ask, why = orders.book_ask(k, D0, sleep=nap)
    assert ask == 801.10 and why is None and sum(naps) == 35


def test_a_book_that_cannot_be_read_is_a_skip_and_nothing_is_built():
    k = FakeKite()
    k.reads_fail = True
    plan, route, need, why = orders._prepare(k, D1, [])
    assert why == orders.SKIP_BOOK_UNREAD and k.calc == [] and k.sent == []


def test_the_cap_reads_the_limit_off_the_ask():
    k = FakeKite()
    k.ask = 1260.0                                          # the decision's quote 1200 is under the cap; the ask's limit 1266.40 x 30 is not
    out = orders.dry_run(k, Plan(**{**D1.__dict__, "price": 1200.0}), [])
    assert not out["done"] and out["why"] == rules.SKIP_CAP and k.calc == []


def test_a_d0_given_its_0915_ask_is_not_read_again():
    k = FakeKite()
    p = Plan(**{**D0.__dict__, "extra": {"ask_0915": 801.10}})
    orders._prepare(k, p, [])
    assert "/quote" not in k.gets
