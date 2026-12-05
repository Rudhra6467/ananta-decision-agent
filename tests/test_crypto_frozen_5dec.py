"""4 Dec 2026 (Madhav): "completely turn off crypto - freeze it and let's get back to it after India is live and settled".
Frozen is stronger than the weekly hold: no paid crypto work, no crypto brief or note, crypto items out of the self-check and run check."""
import sqlite3
from datetime import datetime

from jarvis.service import crypto_hold, runcheck

FROZEN = {"on": True, "frozen": True, "since": "2026-11-23"}


def _frozen(monkeypatch, s=FROZEN):
    monkeypatch.setenv("CRYPTO_HOLD_IN_TESTS", "1")
    monkeypatch.setattr(crypto_hold, "settings", lambda: dict(s))


def test_the_file_says_frozen():
    s = crypto_hold.settings()
    assert s.get("on") is True and s.get("frozen") is True and "undo" in s


def test_no_paid_work_even_on_sunday(monkeypatch):
    _frozen(monkeypatch)
    assert crypto_hold.frozen()
    assert not crypto_hold.weekly_day(datetime(2026, 12, 6))      # Sunday
    assert not crypto_hold.weekly_day(datetime(2026, 12, 8))
    _frozen(monkeypatch, {"on": True})                             # the plain hold still runs on Sundays
    assert not crypto_hold.frozen() and crypto_hold.weekly_day(datetime(2026, 12, 6))


def test_no_turnover_note(monkeypatch):
    _frozen(monkeypatch)
    j = type("J", (), {})()
    j.db = sqlite3.connect(":memory:")
    j.db.execute("CREATE TABLE engine_state (k TEXT PRIMARY KEY, v TEXT)")
    sent = []
    r = crypto_hold.turnover(j, lambda t, b: sent.append(b), state={"dial": 1.0, "why": ["open"]})
    assert r.get("frozen") and not sent


def test_runcheck_keeps_india_and_shared_only():
    parts = [{"id": "explorer_scans", "name": "Explorer"}, {"id": "backup", "name": "Backups"},
             {"id": "india_call", "name": "India call", "area": "india"}]
    seen = []
    orig = runcheck.judge
    try:
        runcheck.judge = lambda p, paths, now, span, hold: (seen.append((p["id"], p.get("area"))) or
                                                             {"part": p["id"], "name": p["name"], "area": p.get("area", "crypto"),
                                                              "expected": 0, "ok": 0, "misses": [], "not_checked": None})
        out = runcheck.run(paths={}, now=1_765_000_000, parts=parts, hold=FROZEN)
    finally:
        runcheck.judge = orig
    ids = {i for i, _ in seen}
    assert "explorer_scans" not in ids and {"backup", "india_call"} <= ids
    assert ("backup", "both") in seen and out["frozen"] == "crypto"


def test_no_crypto_brief_even_sunday_morning(monkeypatch):
    _frozen(monkeypatch)
    from jarvis.service import alerts
    fn = next(getattr(alerts, n).due_brief for n in dir(alerts)
              if isinstance(getattr(alerts, n), type) and hasattr(getattr(alerts, n), "due_brief"))

    class Fake:
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE briefings (day TEXT, kind TEXT)")

        def now(self):
            return datetime(2026, 12, 6, 9, 0).timestamp() + 5 * 3600
    assert fn(Fake()) is None


def test_selfcheck_drops_crypto_items(monkeypatch, tmp_path):
    _frozen(monkeypatch)
    from jarvis import selfcheck
    monkeypatch.setattr(selfcheck, "_runs", lambda now: [{"market": "crypto", "severity": "high", "what": "explorer late"},
                                                         {"market": "both", "severity": "high", "what": "backup late"},
                                                         {"market": "india", "severity": "high", "what": "india call late"}])
    for name in ("_services", "_answers", "_leftovers", "_restarts", "_credit", "_mac", "_gates", "_rx_order", "_disk_and_record",
                 "_changes_name_commits", "_india_scoring", "_fills_against_candles", "_costs_all_coins", "_agree", "_book500",
                 "_india_book", "_kite_refusals", "_signin", "_power"):
        monkeypatch.setattr(selfcheck, name, lambda *a, **k: [])
    out = selfcheck.refresh(now=1_765_000_000, write=False)
    whats = {x["what"] for x in out["items"]}
    assert "explorer late" not in whats and {"backup late", "india call late"} <= whats
