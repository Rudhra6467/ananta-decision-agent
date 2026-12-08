"""Flag 378 (live-path review M8, 2 Dec; built 8 Dec 2026, switched off): the order code took NFO and NRML as fixed, so the stocks step could not
reuse it, and ENFORCE (the survival rules acting on live money) had no hook in the entry path. Nothing here sends anything."""
from __future__ import annotations

import json

import pytest

from india import orders
from india.live import switches
from india.live.rules import Plan

BN = Plan("2026-12-07", "BANKNIFTY", "D0", "NEXTOPEN", "BANKNIFTY26DEC63400CE", 30, 1000.0)
STOCK = Plan("2026-12-07", "INFY", "D0", "NEXTOPEN", "INFY", 10, 1500.0, extra={"exchange": "NSE"})


def test_the_options_line_is_unchanged():
    assert orders.instrument(BN) == ("NFO", "NRML")
    r = orders.entry_request(BN)
    assert r["data"]["exchange"] == "NFO" and r["data"]["product"] == "NRML"
    orders.validate(r, BN)


def test_a_stock_takes_its_exchange_and_delivery_product():
    assert orders.instrument(STOCK) == ("NSE", "CNC")
    r = orders.entry_request(STOCK)
    assert r["data"]["exchange"] == "NSE" and r["data"]["product"] == "CNC"
    orders.validate(r, STOCK)
    g = orders.gtt_request(STOCK, 1400.0, 1500.0)
    assert json.loads(g["data"]["condition"])["exchange"] == "NSE" and g["order"]["product"] == "CNC"
    orders.validate(g, STOCK)


def test_a_mismatch_or_an_unknown_exchange_is_refused():
    r = orders.entry_request(STOCK)
    bad = {**r, "data": {**r["data"], "product": "MIS"}}
    with pytest.raises(orders.Refused):
        orders.validate(bad, STOCK)
    bad = {**r, "data": {**r["data"], "exchange": "NFO", "product": "NRML"}}
    with pytest.raises(orders.Refused):
        orders.validate(bad, STOCK)
    with pytest.raises(orders.Refused):
        orders.instrument(Plan("2026-12-07", "X", "D0", "NEXTOPEN", "X", 1, 10.0, extra={"exchange": "BSE"}))


def test_enforce_off_changes_nothing(tmp_path):
    assert switches.ENFORCE is False
    assert orders.enforce_block(tmp_path / "missing.jsonl") is None       # not even read while off


def _rows(p, rows):
    p.write_text("\n".join(json.dumps(r) for r in rows) + "\n")


def test_enforce_on_blocks_at_the_lines(tmp_path, monkeypatch):
    monkeypatch.setattr(switches, "ENFORCE", True)
    turned = []
    monkeypatch.setattr(switches, "turn_on", lambda why: turned.append(why))
    p = tmp_path / "survival.jsonl"
    _rows(p, [{"date": "2026-12-07", "start": 75000, "low": 74000, "end": 74500}])
    assert orders.enforce_block(p) is None
    _rows(p, [{"date": "2026-12-07", "start": 75000, "low": 71000, "end": 72000}])                  # 5.3% in a day
    assert "5% day line" in orders.enforce_block(p)
    _rows(p, [{"date": "2026-12-04", "start": 75000, "low": 75000, "end": 60000},
              {"date": "2026-12-07", "start": 57000, "low": 57000, "end": 57500}])                   # 24% under the high-water mark
    assert "until Madhav resumes" in orders.enforce_block(p)
    assert orders.enforce_block(tmp_path / "missing.jsonl").startswith("skip: the survival check could not be read")
    assert turned                                                                                    # an unreadable check turns the kill switch on
