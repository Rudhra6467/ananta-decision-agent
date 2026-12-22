"""Flag 241 (8 Dec 2026): the yardstick's live line, ready for day one: live fills (kept by the live path's reconciliation) against the paper
line on the same decisions. Nothing until the first live fill."""
from __future__ import annotations

import json

from india import yardstick as y


def _setup(tmp_path, fills):
    D, L = tmp_path / "data", tmp_path / "live"
    (D / "paper" / "sp1").mkdir(parents=True)
    (L / "live").mkdir(parents=True)
    out = {"kind": "outcome", "date": "2026-12-07", "index": "BANKNIFTY", "point": "D0", "dir": 1,
           "index_proxy": {"net_bps": 45.0, "cost_bps": 6.0, "gross_bps": 51.0},
           "legs": {"option": {"tradingsymbol": "BANKNIFTY26DEC64200CE", "lot": 30.0, "entry_realistic": 1189.0, "exit": 1300.0, "net_rs_realistic": 3000.0}}}
    (D / "paper" / "sp1" / "outcomes.jsonl").write_text(json.dumps(out) + "\n")
    if fills is not None:
        (L / "live" / "fills.jsonl").write_text("".join(json.dumps(f) + "\n" for f in fills))
    return D, L


def test_no_live_fill_means_no_live_line(tmp_path, monkeypatch):
    D, L = _setup(tmp_path, None)
    monkeypatch.setenv("INDIA_LIVE_DIR", str(L))
    assert y.live(D) is None
    assert "Live:" not in y.line("2026-12-08", D)


def test_a_closed_live_trade_beside_the_paper(tmp_path, monkeypatch):
    k = {"date": "2026-12-07", "index": "BANKNIFTY", "point": "D0"}
    D, L = _setup(tmp_path, [{**k, "order_id": "O1", "side": "BUY", "qty": 30, "price": 1251.0},
                             {**k, "order_id": "O2", "side": "SELL", "qty": 30, "price": 1320.5},
                             {"date": "2026-12-08", "index": "BANKNIFTY", "point": "D0", "order_id": "O3", "side": "BUY", "qty": 30, "price": 1200.0}])
    monkeypatch.setenv("INDIA_LIVE_DIR", str(L))
    lv = y.live(D)
    assert lv == {"closed": 1, "open": 1, "live_gross_rs": round((1320.5 - 1251.0) * 30, 2), "paper_gross_rs_same": 3330.0, "matched": 1}
    assert "Live: 1 closed trade and 1 open; on the 1 the paper has scored, Rs 2,085 live against Rs 3,330 for the paper line" in y.line("2026-12-08", D)
