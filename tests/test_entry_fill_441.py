"""Flag 441 (15 Dec 2026): the entry-fill read takes the book inside the order's minute, not the snapshot before the decision."""
import gzip
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import entry_fill_441 as e  # noqa: E402


def _snap(folder: Path, hhmm: str, snap: str, ask: float, qty: int = 30):
    row = {"snap": snap, "key": "NFO:BANKNIFTYTESTCE", "q": {"last_price": ask, "depth": {"sell": [{"price": ask, "quantity": qty}], "buy": []}}}
    with gzip.open(folder / f"{hhmm}.jsonl.gz", "wt") as fh:
        fh.write(json.dumps(row) + "\n")


def test_limit_band():
    assert e.limit_buy(100.0) == 100.6          # +0.5% and 2 ticks, on the 0.05 step
    assert e.limit_buy(839.6) == 843.9           # the live path's limit of 28 Oct


def test_reads_the_minute_after_the_decision(tmp_path):
    folder = tmp_path / "bronze" / "kite_depth" / "date=2026-10-28"
    folder.mkdir(parents=True)
    _snap(folder, "0930", "2026-10-28T09:30:09+05:30", 850.0)      # 35 s before the decision: not the order's book
    _snap(folder, "0931", "2026-10-28T09:31:10+05:30", 856.45)     # inside the order's minute
    _snap(folder, "0932", "2026-10-28T09:32:10+05:30", 834.6)      # after it lapsed
    r = {"decided_at": "2026-10-28T09:30:44+05:30", "tradingsymbol": "BANKNIFTYTESTCE", "decision_quote": 839.6, "units": 30,
         "point": "D1", "fills_at_once": False}
    out = e.one(r, data=tmp_path)
    assert [s["when"] for s in out["snaps"]] == ["before", "in_life", "after"]
    assert out["in_life_fills"] is False
    assert out["first_fill"] == "09:32:10"
    assert out["ask_limit"] == e.limit_buy(856.45)


def test_fills_when_the_ask_comes_down_in_the_minute(tmp_path):
    folder = tmp_path / "bronze" / "kite_depth" / "date=2026-12-10"
    folder.mkdir(parents=True)
    _snap(folder, "0930", "2026-12-10T09:30:13+05:30", 830.95)
    _snap(folder, "0931", "2026-12-10T09:31:14+05:30", 820.7)
    r = {"decided_at": "2026-12-10T09:30:43+05:30", "tradingsymbol": "BANKNIFTYTESTCE", "decision_quote": 822.05, "units": 30,
         "point": "D1", "fills_at_once": False}
    assert e.one(r, data=tmp_path)["in_life_fills"] is True
