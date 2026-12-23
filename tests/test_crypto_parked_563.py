"""Flag 563 (found in the clean-up of the open list, 22 Dec 2026): while crypto is frozen, Ananta's own crypto checks still filed work to do
(the due list's copies 475 and 476, the missed moves 499, the officer and paper-against-backtest checks 411 and 410). From Saturday a new
crypto item from Ananta's checks or from Claude arrives parked; Madhav's own items and India's keep the kind they are filed with."""
import sqlite3
import types

import pytest

from jarvis.service import crypto_hold, requests_log


def _j():
    return types.SimpleNamespace(db=sqlite3.connect(":memory:"), now=lambda: 1798000000)


def _waits(j, num):
    return j.db.execute("SELECT waits FROM owner_requests WHERE num=?", (num,)).fetchone()[0]


@pytest.fixture
def frozen(monkeypatch):
    monkeypatch.setattr(crypto_hold, "frozen", lambda: True)


def test_563_a_crypto_check_files_parked_while_frozen(frozen):
    j = _j()
    r = requests_log.add(j, "data", "The due list says A-OVERDUE is past its day.", about="due list", by="ananta-auto")
    assert _waits(j, r["num"]) == "PARKED"
    r = requests_log.add(j, "idea", "Missed move: SOL ran 9% while buying was off.", "missed moves", by="ananta-auto", waits="WORK")
    assert _waits(j, r["num"]) == "PARKED"


def test_563_madhav_and_india_keep_their_kind(frozen):
    j = _j()
    own = requests_log.add(j, "bug", "The crypto page is blank", about="flag:crypto:home", by="owner", waits="WORK")
    assert _waits(j, own["num"]) == "WORK"
    india = requests_log.add(j, "idea", "[Indian market · list] a finding", about="list:india", by="claude", waits="WORK")
    assert _waits(j, india["num"]) == "WORK"
    both = requests_log.add(j, "idea", "[Both markets · list] a finding", about="list:both", by="claude", waits="WORK")
    assert _waits(j, both["num"]) == "WORK"


def test_563_nothing_changes_when_crypto_is_not_frozen_or_cannot_be_read(monkeypatch):
    j = _j()
    monkeypatch.setattr(crypto_hold, "frozen", lambda: False)
    r = requests_log.add(j, "data", "a crypto check's finding", about="due list", by="ananta-auto", waits="WORK")
    assert _waits(j, r["num"]) == "WORK"
    monkeypatch.setattr(crypto_hold, "frozen", lambda: 1 / 0)
    r = requests_log.add(j, "data", "another crypto check's finding", about="due list", by="ananta-auto", waits="WORK")
    assert _waits(j, r["num"]) == "WORK"
