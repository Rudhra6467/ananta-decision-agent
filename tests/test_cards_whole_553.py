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


def _old(j, *a, **k):
    """A card filed before 24 Dec, when nothing looked at its length."""
    seen = requests_log.CARD_LOOKED_AT.set(True)
    try:
        return requests_log.add(j, *a, **k)
    finally:
        requests_log.CARD_LOOKED_AT.reset(seen)


def test_an_old_card_too_long_is_not_sent_and_the_list_says_why(j):
    r = _old(j, "idea", "[Indian market · list] " + _q(230), about="list:india", by="claude", waits="YOU")
    assert not [x for x in waiting.collect(j, NOW)["items"] if x["id"] == f"ask:{r['num']}"]
    said = [p for p in openlist.problems(j) if requests_log.label(r["num"]) in p]
    assert said and "not shown to Madhav" in said[0] and "230 characters" in said[0]


def test_deliberate_break_the_old_cut_would_show_a_long_card(j, monkeypatch):
    """With the look taken out (as before 24 Dec), the same long card is sent cut: the test above is what holds it."""
    monkeypatch.setattr(openlist, "card_misfit", lambda q, a: [])
    r = _old(j, "idea", "[Indian market · list] " + _q(230), about="list:india", by="claude", waits="YOU")
    assert [x for x in waiting.collect(j, NOW)["items"] if x["id"] == f"ask:{r['num']}"]


# ---------------------------------------------------------------- 25 Dec 2026, what the second Claude found (565, S12)
def test_565_the_advice_on_a_card_is_part_of_its_words(j):
    """"Yes, keep them." became "No, stop them." on his phone, and nothing refused it."""
    r = openlist.open_item(j, "A question.", "YOU", market="india", line="Shall we keep the five picks?", advice="Yes, keep them.")
    for f in (lambda: openlist.set_kind(j, r["num"], "YOU", advice="No, stop them."),
              lambda: openlist.write_note(j, r["num"], "Advice: Yes, keep them.", "Advice: No, stop them."),
              lambda: openlist.write_note(j, r["num"], "Advice: Yes, keep them.", "a note without it"),
              lambda: requests_log.set_status(j, r["num"], "OPEN", note="Advice: No, stop them.")):
        with pytest.raises(openlist.CardRefused, match="advice never changes"):
            f()
    assert openlist.advice_of(requests_log.get(j, r["num"])["note"]) == "Yes, keep them."
    openlist.write_note(j, r["num"], "Advice: Yes, keep them.", "Advice: Yes, keep them. | asked in chat on Friday")        # anything beside it may change
    openlist.set_kind(j, r["num"], "YOU", advice="Yes, keep them.")
    b = openlist.open_item(j, "Another.", "YOU", market="india", line="Shall we go on?")
    with pytest.raises(openlist.CardRefused, match="at most 240"):
        openlist.set_kind(j, b["num"], "YOU", advice="x" * 241)
    openlist.set_kind(j, b["num"], "YOU", advice="Yes.")                                                                    # a card filed without advice gets one


def test_565_no_road_brings_a_fourth_card(j):
    """requests_log.add(waits="YOU") filed a fourth one, and so did opening a closed one again."""
    ns = [openlist.open_item(j, f"Question {n}.", "YOU", market="india", line=f"Shall we do thing {n}?", topic=f"t{n}")["num"] for n in range(3)]
    with pytest.raises(openlist.CardRefused, match="3 cards already wait"):
        requests_log.add(j, "idea", "[Indian market · list] Shall we do thing 4?", about="list:india", by="claude", waits="YOU")
    openlist.close(j, ns[0], "answered", by="Madhav")
    openlist.open_item(j, "Question 5.", "YOU", market="india", line="Shall we do thing 5?")
    with pytest.raises(openlist.CardRefused, match="not opened again"):
        requests_log.set_status(j, ns[0], "OPEN", note="reopened")
    assert len(openlist.open_cards(j)) == 3
    openlist.close(j, ns[1], "answered", by="Madhav")
    with pytest.raises(openlist.CardRefused, match="not opened again"):                           # not even with room for it: its advice went with the answer (S53)
        requests_log.set_status(j, ns[0], "PLANNED", note="Advice: No, stop them.")
    assert len(openlist.open_cards(j)) == 2
    with pytest.raises(openlist.CardRefused, match="must fit whole"):
        requests_log.add(j, "idea", "[Indian market · list] " + _q(230), about="list:india", by="claude", waits="YOU")
    w = openlist.open_item(j, "Some work.", "WORK", market="india", line="Some work.", topic="work")["num"]
    openlist.close(j, w, "done", by="x")
    assert requests_log.set_status(j, w, "OPEN", note="not right yet")["status"] == "OPEN"          # work is opened again as before


def test_565_his_answers_still_pass(j):
    r = openlist.open_item(j, "A question.", "YOU", market="india", line="Shall we keep the stop?", advice="Yes.")
    openlist.answer(j, f"ask:{r['num']}", "yes", now=NOW)
    assert requests_log.get(j, r["num"])["waits"] == "WORK"
    r = openlist.open_item(j, "A question.", "YOU", market="india", line="Shall we move the stop?", advice="No.")
    openlist.answer(j, f"ask:{r['num']}", "no", now=NOW)
    assert requests_log.get(j, r["num"])["status"] in ("DONE", "WONT")


def test_565_a_chat_that_gives_a_card_back_never_moves_its_advice(j):
    """S28: free() put "Looked at it again. Advice: No, stop them." in front of "Yes, keep them.", and a hand-back of 300 letters pushed the advice off."""
    long = "Yes, keep them: the comparison needs about sixty nights to say anything, and they cost nothing on paper. Without them nobody can tell skill from luck."
    n = openlist.open_item(j, "A question.", "YOU", market="india", line="Shall we keep the five picks?", advice=long)["num"]
    openlist.take(j, n, "Vol Regimes", "https://x/1")
    openlist.free(j, n, "Vol Regimes", "Looked at it again. Advice: No, stop them.", "https://x/1")
    assert openlist.advice_of(requests_log.get(j, n)["note"], whole=True) == long and "Looked at it again" in requests_log.get(j, n)["note"]
    openlist.take(j, n, "Vol Regimes", "https://x/1")
    with pytest.raises(openlist.CardRefused, match="characters fit"):
        openlist.free(j, n, "Vol Regimes", "The nightly file with the random picks is read, " * 6, "https://x/1")
    openlist.take(j, n, "Another chat", "https://x/2", his_words="take it over")                         # the other road that writes in front of a note
    assert openlist.advice_of(requests_log.get(j, n)["note"], whole=True) == long and "Taken over from Vol Regimes" in requests_log.get(j, n)["note"]
    b = openlist.open_item(j, "Another.", "YOU", market="india", line="Shall we go on?")["num"]            # a card filed without advice gets none by the way
    openlist.take(j, b, "Vol Regimes", "https://x/1")
    with pytest.raises(openlist.CardRefused, match="advice never changes"):
        openlist.free(j, b, "Vol Regimes", "Looked at it. Advice: No.", "https://x/1")
    w = openlist.open_item(j, "Work.", "WORK", market="india", line="Some work.", topic="w")["num"]        # work is as before: the newest words in front
    openlist.take(j, w, "Vol Regimes", "https://x/1")
    openlist.free(j, w, "Vol Regimes", "First half is done.", "https://x/1"); openlist.take(j, w, "Vol Regimes", "https://x/1")
    openlist.free(j, w, "Vol Regimes", "Second half is done.", "https://x/1")
    assert requests_log.get(j, w)["note"].startswith("Second half is done. | First half is done.")


def test_565_a_card_can_always_be_given_back(j):
    """S47: with an advice of 212 letters and three hand-backs on its note, free() asked for 9 characters and wants at least ten; the name stayed on the card."""
    advice = "Yes, keep them: " + "x" * 196
    n = openlist.open_item(j, "A question.", "YOU", market="india", line="Shall we keep the five picks?", advice=advice)["num"]
    for i in range(6):
        openlist.take(j, n, "Vol Regimes", "https://x/1")
        openlist.free(j, n, "Vol Regimes", f"Hand-back {i}: the count per night is checked, the table is left.", "https://x/1")
        note = requests_log.get(j, n)["note"]
        assert openlist.advice_of(note, whole=True) == advice and f"Hand-back {i}" in note and len(note) <= 400
    openlist.take(j, n, "Vol Regimes", "https://x/1")
    openlist.take(j, n, "Another chat", "https://x/2", his_words="take it over, " * 40)                     # his word is never refused, only cut with the sign
    note = requests_log.get(j, n)["note"]
    assert note.startswith(f"Advice: {advice} | Taken over from Vol Regimes on his word") and note.endswith("…") and len(note) <= 400
