"""Who takes the call when two things collide (Madhav, 23 Dec 2026: "someone to take a call in case of conflicts ... so Claude can take decisions in that
scenario which are aligned with Ananta's goal"), and no sentence is cut inside a bracket (flag 566, found by the new morning hunt)."""
import pytest

from jarvis import placekit as K
from jarvis.service import openlist, surfaces
from test_one_job_one_chat_555 import BRIEF, DAY, T0, j  # noqa: F401

CASE = {"what": "Two chats changed the pattern check on the same day", "decided": "the lines of both go in, 551 first and 522 after it", "undo": "git revert of the second commit"}


def test_a_call_is_written_down_and_told_in_one_line(j):  # noqa: F811
    told = []
    c = openlist.call(j, BRIEF, **CASE, because="both", flags=[551, "522"], push=lambda t, b: told.append((t, b)))
    assert c["num"] == 1 and c["flags"] == [551, 522] and c["his"] is None
    assert told == [("Claude took a call", "Call 1: Two chats changed the pattern check on the same day. Decided: the lines of both go in, 551 first and 522 after it, "
                                           "because both can be kept. To turn it around: git revert of the second commit.")]
    assert openlist.call(j, BRIEF, **CASE, because="first")["num"] == 2 and len(told) == 1, "told only when asked to"


def test_the_order_of_the_lines_is_what_ananta_is_for():
    assert list(openlist.CALL_LINES) == ["both", "safe", "tonight", "golive", "finished", "first"]


@pytest.mark.parametrize("bad, says", [
    ({"because": "newer"}, "the first one, in this order"), ({"undo": ""}, "What cannot be undone is Madhav's"), ({"what": "x"}, "what collided"), ({"decided": ""}, "what was decided"),
    ({"decided": "the first real order waits until Monday"}, "Madhav's call"), ({"decided": "the pass mark for why goes to 3 of 5"}, "Madhav's call"),
    ({"decided": "the paper rules take the new close"}, "Madhav's call"), ({"undo": "nothing, the old folder is deleted"}, "Madhav's call"),
    ({"decided": "his father signs in at 9 am instead"}, "Madhav's call"), ({"decided": "ENFORCE is on from tonight"}, "Madhav's call")])
def test_what_is_madhav_s_is_asked_and_never_decided(j, bad, says):  # noqa: F811
    with pytest.raises(ValueError, match=says):
        openlist.call(j, BRIEF, **{**CASE, "because": "safe", **bad})
    assert openlist.calls(j) == []


def test_his_word_is_kept_and_counted_and_the_list_shows_the_calls(j, monkeypatch):  # noqa: F811
    monkeypatch.setattr(openlist, "_due", lambda jj: [])
    monkeypatch.setattr(openlist, "_strategies", lambda: [])
    assert "Calls Claude took" not in openlist.text(j, now=T0)
    openlist.call(j, BRIEF, **CASE, because="both")
    openlist.call(j, "readiness run", "562 was found by two chats", "one item, the second sighting joined to it", "finished", "file it again under its own topic")
    openlist.call_answer(j, 2, "wrong", "keep them apart")
    openlist.call_answer(j, 1, "right")
    assert openlist.calls_score(j) == {"all": 2, "right": 1, "wrong": 1, "open": 0}
    words = openlist.text(j, now=T0)
    assert "## Calls Claude took, the last 7 days (2 in all: he agreed with 1, turned 1 around)" in words and "- call 2 [readiness run, " in words and "His word: wrong." in words
    assert openlist.collect(j, T0 + 8 * DAY)["calls"] == [], "older ones are history"
    for num, his in ((9, "right"), (1, "maybe")):
        with pytest.raises(ValueError):
            openlist.call_answer(j, num, his)


def test_reading_the_calls_never_writes(j, tmp_path):  # noqa: F811
    import sqlite3
    import types

    openlist.open_item(j, "One job.", "WORK", market="india", line="One job.")
    p = tmp_path / "list.sqlite"
    with sqlite3.connect(p) as disk:
        j.db.backup(disk)
    ro = types.SimpleNamespace(dir=j.dir, db=sqlite3.connect(f"file:{p}?mode=ro", uri=True), now=j.now)
    assert openlist.calls(ro) == [] and openlist.calls_score(ro) == {"all": 0, "right": 0, "wrong": 0, "open": 0}
    assert openlist._board(ro, T0)[0]["line"] == "One job.", "a reader that may not write reads the list too"
    from jarvis import selfknow
    assert "owner_calls" in str(selfknow.CRYPTO_TABLES), "Ananta's map of its own tables names it"


def test_the_script_writes_a_call_and_his_word(j, capsys):  # noqa: F811
    from scripts import open_list

    assert open_list.run(j, ["--call", CASE["what"], "--decided", CASE["decided"], "--because", "both", "--undo", CASE["undo"], "--who", BRIEF, "--flags", "551, 522"]) == 0
    assert open_list.run(j, ["--his-word", "1", "right", "ok"]) == 0
    assert "call 1: he says right" in capsys.readouterr().out and openlist.calls(j)[0]["flags"] == [551, 522]


def test_a_told_call_really_reaches_his_phone_and_a_lost_one_is_said(j, monkeypatch, capsys):  # noqa: F811
    """23 Dec 2026, 08:41: the first drive of the whole road came back "skipped": the phone's own default level is one that is never sent."""
    from scripts import open_list
    from src.intelligence import paper_watch

    sent = []
    monkeypatch.setattr(paper_watch, "_send_now", lambda title, body, level, topic, post, wanted=True: sent.append((title, level, wanted)) or ("sent" if wanted else "skipped"))
    monkeypatch.delenv("ANANTA_NTFY_LEVELS", raising=False)
    args = ["--call", CASE["what"], "--decided", CASE["decided"], "--because", "both", "--undo", CASE["undo"], "--who", BRIEF, "--tell"]
    assert open_list.run(j, args) == 0 and sent == [("Claude took a call", "EVENT", True)] and "his phone has it" in capsys.readouterr().out
    monkeypatch.setattr(paper_watch, "_send_now", lambda *a, **k: "failed: URLError")
    assert open_list.run(j, args) == 0 and "HIS PHONE DOES NOT HAVE IT (failed: URLError)" in capsys.readouterr().out


# ------------------------------------------------------------------------------------------------- no sentence is cut inside a bracket
def test_a_text_is_never_cut_inside_a_bracket():
    nifty = "closed at 25,459.95 on Wed 23 Dec (-0.0%; not final yet: the day's last trade, before Zerodha's official close): above its 50-day average; RSI 54 (neutral)"
    assert K.split_outside(r";\s+|:\s+(?=above|below)", nifty) == [
        "closed at 25,459.95 on Wed 23 Dec (-0.0%; not final yet: the day's last trade, before Zerodha's official close)", "above its 50-day average", "RSI 54 (neutral)"]
    his = "Flag 522 (Madhav in chat, 22 Dec: 'yes to that . Please add that to my mac'). It runs tonight. Twelve nights follow."
    assert surfaces._sentences(his) == ["Flag 522 (Madhav in chat, 22 Dec: 'yes to that . Please add that to my mac')", "It runs tonight", "Twelve nights follow"]
    open_ = "A bracket that never closes (like this one. The next sentence is still its own. And this one."
    assert len(surfaces._sentences(open_)) == 3, "an open bracket with no end holds nothing back"
    assert K.split_outside(r";\s+", "") == [""] and K.split_outside(r";\s+", "a; b") == ["a", "b"]
