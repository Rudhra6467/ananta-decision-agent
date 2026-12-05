"""Flag 337 (pre-live T13, touches live money; Madhav's yes 29 Nov): every alert came from the main Mac, so a sleeping or crashed Mac could
not say that a live position is unclosed. The worker Mac (collector v1.2) now pages Madhav with the exact step when the main Mac goes quiet
for 3 minutes while the live path has marked a live position open (live.json, written by worker.mark_live). No network in these tests."""
import importlib.util
import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def c(tmp_path, monkeypatch):
    monkeypatch.setenv("ANANTA_WORKER_HOME", str(tmp_path))
    spec = importlib.util.spec_from_file_location("collector_337", ROOT / "worker" / "collector.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    sent = []
    monkeypatch.setattr(m, "alert", lambda title, body, priority="4": sent.append((title, body, priority)) or "sent")
    m.STATE.update(down_since=None, alerted_t=None, live_alerted_t=None)
    m.sent = sent
    return m


def _down(c, minutes, t0=1_000_000):
    out = []
    for k in range(minutes + 1):
        r = c.watch_site(t0 + 60 * k, False, "timeout")
        if r:
            out.append((k, r[0]))
    return out


def test_no_live_position_keeps_the_ordinary_10_minute_rule(c):
    assert c.live_open() is None
    assert _down(c, 12) == [(10, "down")] and c.sent[0][2] == "4"


def test_a_live_position_pages_at_3_minutes_with_the_step_and_reminds_every_15(c):
    c.LIVE_FILE.write_text(json.dumps({"open": True, "t": 1, "step": "Close the Bank Nifty position in Kite (Positions, Exit)."}))
    got = _down(c, 19)
    assert got == [(3, "live_down"), (18, "live_still_down")]                       # no milder 10-minute note while live
    title, body, pr = c.sent[0]
    assert pr == "5" and "live position" in title and "Close the Bank Nifty position in Kite" in body and "3 minutes" in body
    r = c.watch_site(1_000_000 + 60 * 20, True, "")
    assert r == ("back", "sent") and "Check the live position" in c.sent[-1][1]


def test_open_false_or_a_broken_file_is_not_live(c):
    c.LIVE_FILE.write_text(json.dumps({"open": False}))
    assert c.live_open() is None
    c.LIVE_FILE.write_text("{not json")
    assert c.live_open() is None
    assert _down(c, 5) == []


def test_the_default_step_when_the_file_gives_none(c):
    c.LIVE_FILE.write_text(json.dumps({"open": True}))
    _down(c, 3)
    assert c.LIVE_STEP in c.sent[0][1]


def test_the_status_line_says_the_live_watch(c, capsys):
    c.HEARTBEAT.write_text(json.dumps({"t": 0, "last_ok": {}, "today": {}, "version": c.VERSION}))
    c.status()
    assert "live watch idle" in capsys.readouterr().out
    c.LIVE_FILE.write_text(json.dumps({"open": True}))
    c.status()
    assert "live watch OPEN" in capsys.readouterr().out and c.VERSION.startswith("1.2")


def test_mark_live_writes_no_figures_and_says_its_result(monkeypatch):
    from jarvis.service import worker

    calls = []

    def run(args, **kw):
        calls.append((args, kw.get("input")))
        return subprocess.CompletedProcess(args, 0, "", "")

    monkeypatch.setattr(worker.subprocess, "run", run)
    assert worker.mark_live(True, "Close it in Kite.", now=100) == "written"
    args, body = calls[0]
    assert args[0] == "ssh" and "live.json" in args[-1] and "umask 077" in args[-1]
    assert json.loads(body) == {"open": True, "t": 100, "step": "Close it in Kite."}
    assert worker.mark_live(False, "ignored", now=200) == "written" and json.loads(calls[-1][1]) == {"open": False, "t": 200}
    monkeypatch.setattr(worker.subprocess, "run", lambda args, **kw: subprocess.CompletedProcess(args, 1, "", "no such dir"))
    assert worker.mark_live(True).startswith("failed: ssh rc 1")
