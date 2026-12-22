"""22 Dec 2026 (flag 510; live_path_design_v1.md part 8, the table's last row): two troubles the storm drives did not put in yet.
(1) A second decision after a bad first: route B's second money stop (flag 401) must refuse the second entry through the real runner,
    with the real enforce_block and the day's trades read from the stand-in Zerodha.
(2) The clock going back: a decision the runner's clock is behind is refused with its reason, and nothing is sent.
After each, the four truths of part 8. All switched off in code: only these tests switch LIVE_ORDERS and ENFORCE on in memory."""
import datetime as dt

from india import orders
from india.live import runner, survival
from live_zerodha import Clock, Zerodha
from test_live_runner_510 import DAY, NXT, at, drive, flat, live, plan, truths  # noqa: F401  (live: the same autouse fixture)


def gap_down(m):                      # flat, then one minute straight through the stop to 62300: the first trade loses over half
    return 63400.0 if m < 60 else 62300.0


def _real_money_stops(monkeypatch):
    """The real enforce_block, with only its survival file stood in (readable, no sleeve stop): route B's second stop is the one tested."""
    monkeypatch.setattr(orders, "enforce_block", ORIG_ENFORCE)
    monkeypatch.setattr(survival, "guard", lambda path, expect=None: {"ok": True, "rows": [{"dd": 0.0}], "why": ""})
    monkeypatch.setattr(survival, "sleeve_stop", lambda rows, sleeve_dd=0.4: [{"sleeve_stopped": False}])


ORIG_ENFORCE = orders.enforce_block


def test_510_a_second_decision_after_a_bad_first_is_refused_by_route_b(monkeypatch):
    _real_money_stops(monkeypatch)
    z = Zerodha(DAY, gap_down, NXT)
    first_at, second_at = at(DAY, 9, 30), at(DAY, 11, 30)
    c = Clock(first_at + dt.timedelta(seconds=10), z)
    z.tick(c.now())
    pages = []
    p1, p2 = plan("ATRSTOP", "D1"), plan("ATRSTOP", "D2")
    out1 = runner.night(z, DAY, [(first_at, p1)], clock=c, page=pages.append)
    assert out1["results"][0].get("filled") and z.pos == 0, out1
    c.sleep(max(0.0, (second_at - c.now()).total_seconds()) + 10)
    if c.now() > second_at + dt.timedelta(seconds=60):    # the first night ran past 11:30: decide the second just before now
        second_at = c.now() - dt.timedelta(seconds=10)
    out2 = runner.night(z, DAY, [(first_at, p1), (second_at, p2)], clock=c, page=pages.append)
    r2 = out2["results"][-1]
    assert not r2.get("done") and "second entry" in str(r2), r2
    entries = [s for s in z.sent if "BUY" in str(s)]
    assert len(entries) == 1, z.sent
    assert truths(z, pages) == []


def test_510_the_clock_gone_back_refuses_the_entry_and_sends_nothing():
    def behind(z, c):
        c.t = c.t - dt.timedelta(minutes=5)                # the Mac's clock set back five minutes before the decision is seen
    z, c, out, pages = drive(setup=behind)
    assert out["results"][0]["why"] == runner.CLOCK_BACK and z.sent == [], out
    assert truths(z, pages) == []
