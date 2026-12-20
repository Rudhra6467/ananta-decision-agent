"""7 Dec 2026, flag 337 (pre-live T13; Madhav's yes in chat 29 Nov): the live path tells the worker Mac when a live position opens and
when its exit has filled, so a sleeping or crashed main Mac cannot leave a live position unwatched (the worker's collector v1.2 pages
Madhav after 3 minutes down while live.json says open). No test reaches the worker: the writer is a stub, and conftest blanks the host."""
import datetime as dt
import json

import pytest

from india import live_alerts, orders
from india.live import switches
from india.live.rules import Plan
from live_fakes import FakeKite

SYM = "BANKNIFTY26DEC63400CE"
BN = Plan("2026-12-07", "BANKNIFTY", "D0", "NEXTOPEN", SYM, 30, 1000.0, extra={"delta": 0.5, "index_entry": 63400.0, "intraday_stop": 62200.0})   # 17 Dec (flag 449)


@pytest.fixture(autouse=True)
def live_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    switches.turn_off(by="Madhav")


@pytest.fixture
def worker(monkeypatch):
    """Every live.json body the live path would write on the worker, caught here."""
    bodies = []
    real = live_alerts.watch
    monkeypatch.setattr(live_alerts, "watch", lambda is_open, step=None, **k: real(is_open, step, run=lambda b: bodies.append(json.loads(b)) or "written"))
    return bodies


def test_the_body_holds_open_time_and_step_and_nothing_else(tmp_path):
    got = []
    r = live_alerts.watch(True, "Open Kite, Positions, exit X, 1 lot (30 units), as a LIMIT sell near the bid.", run=lambda b: got.append(b) or "written", now=100)
    assert r == "written"
    body = json.loads(got[0])
    assert set(body) == {"open", "t", "step"} and body["open"] is True and body["t"] == 100
    live_alerts.watch(False, "ignored when closed", run=lambda b: got.append(b) or "written", now=200)
    assert json.loads(got[1]) == {"open": False, "t": 200}
    rows = [json.loads(x) for x in (tmp_path / "live_india" / "alerts.jsonl").read_text().splitlines()]
    assert [x["kind"] for x in rows] == ["WATCH", "WATCH"] and rows[0]["result"] == "written"


def test_a_worker_that_cannot_be_reached_is_written_down_and_never_raises():
    def boom(body):
        raise TimeoutError("worker asleep")
    assert live_alerts.watch(True, "step", run=boom) == "failed: TimeoutError"
    assert live_alerts.watch(True, "step") == "failed: no worker host"          # conftest blanks the host: no test reaches the worker


def test_switched_off_nothing_is_ever_written_to_the_worker(worker):
    assert not orders.enter(FakeKite(), BN, [])["done"]
    assert orders.morning_check(FakeKite(), BN, "A1", True, dt.time(9, 16))["watch"].startswith("off")
    assert worker == []


def test_a_live_entry_marks_the_position_open_with_the_exact_step(monkeypatch, worker):
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(orders, "_stops_on", lambda: True)          # 20 Dec (flag 511): a live buy needs the money stops on
    out = orders.enter(FakeKite(), BN, [])
    assert out["done"] and out["watch"] == "written"
    assert worker[-1]["open"] is True and worker[-1]["step"] == orders.alert_step(BN)


def test_the_alarm_stays_armed_until_zerodha_shows_the_exit_filled(monkeypatch, worker):
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(orders, "_stops_on", lambda: True)          # 20 Dec (flag 511): a live buy needs the money stops on
    k = FakeKite(held=30)
    k._history["O1"] = [{"status": "OPEN", "filled_quantity": 0}]
    out = orders.exit_now(k, BN, 1000.0, "index stop")
    assert out["done"] and "watch" not in out and worker == []                 # sent, not filled: still open at the worker
    k2 = FakeKite(held=30)
    k2._history["O1"] = [{"status": "COMPLETE", "filled_quantity": 30}]
    other = Plan(**{**BN.__dict__, "point": "D3"})                              # its own decision: the ledger never sends one exit twice
    out = orders.exit_now(k2, other, 1000.0, "index stop")
    assert out["done"] and out["watch"] == "written" and worker[-1] == {"open": False, "t": worker[-1]["t"]}


def test_the_next_open_exit_that_filled_marks_it_closed(monkeypatch, worker):
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(orders, "_stops_on", lambda: True)          # 20 Dec (flag 511): a live buy needs the money stops on
    out = orders.morning_check(FakeKite(), BN, "A1", True, dt.time(9, 16))
    assert out["done"] and out["watch"] == "written" and worker[-1]["open"] is False


def test_the_body_is_what_the_worker_collector_reads():
    """The worker's collector v1.2 (app worker/collector.py, branch offmac-337) reads 'open', 't' and 'step'; the app's own
    jarvis/service/worker.mark_live writes the same three keys. Kept equal by name here."""
    got = []
    live_alerts.watch(True, "s", run=lambda b: got.append(json.loads(b)) or "written", now=1)
    assert sorted(got[0]) == ["open", "step", "t"]
