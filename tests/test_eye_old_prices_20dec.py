"""20 Dec 2026, Madhav with two photos of his lock screen: "why in all bitcoin notifications, it shows 42904 number . And why so many ? And why same
matter ? Something is wrong here". Crypto's saved prices stopped with the freeze (5 Dec, 10:30); each time the live ticker missed a read, the eye set
that old price beside Bitcoin's live one and rang his phone: 104 falls that never happened. And: "Error ssh connect is coming again"."""
import inspect
import time

import pytest

from jarvis.service import crypto_hold, eye, health
from jarvis.service import trade_guard as tg


@pytest.fixture(autouse=True)
def _fresh():
    eye.STATE.update(prices={}, armed={}, ticks=0)
    eye._hist.clear()
    eye._cool.clear()


def _j():
    from tests.test_ask_ananta import _jarvis

    j, _ = _jarvis()
    return j


def _look(j, px, pushed, **kw):
    return [e["kind"] for e in eye.tick(j, px, push=lambda t, b: pushed.append(t), armed={}, **kw)]


def test_a_frozen_saved_price_never_becomes_a_fall():
    j, pushed = _j(), []
    now = time.time()
    j.now = lambda: now
    _look(j, {"BTC": 46510.0}, pushed)
    j.prices = lambda: tg.Prices({"BTC": 42903.5}, {"BTC": now - 15 * 86400})     # the ticker misses a read: the saved price is 15 days old
    assert eye.saved_prices(j) == {}, "an old price is left out, so the eye does not look at all"
    j.prices = lambda: {"BTC": 42903.5}                                           # a price whose time is unknown is not trusted either
    assert eye.saved_prices(j) == {}
    j.prices = lambda: tg.Prices({"BTC": 46400.0, "ETH": 1300.0}, {"BTC": now - 600, "ETH": now - 7200})
    px = eye.saved_prices(j)
    assert px == {"BTC": 46400.0} and tg.times(px) == {"BTC": now - 600}, "a fresh one still stands in, with its time"
    assert "saved_prices(j)" in inspect.getsource(eye.start) and "j.prices()" not in inspect.getsource(eye.start)
    assert pushed == []


def test_a_sudden_fall_is_judged_on_live_prices_only():
    j, pushed = _j(), []
    now = time.time()
    j.now = lambda: now
    _look(j, {"BTC": 46510.0}, pushed)
    assert "BTC_SHOCK" not in _look(j, tg.Prices({"BTC": 42900.0}, {"BTC": now - 600}), pushed, source="explorer 5m (ticker down)")
    assert "BTC_SHOCK" not in _look(j, {"BTC": 46500.0}, pushed), "nor is the saved close kept beside the live ones"
    assert pushed == []
    assert "BTC_SHOCK" in _look(j, {"BTC": 45000.0}, pushed), "a real fall is still caught"
    assert pushed == ["Bitcoin fell 3.2% in 1 minute"]


def test_while_crypto_is_frozen_its_news_stays_off_the_phone(monkeypatch):
    """His freeze of 4 Dec: "completely turn off crypto". The fall is kept in the feed; his own stops and price alerts still ring."""
    from jarvis.service.alerts import Alerts

    monkeypatch.setattr(crypto_hold, "frozen", lambda: True)
    j, pushed = _j(), []
    now = time.time()
    j.now = lambda: now
    Alerts(j.db, j.now).create("o", {"kind": "price_below", "coin": "BTC", "value": 45500.0})
    _look(j, {"BTC": 46510.0}, pushed)
    kinds = _look(j, {"BTC": 45000.0}, pushed)
    assert "BTC_SHOCK" in kinds and "ALERT" in kinds
    assert not any(t.startswith("Bitcoin fell") for t in pushed) and len(pushed) == 1
    assert j.db.execute("SELECT pushed FROM eye_events WHERE kind='BTC_SHOCK'").fetchall() == [(0,)]


def test_the_old_macbook_note_has_no_ssh_words():
    raw = {"ok": False, "state": "ERROR", "line": "ssh: connect to host mahidhar-macbook-air.local port 22: Host is down"}
    for w in (raw, {"ok": False, "state": "UNREACHABLE", "line": "Command '['ssh', ...]' timed out after 20 seconds"}):
        t = health.worker_words(w, 7200)
        assert t.startswith("the old MacBook Air has not answered for") and "ssh" not in t and "port" not in t
    assert "ssh" not in health.FIX["worker"] and "plugged in" in health.FIX["worker"]
    assert "recorded nothing new" in health.worker_words({"ok": False, "state": "STALE", "line": "x"}, 7200)
