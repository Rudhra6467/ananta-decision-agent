"""7 Dec 2026, flag 379: the outside review's LOW finds (records india/registrations/prelive/live_path_review_2026-12-02.md), switched off.
  - the safety scan also reads live_alerts.py and every getattr in the live path, and no file but switches.py sets LIVE_ORDERS or ENFORCE;
  - one tested helper gives the India time from an aware clock (a naive Toronto time is refused);
  - an OrdersOff raised inside _http is written as not sent;
  - a cancel or a GTT delete goes only for an order or trigger this ledger sent;
  - the phone's two tries have a pause between them.
'Only Madhav turns it off' stays a recorded word, not a proof of who typed it: said in the README, its own item."""
import ast
import datetime as dt
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from india import live_alerts, orders
from india.live import switches
from india.live.rules import Plan
from live_fakes import FakeKite, sent_by_us

ROOT = Path(__file__).resolve().parents[1]
LIVE = [ROOT / "india" / "orders.py", ROOT / "india" / "live_alerts.py", *sorted((ROOT / "india" / "live").glob("*.py"))]
BN = Plan("2026-12-07", "BANKNIFTY", "D0", "NEXTOPEN", "BANKNIFTY26DEC63400CE", 30, 1000.0)


@pytest.fixture(autouse=True)
def live_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    switches.turn_off(by="Madhav")


def test_live_alerts_reaches_only_the_phone_and_the_worker():
    tree = ast.parse((ROOT / "india" / "live_alerts.py").read_text())
    funcs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
    calls = []
    for c in ast.walk(tree):
        if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr in {"post", "request", "run", "urlopen", "Popen", "get", "put", "delete"}:
            owner = next((fn.name for fn in funcs if fn.lineno <= c.lineno <= fn.end_lineno), None)
            calls.append((owner, ast.unparse(c.func)))
    net = [x for x in calls if x[1] in ("requests.post", "subprocess.run")]
    assert sorted(net) == [("_post", "requests.post"), ("_watch_run", "subprocess.run")]
    src = (ROOT / "india" / "live_alerts.py").read_text()
    assert "api.kite.trade" not in src and "/orders" not in src and "/gtt" not in src
    mods = [m for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom)) for m in ([a.name for a in n.names] + [getattr(n, "module", "") or ""])]
    assert not any("kite" in m or m.startswith("india") for m in mods)


def test_no_getattr_reaches_a_network_name_in_the_live_path():
    for f in LIVE:
        for c in ast.walk(ast.parse(f.read_text())):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Name) and c.func.id in ("getattr", "setattr", "eval", "exec", "__import__"):
                arg = ast.unparse(c.args[1]) if len(c.args) > 1 else ""
                assert not any(w in arg for w in ("request", "post", "put", "delete", "LIVE_ORDERS", "ENFORCE")), f"{f.name}: {ast.unparse(c)}"


def test_only_switches_py_sets_live_orders_or_enforce():
    found = []
    for f in sorted((ROOT / "india").rglob("*.py")) + sorted((ROOT / "scripts").rglob("*.py")):
        try:
            tree = ast.parse(f.read_text())
        except SyntaxError:
            continue
        for n in ast.walk(tree):
            targets = n.targets if isinstance(n, ast.Assign) else [n.target] if isinstance(n, (ast.AugAssign, ast.AnnAssign)) else []
            for t in targets:
                name = t.id if isinstance(t, ast.Name) else t.attr if isinstance(t, ast.Attribute) else None
                if name in ("LIVE_ORDERS", "ENFORCE"):
                    found.append((f.relative_to(ROOT).as_posix(), name, ast.unparse(n)))
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "setattr" and len(n.args) > 1 \
                    and ast.unparse(n.args[1]).strip("'\"") in ("LIVE_ORDERS", "ENFORCE"):
                found.append((f.relative_to(ROOT).as_posix(), "setattr", ast.unparse(n)))
    assert found == [("india/live/switches.py", "LIVE_ORDERS", "LIVE_ORDERS = False"), ("india/live/switches.py", "ENFORCE", "ENFORCE = False")]


def test_the_india_time_from_the_toronto_clock_across_both_clock_changes():
    tor = ZoneInfo("America/Toronto")
    assert orders.ist_clock(dt.datetime(2026, 12, 7, 22, 45, tzinfo=tor)) == dt.time(9, 15)     # winter: Toronto 22:45 = 09:15 IST
    assert orders.ist_clock(dt.datetime(2027, 3, 15, 23, 45, tzinfo=tor)) == dt.time(9, 15)     # after 14 Mar 2027: 23:45 = 09:15 IST
    assert orders.ist_clock(dt.datetime(2026, 11, 2, 22, 45, tzinfo=tor)) == dt.time(9, 15)     # after 1 Nov 2026
    with pytest.raises(ValueError):
        orders.ist_clock(dt.datetime(2026, 12, 7, 22, 45))                                     # a naive Toronto time is refused


def test_orders_off_inside_http_is_written_as_not_sent(monkeypatch):
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(orders, "_stops_on", lambda: True)          # 20 Dec (flag 511): a live buy needs the money stops on
    calls = {"n": 0}
    real = switches.require_send

    def second_refuses(reduce_only=False):              # the gate passes, then something turns it off before the call
        calls["n"] += 1
        if calls["n"] > 1:
            raise switches.OrdersOff("turned off between the gate and the call")
        return real(reduce_only=reduce_only)
    monkeypatch.setattr(switches, "require_send", second_refuses)
    k = FakeKite()
    with pytest.raises(switches.OrdersOff):
        orders.send(k, orders.entry_request(BN), BN, "test")
    last = orders.read_ledger()[-1]
    assert last["step"] == "after" and last["sent"] is False and "refused at the gate" in last["answer"] and k.sent == []


def test_a_cancel_or_delete_of_something_we_did_not_send_is_refused(monkeypatch):
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(orders, "_stops_on", lambda: True)          # 20 Dec (flag 511): a live buy needs the money stops on
    k = FakeKite()
    with pytest.raises(orders.Refused):
        orders.send(k, orders.cancel_request("X9"), BN, "test")
    with pytest.raises(orders.Refused):
        orders.send(k, orders.gtt_delete_request(777), BN, "test")
    assert k.sent == []
    sent_by_us(order_ids=["X9"], trigger_ids=[777])
    orders.send(k, orders.cancel_request("X9"), BN, "test")
    orders.send(k, orders.gtt_delete_request(777), BN, "test")
    assert [m for m, *_ in k.sent] == ["DELETE", "DELETE"]


def test_the_phone_pauses_between_its_two_tries(tmp_path, monkeypatch):
    monkeypatch.setenv("ANANTA_NTFY_TOPIC", "t-test")
    waits = []
    r = live_alerts.send("x", "y", post=lambda u, d, h: 503, sleep=waits.append)
    assert r == "failed: HTTP 503" and waits == [live_alerts.TRY_PAUSE_S] and live_alerts.TRY_PAUSE_S >= 2
    waits.clear()
    assert live_alerts.send("x", "y", post=lambda u, d, h: 200, sleep=waits.append) == "sent" and waits == []
