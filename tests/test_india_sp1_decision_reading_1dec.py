"""1 Dec 2026, flag 358 (Madhav's yes in chat 1 Dec; flag 140): the options line took a Bank Nifty short at 09:45 with a range stop (ORSTOP)
because the decision saw the stop 129.7 points from its entry estimate; the study, from the next bar's open, saw 121.7 against its 0.1 ATR
line of 122.8, so the trade was 'not defined', and a range-stop note was never tried again: a taken trade with no result for ever. A taken
trade is now scored on the decision's own reading (same prices and exits; the distance is not tested again) and marked so; a noted one is
tried again while its contract trades. A trade the study defines is scored exactly as before. No Kite, no live data."""
import datetime as dt
import json
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from india import ocstudy, sp1paper  # noqa: E402

PREV, DAY = dt.date(2026, 11, 30), dt.date(2026, 12, 1)
TOK = {"NIFTY 50": 1, "NIFTY BANK": 2}
OPT = {"token": 3, "tradingsymbol": "BANKNIFTY26DEC64300PE", "lot": 30, "expiry": "2026-12-29", "strike": 64300, "type": "PE"}
ENTRY, ATR = 64355.75, 1227.9


def _bars(day, base, or_high=None, step=0.0):
    out = []
    for m in range(ocstudy.NMIN):
        p = base - step * m
        hi = or_high if (or_high and m == 3) else p + 1.0
        out.append({"date": day, "m": m, "open": p, "high": hi, "low": p - 1.0, "close": p - 0.5, "volume": 1})
    return out


def _world(tmp_path, monkeypatch, gap_to_stop: float, noted: bool = False):
    root = tmp_path / "paper" / "sp1"
    root.mkdir(parents=True)
    monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path))
    for k, v in (("ROOT", root), ("DECISIONS", root / "decisions.jsonl"), ("OUTCOMES", root / "outcomes.jsonl")):
        monkeypatch.setattr(sp1paper, k, v)
    plan = tmp_path / "plan.json"
    plan.write_text(json.dumps({"prev_date": PREV.isoformat(), "index_tokens": TOK, "overnight": {"BANKNIFTY": {"atr14_prev": ATR}},
                                "contracts": {"NIFTY": {"lot": 75}, "BANKNIFTY": {"lot": 30}}}))
    monkeypatch.setattr(sp1paper, "_plan_path", lambda d: plan)
    monkeypatch.setattr(sp1paper, "_specials", lambda: set())
    monkeypatch.setattr(sp1paper.kite, "Kite", lambda *a, **k: object())

    def candles(k, token, interval, a, b):
        rows = []
        for d in (PREV, DAY):
            if not a <= d <= b:
                continue
            if token == TOK["NIFTY 50"]:
                rows += _bars(d, 26000.0)
            elif token == TOK["NIFTY BANK"]:
                rows += _bars(d, 64800.0) if d == PREV else _bars(d, ENTRY, or_high=ENTRY + gap_to_stop)   # flat after the range: the stop is never hit
            elif token == OPT["token"] and d == DAY:
                rows += _bars(d, 1100.0, step=0.2)
        return pd.DataFrame(rows, columns=["date", "m", "open", "high", "low", "close", "volume"])
    monkeypatch.setattr(sp1paper, "_candles", candles)
    monkeypatch.setattr(sp1paper, "_ist_now", lambda: dt.datetime(2026, 12, 1, 17, 30, tzinfo=sp1paper.IST))
    dec = sp1paper._append(root / "decisions.jsonl", {
        "kind": "decision", "date": DAY.isoformat(), "index": "BANKNIFTY", "point": "D2", "tradable": True, "entry_bar": 30, "fill_next_bar": 31,
        "decided_at": "2026-12-01T09:45:42+05:30", "choice": {"action": 5, "exit": "ORSTOP", "dir": -1, "pred_net": 3.24},
        "contracts": {"option": dict(OPT)}})
    if noted:                                   # what the scorer wrote on 1 Dec before this change
        sp1paper._append(root / "outcomes.jsonl", {"kind": "outcome", "date": DAY.isoformat(), "index": "BANKNIFTY", "point": "D2", "action": 5,
                                                   "note": "the study's outcome is not defined for this day (e.g. NEXTOPEN with no usable next session)",
                                                   "decision_hash": dec["hash"]})
    return root


def test_a_taken_range_stop_trade_inside_the_line_is_scored_on_the_decisions_reading(tmp_path, monkeypatch):
    root = _world(tmp_path, monkeypatch, gap_to_stop=121.7)          # 0.1 ATR is 122.79: the study alone says 'not defined'
    sp1paper.score(day=DAY, log=lambda s: None)
    rows = sp1paper._rows(root / "outcomes.jsonl")
    assert len(rows) == 1 and "index_proxy" in rows[0] and not rows[0].get("note")
    assert rows[0]["scored_on_decision_reading"] is True and "1 Dec 2026" in rows[0]["reading_why"]
    assert rows[0]["legs"]["option"].get("net_rs_realistic") is not None


def test_the_noted_1_dec_trade_is_tried_again_and_scored_late_once(tmp_path, monkeypatch):
    root = _world(tmp_path, monkeypatch, gap_to_stop=121.7, noted=True)
    sp1paper.score(day=dt.date(2026, 12, 2), log=lambda s: None)
    rows = sp1paper._rows(root / "outcomes.jsonl")
    assert len(rows) == 2 and rows[0].get("note") and rows[1]["scored_late"] is True and rows[1]["scored_on_decision_reading"] is True
    assert "decision's own reading" in rows[1]["late_why"]
    sp1paper.score(day=dt.date(2026, 12, 3), log=lambda s: None)
    assert len(sp1paper._rows(root / "outcomes.jsonl")) == 2 and sp1paper.verify()["outcomes"]["chain"] == "intact"
    sp1paper.score(day=dt.date(2026, 12, 30), log=lambda s: None)                         # after the contract's expiry: nothing more


def test_a_trade_the_study_defines_is_scored_as_before(tmp_path, monkeypatch):
    root = _world(tmp_path, monkeypatch, gap_to_stop=200.0)
    sp1paper.score(day=DAY, log=lambda s: None)
    rows = sp1paper._rows(root / "outcomes.jsonl")
    assert len(rows) == 1 and "index_proxy" in rows[0] and "scored_on_decision_reading" not in rows[0]
