"""Flag 284 (26 Nov 2026): the Bank Nifty decision was made 87 minutes late (the Mac slept), marked not tradable and never scored, yet the
read model's brief said "traded BANKNIFTY at D0" and the Ask repeated it. A decision marked not tradable is now named as such."""
from __future__ import annotations

import json

from india import readmodel


def _setup(tmp_path, monkeypatch, tradable):
    d = tmp_path / "paper" / "sp1"
    d.mkdir(parents=True)
    rows = [{"kind": "decision", "date": "2026-11-26", "index": "NIFTY", "point": "D0", "choice": None, "tradable": tradable, "late_s": 5204.6},
            {"kind": "decision", "date": "2026-11-26", "index": "BANKNIFTY", "point": "D0", "tradable": tradable, "late_s": 5204.6,
             "choice": {"action": "BUY_CALL", "dir": 1, "exit": "NEXTOPEN"}}]
    (d / "decisions.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    monkeypatch.setattr(readmodel.paths, "data_dir", lambda: tmp_path)
    monkeypatch.setattr(readmodel, "_options_capital", lambda: 50000)


def test_a_late_untradable_decision_is_not_called_a_trade(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, False)
    w = readmodel.sp1("2026-11-26")["words"]
    assert "traded" not in w.replace("not traded", "")
    assert "no tradable decision for NIFTY, BANKNIFTY (made 87 min late): not traded and not scored" in w


def test_an_on_time_trade_is_still_a_trade(tmp_path, monkeypatch):
    _setup(tmp_path, monkeypatch, True)
    w = readmodel.sp1("2026-11-26")["words"]
    assert "traded BANKNIFTY at D0 (long, exit NEXTOPEN)" in w and "no tradable" not in w
