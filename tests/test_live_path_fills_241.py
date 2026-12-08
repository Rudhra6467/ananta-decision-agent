"""Flag 241 (8 Dec 2026, switched off): reconciliation keeps the live fills (orders the ledger sent that Zerodha shows traded) for the yardstick's
live line: live fills against the paper line against random, from day one."""
from __future__ import annotations

import json

from india.live import reconcile

LEDGER = [
    {"step": "after", "ok": True, "what": "entry", "answer": {"order_id": "O1"},
     "decision": {"date": "2026-12-07", "index": "BANKNIFTY", "point": "D0", "tradingsymbol": "BANKNIFTY26DEC64200CE"}},
    {"step": "after", "ok": True, "what": "exit_amo", "answer": {"order_id": "O2"},
     "decision": {"date": "2026-12-07", "index": "BANKNIFTY", "point": "D0", "tradingsymbol": "BANKNIFTY26DEC64200CE"}},
    {"step": "after", "ok": False, "what": "entry", "answer": {"order_id": "O3"}, "decision": {}},
]
TRADES = [
    {"order_id": "O1", "transaction_type": "BUY", "quantity": 15, "average_price": 1250.0, "fill_timestamp": "2026-12-07 09:15:20"},
    {"order_id": "O1", "transaction_type": "BUY", "quantity": 15, "average_price": 1252.0, "fill_timestamp": "2026-12-07 09:15:21"},
    {"order_id": "O2", "transaction_type": "SELL", "quantity": 30, "average_price": 1320.5},
    {"order_id": "X9", "transaction_type": "BUY", "quantity": 30, "average_price": 10.0},          # not ours: reconcile's differences say it
    {"order_id": "O3", "transaction_type": "BUY", "quantity": 30, "average_price": 10.0},          # a failed send is not ours either
]


def test_fills_are_ours_only_and_averaged():
    rows = {r["order_id"]: r for r in reconcile.fills(LEDGER, TRADES)}
    assert set(rows) == {"O1", "O2"}
    assert rows["O1"]["qty"] == 30 and rows["O1"]["price"] == 1251.0 and rows["O1"]["side"] == "BUY" and rows["O1"]["what"] == "entry"
    assert rows["O2"]["side"] == "SELL" and rows["O2"]["price"] == 1320.5 and rows["O2"]["date"] == "2026-12-07" and rows["O2"]["point"] == "D0"


def test_fills_are_kept_once(tmp_path):
    p = tmp_path / "fills.jsonl"
    rows = reconcile.fills(LEDGER, TRADES)
    assert reconcile.keep_fills(rows, p) == 2
    assert reconcile.keep_fills(rows, p) == 0
    assert len([json.loads(x) for x in p.read_text().splitlines()]) == 2
