"""7 Dec 2026, flag 404: the 10-session live dry run, morning-after form. From the recorder's book at the decision minute it reads the
09:15 ask, whether the live LIMIT fills a lot at once, the premium at the limit against the cap, and the next-open AMO against the
lower band; nothing is ever sent. No Kite here (use_kite=False); a stand-in data folder."""
import gzip
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _m():
    spec = importlib.util.spec_from_file_location("live_dry_run_under_test", ROOT / "scripts" / "live_dry_run.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def _data(tmp_path, ask=1263.1, ask_qty=60, lower=174.7):
    sp1 = tmp_path / "paper" / "sp1"
    sp1.mkdir(parents=True)
    dec = {"kind": "decision", "date": "2026-12-07", "index": "BANKNIFTY", "point": "D0", "decided_at": "2026-12-07T09:15:10+05:30",
           "tradable": True, "choice": {"action": 10, "exit": "NEXTOPEN", "dir": 1},
           "contracts": {"option": {"tradingsymbol": "BANKNIFTY26DEC64200CE", "lot": 30, "expiry": "2026-12-29"}},
           "quotes_at_decision": {"NFO:BANKNIFTY26DEC64200CE": 1258.8}}
    (sp1 / "decisions.jsonl").write_text(json.dumps(dec) + "\n")
    d = tmp_path / "bronze" / "kite_depth" / "date=2026-12-07"
    d.mkdir(parents=True)
    q = {"key": "NFO:BANKNIFTY26DEC64200CE", "snap": "2026-12-07T09:15:13+05:30", "q": {"lower_circuit_limit": lower, "depth": {"sell": [{"price": ask, "quantity": ask_qty}], "buy": [{"price": 1255.0, "quantity": 30}]}}}
    with gzip.open(d / "0915.jsonl.gz", "wt") as f:
        f.write(json.dumps(q) + "\n")
    return tmp_path


def test_the_7_dec_trade_is_priced_from_the_book_and_found_over_the_cap(tmp_path, monkeypatch):
    m = _m()
    res = m.run("2026-12-07", tmp_path / "out", use_kite=False, data=_data(tmp_path))
    r = res["decisions"][0]
    assert res["nothing_sent"] and r["best_ask"] == 1263.1 and r["limit"] >= r["best_ask"] and r["fills_at_once"]
    assert r["premium_at_limit"] > 37_500 and r["within_cap"] is False          # 1 lot of 30 at the limit: over the Rs 37,500 cap
    assert r["amo_inside_band"] and (tmp_path / "out" / "dryrun_2026-12-07.json").exists()
    assert "OVER the cap" in m.line(r)


def test_a_thin_book_is_a_missed_fill_and_an_amo_under_the_band_is_named(tmp_path):
    m = _m()
    res = m.run("2026-12-07", None, use_kite=False, data=_data(tmp_path, ask_qty=10, lower=1000.0))
    r = res["decisions"][0]
    assert r["fills_at_once"] is False and r["amo_inside_band"] is False
    assert "WOULD NOT FILL" in m.line(r) and "OUTSIDE" in m.line(r)


def test_no_book_at_the_minute_is_said(tmp_path):
    m = _m()
    data = _data(tmp_path)
    (data / "bronze" / "kite_depth" / "date=2026-12-07" / "0915.jsonl.gz").unlink()
    r = m.run("2026-12-07", None, use_kite=False, data=data)["decisions"][0]
    assert r["what"] == "no book"
