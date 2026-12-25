"""Nothing found is left (flags 557, 555 and 568). Madhav, 23 Dec 2026, 07:45: "If we analyze something, found something that needs attention. Do not leave it
unattended. We have some things left like that. It should not repeat again." That morning the hunt said "0 to look at" while two of Ananta's own alarms had
been red since the night. Each hunt is shown its own past case, and the clean state."""
import datetime as dt
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import commit_check  # noqa: E402
import look_first as L  # noqa: E402
import pattern_check as P  # noqa: E402

NOW = dt.datetime(2026, 12, 23, 8, 37).timestamp()
TODAY = dt.date(2026, 12, 23)
H = 3600
BOOK = json.loads((ROOT / "india/registrations/patterns_v1.json").read_text())


def _r(flag, status="PLANNED", kind="WORK", due="2026-12-23", line="", text="", note="", held=None, updated=NOW, mistake="", opened=NOW):
    return {"flag": flag, "status": status, "kind": kind, "due": due, "line": line or f"job {flag}", "text": text, "whole": text, "note": note, "closed_by": "commit",
            "held": json.dumps(held) if held else "", "updated": updated, "mistake": mistake, "opened": opened}


# ------------------------------------------------------------------------------------------------- Ananta's own alarms
NIGHT = {"items": [
    {"market": "india", "severity": "high", "source": "firewall", "parts": ["static_scan"], "what": "the sealed-data firewall fails on its scan of the app's code"},
    {"market": "india", "severity": "medium", "source": "fact map", "what": "the fact map found 2 place(s) where a screen and my answers disagree"},
    {"market": "india", "severity": "low", "source": "nightly replay", "what": "last night's replay found 2 of my India answers wrong"},
    {"market": "india", "severity": "low", "source": "index feed", "what": "the INDIA VIX day chart held one price"},
    {"market": "crypto", "severity": "medium", "source": "book500", "what": "crypto is frozen"},
    {"market": "crypto", "severity": "high", "source": "the crypto service", "what": "the service that signs him in does not answer"}]}


def test_the_two_alarms_of_the_night_of_23_dec_are_said_566():
    out = P.alarms(NIGHT, [_r(555, text="the fact map, the firewall's lists and the job lists run only the night after")], "2 change(s) went in since the day before, for flags 550, 551")
    told = [x for x, f in out["P8:told"]]
    assert len(told) == 2 and all(f is None for _, f in out["P8:told"]), "an item that only speaks of the firewall does not cover its alarm"
    assert "fails on its scan of the app's code. 2 change(s) went in since the day before, for flags 550, 551. No open item names it" in told[0]
    assert "[alarm: firewall static_scan]" in told[0] and "[alarm: fact map]" in told[1]
    assert [x.split(": ")[1].split(".")[0] for x, _ in out["P14:alarms"]] == ["last night's replay found 2 of my India answers wrong", "the service that signs him in does not answer"]


def test_an_alarm_that_an_open_item_names_is_known_and_a_closed_item_covers_nothing():
    rows = [_r(566, note="Two alarms are red. [alarm: Firewall static_scan] [alarm: fact map]"), _r(529, note="[alarm: nightly replay]", status="DONE")]
    out = P.alarms(NIGHT, rows)
    assert [f for _, f in out["P8:told"]] == [566, 566] and out["P14:alarms"][0][1] is None
    new, old = P.sort_out(out, {}, {566})
    assert len(old) == 2 and all(x.endswith("(flag 566)") and "No open item" not in x for x in old) and len(new) == 2
    late, _ = P.sort_out(out, {}, {566}, late={566})
    assert sum("flag 566 is past its day, and it is still so" in x for x in late) == 2, "nobody looks twice at a known line, so a late one is said again"


def test_a_self_check_that_cannot_be_read_is_never_quiet():
    for bad in (None, {}, {"items": "x"}):
        assert "could not be read" in P.alarms(bad, [])["P14:alarms"][0]
    assert P.alarms({"items": []}, []) == {"P8:told": [], "P14:alarms": []}


def test_what_went_in_since_the_day_before_is_named_with_an_alarm():
    book = [{"date": "2026-12-20", "status": "live", "closes": [600]}, {"date": "2026-12-22", "status": "live", "closes": [{"num": 631}]},
            {"date": "2026-12-22", "status": "live", "closes": [632]}, {"date": "2026-12-23", "status": "decided", "closes": [633]}, {"date": "2026-12-23", "status": "live"}]
    assert P.went_in(book, TODAY) == "3 change(s) went in since the day before, for flags 550, 551"
    assert P.went_in(book[:1], TODAY) == "nothing went in since the day before"


# ------------------------------------------------------------------------------------------------- one job, one chat
ME = {"who": "Error codes and the go-live", "since": NOW - 40 * H, "where": "ananta-records-fx1222"}


def test_a_job_that_has_stood_since_yesterday_is_named_550():
    stood = _r(550, held=ME, updated=NOW - 19 * H, line="The closes are read again at 8:25 pm")
    out = P.stands([stood], {}, NOW)
    assert len(out) == 1 and "flag 550 (The closes are read again at 8:25 pm) is with Error codes and the go-live and has not moved since Tue 22 Dec 13:37" in out[0]
    assert P.stands([stood], {"ananta-records-fx1222": NOW - 2 * H}, NOW) == [], "its folder moved"
    assert P.stands([_r(550, held=ME, updated=NOW - 12 * H)], {}, NOW) == [], "stopped at 8:30 pm, on again at 8"
    assert P.stands([_r(561, held=ME, updated=NOW - 60 * H, due="2026-12-29")], {}, NOW) == [], "not due before Tuesday"
    assert P.stands([{**stood, "status": "DONE"}, {**stood, "kind": "PARKED"}, _r(562, updated=NOW - 90 * H)], {}, NOW) == []
    old_way = _r(550, note="In hand: Error codes and the go-live, since Tue 22 Dec 13:33, in ananta-records-fx1222.", updated=NOW - 19 * H)
    assert len(P.stands([old_way], {}, NOW)) == 1 and P.stands([old_way], {"ananta-records-fx1222": NOW}, NOW) == []


def test_a_job_that_waits_for_the_day_of_its_own_task_does_not_stand_565():
    """24 Dec 2026, 07:29: the second Claude's job of Fri 25 Dec, 12:10, taken in its task's name on Wed, was said to stand still."""
    name = "a second Claude tests Saturday's jobs (Madhav's yes of 22 Dec, 565)"
    cards = {"tasks": [{"name": name, "duties": [{"date": "2026-12-25", "do": "test", "flags": [565]}, {"do": "test", "flags": [566]}]}, {"name": "daily review", "duties": []}]}
    job = _r(565, held={**ME, "who": name, "session": ""}, updated=NOW - 24 * H, due="2026-12-24")
    assert P.stands([job], {}, NOW, cards) == [] and len(P.stands([job], {}, NOW)) == 1
    assert len(P.stands([job], {}, NOW + 72 * H, cards)) == 1, "its day has passed and the job is still open"
    assert len(P.stands([{**job, "flag": 550}], {}, NOW, cards)) == 1, "the task's day is for 565 only"
    assert len(P.stands([{**job, "flag": 566}], {}, NOW, cards)) == 1, "a duty without a day waits for nothing"
    assert len(P.stands([_r(565, held=ME, updated=NOW - 24 * H, due="2026-12-24")], {}, NOW, cards)) == 1, "another chat holds it"


def test_a_job_in_two_hands_is_named_558():
    cards = {"tasks": [{"name": "the build of 22 Dec", "duties": [{"do": "build", "date": "2026-12-23", "flags": [558, 551]}, {"do": "land", "date": "2026-12-26", "flags": [558]}]},
                       {"name": "readiness run", "duties": [{"do": "build", "date": "2026-12-22", "flags": [558]}]}]}
    rows = [_r(558, held={**ME, "who": "Ananta project brief edits"}), _r(551, held={**ME, "who": "the build of 22 Dec"})]
    assert P.two_hands(rows, cards, TODAY) == ["flag 558 is with Ananta project brief edits, and the scheduled task 'the build of 22 Dec' is set to build it on 2026-12-23"]
    assert P.two_hands([_r(558)], cards, TODAY) == [] and P.two_hands([{**rows[0], "status": "DONE"}], cards, TODAY) == []


def test_work_that_no_item_names_is_named_564():
    piece = {"name": "app-says-1226", "folder": "ananta-agent-research-says", "files": {"a", "b"}, "saved": True, "live": False, "at": NOW, "side": "app"}
    out = P.left_work([_r(1, note="branch app-says-122 waits")], [piece])
    assert len(out) == 1 and "app-says-1226 holds 2 changed file(s) that are not in yet" in out[0]
    assert P.left_work([_r(564, note="Built on branch app-says-1226, lands Sat 26.")], [piece]) == []
    assert P.left_work([_r(564, held={**ME, "where": "ananta-agent-research-says"})], [piece]) == []
    assert P.left_work([_r(564, note="app-says-1226", status="DONE")], [piece]) != [], "a closed item brings nothing in"
    assert P.left_work([], [{**piece, "live": True}]) == [], "the live path is every item's"


def test_a_line_that_says_something_is_left_names_its_flag():
    """The trap of 18 Dec stood on a run note for five days and on no list."""
    trap = "4. Never read the open list from a checkout that holds unlanded change-book lines: it closes their items."
    page = {"prelive/run_2026-12-18.md": f"# Readiness run\n\n{trap}\n- T3, T4 and T5 were not run again (flag 515).\n- Open list: 0 things need your yes, 42 are work to do.\n"
                                         "## Still to build before the live day\n- The credit watch is recommended for the morning page.\n- Fixed: the note was not checked.\n"}
    out = P.left_on_pages(page)
    assert len(out) == 2 and out[0].startswith("prelive/run_2026-12-18.md:3 says that something is left") and "credit watch" in out[1]
    assert P.left_on_pages({}) == []


def test_the_pages_of_the_week_are_read_on_sundays(tmp_path, monkeypatch):
    monkeypatch.setattr(P, "REG", tmp_path)
    for n in ("reviews/2026-12-23.md", "reviews/2026-12-10.md", "prelive/run_2026-12-22.md", "prelive/golive_plan.md"):
        (tmp_path / n).parent.mkdir(exist_ok=True)
        (tmp_path / n).write_text("x")
    assert set(P._pages_of_the_week(dt.date(2026, 12, 27))) == {"reviews/2026-12-23.md", "prelive/run_2026-12-22.md"}
    assert P._pages_of_the_week(dt.date(2026, 12, 23)) == {}


# ------------------------------------------------------------------------------------------------- an old copy, a cut sentence, a blind check
def test_the_live_code_s_old_copy_of_shared_code_is_named():
    behind = [("india/dayplan.py", NOW - 25 * 24 * H), ("india/desk.py", NOW - 5 * H)]
    assert P.old_copies(behind, NOW) == ["the live order code, and so every rehearsal night, runs 1 shared file(s) in an older version for more than 2 days: dayplan.py"]
    assert P.old_copies(behind[1:], NOW) == [] and P.old_copies([], NOW) == []


def test_a_sentence_cut_in_two_on_a_page_is_said_566():
    out = P.cut_sentences({"read": 4394, "cut": [["nifty", "Closed at 25,459.95 on Wed 23 Dec (-0.0%"]], "lost": []})
    assert out == ['a sentence on the page nifty is cut in two: "Closed at 25,459.95 on Wed 23 Dec (-0.0%"']
    assert P.cut_sentences({"read": 4394, "cut": [], "lost": []}) == []
    assert "could not be read" in P.cut_sentences(None)[0] and "could not be read" in P.cut_sentences({"read": 0})[0]
    assert "home (KeyError)" in P.cut_sentences({"read": 9, "cut": [], "lost": ["home (KeyError)"]})[0]


def test_a_check_that_has_not_run_is_said():
    limits = {"~/ananta_data/selfcheck.json": 3, "manifests/firewall.json": 30}
    assert P.ages(limits, {"~/ananta_data/selfcheck.json": NOW - 5 * H, "manifests/firewall.json": NOW - H}, NOW) == ["~/ananta_data/selfcheck.json is 5 hours old (its limit is 3)"]
    assert set(limits) <= set(BOOK["ages_hours"]) and "~/code/ananta-agent-research/docs/repair_shop/factmap/latest.json" in BOOK["ages_hours"]


def test_the_official_close_arriving_is_no_later_correction_557():
    """22 Dec 2026: the hunt said that the note for Tue 22 Dec had Monday's close wrong. The note was right; the hunt read the arrival of the official close as a
    correction. Its past case, with the record as it stood (the mark was_last_trade is written by no code any more, so it is not what decides)."""
    view = {"session": "2026-12-22", "built_at": "2026-12-22T03:00:09+00:00", "overnight": {"india": {"Nifty": {"date": "2026-12-21", "close": 25562.55}}}}
    came = {"index": "NIFTY 50", "date": "2026-12-21", "was": 25553.70, "now": 25562.55, "seen_at": "2026-12-22T12:20:05+00:00"}
    watch = {"closes": {"NIFTY 50": {"2026-12-21": 25562.55}}, "changes": [came]}
    assert P.note_closes(view, watch, []) == [], "nobody corrected an official close, says its owner"
    corrected = {**came, "was": 25562.55, "now": 25570.0}
    after = {"closes": {"NIFTY 50": {"2026-12-21": 25570.0}}, "changes": [came, corrected]}
    assert P.note_closes(view, after, [corrected]) == [], "a close corrected after the note went out was right when it was written"
    wrong = {**view, "overnight": {"india": {"Nifty": {"date": "2026-12-21", "close": 25553.70}}}}
    assert "gave the Nifty at 25,553.70" in P.note_closes(wrong, watch, [])[0] and "the official close is 25,562.55" in P.note_closes(wrong, watch, [])[0]


def test_the_corrections_come_from_their_one_owner(monkeypatch):
    import inspect
    assert "note_closes(view, watch, _corrections())" in inspect.getsource(P.look) and "t.close_changes(" in inspect.getsource(P._corrections)
    monkeypatch.setattr(P.subprocess, "run", lambda *a, **k: type("R", (), {"stdout": "", "stderr": "Traceback\nKeyError: 'x'"}))
    with pytest.raises(RuntimeError, match="could not be read: KeyError"):
        P._corrections()


# ------------------------------------------------------------------------------------------------- the book, and the repeats
def test_every_kind_has_its_cases_its_hunt_and_its_question():
    # 25 Dec 2026: P15 came on 24 Dec and this line still wanted fourteen, red on records since; the book's kinds are counted from the book
    ids = [p["id"] for p in BOOK["patterns"]]
    assert len(ids) >= 15 and ids == [f"P{i}" for i in range(1, len(ids) + 1)]
    for p in BOOK["patterns"]:
        assert p["cases"] and p["hunt"] and p["plain"] and p["ask"].rstrip(")").endswith(("?", ".", "look", "itself")), p["id"]
        assert len(p["cases"]) == len(set(p["cases"])), p["id"]
        if p["id"] not in ("P12", "P14"):                                             # the look itself asks these two, every time
            assert p["fits"] and p["last"] and 0 < p["weight"] <= 2, p["id"]
    assert {k.split(":")[0] for k in BOOK["known"]} <= {p["id"] for p in BOOK["patterns"]}
    assert "when was it born" in BOOK["second_time"] and "ends the same day in one of four places" in BOOK["nothing_found_is_left"]


def test_a_kind_met_twice_in_two_weeks_is_counted_from_the_list():
    rows = [_r(555, mistake="P8", opened=NOW - 2 * 24 * H, status="DONE"), _r(566, mistake="P8"), _r(562, mistake="P11"), _r(560, mistake="none"), _r(561, mistake="none"),
            _r(482, mistake="P8", opened=NOW - 20 * 24 * H)]
    assert P.met_again(rows, NOW) == ["P8 2 times (flags 555, 566)"]


def test_every_new_hunt_is_run_in_the_morning():
    src = (ROOT / "scripts/pattern_check.py").read_text()
    look = src[src.index("def look("):src.index("def main(")]
    for f in ("alarms(", "went_in(", "stands(", "two_hands(", "left_work(", "left_on_pages(", "old_copies(", "cut_sentences(", "commit_check.installed()", "met_again("):
        assert f in look, f"{f} is built and nobody runs it (P2)"
    assert 'stands(said["rows"], work, now, cards' in look and 'two_hands(said["rows"], cards, here)' in look, "both read the tasks' cards (565)"
    assert "'before'" in P.CUT, "a page that quotes the old, cut sentence of a repair is no fault"


@pytest.mark.parametrize("name", ["held", "mistake", "due", "opened", "whole"])
def test_the_hunt_reads_the_fields_its_checks_need(name):
    assert f"'{name}':" in P.SAID and callable(L.hand) and callable(commit_check.installed)
