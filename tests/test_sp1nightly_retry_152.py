"""Flag 152 (Madhav's yes in chat 1 Dec 2026): the nightly SP1 replay tries once more after the sign-in's last try when it found no token."""
from __future__ import annotations

import datetime as dt

from india import sp1nightly


def _clock(h, m):
    return lambda: dt.datetime(2026, 12, 4, h, m)


def _fake(statuses, monkeypatch):
    seen = []

    def run(day=None, log=print):
        seen.append(day)
        return {"status": statuses[len(seen) - 1]}

    monkeypatch.setattr(sp1nightly, "run", run)
    return seen


def test_no_token_at_2025_waits_once_then_runs_again(monkeypatch):
    seen = _fake(["skipped (no token)", "PASS"], monkeypatch)
    waits = []
    r = sp1nightly.run_with_retry(dt.date(2026, 12, 4), log=lambda *_: None, sleep=waits.append, now=_clock(20, 25))
    assert len(seen) == 2 and waits == [sp1nightly.RETRY_WAIT_S] and r["status"] == "PASS" and r["retried"]


def test_never_more_than_one_retry(monkeypatch):
    seen = _fake(["skipped (no token)", "skipped (no token)", "PASS"], monkeypatch)
    r = sp1nightly.run_with_retry(log=lambda *_: None, sleep=lambda s: None, now=_clock(20, 25))
    assert len(seen) == 2 and r["status"] == "skipped (no token)"


def test_other_results_are_not_retried(monkeypatch):
    for st in ("PASS", "FAIL", "ERROR", "skipped (holiday)", "skipped (no ledger rows)"):
        seen = _fake([st, "PASS"], monkeypatch)
        r = sp1nightly.run_with_retry(log=lambda *_: None, sleep=lambda s: (_ for _ in ()).throw(AssertionError("slept")), now=_clock(20, 25))
        assert len(seen) == 1 and r["status"] == st


def test_no_retry_that_would_run_into_the_session_jobs(monkeypatch):
    seen = _fake(["skipped (no token)", "PASS"], monkeypatch)
    r = sp1nightly.run_with_retry(log=lambda *_: None, sleep=lambda s: (_ for _ in ()).throw(AssertionError("slept")), now=_clock(20, 40))
    assert len(seen) == 1 and r["status"] == "skipped (no token)"
