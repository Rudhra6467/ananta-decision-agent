"""17 Dec 2026, the readiness run (flags 449, 450, 480; all switched off, LIVE_ORDERS stays False).

449: the paper line stops a next-open trade during the day at its entry -/+ 1 ATR (SP1, to the close). The live path now watches that
     level each minute (orders.watch, the watch's own loop), places a GTT backstop for it after the fill, and deletes that backstop once
     the next-open AMO is at Zerodha. A next-open trade without the level or the delta is not entered.
450: the live code itself refuses to hold overnight an option that expires that day (Madhav's yes, 15 Dec).
480: a time exit (T1130, T1515) carries a backstop price from the decision itself, so it is no longer skipped; the watch sells it at its
     time and never earlier (paper has no stop on it)."""
import dataclasses
import datetime as dt

import numpy as np
import pytest

from india import ocstudy, orders
from india.live import rules, switches
from india.live.rules import Plan

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SYM = "BANKNIFTY26DEC63400CE"
PUT = "BANKNIFTY26DEC63400PE"


@pytest.fixture(autouse=True)
def _live_dir(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))


def _row(exit_, dirc=1, point="D0", sym=SYM, expiry="2026-12-29", day="2026-12-14"):
    return {"kind": "decision", "date": day, "index": "BANKNIFTY", "point": point, "decided_at": f"{day}T09:15:10+05:30",
            "choice": {"exit": exit_, "dir": dirc}, "entry_estimate": 63400.0, "state": {"atr14_prev": 1000.0},
            "contracts": {"option": {"tradingsymbol": sym, "lot": 30, "expiry": expiry, "strike": 63400.0, "type": sym[-2:]},
                          "future": {"tradingsymbol": "BANKNIFTY26DECFUT"}},
            "quotes_at_decision": {f"NFO:{sym}": 900.0, "NFO:BANKNIFTY26DECFUT": 63600.0}}


class Bars:
    """GET only: the index's minute bars (historical) and the option's book (/quote)."""

    def __init__(self, o, h, lo, day="2026-12-14", bid=850.0):
        self.o, self.h, self.lo, self.day, self.bid = o, h, lo, day, bid
        self.gets = []

    def historical(self, token, interval, a, b):
        return [[f"{self.day}T{9 + (15 + m) // 60:02d}:{(15 + m) % 60:02d}:00+0530", float(self.o[m]), float(self.h[m]), float(self.lo[m]),
                 float(self.o[m]), 0] for m in range(len(self.o))]

    def get(self, path, params=None, raw=False):
        self.gets.append(path)
        if path == "/quote":
            key = (params or {}).get("i")
            return {key: {"depth": {"buy": [{"price": self.bid, "quantity": 300}], "sell": []}, "last_price": self.bid}}
        return []


def _clock(day="2026-12-14", start_min=0):
    """An India clock that moves one minute each time it is read."""
    t = {"m": start_min}

    def now():
        base = dt.datetime.fromisoformat(f"{day}T09:15:00").replace(tzinfo=IST) + dt.timedelta(minutes=t["m"])
        t["m"] += 1
        return base
    return now


def _path(rng, n=375, vol=0.0009):
    c = 63400.0 * np.exp(np.cumsum(rng.normal(0, vol, n)))
    o = np.concatenate([[63400.0], c[:-1]])
    w = np.abs(rng.normal(0, 0.0004, n)) * c
    return o, np.maximum(o, c) + w, np.minimum(o, c) - w


# ---------------------------------------------------------------- 450
def test_450_an_option_expiring_today_is_never_held_overnight():
    p = rules.plan_from_decision(_row("NEXTOPEN", expiry="2026-12-14"))
    assert rules.verdict(p, []) == ("skip", rules.SKIP_EXPIRES_TODAY)
    assert rules.verdict(dataclasses.replace(p, expiry="2026-12-10"), []) == ("skip", rules.SKIP_EXPIRES_TODAY)   # already expired
    assert rules.verdict(dataclasses.replace(p, expiry="2026-12-29"), [])[0] == "trade"                          # next month: as before
    t = rules.plan_from_decision(_row("T1515", expiry="2026-12-14"))
    assert rules.verdict(t, [])[0] == "trade"                                  # a same-day exit on its expiry day is not held overnight


# ---------------------------------------------------------------- 480
def test_480_a_time_exit_carries_its_backstop_and_is_prepared():
    p = rules.plan_from_decision(_row("T1515"))
    assert p.extra["time_backstop_index"] == 62400.0 and "delta" in p.extra
    ok, route = orders.exit_route(p)
    assert ok and "15:15" in route and "GTT" in route
    trig = orders.backstop_for(p, p.price)
    assert 0 < trig < p.price
    bare = dataclasses.replace(p, extra={k: v for k, v in p.extra.items() if k != "time_backstop_index"})
    assert orders.exit_route(bare)[0] is False                                # with no level, still never guessed


def test_480_the_dry_run_builds_entry_backstop_and_time_exit():
    class K(Bars):
        def positions(self):
            return {"net": []}

        def basket_margin(self, o):
            return {"final": {"total": 27_500.0}}
    o, h, lo = _path(np.random.default_rng(1))
    p = rules.plan_from_decision(_row("T1515"))
    out = orders.dry_run(K(o, h, lo), dataclasses.replace(p, extra={**p.extra, "ask_now": 905.0}), [])
    assert out["done"], out["why"]
    assert [r["what"] for r in out["would_send"]] == ["entry", "gtt", "exit"]


def test_480_the_watch_sells_a_time_exit_at_its_time_and_never_before():
    # a fall of 3 ATR by midday: paper holds a T1515 trade to 15:15 (no stop), so the watch must too; the GTT backstop is Zerodha's
    n = 375
    o = 63400.0 - np.linspace(0, 3000.0, n)
    h, lo = o + 20.0, o - 20.0
    p = rules.plan_from_decision(_row("T1515"))
    out = orders.watch(Bars(o, h, lo), p, now=_clock(start_min=1), sleep=lambda s: None, max_polls=400)
    assert out["minute"] == 360 and "time exit" in out["why"]
    assert "refused at the gate" in out["exit"]["why"]                    # LIVE_ORDERS off: nothing sent


# ---------------------------------------------------------------- 449
def test_449_a_next_open_trade_without_its_same_day_stop_is_not_entered():
    p = rules.plan_from_decision(_row("NEXTOPEN"))
    assert orders.exit_route(p)[0] is True and orders.watch_stop(p) == p.extra["intraday_stop"] == 62400.0
    for k in ("intraday_stop", "delta"):
        bare = dataclasses.replace(p, extra={x: v for x, v in p.extra.items() if x != k})
        assert orders.exit_route(bare)[0] is False


@pytest.mark.parametrize("seed", range(200))
def test_449_the_watch_stops_a_next_open_trade_in_the_same_minute_as_paper(seed):
    rng = np.random.default_rng(seed)
    dirc = 1 if seed % 2 == 0 else -1
    sym = SYM if dirc > 0 else PUT
    o, h, lo = _path(rng, vol=0.0012)
    p = rules.plan_from_decision(_row("NEXTOPEN", dirc=dirc, sym=sym))
    stop = p.extra["intraday_stop"]
    pad = lambda a: np.concatenate([a, [o[-1]]])[None, :]                   # as SP1: the next open as one more column
    _, tx, stp, _, _ = ocstudy.simulate(pad(o), pad(h), pad(lo), np.array([1]), np.array([dirc]), np.array([stop]), 375)
    paper = int(tx[0]) if bool(stp[0]) else None
    out = orders.watch(Bars(o, h, lo), p, now=_clock(start_min=2), sleep=lambda s: None, max_polls=400)
    if paper is None:
        assert out.get("next_open") and out["minute"] == 375                 # handed on to the next-open AMO at the close
    else:
        assert out["minute"] == paper and out["done"] and "refused at the gate" in out["exit"]["why"]


def test_449_480_the_dry_watch_reaches_no_step_that_sends(monkeypatch):
    def boom(*a, **k):
        raise AssertionError("a dry watch reached a step that sends")
    monkeypatch.setattr(orders, "exit_now", boom)
    monkeypatch.setattr(orders, "send", boom)
    n = 375
    o = 63400.0 - np.linspace(0, 3000.0, n)
    p = rules.plan_from_decision(_row("NEXTOPEN"))
    out = orders.watch(Bars(o, o + 20.0, o - 20.0), p, now=_clock(start_min=2), sleep=lambda s: None, max_polls=400, dry=True)
    assert out["dry_run"] and out["would"] == "sell now" and out["minute"] < 375
    t = rules.plan_from_decision(_row("T1515"))
    out = orders.watch(Bars(o, o + 20.0, o - 20.0), t, now=_clock(start_min=16), sleep=lambda s: None, max_polls=400, dry=True)
    assert out["dry_run"] and out["minute"] == 360


def test_449_a_blind_watch_says_so_once_and_the_backstop_stands():
    class Blind(Bars):
        def historical(self, *a):
            return []
    o, h, lo = _path(np.random.default_rng(3))
    p = rules.plan_from_decision(_row("NEXTOPEN"))
    out = orders.watch(Blind(o, h, lo), p, now=_clock(start_min=2), sleep=lambda s: None, max_polls=400)
    assert out.get("next_open") and len(out["alerts"]) == 1 and "GTT backstop" in out["alerts"][0]


def test_449_after_the_fill_the_same_day_stop_gets_its_backstop(monkeypatch):
    sent = []
    monkeypatch.setattr(orders, "send", lambda k, req, plan, why: sent.append(req) or {"trigger_id": 77})
    p = rules.plan_from_decision(_row("NEXTOPEN"))
    out = orders.after_fill(object(), p, 900.0)
    assert out["done"] and out["trigger_id"] == 77 and sent[0]["what"] == "gtt"
    # 23 Dec 2026 (flag 572): from the option valued at the stop (stop_share), no longer the straight line on the delta
    assert "stop_share" in p.extra
    # 24 Dec 2026 (flag 578): at the option's value 1.25 stops away, widened on the index, no longer on the rupee loss
    assert "backstop_share" in p.extra
    assert out["trigger"] == orders.backstop_at_value(900.0, p.extra["backstop_share"])
    assert out["trigger"] > orders.backstop_at_share(900.0, p.extra["stop_share"])
    assert orders.TICK < out["trigger"] < 900.0


def test_449_the_amo_goes_first_then_the_backstop_is_deleted(monkeypatch):
    sent = []

    def fake_send(k, req, plan, why):
        sent.append(req["what"])
        if req["what"] == "exit_amo" and fail["amo"]:
            raise RuntimeError("no answer")
        return {"order_id": "A1"}
    fail = {"amo": False}
    monkeypatch.setattr(orders, "send", fake_send)
    monkeypatch.setattr(orders, "order_status", lambda k, oid: {"status": "OPEN", "filled": 0})
    p = rules.plan_from_decision(_row("NEXTOPEN"))
    out = orders.exit_next_open(object(), p, 900.0, dt.time(16, 0), trigger_id=77)
    assert out["done"] and out["backstop"]["done"] and sent == ["exit_amo", "gtt_delete"]
    sent.clear()
    fail["amo"] = True
    out = orders.exit_next_open(object(), p, 900.0, dt.time(16, 0), trigger_id=77)
    assert not out["done"] and sent == ["exit_amo"]                          # the AMO failed: the backstop stays


def test_the_master_switch_is_still_off():
    assert switches.LIVE_ORDERS is False and switches.ENFORCE is False
