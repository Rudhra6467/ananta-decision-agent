"""21 Dec 2026 (flag 510; live_path_design_v1.md part 8): the runner, driven through whole made-up nights against the stand-in Zerodha
(tests/live_zerodha.py). These are its first drives: a clean night of each exit kind, a restart between steps, two runners, a late
decision, a closed day, and the preflight's no. The storm drives (every trouble alone and in pairs, many seeds) build on these.
All switched off: LIVE_ORDERS and ENFORCE are False in code; only these tests switch them on in memory."""
import datetime as dt

import pytest

from india import orders
from india.live import rules, runner, switches
from live_zerodha import IST, SYM, Clock, Zerodha

DAY, NXT = "2026-12-22", "2026-12-23"


def at(day, hh, mm, ss=0):
    return dt.datetime.combine(dt.date.fromisoformat(day), dt.time(hh, mm, ss), tzinfo=IST).astimezone(dt.timezone.utc)


def plan(exit_="ATRSTOP", point="D1", **extra):
    return rules.Plan(date=DAY, index="BANKNIFTY", point=point, exit=exit_, tradingsymbol=SYM, lot=30, price=900.0, expiry="2026-12-29",
                      extra={"delta": 0.5, "index_entry": 63400.0, "index_stop": 63000.0, "intraday_stop": 63000.0,
                             "time_backstop_index": 63000.0, **extra})


def falling(m):                       # flat, then down through the stop (63000) from minute 60 to 180, then flat
    return 63400.0 if m < 60 else max(62800.0, 63400.0 - (m - 60) * 5.0)


def flat(m):
    return 63400.0


@pytest.fixture(autouse=True)
def live(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path / "no_data"))
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(switches, "ENFORCE", True)
    monkeypatch.setattr(orders, "enforce_block", lambda **kw: None)          # the money stops have their own tests (511, 401, 461)
    monkeypatch.setattr(orders, "capital_money", lambda net, kite=None, day=None: (rules.OPTIONS_MONEY, None))
    monkeypatch.setattr(orders, "HELD_PAUSE_S", 0)
    monkeypatch.setattr(orders, "ASK_POLL_S", 0)
    monkeypatch.setattr(orders, "_watch", lambda is_open, p: "watch stand-in")
    monkeypatch.setattr(switches, "_tell_phone", lambda why, by: "phone stand-in")
    switches.turn_off(by="Madhav")


def drive(path=falling, exit_="ATRSTOP", point="D1", decide_min=15, gap=0.0, setup=None, **kw):
    z = Zerodha(DAY, path, NXT, gap=gap)
    decided = at(DAY, 9, 15) + dt.timedelta(minutes=decide_min)
    c = Clock(decided + dt.timedelta(seconds=10), z)
    z.tick(c.now())
    pages = []
    p = plan(exit_, point)
    if setup:
        setup(z, c)
    out = runner.night(z, DAY, [(decided, p)], clock=c, page=pages.append, **kw)
    return z, c, out, pages


def truths(z, pages):
    """The four truths of part 8, after a night."""
    from india.live import reconcile
    bad = []
    if z.pos < 0:
        bad.append(f"short {z.pos}")
    if z.max_held > 30:
        bad.append(f"more than one lot held ({z.max_held})")
    stop = any(g["status"] == "active" for g in z.gtt.values())
    if z.pos > 0 and not stop and not pages:
        bad.append("an open lot with no stop at Zerodha and no page")
    diffs = reconcile.differences(orders.read_ledger(), z.trades(), z.positions(), z.get("/gtt/triggers"), z.orders())
    if diffs and z.pos >= 0:
        bad += diffs
    return bad


def test_510_a_clean_night_with_an_index_stop():
    z, c, out, pages = drive()
    r = out["results"][0]
    assert out["preflight"]["ok"] and r["done"] and r.get("filled"), out
    assert z.pos == 0 and truths(z, pages) == [] and out["reconcile"]["ok"]
    assert [g["status"] for g in z.gtt.values()] == ["deleted"]


def test_510_a_clean_night_with_a_time_exit():
    z, c, out, pages = drive(path=flat, exit_="T1515")
    assert out["results"][0]["done"] and z.pos == 0 and truths(z, pages) == []


def test_510_a_clean_overnight_trade_sold_at_the_next_open():
    z, c, out, pages = drive(path=flat, exit_="NEXTOPEN", gap=-100.0)
    r = out["results"][0]
    assert r["done"], r
    assert z.pos == 0 and truths(z, pages) == []
    amo = [o for o in z.book.values() if o["variety"] == "amo"]
    assert len(amo) == 1 and amo[0]["status"] == "COMPLETE"


def test_510_a_late_decision_is_refused_with_its_reason():
    z, c, out, pages = drive(setup=lambda z, c: c.sleep(200))
    assert out["results"][0]["why"] == runner.LATE and z.sent == []


def test_510_a_closed_day_means_no_entry_and_one_page():
    z, c, out, pages = drive(is_session=lambda d: False)
    assert not out["preflight"]["ok"] and z.sent == [] and len(pages) == 1 and "not a session" in pages[0]


def test_510_the_kill_switch_on_means_no_entry():
    switches.turn_on("test")
    z, c, out, pages = drive()
    assert not out["preflight"]["ok"] and z.sent == []


def test_510_two_runners_at_once_the_second_is_refused():
    with runner.Lock():
        z, c, out, pages = drive()
    assert out == {"refused": runner.BUSY} and z.sent == []


@pytest.mark.parametrize("path,exit_,gap", [(falling, "ATRSTOP", 0.0), (flat, "T1515", 0.0), (flat, "NEXTOPEN", -100.0)])
def test_510_killed_between_any_two_steps_it_goes_on_with_the_next_step_once(path, exit_, gap):
    """The runner is stopped after its n-th send (any step), then started again on the same night: every step happens once."""
    for n in range(1, 12):
        z = Zerodha(DAY, path, NXT, gap=gap)
        decided = at(DAY, 9, 30)
        c = Clock(decided + dt.timedelta(seconds=10), z)
        z.tick(c.now())
        p = plan(exit_)
        real = z.request
        count = {"n": 0}

        class Stop(BaseException):
            pass

        def request(method, url, data=None, timeout=None):
            ans = real(method, url, data, timeout)
            count["n"] += 1
            if count["n"] == n:
                raise Stop()
            return ans
        z.request = request
        try:
            runner.night(z, DAY, [(decided, p)], clock=c, page=lambda t: None)
            stopped = False
        except Stop:
            stopped = True
        z.request = real
        if not stopped:                                    # the night has fewer sends than n: every point has been tried
            assert n > 3, "the night sends at least the entry, its backstop and the exit"
            break
        c.sleep(30)
        pages = []
        runner.night(z, DAY, [(decided, p)], clock=c, page=pages.append)
        posts = [s for s in z.sent if s[0] == "POST"]
        buys = [s for s in posts if s[2].get("transaction_type") == "BUY"]
        assert len(buys) == 1, (n, z.sent)
        assert z.pos == 0 and truths(z, pages) == [], (n, z.pos, truths(z, pages))
        # a fresh live folder for the next n
        import shutil
        shutil.rmtree(switches.live_dir() / "live", ignore_errors=True)
        switches.turn_off(by="Madhav")


def crash(m):                          # a fast fall through the backstop at 10:15 IST
    return 63400.0 if m < 60 else 62500.0


def test_510_a_fired_backstop_whose_sell_rests_is_lowered_never_sold_beside():
    """Found by this drive on 21 Dec: the Mac asleep through a crash, the GTT backstop fires with no bid, its own LIMIT sell rests above the
    bid. The watch then saw the stop and sent a second sell of the same lot: once the price came back both would fill, a naked short. Now the
    second sell is refused while a sell is working, and the backstop's own order is lowered until it sells."""
    def setup(z, c):
        c.naps.append((at(DAY, 10, 14), 30))
        z.no_bid_until = at(DAY, 10, 30)
    z, c, out, pages = drive(path=crash, setup=setup)
    sells = [o for o in z.book.values() if o["transaction_type"] == "SELL"]
    assert len(sells) == 1 and sells[0]["status"] == "COMPLETE" and sells[0]["tag"] is None, "only the backstop's own sell"
    assert z.pos == 0 and truths(z, pages) == []


def test_510_an_exit_that_cannot_fill_for_half_an_hour_pages_madhav_once():
    """Found 21 Dec by the first storm drive: the exit's page carried its price, so each five-minute look paged again (39 pages in one
    night). Madhav is told each thing once."""
    def setup(z, c):
        z.no_bid_until = at(DAY, 11, 50)               # the stop is touched near 10:30 IST; no bid until 11:50
    z, c, out, pages = drive(setup=setup)
    assert sum("has not filled" in p for p in pages) == 1, pages
    assert z.pos == 0 and truths(z, pages) == []
