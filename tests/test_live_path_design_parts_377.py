"""Live path, the outside review of 2 Dec 2026, M7 (flag 377): the design's parts that were not built, now built switched off.
  - the kill switch goes on when the survival check cannot be read (survival.guard);
  - the phone is told when the kill switch turns on (switches.turn_on, through india/live_alerts.py; once per turn-on);
  - reconciliation reads Zerodha's order book (GET /orders), so a working order the ledger did not send is seen before it fills;
  - a dry-run mode (orders.dry_run): every check and every request built and validated, nothing sent, whatever the switches say.
The live/paper/random yardstick line (flag 241) and the daily survival job (flag 339) keep their own items. Nothing reaches the network."""
import ast
import json
from pathlib import Path

import pytest

from india import live_alerts, orders
from india.live import reconcile, rules, survival, switches
from india.live.rules import Plan
from live_fakes import FakeKite

ROOT = Path(__file__).resolve().parents[1]
SYM = "BANKNIFTY26DEC63400CE"
BN = Plan("2026-12-07", "BANKNIFTY", "D1", "NEXTOPEN", SYM, 30, 1000.0, extra={"delta": 0.5, "index_entry": 63400.0, "intraday_stop": 62200.0})   # 17 Dec (flag 449): its same-day stop
ST = Plan("2026-12-07", "BANKNIFTY", "D1", "ATRSTOP", SYM, 30, 1000.0, extra={"delta": 0.5, "index_entry": 63400.0, "index_stop": 63000.0})


@pytest.fixture(autouse=True)
def live_tmp(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    switches.turn_off(by="Madhav")


@pytest.fixture
def phone(monkeypatch):
    """Every phone note the live path would send, caught here (the tests never reach a phone)."""
    notes = []
    monkeypatch.setattr(live_alerts, "send", lambda title, body, kind="STEP", **k: notes.append((title, body, kind)) or "sent")
    return notes


# ---------------------------------------------------------------- the phone told when the kill switch turns on
def test_the_phone_is_told_once_when_the_kill_switch_turns_on(phone):
    d = switches.turn_on("reconciliation: a trade at Zerodha the ledger did not send")
    assert switches.kill_on() and d["phone"] == "sent"
    assert len(phone) == 1 and phone[0][2] == "STEP" and "kill switch is ON" in phone[0][0] and "did not send" in phone[0][1]
    switches.turn_on("a second reason")                              # already on: the reason is written, no second note
    assert len(phone) == 1 and switches.kill_state()["why"] == "a second reason"


def test_a_phone_that_fails_never_undoes_the_kill_switch(monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("no phone")
    monkeypatch.setattr(live_alerts, "send", boom)
    d = switches.turn_on("test")
    assert switches.kill_on() and d["phone"].startswith("failed")


def test_without_a_topic_the_note_is_written_as_failed_in_the_live_folder():
    d = switches.turn_on("test")                                      # the tests' conftest blanks the topic
    assert d["phone"] == "failed: no phone topic"
    lines = (switches.live_dir() / "alerts.jsonl").read_text().splitlines()
    assert json.loads(lines[-1])["result"] == "failed: no phone topic"


def test_failures_and_reconciliation_reach_the_phone(phone):
    switches.note_failure("one")
    switches.note_failure("two")
    assert switches.kill_on() and len(phone) == 1 and "2 order calls failed" in phone[0][1]
    switches.turn_off(by="Madhav")
    k = FakeKite()
    k._trades = [{"order_id": "X9", "tradingsymbol": SYM}]
    reconcile.run(k, [])
    assert len(phone) == 2 and "reconciliation" in phone[1][1]


def test_the_only_send_calls_in_the_live_path_are_the_gate_and_the_phone_note():
    files = [ROOT / "india" / "orders.py", *sorted((ROOT / "india" / "live").glob("*.py"))]
    found = []
    for f in files:
        tree = ast.parse(f.read_text())
        funcs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        for c in ast.walk(tree):
            if isinstance(c, ast.Call) and isinstance(c.func, ast.Attribute) and c.func.attr == "send":
                owner = next((fn.name for fn in funcs if fn.lineno <= c.lineno <= fn.end_lineno), None)
                found.append((f.name, owner, ast.unparse(c.func)))
    assert found == [("switches.py", "_tell_phone", "live_alerts.send")]
    tree = ast.parse((ROOT / "india" / "live_alerts.py").read_text())            # the note module imports nothing of India's: no order path
    mods = [m for n in ast.walk(tree) if isinstance(n, (ast.Import, ast.ImportFrom))
            for m in ([a.name for a in n.names] + [getattr(n, "module", "") or ""])]
    assert not any(m.startswith("india") or m in ("orders", "kite") for m in mods)


# ---------------------------------------------------------------- the kill switch on when the survival check cannot be read
def test_an_unreadable_survival_check_turns_the_kill_switch_on(tmp_path, phone):
    out = survival.guard(tmp_path / "missing.jsonl")
    assert not out["ok"] and "could not be read" in out["why"] and switches.kill_on() and len(phone) == 1
    switches.turn_off(by="Madhav")
    bad = tmp_path / "bad.jsonl"
    bad.write_text("{not json\n")
    assert not survival.guard(bad)["ok"] and switches.kill_on()
    switches.turn_off(by="Madhav")
    empty = tmp_path / "empty.jsonl"
    empty.write_text("")
    assert survival.guard(empty)["why"] == "the survival check has no rows" and switches.kill_on()


def test_a_stale_survival_check_turns_it_on_and_a_good_one_changes_nothing(tmp_path):
    f = tmp_path / "book.jsonl"
    f.write_text('{"date": "2026-12-03", "start": 75000, "low": 74000, "end": 74500}\n')
    out = survival.guard(f, expect="2026-12-04")
    assert not out["ok"] and "not 2026-12-04" in out["why"] and switches.kill_on()
    switches.turn_off(by="Madhav")
    out = survival.guard(f, expect="2026-12-03")
    assert out["ok"] and not switches.kill_on() and out["actions"] == ["record only (ENFORCE is off)"]


# ---------------------------------------------------------------- reconciliation reads /orders
LED = [{"step": "before", "what": "entry", "data": {"tag": "an261207BAD1EN"}},
       {"step": "after", "what": "entry", "ok": True, "qty": 30, "answer": {"order_id": "O1"}, "decision": {"tradingsymbol": SYM}}]


def test_a_working_order_the_ledger_did_not_send_is_a_difference():
    d = reconcile.order_differences(LED, [{"order_id": "Z5", "tradingsymbol": SYM, "transaction_type": "BUY", "quantity": 30, "status": "OPEN"}])
    assert len(d) == 1 and "did not send" in d[0] and "Z5" in d[0]


def test_own_orders_done_orders_and_a_fired_backstop_are_not():
    gtt = {"step": "after", "what": "gtt", "ok": True, "answer": {"trigger_id": 901}, "decision": {"tradingsymbol": SYM}}
    book = [{"order_id": "O1", "status": "OPEN"},
            {"order_id": "Q2", "tag": "an261207BAD1EN", "status": "OPEN"},             # a lost answer, found by its tag
            {"order_id": "Z3", "status": "CANCELLED"}, {"order_id": "Z4", "status": "REJECTED"}, {"order_id": "Z6", "status": "COMPLETE"},
            {"order_id": "G7", "tradingsymbol": SYM, "transaction_type": "SELL", "status": "OPEN"}]
    assert reconcile.order_differences(LED + [gtt], book) == []
    assert reconcile.order_differences(LED, book[-1:]) != []                          # no backstop placed: a sell from nowhere


def test_run_reads_the_order_book_and_turns_the_kill_switch_on(phone):
    k = FakeKite()
    k._orders = [{"order_id": "Z5", "tradingsymbol": SYM, "transaction_type": "BUY", "quantity": 30, "status": "TRIGGER PENDING"}]
    out = reconcile.run(k, [])
    assert not out["ok"] and "/orders" in k.gets and switches.kill_on() and k.sent == []
    switches.turn_off(by="Madhav")
    k2 = FakeKite()
    k2.orders = lambda: (_ for _ in ()).throw(ConnectionError("down"))
    assert not reconcile.run(k2, [])["ok"] and switches.kill_on()


# ---------------------------------------------------------------- the dry run
@pytest.mark.parametrize("live_orders", [False, True])
def test_the_dry_run_builds_every_request_and_sends_nothing(monkeypatch, live_orders):
    monkeypatch.setattr(switches, "LIVE_ORDERS", live_orders)                       # whatever the master switch says
    k = FakeKite()
    out = orders.dry_run(k, BN, [])
    assert out["done"] and out["dry_run"] and k.sent == [] and len(k.calc) == 1
    # 17 Dec 2026 (flag 449): the same-day stop's GTT backstop is built too, between the entry and the AMO
    assert [r["what"] for r in out["would_send"]] == ["entry", "gtt", "exit_amo"]
    e, g, a = out["would_send"]
    assert g["path"] == orders.GTT_PATH
    assert e["data"]["validity"] == "TTL" and e["data"]["tag"] == orders.order_tag("entry", BN) and a["path"] == orders.AMO_PATH
    assert a["data"]["price"] == orders.amo_sell_price(1000.0)
    led = orders.read_ledger()
    assert [r["step"] for r in led] == ["note"] and led[0]["what"] == "dry_run"
    assert orders._prior(orders.entry_request(BN), BN) is None                        # a dry run never counts as sent


def test_the_dry_run_of_a_stop_shows_its_backstop_and_says_why_not():
    k = FakeKite()
    out = orders.dry_run(k, ST, [])
    assert [r["what"] for r in out["would_send"]] == ["entry", "gtt", "exit"] and k.sent == []
    k2 = FakeKite()
    k2._positions = {"net": [{"tradingsymbol": "BANKNIFTY26DEC62000CE", "quantity": 30, "average_price": 900.0}]}
    out = orders.dry_run(k2, BN, [])                                                   # an overnight position already held
    assert not out["done"] and out["why"] == rules.SKIP_OVERNIGHT and out["would_send"] == [] and k2.sent == []


def test_the_dry_run_sees_the_kill_switch_nowhere_and_enter_still_does(monkeypatch):
    monkeypatch.setattr(switches, "LIVE_ORDERS", True)
    monkeypatch.setattr(orders, "_stops_on", lambda: True)          # 20 Dec (flag 511): a live buy needs the money stops on
    switches.turn_on("test")
    k = FakeKite()
    assert orders.dry_run(k, BN, [])["done"] and k.sent == []
    assert not orders.enter(k, BN, [])["done"] and k.sent == []
