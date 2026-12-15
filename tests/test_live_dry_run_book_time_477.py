"""Flag 477 (15 Dec 2026): the dry run and the back-run judge an entry on the book of the order's own minute: never a snapshot taken half a
minute before the decision (the D1-D3 fault), and never the next minute's when the decision minute's snapshot is the same moment (a 09:15
entry). With flag 478 the entry is priced off that book's ask; no ask within a minute is a skip, as live does."""
import gzip
import importlib.util
import json
from pathlib import Path

from india import orders

ROOT = Path(__file__).resolve().parents[1]


def _m():
    spec = importlib.util.spec_from_file_location("live_dry_run_477", ROOT / "scripts" / "live_dry_run.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _snap(folder: Path, hhmm: str, snap: str, ask, sym: str):
    sell = [{"price": ask, "quantity": 60}] if ask else []
    row = {"snap": snap, "key": f"NFO:{sym}", "q": {"lower_circuit_limit": 1.0, "depth": {"sell": sell, "buy": [{"price": 1.0, "quantity": 30}]}}}
    with gzip.open(folder / f"{hhmm}.jsonl.gz", "wt") as fh:
        fh.write(json.dumps(row) + "\n")


def _dec(day, point, at, sym, quote):
    return {"kind": "decision", "date": day, "index": "BANKNIFTY", "point": point, "decided_at": f"{day}T{at}+05:30", "tradable": True,
            "choice": {"action": 10, "exit": "NEXTOPEN", "dir": 1}, "contracts": {"option": {"tradingsymbol": sym, "lot": 30, "expiry": "2026-12-29"}},
            "quotes_at_decision": {f"NFO:{sym}": quote}}


def test_a_late_decision_is_judged_on_the_book_inside_its_minute(tmp_path):
    f = tmp_path / "bronze" / "kite_depth" / "date=2026-10-28"
    f.mkdir(parents=True)
    _snap(f, "0930", "2026-10-28T09:30:09+05:30", 850.0, "X")          # 35 s before the decision: the old read
    _snap(f, "0931", "2026-10-28T09:31:10+05:30", 856.45, "X")         # inside the order's minute
    r = _m().check(_dec("2026-10-28", "D1", "09:30:44", "X", 839.6), [], tmp_path)
    assert r["best_ask"] == 856.45 and r["limit"] == orders.limit_price("BUY", 856.45) and r["fills_at_once"]
    assert r["fills_at_quote"] is False                                 # the decision's own quote would have missed (flag 441)


def test_a_0915_decision_uses_the_same_moments_book_not_the_next_minutes(tmp_path):
    f = tmp_path / "bronze" / "kite_depth" / "date=2026-12-08"
    f.mkdir(parents=True)
    _snap(f, "0915", "2026-12-08T09:15:09+05:30", 1227.3, "Y")         # 1 s before a 09:15:10 decision: the same moment
    _snap(f, "0916", "2026-12-08T09:16:09+05:30", 1275.6, "Y")
    r = _m().check(_dec("2026-12-08", "D0", "09:15:10", "Y", 1218.6), [], tmp_path)
    assert r["best_ask"] == 1227.3 and r["within_cap"] is True            # 1233.55 x 30 = Rs 37,006, as on 8 Dec


def test_an_empty_book_waits_for_the_first_ask_inside_the_minute(tmp_path):
    f = tmp_path / "bronze" / "kite_depth" / "date=2026-11-05"
    f.mkdir(parents=True)
    _snap(f, "0915", "2026-11-05T09:15:07+05:30", None, "Z")
    _snap(f, "0916", "2026-11-05T09:16:07+05:30", 801.1, "Z")          # 34 s after the decision
    r = _m().check(_dec("2026-11-05", "D0", "09:15:33", "Z", 770.75), [], tmp_path)
    assert r["best_ask"] == 801.1 and not r["no_ask_in_minute"]


def test_no_ask_within_a_minute_is_a_skip_not_a_missed_fill_or_a_cap(tmp_path):
    f = tmp_path / "bronze" / "kite_depth" / "date=2026-11-05"
    f.mkdir(parents=True)
    _snap(f, "0915", "2026-11-05T09:15:37+05:30", None, "Z")
    _snap(f, "0916", "2026-11-05T09:16:37+05:30", 801.1, "Z")          # 64 s after: live has stopped waiting
    r = _m().check(_dec("2026-11-05", "D0", "09:15:33", "Z", 770.75), [], tmp_path)
    assert r["no_ask_in_minute"] and r["best_ask"] is None and r["within_cap"] is None
    assert "NO ASK" in _m().line(r)
