"""Live path, the outside review of 2 Dec 2026, M5 (flag 375): the one-overnight rule and the money check read what Zerodha shows held,
not the decision dates. An unfilled next-open sell or a failed 15:15 exit is still a position. Nothing reaches the network."""
import pytest

from india import orders
from india.live import rules, switches
from india.live.rules import Plan
from live_fakes import FakeKite

OLD = "BANKNIFTY26DEC63000CE"
NEW = "BANKNIFTY26DEC63400CE"
YDAY_NEXTOPEN = Plan("2026-12-07", "BANKNIFTY", "D0", "NEXTOPEN", OLD, 30, 900.0)        # should have left at 8 Dec's open
YDAY_INTRADAY = Plan("2026-12-07", "BANKNIFTY", "D2", "T1515", OLD, 30, 900.0)           # its 15:15 exit failed
TODAY_NEXTOPEN = Plan("2026-12-08", "BANKNIFTY", "D0", "NEXTOPEN", NEW, 30, 1000.0, extra={"delta": 0.5, "index_entry": 63400.0, "intraday_stop": 62200.0})   # 17 Dec (flag 449)


@pytest.fixture(autouse=True)
def live_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    switches.turn_off(by="Madhav")


@pytest.fixture
def switched_on(monkeypatch):
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(orders, "_stops_on", lambda: True)          # 20 Dec (flag 511): a live buy needs the money stops on


def test_dates_alone_would_let_a_second_overnight_through():
    """The reviewer's scenario, as the dates see it: yesterday's next-open position 'has left', so today's overnight trade passes."""
    assert rules.verdict(TODAY_NEXTOPEN, [YDAY_NEXTOPEN]) == ("trade", "")


def test_an_unfilled_next_open_sell_still_blocks_a_second_overnight():
    held = rules.held_now("2026-12-08", [YDAY_NEXTOPEN], [{"tradingsymbol": OLD, "exchange": "NFO", "quantity": 30, "average_price": 900.0}])
    assert [h.tradingsymbol for h in held] == [OLD] and held[0].overnight and held[0].date == "2026-12-08"
    assert rules.verdict(TODAY_NEXTOPEN, held) == ("skip", rules.SKIP_OVERNIGHT)


def test_a_failed_1515_exit_counts_as_held_and_uses_money():
    held = rules.held_now("2026-12-08", [YDAY_INTRADAY], [{"tradingsymbol": OLD, "exchange": "NFO", "quantity": 30, "average_price": 900.0}])
    assert rules.committed(TODAY_NEXTOPEN, held) == 27_000.0
    big = Plan("2026-12-08", "BANKNIFTY", "D1", "T1515", NEW, 30, 1240.0)                  # 37,200 + 27,000 = 64,200: within Rs 75,000
    assert rules.verdict(big, held) == ("trade", "")
    two = rules.held_now("2026-12-08", [YDAY_INTRADAY], [{"tradingsymbol": OLD, "quantity": 30, "average_price": 900.0},
                                                         {"tradingsymbol": "BANKNIFTY26DEC62000PE", "quantity": 30, "average_price": 600.0}])
    assert rules.verdict(big, two) == ("skip", rules.SKIP_MONEY)                           # 37,200 + 27,000 + 18,000 > 75,000


def test_a_position_with_no_price_counts_as_all_the_money():
    held = rules.held_now("2026-12-08", [], [{"tradingsymbol": "NIFTY26DEC26000CE", "quantity": 75}])
    assert held[0].premium == rules.OPTIONS_MONEY and held[0].index == "NIFTY"
    intraday = Plan("2026-12-08", "BANKNIFTY", "D1", "T1515", NEW, 30, 500.0)
    assert rules.verdict(intraday, held) == ("skip", rules.SKIP_MONEY)


def test_a_left_position_counts_for_nothing_and_stocks_are_not_options():
    held = rules.held_now("2026-12-08", [YDAY_NEXTOPEN], [{"tradingsymbol": OLD, "quantity": 0},
                                                         {"tradingsymbol": "INFY", "exchange": "NSE", "quantity": 10, "average_price": 1500.0}])
    assert held == [] and rules.verdict(TODAY_NEXTOPEN, held) == ("trade", "")


def test_todays_own_entry_is_not_counted_twice():
    held = rules.held_now("2026-12-08", [TODAY_NEXTOPEN], [{"tradingsymbol": NEW, "quantity": 30, "average_price": 1000.0}])
    assert held == [TODAY_NEXTOPEN]


def test_enter_reads_zerodha_positions_before_the_rules(switched_on):
    k = FakeKite()
    k._positions = {"net": [{"tradingsymbol": OLD, "exchange": "NFO", "quantity": 30, "average_price": 900.0}]}
    out = orders.enter(k, TODAY_NEXTOPEN, [YDAY_NEXTOPEN])
    assert out == {"done": False, "why": rules.SKIP_OVERNIGHT} and k.sent == [] and k.calc == []
    assert "/portfolio/positions" in k.gets


def test_enter_says_no_when_positions_cannot_be_read(switched_on):
    k = FakeKite()
    k.positions = lambda: (_ for _ in ()).throw(ConnectionError("down"))
    assert orders.enter(k, TODAY_NEXTOPEN, [])["why"] == rules.SKIP_POSITIONS and k.sent == [] and k.calc == []
    k2 = FakeKite()
    k2.positions = lambda: None
    assert orders.enter(k2, TODAY_NEXTOPEN, [])["why"] == rules.SKIP_POSITIONS and k2.sent == []


def test_enter_with_nothing_held_still_trades(switched_on):
    k = FakeKite()
    assert orders.enter(k, TODAY_NEXTOPEN, [YDAY_NEXTOPEN])["done"]
