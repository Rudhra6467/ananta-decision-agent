"""Live path (flag 239, design: "Where it is built"): while LIVE_ORDERS is off, no code path reaches Kite's order or GTT endpoints, nor any
POST, PUT or DELETE other than the margin calculator; the only network call is orders._http, reached only through orders.send after the
gate; and nothing running imports the live path. Proven two ways: a scan of the code, and every public function called with a fake Kite."""
import ast
import datetime as dt
import inspect
from pathlib import Path

import pytest

from india import leakcheck, orders
from india.live import capital, reconcile, rules, runner, survival, switches
from india.live.rules import Plan
from live_fakes import FakeKite

ROOT = Path(__file__).resolve().parents[1]
LIVE_FILES = [ROOT / "india" / "orders.py", *sorted((ROOT / "india" / "live").glob("*.py"))]
NET_ATTRS = {"request", "post", "put", "delete", "patch", "urlopen", "send", "connect"}


def _calls(tree):
    return [n for n in ast.walk(tree) if isinstance(n, ast.Call)]


def test_no_network_library_in_the_live_path():
    for f in LIVE_FILES:
        tree = ast.parse(f.read_text())
        for n in ast.walk(tree):
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                names = [a.name for a in n.names] + [getattr(n, "module", "") or ""]
                assert not any(x.split(".")[0] in ("requests", "urllib", "http", "socket", "httpx", "aiohttp") for x in names), f"{f.name}: {names}"


def test_the_one_network_call_is_in_http_behind_the_gate():
    found = []
    for f in LIVE_FILES:
        tree = ast.parse(f.read_text())
        funcs = [n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef)]
        for c in _calls(tree):
            if isinstance(c.func, ast.Attribute) and c.func.attr in NET_ATTRS - {"send"}:
                owner = next((fn.name for fn in funcs if fn.lineno <= c.lineno <= fn.end_lineno), None)
                found.append((f.name, owner, ast.unparse(c.func)))
    assert found == [("orders.py", "_http", "kite.s.request")]
    tree = ast.parse((ROOT / "india" / "orders.py").read_text())
    fns = {n.name: n for n in tree.body if isinstance(n, ast.FunctionDef)}
    callers = {fn.name for fn in fns.values() for c in _calls(fn) if isinstance(c.func, ast.Name) and c.func.id == "_http"}
    assert callers == {"send"}
    first = fns["_http"].body[1] if isinstance(fns["_http"].body[0], ast.Expr) and isinstance(fns["_http"].body[0].value, ast.Constant) else fns["_http"].body[0]
    assert ast.unparse(first) == "switches.require_send(reduce_only=bool(req.get('reduce_only')))"   # 2 Dec (flag 381): reduce-only exits
    gate = [c.lineno for c in _calls(fns["send"]) if ast.unparse(c.func) == "switches.require_send"]
    http = [c.lineno for c in _calls(fns["send"]) if ast.unparse(c.func) == "_http"]
    assert gate and http and min(gate) < min(http)


BN = Plan("2026-12-07", "BANKNIFTY", "D0", "NEXTOPEN", "BANKNIFTY26DEC63400CE", 30, 1000.0, extra={"delta": 0.5, "index_entry": 63400.0, "intraday_stop": 62200.0})   # 17 Dec (flag 449)
ST = Plan("2026-12-07", "BANKNIFTY", "D1", "ATRSTOP", "BANKNIFTY26DEC63400CE", 30, 1000.0,
          extra={"delta": 0.5, "index_entry": 63400.0, "index_stop": 63000.0})
DAYS = [{"date": "2026-12-01", "start": 100.0, "low": 90.0, "end": 95.0}]
SAMPLES = {
    "orders.limit_price": lambda k, p: orders.limit_price("BUY", 100.0),
    "orders.entry_request": lambda k, p: orders.entry_request(BN),
    "orders.exit_request": lambda k, p: orders.exit_request(BN, 1000.0, next_open=True),
    "orders.gtt_request": lambda k, p: orders.gtt_request(BN, 800.0, 1000.0),
    "orders.cancel_request": lambda k, p: orders.cancel_request("O1"),
    "orders.gtt_delete_request": lambda k, p: orders.gtt_delete_request(901),
    "orders.validate": lambda k, p: orders.validate(orders.entry_request(BN), BN),
    "orders.ledger_path": lambda k, p: orders.ledger_path(),
    "orders.instrument": lambda k, p: orders.instrument(BN),                  # flag 378
    "orders.survival_path": lambda k, p: orders.survival_path(),              # flag 378
    "orders.enforce_block": lambda k, p: orders.enforce_block(),              # flag 378 (ENFORCE off: None)
    "orders.read_ledger": lambda k, p: orders.read_ledger(),
    "orders.note": lambda k, p: orders.note(BN, "test", "test"),
    "orders.send": lambda k, p: pytest.raises(switches.OrdersOff, orders.send, k, orders.entry_request(BN), BN, "test"),
    "orders.amo_window_open": lambda k, p: orders.amo_window_open(dt.time(16, 0)),
    "orders.ist_clock": lambda k, p: orders.ist_clock(dt.datetime(2026, 12, 7, 14, 0, tzinfo=dt.timezone.utc)),
    "orders.backstop_trigger": lambda k, p: orders.backstop_trigger(1000.0, 0.5, 63400.0, 63000.0),
    "orders.backstop_at_share": lambda k, p: orders.backstop_at_share(1000.0, 0.6),                       # flag 572
    "orders.floor_trigger": lambda k, p: orders.floor_trigger(0.05, 514.55),                               # flag 572
    "orders.backstop_at_value": lambda k, p: orders.backstop_at_value(1000.0, 0.4),                       # flag 578
    "orders.index_stop_hit": lambda k, p: orders.index_stop_hit("CE", 1.0, 2.0),
    "orders.index_stop_touched": lambda k, p: orders.index_stop_touched("CE", (3.0, 3.0, 1.0), 2.0),     # flag 486
    "orders.watch_stop": lambda k, p: orders.watch_stop(BN),                                              # flag 449
    "orders.backstop_index": lambda k, p: orders.backstop_index(BN),                                      # flag 449
    "orders.backstop_for": lambda k, p: orders.backstop_for(BN, 1000.0),                                  # flags 449, 480
    "orders.option_ref": lambda k, p: orders.option_ref(k, BN),                                           # flag 449 (GET /quote)
    # flags 449, 480: the watch at 15:20 IST (past the time exit), one poll: its sell is refused at the gate
    "orders.watch": lambda k, p: orders.watch(k, ST, now=lambda: dt.datetime(2026, 12, 7, 9, 50, tzinfo=dt.timezone.utc),
                                              sleep=lambda s: None, max_polls=1),
    "orders.exit_route": lambda k, p: orders.exit_route(ST),
    "orders.alert_step": lambda k, p: orders.alert_step(BN),
    "orders.enter": lambda k, p: orders.enter(k, BN, []),
    "orders.cancel_if_unfilled": lambda k, p: orders.cancel_if_unfilled(k, BN, "O1", 0.0, False, now=100.0),
    "orders.after_fill": lambda k, p: orders.after_fill(k, ST, 1000.0),
    "orders.exit_now": lambda k, p: orders.exit_now(k, BN, 1000.0, "test"),
    "orders.exit_next_open": lambda k, p: orders.exit_next_open(k, BN, 1000.0, dt.time(16, 0)),
    "orders.morning_check": lambda k, p: orders.morning_check(k, BN, "A1", False, dt.time(9, 21), new_ref=990.0),
    # 21 Dec 2026 (flag 520): the exit lowered until it sells; with the switch off its re-price is refused at the gate
    "orders.reprice_request": lambda k, p: orders.reprice_request(BN, "O1", 990.0, 30),
    "orders.working_sells": lambda k, p: orders.working_sells(k, BN.tradingsymbol),        # 21 Dec: GET /orders only
    "orders.option_ref_patient": lambda k, p: orders.option_ref_patient(k, BN, sleep=lambda s: None),   # 21 Dec: GET /quote only
    "orders.exit_until_filled": lambda k, p: orders.exit_until_filled(k, BN, "O1", 1000.0, now=lambda: 0.0, sleep=lambda s: None, give_up_s=0),
    # 29 Nov 2026 (T13 and flag 305's answers, Madhav's yes in chat)
    "orders.amo_sell_price": lambda k, p: orders.amo_sell_price(1000.0),
    "orders.entry_reference": lambda k, p: orders.entry_reference(BN),
    # 15 Dec 2026 (flags 441, 478): the book's ask, read by GET /quote only
    "orders.best_ask": lambda k, p: orders.best_ask({"sell": [{"price": 1000.0, "quantity": 30}]}),
    "orders.book_ask": lambda k, p: orders.book_ask(k, BN, wait_s=0),
    "orders.delete_backstop": lambda k, p: orders.delete_backstop(k, ST, 901),
    "orders.amo_deadline": lambda k, p: orders.amo_deadline(BN, False, dt.time(19, 0)),
    # 2 Dec 2026 (the outside review, H2 and H3): reads by GET only
    "orders.order_tag": lambda k, p: orders.order_tag("entry", BN),
    "orders.order_status": lambda k, p: orders.order_status(k, "O1"),
    "orders.settle": lambda k, p: orders.settle(k, orders.entry_request(BN), BN),
    "orders.rejected": lambda k, p: orders.rejected(k, BN, "O1", "entry"),
    "orders.held_units": lambda k, p: orders.held_units(k, BN.tradingsymbol),
    # 3 Dec 2026 (the outside review, M5, flag 375): positions read by GET only
    "orders.positions_net": lambda k, p: orders.positions_net(k),
    "rules.held_now": lambda k, p: rules.held_now(BN.date, [BN], [{"tradingsymbol": "X", "quantity": 30}]),
    # 3 Dec 2026 (the outside review, M7, flag 377): the dry run, the survival guard, the order book read by GET
    "orders.dry_run": lambda k, p: orders.dry_run(k, ST, []),
    "survival.guard": lambda k, p: (survival.guard(p), switches.turn_off(by="Madhav")),
    "reconcile.order_differences": lambda k, p: reconcile.order_differences([], [{"order_id": "Z1", "status": "OPEN"}]),
    "rules.plan_from_decision": lambda k, p: rules.plan_from_decision({"kind": "decision", "choice": {}}),
    "rules.held_overnight": lambda k, p: rules.held_overnight(BN, [BN]),
    "rules.committed": lambda k, p: rules.committed(BN, [BN]),
    "rules.verdict": lambda k, p: rules.verdict(BN, []),
    "rules.walk": lambda k, p: rules.walk([BN, ST]),
    "rules.margin_order": lambda k, p: rules.margin_order(BN),
    "rules.margin_check": lambda k, p: rules.margin_check(k, BN, []),
    "reconcile.differences": lambda k, p: reconcile.differences([], [], {}, []),
    "reconcile.run": lambda k, p: reconcile.run(k, []),
    "reconcile.fills": lambda k, p: reconcile.fills([], []),                                  # flag 241
    "reconcile.fired": lambda k, p: reconcile.fired([], []),
    "reconcile.trades_today": lambda k, p: reconcile.trades_today([], "2026-12-14", []),      # flag 431
    "rules.stop_inputs": lambda k, p: rules.stop_inputs({"choice": {"exit": "ATRSTOP", "dir": 1}, "entry_estimate": 63000.0,
                                                        "state": {"atr14_prev": 1200.0}}),     # flag 430
    "rules.option_delta": lambda k, p: rules.option_delta(800.0, 63200.0, 63000.0, 0.05, True),   # flag 430
    "rules.stop_share": lambda k, p: rules.stop_share(800.0, 63200.0, 63000.0, 0.05, True, -400.0),  # flag 572
    "orders.index_token": lambda k, p: orders.index_token("2026-12-14", data=p.parent),         # flag 430
    "orders.index_minutes": lambda k, p: orders.index_minutes(k, "2026-12-14", 260105),         # flag 430 (GET only)
    "orders.opening_range": lambda k, p: orders.opening_range(k, "2026-12-14", 260105),         # flag 430 (GET only)
    "orders.index_reading": lambda k, p: orders.index_reading(k, {"date": "2026-12-14", "entry_bar": 15}, 260105),   # flag 430
    "reconcile.keep_fills": lambda k, p: reconcile.keep_fills([]),                            # flag 241 (nothing to add: writes nothing)
    "survival.check": lambda k, p: survival.check(DAYS),
    "survival.actions": lambda k, p: survival.actions(survival.check(DAYS)),
    "survival.sleeve_stop": lambda k, p: survival.sleeve_stop(survival.check(DAYS)),                                      # flag 401
    "survival.second_entry_blocked": lambda k, p: survival.second_entry_blocked([{"premium_rs": 37500, "net_rs": -20000}]),  # flag 401
    "survival.read_series": lambda k, p: survival.read_series(p),
    "survival.record": lambda k, p: survival.record(p),
    "switches.live_dir": lambda k, p: switches.live_dir(),
    "switches.kill_state": lambda k, p: switches.kill_state(),
    "switches.kill_on": lambda k, p: switches.kill_on(),
    "switches.turn_on": lambda k, p: (switches.turn_on("test"), switches.turn_off(by="Madhav")),
    "switches.turn_off": lambda k, p: switches.turn_off(by="Madhav"),
    "switches.note_failure": lambda k, p: switches.note_failure("test"),
    "switches.note_success": lambda k, p: switches.note_success(),
    "switches.fails": lambda k, p: switches.fails(),
    "switches.may_send": lambda k, p: switches.may_send(),
    "switches.require_send": lambda k, p: pytest.raises(switches.OrdersOff, switches.require_send),
    # 16 Dec 2026 (flag 461, the capital plan): reads the live folder only; the two records write only there
    "orders.capital_money": lambda k, p: orders.capital_money([]),
    "capital.now_ist": lambda k, p: capital.now_ist(),
    "capital.fills_path": lambda k, p: capital.fills_path(),
    "capital.refill_path": lambda k, p: capital.refill_path(),
    "capital.reviews_path": lambda k, p: capital.reviews_path(),
    "capital.live_trades": lambda k, p: capital.live_trades([], []),
    "capital.state": lambda k, p: capital.state([]),
    "capital.read_record": lambda k, p: capital.read_record([]),
    "capital.read_refill": lambda k, p: capital.read_refill(),
    "capital.read_reviews": lambda k, p: capital.read_reviews(),
    "capital.read_state": lambda k, p: capital.read_state([], []),
    "capital.record_review": lambda k, p: pytest.raises(capital.Refused, capital.record_review, 3, "ordinary", "x"),
    "capital.record_refill": lambda k, p: pytest.raises(capital.Refused, capital.record_refill, "", "", ""),
    # 21 Dec 2026 (flag 510, the runner): with the switch off a whole night sends nothing
    "runner.journal_path": lambda k, p: runner.journal_path(),
    "runner.answer": lambda k, p: runner.answer({"answer": "an error, not a dict"}),
    "runner.read_journal": lambda k, p: runner.read_journal(),
    "runner.sent": lambda k, p: runner.sent(BN, "entry"),
    "runner.order_fill": lambda k, p: runner.order_fill(k, "O1"),
    "runner.ist": lambda k, p: runner.ist(_Still()),
    "runner.next_session": lambda k, p: runner.next_session("2026-12-18"),
    "runner.preflight": lambda k, p: runner.preflight(k, "2026-12-07", _Still()),
    "runner.settle_unfinished": lambda k, p: runner.settle_unfinished(k),
    "runner.backstop_gone": lambda k, p: runner.backstop_gone(k, ST, 901, lambda t: None),
    "runner.run_decision": lambda k, p: runner.run_decision(k, ST, _Still().now(), _Still()),
    "runner.night": lambda k, p: runner.night(k, "2026-12-07", [(_Still().now(), ST)], clock=_Still()),
    # 22 Dec 2026 (flag 556): the backstop put back on a lot that could not be sold goes through the same gate
    "orders.backstop_again": lambda k, p: orders.backstop_again(k, ST),
    "reconcile.unguarded": lambda k, p: reconcile.unguarded([], {"net": []}, [], []),
    "runner.keep_stopped": lambda k, p: runner.keep_stopped(k, ST, _Still(), lambda t: None),
}


class _Still:
    """A clock that never moves (the runner's samples must not wait)."""
    def now(self):
        return dt.datetime(2026, 12, 7, 4, 0, 10, tzinfo=dt.timezone.utc)

    def sleep(self, s):
        raise AssertionError("a runner sample slept")


def _public(mod, name):
    return {f"{name}.{n}" for n, f in inspect.getmembers(mod, inspect.isfunction) if not n.startswith("_") and f.__module__ == mod.__name__}


def test_every_public_function_called_with_the_switch_off_sends_nothing(tmp_path, monkeypatch):
    monkeypatch.setenv("INDIA_LIVE_DIR", str(tmp_path / "live_india"))
    switches.turn_off(by="Madhav")                     # the worst case: the kill switch off; only LIVE_ORDERS (False) stands
    assert switches.LIVE_ORDERS is False
    public = set()
    for mod, name in ((orders, "orders"), (rules, "rules"), (reconcile, "reconcile"), (survival, "survival"), (switches, "switches"),
                      (capital, "capital"), (runner, "runner")):
        public |= _public(mod, name)
    assert public == set(SAMPLES), f"a public function without a sample here: {sorted(public ^ set(SAMPLES))}"
    series = tmp_path / "book.jsonl"
    series.write_text('{"date": "2026-12-01", "start": 100, "low": 90, "end": 95}\n')
    k = FakeKite()
    for key in sorted(SAMPLES):
        SAMPLES[key](k, series)
    assert k.sent == [], f"reached an order or GTT endpoint with the switch off: {k.sent}"
    assert all(p in ("/trades", "/portfolio/positions", "/gtt/triggers", "/orders", "/quote") or p.startswith("/orders/") for p in k.gets)


def test_nothing_running_imports_the_live_path():
    bad = []
    for f in ROOT.rglob("*.py"):
        rel = f.relative_to(ROOT).parts
        if rel[0] in ("tests", ".venv", "venv", "node_modules") or "site-packages" in rel or f in LIVE_FILES:
            continue
        src = f.read_text(errors="ignore")
        if "india.orders" in src or "india.live" in src or "from india import orders" in src or "import orders" in src:
            bad.append(str(f.relative_to(ROOT)))
    # 7 Dec 2026 (flag 404, the 10-session dry run; Madhav's yes 4 Dec): the one allowed reader, and it may call only the dry run and the
    # price helpers, never a step that sends
    # 10 Dec 2026 (flag 434, the back-run over every past decision; Madhav's yes 9 Dec): the second allowed reader, with no Zerodha at all,
    # and only the plan-level checks (the 09:15 reference, the limit price, whether the exit can be placed)
    # 11 Dec 2026 (flag 402, the 30-day rehearsal; Madhav's yes 4 and 5 Dec): the third allowed reader, on made-up days with a stand-in
    # Zerodha in memory, through the dry run only; it reads the stop inputs (flag 430) and route B's input (flag 431), and writes only to a
    # fresh temporary live folder. Flag 430 adds the index's reading (GET, minute bars) to the dry run and the back-run.
    assert sorted(bad) == ["scripts/live_back_run.py", "scripts/live_dry_run.py", "scripts/rehearsal_30.py"]
    for name, allowed in (("live_dry_run.py", {"best_ask", "dry_run", "limit_price", "amo_sell_price", "index_reading", "index_token"}),
                          ("live_back_run.py", {"entry_reference", "limit_price", "exit_route", "index_reading", "index_token"}),
                          ("rehearsal_30.py", {"index_reading", "dry_run", "backstop_trigger", "index_stop_hit", "index_stop_touched", "limit_price",
                                               "_ledger", "read_ledger", "watch", "watch_stop", "backstop_for"})):
        tree = ast.parse((ROOT / "scripts" / name).read_text())
        used = {c.func.attr for c in _calls(tree) if isinstance(c.func, ast.Attribute) and isinstance(c.func.value, ast.Name) and c.func.value.id == "orders"}
        assert used <= allowed, (name, used)
    src = (ROOT / "scripts" / "rehearsal_30.py").read_text()
    assert "LIVE_ORDERS =" not in src and "LIVE_ORDERS=" not in src     # the rehearsal never turns the master switch on, even in memory
    # 17 Dec 2026 (flags 449, 480): the rehearsal reads the watch's own loop, and only dry (no step that sends is reached)
    calls = [c for c in _calls(ast.parse(src)) if isinstance(c.func, ast.Attribute) and c.func.attr == "watch"]
    assert calls and all(any(k.arg == "dry" and isinstance(k.value, ast.Constant) and k.value.value is True for k in c.keywords) for c in calls)


def test_kite_client_stays_get_plus_the_calculator():
    assert leakcheck.check_kite_calls()[0]
    assert "orders import" not in (ROOT / "india" / "kite.py").read_text() and "india.live" not in (ROOT / "india" / "kite.py").read_text()
