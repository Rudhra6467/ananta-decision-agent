"""One job, one chat (flag 555), and nothing found is left (flags 557, 568). Madhav, 22 Dec 2026: "Are there anything that can overlap like
this . Any where else to check for these things"; 23 Dec: "If we analyze something, found something that needs attention. Do not leave it
unattended." The cases of 20 to 22 December are the tests: one job built twice (558), one fault found twice because the printed list
stopped at 40 (562), a note written over his words, a name put on somebody else's job ("flag 551" gave flag 470)."""
import calendar
import json
import sqlite3
import sys
import time
import types
from pathlib import Path

import pytest

from jarvis.service import openlist, places, requests_log

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
T0 = calendar.timegm(time.strptime("2026-12-22 17:40", "%Y-%m-%d %H:%M"))          # Tue 22 Dec, 12:40 in Toronto
DAY = 86400
BRIEF, CODES = "Ananta project brief edits", "Error codes and the go-live"


@pytest.fixture
def j(tmp_path, monkeypatch):
    monkeypatch.setattr(openlist, "CHANGES", tmp_path / "changes.jsonl")
    (tmp_path / "changes.jsonl").write_text("")
    openlist._APPLIED["m"] = None
    clock = types.SimpleNamespace(t=T0)
    out = types.SimpleNamespace(dir=str(tmp_path), db=sqlite3.connect(":memory:"), clock=clock, now=lambda: clock.t)
    return out


def item(j, flag, text="Build the files for the outside review.", waits="WORK", due="2026-12-22", **kw):
    """An open item with the flag number it had."""
    r = openlist.open_item(j, f"{text} [{flag}]", waits, market="india", due=due, line=f"Plain words about the job {flag}.", **kw)
    j.db.execute("UPDATE owner_requests SET num=? WHERE num=?", (flag + 81, r["num"]))
    j.db.commit()
    return flag + 81


# ------------------------------------------------------------------------------------------------- the name on the job
def test_a_second_chat_is_refused_and_the_first_one_is_not_558(j):
    n = item(j, 558)
    r = openlist.take(j, n, BRIEF, session="https://claude.ai/code/session_01AAA", where="outside_packs_1222")
    assert r["status"] == "PLANNED" and openlist.held_of(r)["who"] == BRIEF
    with pytest.raises(openlist.Held) as e:
        openlist.take(j, n, CODES, session="https://claude.ai/code/session_01BBB")
    said = str(e.value)
    assert "flag 558 is with Ananta project brief edits, since Tue 22 Dec, 12:40 pm Toronto, in outside_packs_1222" in said and "tell Madhav" in said
    j.clock.t += 3600
    again = openlist.held_of(openlist.take(j, n, BRIEF, session="cse_01AAA"))                    # its own chat, also by the other form of its link
    assert again["since"] == T0 and again["where"] == "outside_packs_1222"
    assert openlist.held_of(openlist.take(j, n, "The brief, renamed", session="session_01AAA"))["who"] == "The brief, renamed"
    assert openlist.held_of(openlist.close(j, n, "Both files built.", by="the packs")) is None, "closing clears the name"
    with pytest.raises(ValueError, match="no open item"):
        openlist.take(j, n, CODES)


def test_a_scheduled_run_has_one_name_and_a_new_link_every_day(j):
    n = item(j, 562, due="2026-12-23")
    openlist.take(j, n, "readiness run", session="session_01MON")
    assert openlist.held_of(openlist.take(j, n, "Readiness run", session="session_01TUE"))["session"] == "session_01TUE"


def test_a_name_is_replaced_on_his_word_only_and_his_word_stays_on_the_note(j):
    n = item(j, 551)
    openlist.write_note(j, n, "", "Do this first: you asked for it in the app.")
    openlist.take(j, n, CODES)
    r = openlist.take(j, n, "The 522 chat", his_words="Carry on with 550 and 551")
    assert openlist.held_of(r)["who"] == "The 522 chat"
    assert r["note"].startswith('Taken over from Error codes and the go-live on his word: "Carry on with 550 and 551" | Do this first: you asked')


def test_a_run_takes_over_only_a_job_that_is_due_and_has_stood_since_the_day_before_550(j):
    due_later, due = item(j, 560, due="2026-12-29"), item(j, 550, due="2026-12-22")
    for n in (due_later, due):
        openlist.take(j, n, CODES)
    with pytest.raises(openlist.Held):
        openlist.take(j, due, "readiness run", run=True)                                          # due, and moved today
    j.clock.t = T0 + DAY
    with pytest.raises(openlist.Held):
        openlist.take(j, due, "readiness run")                                                    # a chat that is no run asks him
    with pytest.raises(openlist.Held):
        openlist.take(j, due_later, "readiness run", run=True)                                    # not due yet
    r = openlist.take(j, due, "readiness run", run=True)
    assert openlist.held_of(r)["who"] == "readiness run" and "had not moved since the day before" in r["note"]


def test_a_job_is_given_back_with_what_is_left_564(j):
    n = item(j, 550)
    openlist.write_note(j, n, "", "Tested, not in.")
    openlist.take(j, n, CODES)
    with pytest.raises(ValueError, match="what is left"):
        openlist.free(j, n, CODES, "")
    with pytest.raises(openlist.Held):
        openlist.free(j, n, BRIEF, "The app still says nothing of it.")
    r = openlist.free(j, n, CODES, "Left: Home and the voice don't say 'not final yet'; nothing begun.")
    assert openlist.held_of(r) is None and r["note"] == "Left: Home and the voice don't say 'not final yet'; nothing begun. | Tested, not in."
    with pytest.raises(ValueError, match="nobody has"):
        openlist.free(j, n, CODES, "Left: something else entirely.")


def test_the_old_way_to_take_a_job_puts_the_name_on_it_too(j):
    n = item(j, 566)
    put = lambda note: requests_log.set_status(j, f"request {n}", "PLANNED", note)                 # noqa: E731
    r = put("In hand: Ananta project brief edits, since Wed 23 Dec 07:50, in the records side copy. Before the 12:45 build.")
    assert openlist.held_of(r) == {"who": BRIEF, "since": T0, "session": "", "where": "the records side copy"}
    with pytest.raises(openlist.Held, match="flag 566 is with Ananta project brief edits"):
        put("In hand: readiness run, since Wed 23 Dec 08:40.")
    assert "Before the 12:45 build" in requests_log.get(j, "flag 566")["note"], "nothing was written over"
    assert openlist.held_of(put("Tests green; the landing is left."))["who"] == BRIEF, "another note leaves the name"
    assert openlist.held_of(put("In hand: nobody yet. Built by Friday.")) is None, "nobody is not a holder"
    assert openlist.held_of(put("In hand: Ananta project brief edits, since 9:00")) and openlist.held_of(put("Free again: the tests are left.")) is None
    assert openlist.held_of(requests_log.set_status(j, f"request {n}", "DONE", "In hand: Ananta project brief edits")) is None


def test_a_note_is_written_only_over_the_words_it_was_read_with(j):
    n = item(j, 510)
    read = "First answer: the runner is built."
    openlist.write_note(j, n, "", read)
    openlist.write_note(j, n, read, "Do this first: you asked for it in the app (Sun 20 Dec).")
    with pytest.raises(ValueError, match="changed since you read it.*Do this first"):
        openlist.write_note(j, n, read, "The storms ran, none failed.")
    assert requests_log.get(j, "flag 510")["note"].startswith("Do this first")
    with pytest.raises(ValueError, match="450 characters and 400 are kept"):
        openlist.write_note(j, n, requests_log.get(j, "flag 510")["note"], "x" * 450)


def test_no_word_of_an_older_note_is_ever_lost(j, capsys):
    from scripts import open_list

    n = item(j, 510)
    assert openlist.notes_of(j, n) == []
    his, long_ = "Do this first: you asked for it in the app (Sun 20 Dec).", "The storms ran. " * 20
    openlist.write_note(j, n, "", his)
    requests_log.set_status(j, f"request {n}", "PLANNED", long_)                                       # the old way writes over it
    openlist.take(j, n, CODES)
    openlist.take(j, n, BRIEF, his_words="take it")                                                    # its end falls off the 400 characters
    openlist.free(j, n, BRIEF, "Left: the price floor is not driven.")
    openlist.close(j, n, "Driven and passed.")
    kept = [x["note"] for x in openlist.notes_of(j, n)]
    assert his in kept and any(long_.strip() in x for x in kept) and any(x.startswith("Left: the price floor") for x in kept)
    openlist.keep_note(j, n, "same", "same"), openlist.keep_note(j, n, "short", "a longer one with short in it")
    assert len(openlist.notes_of(j, n)) == len(kept), "what still stands there is not kept twice"
    assert open_list.run(j, ["--notes", "510"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("now: Driven and passed.") and his in out


def test_the_frozen_crypto_items_are_each_named_in_one_line(j, monkeypatch):
    monkeypatch.setattr(openlist, "_due", lambda jj: [{"id": "CHECKPOINT-60", "kind": "PARKED", "market": "crypto", "line": "paused", "source": "due list"}])
    monkeypatch.setattr(openlist, "_strategies", lambda: [])
    item(j, 230, "A study.", waits="PARKED", due=None)
    a = openlist.open_item(j, "Crypto one.", "PARKED", market="crypto")
    words = openlist.text(j, now=T0)
    assert "## Parked on purpose (1)\n- flag 230 [india] Plain words about the job 230." in words
    assert f"- crypto, 2 more: {requests_log.label(a['num'])}, CHECKPOINT-60\n" in words and "paused" not in words


# ------------------------------------------------------------------------------------------------- the right job, by its number
def test_flag_551_is_flag_551_and_no_other_job(j):
    item(j, 470, "A call and a put held together."), item(j, 551, "The morning note by plain code.")
    assert requests_log.get(j, "flag 551")["num"] == 632 and requests_log.get(j, "flag 470")["num"] == 551
    assert requests_log.get(j, "request 551")["no"] == 470 and requests_log.get(j, 551)["no"] == 470, "a bare number stays the stored one"
    assert requests_log.get(j, "flag 900") is None and requests_log.get(j, "flag 632") is None, "no job is better than somebody else's (632 is stored)"
    for r in requests_log._select(j):
        assert requests_log.get(j, r["label"])["num"] == r["num"], r["label"]


def test_his_comment_lands_on_the_flag_he_says(j, monkeypatch):
    from jarvis.service import ask, fixflow

    item(j, 470, "A call and a put held together."), item(j, 551, "The morning note by plain code.")
    got = []
    monkeypatch.setattr(fixflow, "comment", lambda jj, num, words: got.append((num, words)) or {})
    kit = next(c for c in vars(ask).values() if isinstance(c, type) and hasattr(c, "t_comment_flag"))
    kit.t_comment_flag(types.SimpleNamespace(j=j), 551, "make it shorter")
    assert got == [(632, "make it shorter")]


# ------------------------------------------------------------------------------------------------- the whole list, with the names
def test_all_45_jobs_are_printed_562(j, monkeypatch):
    for f in range(518, 563):
        item(j, f, "A job")
    openlist.take(j, 558 + 81, BRIEF, where="outside_packs_1222")
    monkeypatch.setattr(openlist, "_due", lambda jj: [])
    monkeypatch.setattr(openlist, "_strategies", lambda: [])
    words = openlist.text(j, now=T0)
    assert "## Work to do (45)" in words and "- flag 562 " in words and " more" not in words
    line = next(x for x in words.splitlines() if x.startswith("- flag 558 "))
    assert "IN HAND: Ananta project brief edits, since Tue 22 Dec, 12:40 pm Toronto, in outside_packs_1222" in line
    assert sum("IN HAND" in x for x in words.splitlines()) == 1


def test_the_app_s_sheet_and_claude_s_connector_say_who_has_it(j, monkeypatch):
    from jarvis.service import connector

    n = item(j, 566)
    requests_log.set_status(j, f"request {n}", "PLANNED", "In hand: Ananta project brief edits, since 07:50, in a side copy. Repaired and tested.")
    it = openlist._board(j, T0)[0]
    assert it["in_hand"].startswith(BRIEF)
    cards = {c["label"]: c for c in places.item_sheet_parts(it, requests_log.get(j, "flag 566"))["cards"]}
    assert cards["In hand"] == {"label": "In hand", "value": BRIEF, "sub": "since Tue 22 Dec"} and cards["Latest"]["value"].startswith("Repaired and tested")
    monkeypatch.setattr(connector, "_ro", lambda: types.SimpleNamespace(db=j.db, dir=j.dir, now=j.now, close=lambda: None))
    monkeypatch.setattr(openlist, "_due", lambda jj: [])
    work = connector.what_needs_me({})["open_list"]["work"]
    assert work[0]["id"] == "flag 566" and work[0]["in_hand"].startswith(BRIEF)
    openlist.close(j, n, "Done.")
    assert "In hand" not in {c["label"] for c in places.item_sheet_parts({"kind": "WORK", "since": "2026-12-22"}, requests_log.get(j, "flag 566"))["cards"]}


def test_the_script_takes_frees_and_refuses_in_plain_lines(j, capsys):
    from scripts import open_list

    item(j, 562)
    assert open_list.run(j, ["--take", "562", "--who", BRIEF, "--where", "a side copy"]) == 0 and "flag 562 is yours" in capsys.readouterr().out
    with pytest.raises(openlist.Held):
        open_list.run(j, ["--take", "flag 562", "--who", CODES])
    assert open_list.run(j, ["--free", "562", "--who", BRIEF, "--left", "Left: the limits are not built."]) == 0
    assert open_list.run(j, ["--note", "562", "--was", "Left: the limits are not built.", "--new", "Limits built."]) == 0
    assert requests_log.get(j, "flag 562")["note"] == "Limits built."
    with pytest.raises(ValueError, match="no flag 999"):
        open_list.run(j, ["--take", "999", "--who", BRIEF])
    assert open_list.run(j, ["--close", str(562 + 81), "Done.", "--by", "a test"]) == 0 and requests_log.get(j, "flag 562")["status"] == "DONE"


# ------------------------------------------------------------------------------------------------- nothing found is left
def test_work_past_its_day_is_overdue_and_his_day_is_toronto_s(j):
    item(j, 551, due="2026-12-22"), item(j, 230, waits="PARKED", due="2026-12-01")
    late = lambda t: [x["id"] for x in openlist._board(j, t) if x.get("overdue")]                    # noqa: E731
    assert late(T0) == []
    assert late(T0 + 7 * 3600) == [], "7:40 pm in Toronto is the next day in UTC, and still his Tuesday"
    assert late(T0 + 12 * 3600) == ["flag 551"], "past midnight in Toronto the job is late, and what is parked is not"
    assert any("flag 551 was due on 2026-12-22 and is still open" in p for p in openlist.problems(j, board=openlist._board(j, T0 + 12 * 3600)))


def test_a_fault_carries_its_kind_and_repeats_count_themselves(j):
    item(j, 555, "New files turn a night check red.", mistake="P8"), item(j, 566, "Two alarms red from our own new files.", mistake="p8")
    item(j, 560, "Write to Zerodha.", mistake="none"), item(j, 537, "A small server.")
    assert openlist.repeats(j) == {"P8": [555, 566]}
    openlist.close(j, 555 + 81, "Built.")
    openlist.set_kind(j, 537 + 81, "WORK", mistake="P2")
    assert openlist.repeats(j) == {"P2": [537], "P8": [555, 566]}, "a closed one still counts: it happened"
    for bad in ("8", "P", "P123", "new files"):
        with pytest.raises(ValueError, match="kind of mistake"):
            openlist.set_kind(j, 560 + 81, "WORK", mistake=bad)


def test_a_new_item_that_does_not_say_its_kind_is_named(j):
    item(j, 566, "An older one.")
    j.clock.t = openlist.MISTAKE_FROM + 60
    assert time.strftime("%Y-%m-%d %H", time.gmtime(openlist.MISTAKE_FROM)) == "2026-12-25 05", "midnight in Toronto"
    item(j, 600, "Found: a screen says Friday."), item(j, 601, "Ask Zerodha.", mistake="none")
    openlist.open_item(j, "A crypto thing.", "WORK", market="crypto")
    assert [p for p in openlist.problems(j) if "kind of mistake" in p] == [
        "flag 600 does not say its kind of mistake: give it one from the pattern book, or none (set_kind mistake=)"]


def test_a_fault_that_comes_back_after_its_repair_says_so(j):
    a = openlist.open_item(j, "The Nifty close is wrong in the evening.", "WORK", market="india", topic="nifty-close", line="The close is wrong.")
    openlist.close(j, a["num"], "Repaired at one reader.")
    b = openlist.open_item(j, "The note gives another close.", "WORK", market="india", topic="nifty-close", line="Two closes.", advice="read it again")
    assert b["came_back"] == [requests_log.label(a["num"])] and "find where it was born" in b["say"]
    assert requests_log._select(j, "WHERE num=?", (b["num"],))[0]["note"].startswith("Advice: read it again | It came back: ")
    c = openlist.open_item(j, "Another thing.", "WORK", market="india", topic="another", line="Another thing.")
    assert "came_back" not in c and not requests_log._select(j, "WHERE num=?", (c["num"],))[0]["note"]


def test_a_side_copy_s_own_change_book_closes_nothing(j, tmp_path, monkeypatch):
    """Run note of 18 Dec: reading the list from a side copy with a line that is not in yet closed the item of a repair that did not exist."""
    n = item(j, 566)
    for folder, closed in (("ananta-agent-research-memory", False), ("ananta-agent-research", True)):
        book = tmp_path / folder / "docs/knowledge/changes.jsonl"
        book.parent.mkdir(parents=True)
        book.write_text(json.dumps({"date": "2026-12-23", "words": "Fixed.", "commits": ["abc1234"], "closes": [{"num": n, "how": "Fixed."}]}) + "\n")
        monkeypatch.setattr(openlist, "ROOT", tmp_path / folder)
        monkeypatch.setattr(openlist, "CHANGES", book)
        openlist._APPLIED["m"] = None
        assert bool(openlist.apply_closes(j)) is closed, folder


def test_a_table_from_before_gets_the_two_fields_and_the_old_code_still_writes(j):
    old = [c for c in requests_log.COLS if c not in ("held", "mistake")]
    j.db.execute(f"CREATE TABLE owner_requests ({', '.join(old)})")
    write = f"INSERT INTO owner_requests ({', '.join(old)}) VALUES ({', '.join('?' * len(old))})"
    row = lambda n: [f"id{n}", n, T0, "claude", "idea", f"[Indian market · list] Job {n}", "list:india", None, "OPEN", ""] + [None] * (len(old) - 10)      # noqa: E731
    j.db.execute(write, row(639))
    assert openlist.held_of(openlist.take(j, 639, BRIEF))["who"] == BRIEF
    j.db.execute(write, row(640))                                                                    # the running service, until its restart on Saturday
    assert requests_log.get(j, "flag 559")["held"] is None and len(requests_log.list_(j)) == 2
