"""Flag 306 (pre-live T5, 27 Nov; built 8 Dec 2026): each scored option trade gets the recorder's best ask (its buy) and best bid (its sell)
at the fill minute beside the paper fill, as a check only. Built on a toy data folder with a known book."""
from __future__ import annotations

import gzip
import json

from india import fillcheck as fc


def _book(root, day, hhmm, key, bids, asks):
    d = root / "bronze" / "kite_depth" / f"date={day}"
    d.mkdir(parents=True, exist_ok=True)
    q = {"depth": {"buy": [{"price": p, "quantity": 30} for p in bids], "sell": [{"price": p, "quantity": 30} for p in asks]}}
    with gzip.open(d / f"{hhmm}.jsonl.gz", "at") as fh:
        fh.write(json.dumps({"key": key, "q": q}) + "\n")


def _setup(tmp_path):
    sp = tmp_path / "paper" / "sp1"
    sp.mkdir(parents=True)
    dec = [{"kind": "decision", "hash": "h1", "date": "2026-12-07", "fill_next_bar": 1},
           {"kind": "decision", "hash": "h2", "date": "2026-12-08"}]
    out = [{"kind": "outcome", "date": "2026-12-07", "index": "BANKNIFTY", "point": "D0", "exit": "NEXTOPEN", "exit_day": "2026-12-08",
            "decision_hash": "h1", "index_proxy": {"next_day": True},
            "legs": {"option": {"tradingsymbol": "BANKNIFTY26DEC64200CE", "lot": 30.0, "entry_realistic": 1189.0, "exit": 1300.0}}},
           {"kind": "outcome", "date": "2026-12-08", "index": "NIFTY", "point": "D3", "decision_hash": "h2",
            "index_proxy": {"next_day": False, "exit_min": 360},
            "legs": {"option": {"tradingsymbol": "NIFTY26D1526000CE", "lot": 65.0, "entry_realistic": 250.0, "exit": 240.0}}}]
    (sp / "decisions.jsonl").write_text("\n".join(json.dumps(x) for x in dec) + "\n")
    (sp / "outcomes.jsonl").write_text("\n".join(json.dumps(x) for x in out) + "\n")
    k = "NFO:BANKNIFTY26DEC64200CE"
    _book(tmp_path, "2026-12-07", "0916", k, [1240.0, 1238.0], [1250.0, 1245.25])     # best ask is the LOWEST ask
    _book(tmp_path, "2026-12-08", "0916", k, [1320.0, 1325.2], [1330.0])               # best bid is the HIGHEST bid
    _book(tmp_path, "2026-12-08", "1015", "NFO:NIFTY26D1526000CE", [249.0], [251.0])    # D3: 60 minutes after 09:15
    return tmp_path


def test_minutes_follow_the_rule():
    assert fc.hhmm(0) == "0915" and fc.hhmm(1) == "0916" and fc.hhmm(360) == "1515"


def test_fills_beside_the_book(tmp_path):
    r = fc.run(data=_setup(tmp_path), write=False)
    a, b = r["rows"]
    assert a["book_ask"] == 1245.25 and a["book_bid"] == 1325.2 and a["entry_at"] == "2026-12-07 0916" and a["exit_at"] == "2026-12-08 0916"
    assert a["entry_inside_book"] is False and a["exit_inside_book"] is False         # the paper bought under the bid, sold under the bid
    assert a["gross_rs_paper"] == 3330.0 and a["gross_rs_at_book"] == round((1325.2 - 1245.25) * 30, 2)
    assert b["entry_at"] == "2026-12-08 1015" and b["entry_inside_book"] is True and "gross_rs_at_book" not in b    # 250 inside 249-251; no exit book
    assert r["legs_with_a_book"] == 3 and r["legs_inside_the_book"] == 1 and r["trades_with_a_book_at_both_ends"] == 1
    assert "A check only" in r["words"]
