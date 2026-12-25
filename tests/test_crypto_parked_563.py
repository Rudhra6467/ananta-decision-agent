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


# ---------------------------------------------------------------- 25 Dec 2026, what the second Claude found (565, S9)
def test_565_the_checks_that_file_under_his_name_are_parked_too(frozen):
    """The officer check (flag 411, one of the five cases) and the night test file through fixflow.flag, by "owner": both still arrived as work."""
    from jarvis.service import discipline, nightcheck
    j = _j()
    a = discipline.file_failed_checks(j, [{"id": "stale_prices", "state": "FAIL", "words": "the crypto book reads prices 21 days old"}])
    b = nightcheck.file_wrong(j, [{"id": "dial", "question": "Is the dial open?", "why": "said open, it is closed"}])
    assert [_waits(j, n) for n in (*a, *b)] == ["PARKED", "PARKED"]


def test_565_his_own_flag_in_the_app_is_never_parked(frozen):
    from jarvis.service import fixflow
    j = _j()
    r = fixflow.flag(j, "The crypto chart is empty", market="crypto", screen="home", notes_only=True)
    assert _waits(j, r["num"]) is None
    r = fixflow.flag(j, "The Nifty page is wrong", market="india", screen="nifty", notes_only=True, waits="WORK")
    assert _waits(j, r["num"]) == "WORK"


def test_565_a_fault_that_names_no_market_is_not_crypto(frozen):
    """"Nightly backup of the Mac failed twice" and "The phone app closes when the sheet is dragged" were parked without a word."""
    j = _j()
    for text, about, by in (("Nightly backup of the Mac failed twice", None, "claude"), ("The phone app closes when the sheet is dragged", None, "claude"),
                            ("The tunnel service was down for 40 minutes", "flag:system", "claude"),
                            ("The repair ledger disagrees with its own files (the nightly check): 3 lines", "ledger check", "ananta-auto")):
        r = requests_log.add(j, "bug", text, about=about, by=by, waits="WORK")
        assert _waits(j, r["num"]) == "WORK" and "parked" not in r, text


def test_565_whoever_files_is_told_that_it_was_parked(frozen, monkeypatch):
    from jarvis.service import openlist
    j = _j()
    r = requests_log.add(j, "data", "The due list says A-OVERDUE is past its day.", about="due list", by="ananta-auto")
    assert r["parked"] and r["waits"] == "PARKED" and "PARKED, because crypto is frozen" in r["say"]
    r = openlist.open_item(j, "Shall crypto's exam run again?", "YOU", market="crypto", line="Shall crypto's exam run again?")
    assert _waits(j, r["num"]) == "PARKED" and "PARKED" in r["say"]
    r = requests_log.add(j, "data", "already parked by hand", about="list:crypto", by="claude", waits="PARKED")
    assert "parked" not in r


def test_565_an_item_that_names_india_is_never_taken_for_cryptos(frozen):
    j = _j()
    for text, about in (("Nifty data gap found on 24 Dec", "india news"), ("Gap found while answering: \"How did my Indian holdings do?\"", "auto-flag"),
                        ("Zerodha's bill reader failed", "due list")):
        assert _waits(j, requests_log.add(j, "data", text, about=about, by="ananta-auto", waits="WORK")["num"]) == "WORK", text
    r = requests_log.add(j, "data", "The Nifty pair of the crypto pages", about="flag:crypto:home", by="claude", waits="WORK")          # filed as crypto's by name
    assert _waits(j, r["num"]) == "PARKED"


def test_565_an_answer_never_promises_the_next_work_session_for_a_parked_gap(frozen, monkeypatch):
    from jarvis.service import ask
    j = _j()
    reply = {"kind": "answer", "answer": "I don't have the order book on SOL."}
    r = ask._self_flag(j, "what's the order book on SOL?", reply, [], "t1")
    assert r["parked"] and "it waits while crypto is frozen" in reply["answer"] and "next work session" not in reply["answer"]
    monkeypatch.setattr(crypto_hold, "frozen", lambda: False)
    reply = {"kind": "answer", "answer": "I don't have the funding rate on ADA."}
    ask._self_flag(j, "what's the funding rate on ADA?", reply, [], "t1")
    assert reply["answer"].endswith("for the next work session.")


def test_565_claudes_item_on_cryptos_list_is_parked_and_one_in_rupees_is_still_cryptos(frozen):
    """Round 2: with "list:crypto" taken out no test turned red; and a bitcoin item that said "rupees" stayed work."""
    j = _j()
    r = requests_log.add(j, "idea", "Bitcoin's page is slow", about="list:crypto", by="claude", waits="WORK")
    assert _waits(j, r["num"]) == "PARKED" and r["parked"]
    r = requests_log.add(j, "data", "Bitcoin in rupees is a day old", about="due list", by="ananta-auto", waits="WORK")
    assert _waits(j, r["num"]) == "PARKED"
