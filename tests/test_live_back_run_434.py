"""10 Dec 2026, flag 434: the live code run over every past Bank Nifty paper decision. Nothing is sent and Zerodha is not asked; each way
the live code would act differently from paper is named (the exit it cannot place, the cap at the limit, a missed fill). Stand-in data."""
import gzip
import importlib.util
import json
import re
from pathlib import Path

from india import orders

ROOT = Path(__file__).resolve().parents[1]


def _m():
    spec = importlib.util.spec_from_file_location("live_back_run_under_test", ROOT / "scripts" / "live_back_run.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _dec(day, point, exit_, sym, quote, at):
    k = float(re.search(r"(\d{5})(CE|PE)$", sym).group(1))                    # 17 Dec (flag 449): the inputs of the same-day stop
    fut = sym[:sym.index("26DEC") + 5] + "FUT"
    return {"kind": "decision", "date": day, "index": "BANKNIFTY", "point": point, "decided_at": f"{day}T{at}:10+05:30", "tradable": True,
            "choice": {"action": 10, "exit": exit_, "dir": 1}, "entry_estimate": k, "state": {"atr14_prev": 900.0},
            "contracts": {"option": {"tradingsymbol": sym, "lot": 30, "expiry": "2026-12-29", "strike": k, "type": sym[-2:]},
                          "future": {"tradingsymbol": fut}},
            "quotes_at_decision": {f"NFO:{sym}": quote, f"NFO:{fut}": k + 100.0}}


def _data(tmp_path):
    sp1 = tmp_path / "paper" / "sp1"
    sp1.mkdir(parents=True)
    decs = [_dec("2026-12-07", "D0", "NEXTOPEN", "BANKNIFTY26DEC64200CE", 1258.8, "09:15"),      # over the cap at the limit
            _dec("2026-12-08", "D0", "NEXTOPEN", "BANKNIFTY26DEC64300CE", 1000.0, "09:15"),      # as paper
            _dec("2026-12-09", "D3", "ORSTOP", "BANKNIFTY26DEC64300PE", 800.0, "10:15"),         # exit cannot be placed; ask over the limit
            {**_dec("2026-12-09", "D0", "NEXTOPEN", "NIFTY26DEC26000CE", 100.0, "09:15"), "index": "NIFTY"}]
    (sp1 / "decisions.jsonl").write_text("".join(json.dumps(d) + "\n" for d in decs))
    for day, hhmm, sym, ask in (("2026-12-07", "0915", "BANKNIFTY26DEC64200CE", 1263.1), ("2026-12-08", "0915", "BANKNIFTY26DEC64300CE", 1001.0),
                                ("2026-12-09", "1015", "BANKNIFTY26DEC64300PE", 812.0)):
        d = tmp_path / "bronze" / "kite_depth" / f"date={day}"
        d.mkdir(parents=True, exist_ok=True)
        q = {"key": f"NFO:{sym}", "snap": f"{day}T{hhmm[:2]}:{hhmm[2:]}:13+05:30", "q": {"lower_circuit_limit": 1.0, "depth": {"sell": [{"price": ask, "quantity": 60}], "buy": [{"price": ask - 4, "quantity": 30}]}}}
        with gzip.open(d / f"{hhmm}.jsonl.gz", "wt") as f:
            f.write(json.dumps(q) + "\n")
    return tmp_path


def test_every_past_decision_is_run_and_each_difference_named(tmp_path):
    m = _m()
    res = m.run("2026-10-26", "BANKNIFTY", data=_data(tmp_path))
    assert res["nothing_sent"] and res["zerodha_asked"] is False
    assert res["decisions"] == 3 and res["as_paper"] == 1                     # the Nifty decision is not on the live path
    by_day = {r["decided_at"][:10]: r for r in res["rows"]}
    assert by_day["2026-12-07"]["differs"] == ["skip: over the Rs 37,500 cap at the limit price"]   # said once, not twice
    assert "skip: the exit cannot be placed" in by_day["2026-12-09"]["differs"]
    # 15 Dec (flags 441, 478): priced off the book's ask, the 9 Dec entry takes its lot (at the quote it would have lapsed)
    assert not any("would not fill" in x for x in by_day["2026-12-09"]["differs"])
    assert by_day["2026-12-09"]["limit"] == orders.limit_price("BUY", 812.0) and by_day["2026-12-09"]["fills_at_quote"] is False
    assert by_day["2026-12-08"]["differs"] == []
    assert res["by_kind"]["skip: the exit cannot be placed"] == 1


def test_a_book_with_no_asks_is_named_as_such():
    m = _m()
    r = {"what": "checked", "within_cap": None, "fills_at_once": False, "best_ask": None, "no_ask_in_minute": True, "verdict": "skip",
         "verdict_why": orders.SKIP_NO_ASK, "exit_ok": True}
    assert m.kinds_of(r) == ["skip: no asks in the book within a minute"]      # 15 Dec (478): live reads a minute, then skips
