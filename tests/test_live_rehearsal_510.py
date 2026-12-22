"""22 Dec 2026 (flag 510's dry sessions, the job of flag 522): the runner's rehearsal night (tests/rehearsal_night.py). A whole session on a
made-up clock, through the real runner, with the paper line's decision read from its file as it appears and a paper exchange priced by a
stand-in for the real Zerodha that can only be read. Nothing is ever sent to Zerodha."""
import datetime as dt
import json

import pytest

import rehearsal_night as R
from india import orders
from india.live import runner, switches

IST = R.IST
SYM, FUT = "BANKNIFTY26DEC63400CE", "BANKNIFTY26DECFUT"


@pytest.fixture(autouse=True)
def back(monkeypatch, tmp_path):
    for mod, name in ((switches, "LIVE_ORDERS"), (switches, "ENFORCE"), (orders, "enforce_block"), (orders, "capital_money"),
                      (orders, "_watch"), (switches, "_tell_phone"), (switches, "PRESENCE"), (orders, "PAUSE"), (orders, "_http"),
                      (orders, "HELD_PAUSE_S"), (orders, "ASK_POLL_S")):
        monkeypatch.setattr(mod, name, getattr(mod, name))
    monkeypatch.setattr(R, "REHEARSAL_ROOT", tmp_path / "rehearsal")
    monkeypatch.setattr(R, "QUOTE_EVERY_S", 0.0)
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "never_the_live_folder"))
    orders.HELD_PAUSE_S = 0
    orders.ASK_POLL_S = 0


class Clock:
    def __init__(self, t):
        self.t = t

    def now(self):
        return self.t

    def sleep(self, s):
        self.t += dt.timedelta(seconds=max(1.0, float(s)))


class ReadOnlyZerodha:
    """The real Zerodha as the rehearsal may use it: quotes, minute candles and the margin calculator. Its session refuses to send."""

    def __init__(self, clock, level=lambda m: 63400.0 + 2 * m):
        self.clock, self.level, self.reads = clock, level, []

        class _NoSend:
            def request(*a, **k):
                raise AssertionError("the rehearsal reached the real Zerodha's order road")
        self.s = _NoSend()

    def _m(self):
        ti = self.clock.now().astimezone(IST)
        return max(0, min(374, ti.hour * 60 + ti.minute - 555))

    def get(self, path, params=None, raw=False):
        self.reads.append(path)
        assert path == "/quote", path
        opt = round(900 + 0.5 * (self.level(self._m()) - 63400.0), 1)
        return {f"NFO:{SYM}": {"last_price": opt, "depth": {"buy": [{"price": opt - 0.5, "quantity": 600}],
                                                            "sell": [{"price": opt + 0.5, "quantity": 600}]}}}

    def historical(self, token, interval, a, b):
        self.reads.append("historical")
        rows = []
        for m in range(0, self._m()):
            hh, mm = divmod(555 + m, 60)
            lv = self.level(m)
            rows.append([f"{a} {hh:02d}:{mm:02d}:00+05:30", lv, lv + 5, lv - 5, lv, 0])
        return rows

    def basket_margin(self, basket):
        self.reads.append("margin")
        return {"initial": {"total": 30_000.0}, "final": {"total": 30_000.0}}


def _decision(exit_="T1130", point="D1", at="2026-12-22T09:30:43+05:30"):
    return {"kind": "decision", "date": "2026-12-22", "index": "BANKNIFTY", "point": point, "decided_at": at, "tradable": True,
            "choice": {"exit": exit_, "dir": 1}, "entry_estimate": 63430.0, "state": {"atr14_prev": 900.0},
            "contracts": {"option": {"tradingsymbol": SYM, "lot": 30, "expiry": "2026-12-29", "strike": 63400, "type": "CE"},
                          "future": {"tradingsymbol": FUT}},
            "quotes_at_decision": {f"NFO:{SYM}": 915.0, f"NFO:{FUT}": 63480.0}}


def _night(tmp_path, decision, until=dt.time(11, 45), start=dt.time(9, 29)):
    c = Clock(dt.datetime.combine(dt.date(2026, 12, 22), start, tzinfo=IST))
    real = ReadOnlyZerodha(c)
    f = tmp_path / "decisions.jsonl"
    f.write_text("")
    real_sleep = c.sleep

    def sleep(s):                                             # the paper line writes its decision 43 s after its point, as it does
        real_sleep(s)
        if decision and c.now() >= dt.datetime.fromisoformat(decision["decided_at"]) and not f.read_text():
            f.write_text(json.dumps(decision) + "\n")
    c.sleep = sleep
    res = R.run("2026-12-22", R.REHEARSAL_ROOT, real, clock=c, until=until, decisions_path=f, poll_s=5)
    return res, real


def test_510_a_rehearsal_night_follows_the_paper_decision_to_its_exit_and_sends_nothing(tmp_path):
    res, real = _night(tmp_path, _decision())
    sides = [t["transaction_type"] for t in res["fills"]]
    assert sides == ["BUY", "SELL"], res["fills"]
    sell = next(t for t in res["fills"] if t["transaction_type"] == "SELL")
    t = dt.datetime.fromisoformat(sell["fill_timestamp"]).astimezone(IST)
    assert (t.hour, t.minute) == (11, 30), sell                                              # the 11:30 IST time exit
    assert all(res["end"][k] for k in ("never_short", "one_lot_at_most", "no_lot_without_a_stop", "record_equals_paper_exchange")), res["end"]
    assert set(real.reads) <= {"/quote", "historical", "margin"}
    steps = [r["step"] for r in res["journal"] if r.get("key")]
    assert steps[:3] == ["entry", "fill", "backstop"] and "closed" in steps
    written = json.loads((R.REHEARSAL_ROOT / "2026-12-22" / "rehearsal.json").read_text())
    assert written["nothing_sent_to_zerodha"] and written["decisions"][0]["point"] == "D1"


def test_510_with_no_decision_the_night_still_rehearses_its_preflight(tmp_path):
    res, _ = _night(tmp_path, None, until=dt.time(9, 20), start=dt.time(9, 5))
    assert [r["step"] for r in res["journal"]][:1] == ["preflight"] and res["fills"] == []


def test_510_deliberate_break_a_paper_exchange_wired_to_the_real_order_road_is_refused(tmp_path, monkeypatch):
    """The break: the paper exchange's order road points at the real client. The guard refuses every send before it leaves."""
    real_init = R.Exchange.__init__

    def wired(self, real, now=None):
        real_init(self, real, now)
        self.s = real.s
    monkeypatch.setattr(R.Exchange, "__init__", wired)
    res, real = _night(tmp_path, _decision(), until=dt.time(9, 40))
    assert res["fills"] == []
    assert any("NotPaper" in str(r.get("answer") or r.get("error") or "") for r in res["ledger"] if r.get("step") == "after"), res["ledger"][:4]


def test_510_a_rehearsal_never_runs_outside_its_own_folder(tmp_path):
    with pytest.raises(R.NotPaper):
        R.arm(tmp_path / "somewhere_else")
