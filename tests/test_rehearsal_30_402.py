"""Flag 402 (Madhav's yes 4 and 5 Dec 2026): the 30-day rehearsal runs 30 made-up sessions through the live path's own code with a stand-in
Zerodha, sends nothing, and reports by type of day. Built Fri 11 Dec; its run and read are Wed 16 Dec (flag 403)."""
import importlib.util
from pathlib import Path

from india import orders
from india.live import switches

ROOT = Path(__file__).resolve().parents[1]


def _m():
    spec = importlib.util.spec_from_file_location("rehearsal_30_under_test", ROOT / "scripts" / "rehearsal_30.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_thirty_days_every_type_nothing_sent(monkeypatch, tmp_path):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live"))
    m = _m()
    phone = switches._tell_phone
    monkeypatch.setattr(switches, "_tell_phone", phone)                  # restored after the test
    res = m.run()
    assert len(res["days"]) == 30 and res["nothing_sent"] and res["live_orders"] is False
    assert set(res["scoreboard"]) == {"trend up", "trend down", "chop", "gap up", "gap down", "crash", "expiry", "event", "holiday", "fault"}
    assert sum(b["days"] for b in res["scoreboard"].values()) == 30
    by = {d["day"]: d for d in res["days"]}
    for no in (27, 28, 29, 30):                                          # the faults: each refused or stopped as written
        assert all(c["result"] == "PASS" for c in by[no]["checks"]), by[no]["checks"]
    assert any(c["check"].startswith("reconciliation") and c["result"] == "PASS" for c in by[30]["checks"])
    assert all(c["result"] == "PASS" for c in by[18]["checks"] + by[19]["checks"])     # a crash's premium: the cap skips it
    assert by[25]["checks"][0]["result"] == "PASS" and "date" not in by[25]          # a holiday: the live path is not called
    # 15 Dec 2026 (flags 441, 478): the entry now reads the book's ask first; no day may be stopped by the stand-in's book, so a day's
    # result says what that day was written to test (a silent skip here would hide a real fail: a false negative)
    assert not any("book" in c["detail"] for d in res["days"] for c in d["checks"] if c["result"] != "PASS")
    assert all(d.get("dry_run", {}).get("why") not in (orders.SKIP_NO_ASK, orders.SKIP_BOOK_UNREAD) for d in res["days"])
    md = m.markdown(res)
    assert md.startswith("| Type of day | Days | PASS | FAIL | WATCH |")
