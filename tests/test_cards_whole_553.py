"""Flag 553 (Madhav's yes in chat, 21 Dec 2026: "Yes to all your recommendations"; claude/plan-2026-12-21-one-question-one-place.md):
a card in the app (a YOU item) shows its whole question and advice or it is not sent; its words never change once filed; never more than
three are open. Before, the list and the bar cut a long question at 190 characters and its advice at 240, in silence."""
import json
import sqlite3
import time
import types
from pathlib import Path

import pytest

from jarvis.service import core, openlist, requests_log, strategy_status, waiting

NOW = time.mktime(time.strptime("2026-12-24 10:00", "%Y-%m-%d %H:%M"))


@pytest.fixture
def j(tmp_path, monkeypatch):
    k = tmp_path / "docs" / "knowledge"
    k.mkdir(parents=True)
    (k / "due_list.json").write_text(json.dumps({"version": 1, "items": []}))
    monkeypatch.setattr(core, "docs_dir", lambda base: Path(base) / "docs")
    monkeypatch.setattr(strategy_status, "load", lambda *a, **k2: {"evidence_window": {"start": "2026-10-15", "days": 60}, "strategies": {}})
    monkeypatch.setattr(waiting, "_drafts", lambda: [])
    monkeypatch.setattr(waiting, "_needs", lambda jj: [])
    monkeypatch.setattr(openlist, "CHANGES", tmp_path / "changes.jsonl")
    (tmp_path / "changes.jsonl").write_text("")
    openlist._APPLIED["m"] = None
    return types.SimpleNamespace(dir=str(tmp_path), db=sqlite3.connect(":memory:"), now=lambda: NOW)


def _q(n: int) -> str:
    s = ("Your step: shall the exam ask about the last trading day of next year instead of a day that has passed, so a right answer "
         "is never marked wrong by the date alone, and nothing else in it changes at all")
    s = (s * 3)[: n - 1].rstrip()
    return s + "?" if len(s) == n - 1 else s.ljust(n - 1, "x") + "?"


def test_a_card_that_fits_is_filed_and_shown_whole(j):
    q = _q(190)
    r = openlist.open_item(j, "A question for Madhav.", "YOU", market="india", line=q, advice="a" * 240)
    shown = [x for x in waiting.collect(j, NOW)["items"] if x["id"] == f"ask:{r['num']}"]
    assert shown and shown[0]["line"] == q and len(shown[0]["line"]) == 190                 # whole, with its question mark
    assert shown[0]["review"]["proposal"] == "a" * 240
    you = [x for x in openlist.collect(j, NOW)["you"] if x["key"] == f"ask:{r['num']}"]
    assert you and you[0]["line"] == q


def test_a_card_too_long_is_refused_not_cut(j):
    with pytest.raises(openlist.CardRefused, match="191 characters"):
        openlist.open_item(j, "A question.", "YOU", market="india", line=_q(191))
    with pytest.raises(openlist.CardRefused, match="241 characters"):
        openlist.open_item(j, "A question.", "YOU", market="india", line=_q(120), advice="a" * 241)
    assert openlist.open_cards(j) == []


def test_never_a_fourth_card(j):
    for n in range(3):
        openlist.open_item(j, f"Question {n}.", "YOU", market="india", line=f"Shall we do thing {n}?", topic=f"t{n}")
    with pytest.raises(openlist.CardRefused, match="3 cards already wait"):
        openlist.open_item(j, "Question 4.", "YOU", market="india", line="Shall we do thing 4?", topic="t4")
    openlist.open_item(j, "Question 1, seen again.", "YOU", market="india", line="Shall we do thing 1?", topic="t1")   # joins: no fourth
    assert len(openlist.open_cards(j)) == 3
    w = openlist.open_item(j, "Question 4, asked in chat.", "WORK", market="india", line="Asked in chat: thing 4.", topic="t4")
    with pytest.raises(openlist.CardRefused, match="3 cards already wait"):
        openlist.set_kind(j, w["num"], "YOU")


def test_a_cards_words_never_change(j):
    r = openlist.open_item(j, "A question.", "YOU", market="india", line="Shall we keep the stop?")
    with pytest.raises(openlist.CardRefused, match="never change"):
        openlist.set_kind(j, r["num"], "YOU", line="Shall we move the stop?")
    assert requests_log.get(j, r["num"])["line"] == "Shall we keep the stop?"
    openlist.set_kind(j, r["num"], "YOU", line="Shall we keep the stop?")                     # the same words: nothing changes
    openlist.set_kind(j, r["num"], "WORK", touch=True)                                         # a card that became work keeps its words


def test_an_old_card_too_long_is_not_sent_and_the_list_says_why(j):
    r = requests_log.add(j, "idea", "[Indian market · list] " + _q(230), about="list:india", by="claude", waits="YOU")
    assert not [x for x in waiting.collect(j, NOW)["items"] if x["id"] == f"ask:{r['num']}"]
    said = [p for p in openlist.problems(j) if requests_log.label(r["num"]) in p]
    assert said and "not shown to Madhav" in said[0] and "230 characters" in said[0]


def test_deliberate_break_the_old_cut_would_show_a_long_card(j, monkeypatch):
    """With the look taken out (as before 24 Dec), the same long card is sent cut: the test above is what holds it."""
    monkeypatch.setattr(openlist, "card_misfit", lambda q, a: [])
    r = requests_log.add(j, "idea", "[Indian market · list] " + _q(230), about="list:india", by="claude", waits="YOU")
    assert [x for x in waiting.collect(j, NOW)["items"] if x["id"] == f"ask:{r['num']}"]
