"""5 Dec 2026, Madhav with two screenshots: "I keep getting the notification check the app backend 8001", "the login issue", and
"What is the language used in here? Why is it still very bad".
1. The crypto freeze stopped Hands (port 8001), the Explorer and the other crypto jobs on purpose; the health check still called them down
   every 3 hours. While crypto is frozen its parts are not checked, and a part already counted down is closed quietly.
2. The run check named the 3 Dec sign-in as missed: a sign-in by hand gave that session its token minutes earlier. An on-demand sign-in in
   the slot's grace is proof.
3. The open list showed India items in the record's words (file paths, audit codes). Every India item carries a plain line; open_item takes
   one and refuses a line with a path or a code; the list names an India item without one."""
import json
import sqlite3
import time
import types
from pathlib import Path

import pytest

from jarvis.service import health, openlist, requests_log


def _j(tmp_path, t):
    return types.SimpleNamespace(dir=str(tmp_path), db=sqlite3.connect(":memory:"), now=lambda: t)


def test_frozen_crypto_parts_are_not_checked_and_a_down_one_closes_quietly(tmp_path, monkeypatch):
    t0 = 2_000_000_000
    j = _j(tmp_path, t0)
    p = tmp_path / "explorer_state.pkl"
    p.write_text("x")
    import os

    os.utime(p, (t0 - 3600, t0 - 3600))                                   # the Explorer quiet for an hour
    get = lambda url, timeout=5: (_ for _ in ()).throw(OSError("refused")) if "8001" in url else (200, {"ok": True})   # noqa: E731
    pushed = []
    push = lambda title, body: pushed.append(title)                       # noqa: E731
    monkeypatch.setattr(health, "crypto_frozen", lambda: False)
    health.watch(j, push=push, get=get, now=t0)
    r = health.watch(j, push=push, get=get, now=t0 + 120)
    assert set(r["went_down"]) >= {"explorer", "hands"} and pushed           # before the freeze: down, with a note
    pushed.clear()
    monkeypatch.setattr(health, "crypto_frozen", lambda: True)
    for k in range(1, 4):
        r = health.watch(j, push=push, get=get, now=t0 + 120 + k * 4 * 3600)    # past the 3-hour reminder each time
        assert "hands" not in r["parts"] and "explorer" not in r["parts"] and r["went_down"] == [] and r["came_back"] == []
    assert pushed == []                                                    # no "Still down" and no "Back" notes
    rows = dict(j.db.execute("SELECT part, detail FROM health_state").fetchall())
    assert rows["hands"] == "switched off: crypto frozen" and rows["explorer"] == "switched off: crypto frozen"
    assert "tunnel" in r["parts"]                                           # shared parts are still checked


def test_the_crypto_parts_list_names_hands_and_its_login():
    assert {"hands", "hands_login", "explorer", "eye", "universe_feed"} <= set(health.CRYPTO_PARTS)
    assert "worker" not in health.CRYPTO_PARTS and "tunnel" not in health.CRYPTO_PARTS and "jobs" not in health.CRYPTO_PARTS


def test_an_on_demand_sign_in_in_the_slot_is_proof():
    import re

    from jarvis.service import runcheck_parts

    part = next(x for x in runcheck_parts.PARTS if x["id"] == "india_autologin")
    rx = re.compile(part["proof"]["regex"])
    assert rx.match("2026-12-04T01:25:07+00:00 on-demand sign-in ok until 2026-12-05 06:00 IST")
    assert rx.match("2026-12-05T01:10:07+00:00 auto sign-in ok until 2026-12-06 06:00 IST")
    m = rx.match("2026-11-20T01:40:07+00:00 auto sign-in FAILED: no request_token")
    assert m and m.group("err").startswith("FAILED")


@pytest.fixture
def lj(tmp_path, monkeypatch):
    from jarvis.service import core, strategy_status, waiting

    (tmp_path / "docs" / "knowledge").mkdir(parents=True)
    (tmp_path / "docs" / "knowledge" / "due_list.json").write_text(json.dumps({"version": 1, "items": []}))
    monkeypatch.setattr(core, "docs_dir", lambda base: Path(base) / "docs")
    monkeypatch.setattr(strategy_status, "load", lambda *a, **k: {"strategies": {}})
    monkeypatch.setattr(waiting, "_drafts", lambda: [])
    monkeypatch.setattr(waiting, "_needs", lambda jj: [])
    monkeypatch.setattr(openlist, "CHANGES", tmp_path / "changes.jsonl")
    (tmp_path / "changes.jsonl").write_text("")
    openlist._APPLIED["m"] = None
    return types.SimpleNamespace(dir=str(tmp_path), db=sqlite3.connect(":memory:"), now=lambda: time.time())


def test_an_india_item_carries_a_plain_line_and_the_list_names_one_without(lj):
    a = openlist.open_item(lj, "Repair 2's wording pass (S4 and S5 finds, ~/ananta_runs/keen_audit/recheck/pkg2_check.md)", "WORK", market="india",
                           line="Fix small wording slips on India screens.")
    b = openlist.open_item(lj, "Pre-live T7: the guard checks no dates (IA28)", "WORK", market="india")
    d = openlist.collect(lj)
    shown = {x["id"]: x["line"] for x in d["work"]}
    assert shown[requests_log.label(a["num"])] == "Fix small wording slips on India screens."
    probs = openlist.problems(lj)
    assert any(requests_log.label(b["num"]) + " has no plain line" in p for p in probs)
    assert not any(requests_log.label(a["num"]) + " has no plain line" in p for p in probs)
    with pytest.raises(ValueError):
        openlist.open_item(lj, "x", "WORK", market="india", line="See ~/ananta_runs/x.md for the S4 find")
    for bad in ("pkg2_confirm.md", "the S4 find", "G02 met", "R-015 open", "the SP1 line", "keen_audit"):
        assert openlist.RECORD_WORDS.search(bad), bad
    for ok in ("Fix small wording slips on India screens.", "Tue 8 Dec at 10:00 Toronto", "The options money's own stops: 40% below its high"):
        assert not openlist.RECORD_WORDS.search(ok), ok
