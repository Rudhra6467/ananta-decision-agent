"""7 Dec 2026, flag 367: the SP1 nightly replay re-reads the session's bars hours later; on 1 and 4 Dec Kite had revised them, the evening
read flipped agreement and the replay chose differently, and the night read FAIL. The replay now checks the live choice against what the
live decision itself read (its recorded candidates); if it follows from them and only the later bars differ, that is a bar revision, named
as its own line, not a fault. A live choice that does not follow from its own inputs is still a mismatch. No Kite, no model file."""
import datetime as dt
import json

import pytest

from india import sp1paper

DAY = dt.date(2026, 12, 4)
CANDS = [{"action": 5, "pred_net": 4.0, "se": 3.0}, {"action": 2, "pred_net": 1.0, "se": 3.0}]


@pytest.fixture
def sp1(tmp_path, monkeypatch):
    root = tmp_path / "sp1"
    (root / "plans").mkdir(parents=True)
    monkeypatch.setattr(sp1paper, "ROOT", root)
    monkeypatch.setattr(sp1paper, "DECISIONS", root / "decisions.jsonl")
    monkeypatch.setattr(sp1paper, "load_model", lambda: {})
    monkeypatch.setattr(sp1paper.kite, "Kite", lambda *a, **k: object())
    plan = {"model_sha": "m", "c": {"BANKNIFTY": 0.5, "NIFTY": 2.5}, "overnight": {}, "d0_by_gap_bucket": {}}
    (root / "plans" / f"{DAY}.json").write_text(json.dumps(plan))
    return root, plan


def _run(sp1, monkeypatch, live_choice, live_state, later_state, later_choice, cands=CANDS):
    root, plan = sp1
    live = {"kind": "decision", "date": DAY.isoformat(), "index": "BANKNIFTY", "point": "D2", "choice": {"action": live_choice} if live_choice else None,
            "levels": {"agreement": "yes"}, "state": live_state, "candidates": cands}
    (root / "decisions.jsonl").write_text(json.dumps(live) + "\n")
    later = {"index": "BANKNIFTY", "point": "D2", "choice": {"action": later_choice} if later_choice else None,
             "levels": {"agreement": "no" if later_state != live_state else "yes"}, "state": later_state}
    monkeypatch.setattr(sp1paper, "_replay_rows", lambda k, m, d, log=print: (plan, {"BANKNIFTY": [later]}))
    return sp1paper.replay_ledger(DAY, log=lambda *a: None)


def test_a_revised_bar_is_a_bar_revision_not_a_mismatch(sp1, monkeypatch):
    rep = _run(sp1, monkeypatch, 5, {"move_D2": 0.002}, {"move_D2": -0.001}, None)
    assert rep["mismatches"] == [] and len(rep["bar_revisions"]) == 1
    r = rep["bar_revisions"][0]
    assert r["what"] == "BANKNIFTY D2" and r["live"] == 5 and r["replay_on_later_bars"] is None and r["bars_changed"] == ["move_D2"]


def test_a_live_choice_that_does_not_follow_from_its_own_inputs_is_still_a_mismatch(sp1, monkeypatch):
    rep = _run(sp1, monkeypatch, 2, {"move_D2": 0.002}, {"move_D2": -0.001}, None)   # choose(CANDS, 0.5) gives 5, not 2
    assert any("own inputs" in m["what"] for m in rep["mismatches"]) and rep["bar_revisions"] == []


def test_same_bars_and_a_different_choice_is_still_a_mismatch(sp1, monkeypatch):
    rep = _run(sp1, monkeypatch, 5, {"move_D2": 0.002}, {"move_D2": 0.002}, 2)
    assert any(m["what"] == "BANKNIFTY D2 choice" for m in rep["mismatches"]) and rep["bar_revisions"] == []


def test_the_nightly_passes_and_names_the_revision(monkeypatch, tmp_path):
    from india import kite, paths, sp1nightly
    monkeypatch.setattr(paths, "manifest_dir", lambda: tmp_path / "manifests")
    monkeypatch.setattr(sp1nightly, "_non_session", lambda d: None)
    monkeypatch.setattr(sp1paper, "verify", lambda: {"ok": True})
    monkeypatch.setattr(sp1paper, "_rows", lambda p: [{"kind": "decision", "date": DAY.isoformat(), "index": "BANKNIFTY", "point": "D2"}])
    monkeypatch.setattr(kite, "token", lambda: {})
    monkeypatch.setattr(sp1nightly, "open_check", lambda d, led, rep: [])
    rev = [{"what": "BANKNIFTY D2", "live": 5, "replay_on_later_bars": None}]
    monkeypatch.setattr(sp1paper, "replay_ledger", lambda day, log=print: {"compared": 1, "mismatches": [], "bar_revisions": rev})
    out = sp1nightly.run(DAY, log=lambda *a: None)
    assert out["status"] == "PASS" and out["detail"].startswith("bar revision") and "BANKNIFTY D2 live 5" in out["detail"]
