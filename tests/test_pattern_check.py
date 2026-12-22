"""The morning hunt for the kinds of mistake that came back (Madhav, 20 Dec 2026). Each hunt is shown its own past case, and the clean state."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import pattern_check as P  # noqa: E402

SAID = {"rows": [], "answers": [], "shown": 5, "held": 5, "read": "prelive/liveready_read_2026-12-20.md", "claude_tests": ["T2"], "ananta_tests": ["T2"]}


def _r(flag, status="PLANNED", line="", note="", closed_by="commit", updated=100):
    return {"flag": flag, "status": status, "kind": "WORK", "line": line, "text": "", "note": note, "closed_by": closed_by, "updated": updated}


def test_p1_a_go_live_day_written_by_hand_in_what_ananta_says():
    bad = {"a.py": 'X = "There is no live date yet: first live money is aimed at early January."'}
    assert len(P.hand_written_days(bad)) == 1
    ok = {"a.py": '"""The live-ready read moved to 20 Dec."""\ndef f():\n    """going live on 12 Jan"""\n    # live day 12 Jan\n    return "the go-live decision is yours"'}
    assert P.hand_written_days(ok) == [], "the record in docstrings and comments is not speech"


def test_p1_claude_and_ananta_speak_with_one_voice():
    reads = ["golive_read_2026-12-04.md", "liveready_read_2026-12-20.md", "exam_read_2026-12-30.md"]
    assert P.one_voice(SAID, reads) == []
    assert "newest is liveready_read" in P.one_voice({**SAID, "read": "prelive/golive_read_2026-12-04.md"}, reads)[0]
    assert "T14" in P.one_voice({**SAID, "claude_tests": ["T14", "T2"]}, reads)[0]


def test_p1_the_morning_note_and_the_options_line_give_one_close_528():
    view = {"session": "2026-12-21", "overnight": {"india": {"Nifty": {"date": "2026-12-18", "close": 25808.10}}}}
    sp1 = {"overnight": {"NIFTY": {"prev_date": "2026-12-18", "prev_close": 25728.55}}}
    assert "25,808.10" in P.closes(view, sp1)[0] and "25,728.55" in P.closes(view, sp1)[0], "21 Dec's own case"
    view["overnight"]["india"]["Nifty"]["close"] = 25728.55
    assert P.closes(view, sp1) == []
    assert P.closes(None, sp1) == [] and P.closes(view, None) == []
    assert P.closes(view, {"overnight": {"NIFTY": {"prev_date": "2026-12-17", "prev_close": 1.0}}}) == [], "another day is not compared"


def test_p5_a_red_change_book_test_on_the_app_is_said():
    """21 Dec 2026: three change-book lines of 20 Dec over the 600-character limit kept test_changebook red on jarvis-4."""
    assert P.red_book(0, "3 passed") == [] and P.red_book(None, "") == []
    out = "F..\n1 failed, 2 passed in 0.3s"
    assert "1 failed" in P.red_book(1, out)[0]
    assert P.red_book(2, "could not run: TimeoutExpired"), "a test that cannot run is never a pass"


def test_p2_a_step_with_only_a_rehearsal_behind_it_is_not_connected():
    files = {"india/orders.py": "orders.enter(1)", "scripts/rehearsal_30.py": "orders.watch(1)", "india/live/runner.py": "orders.enter(1)"}
    assert P.callers(files, ["enter", "watch"]) == ["watch"]


def test_p2_an_exit_left_resting_is_a_step_nobody_runs_520():
    """21 Dec 2026 (flag 520, its past case): the exit was sent and nothing lowered it until it sold. The book's live steps name the loop
    that does, the restart's settling and the backstop's delete, so a runner that stops calling one of them is caught the next morning."""
    book = json.loads((ROOT / "india/registrations/patterns_v1.json").read_text())
    assert {"exit_until_filled", "settle", "delete_backstop"} <= set(book["live_steps"])
    runner_before = {"india/live/runner.py": "orders.enter(1)\norders.watch(1)\norders.exit_now(1)"}
    assert P.callers(runner_before, ["exit_until_filled", "settle"]) == ["exit_until_filled", "settle"]
    runner_now = {"india/live/runner.py": "orders.exit_until_filled(1)\norders.settle(1)"}
    assert P.callers(runner_now, ["exit_until_filled", "settle"]) == []


def test_p2_the_money_stops_come_before_the_first_order():
    good = "## Part 7. The join\n6. `ENFORCE` on.\n7. `LIVE_ORDERS` on.\n## Part 8\n"
    assert P.join_order(good) == []
    assert P.join_order("## Part 7. The join\n6. `LIVE_ORDERS` on.\n7. stocks, `ENFORCE` on.\n")
    assert P.join_order("## Part 7. The join\n6. `LIVE_ORDERS` on for options only\n7. the survival rules on enforce\n"), "20 Dec's own page"
    assert P.join_order((ROOT / "india/registrations/live_path_design_v1.md").read_text()) == []


def test_p3_the_storms_are_driven_again_when_the_live_path_changes():
    assert P.storms(None, "abc1234") and P.storms({"commit": "abc1234", "failed": ["asleep"]}, "abc1234ff")
    assert P.storms({"commit": "old1234", "counted": "strict"}, "abc1234ff")
    assert P.storms({"commit": "abc1234", "counted": "strict"}, "abc1234ff") == []


def test_p3_a_storm_drive_counted_softly_is_said():
    """22 Dec 2026 (flag 556), its past case: the drive of 21 Dec (e999f626) wrote no 'counted' and its check read
    `if diffs and not pages`, so 31 nights with a lot left without a stop passed because Madhav had been paged."""
    soft_21dec = "    if diffs and not pages:\n        bad += [f'the record differs from Zerodha and nobody was told: {d}' for d in diffs]\n"
    strict = "    naked = reconcile.unguarded(led, pos, gtts, book)\n    bad += [f'the record differs: {d}' for d in diffs]\n"
    assert P.storms({"commit": "abc1234"}, "abc1234ff"), "a record that does not say it was counted strictly"
    assert P.storms({"commit": "abc1234", "counted": "strict"}, "abc1234ff", soft_21dec), "the soft check of 21 Dec"
    assert P.storms({"commit": "abc1234", "counted": "strict"}, "abc1234ff", strict) == []


def test_p1_a_toronto_clock_fixed_at_one_offset_is_said():
    """22 Dec 2026 (flag 559), its past case: jarvis/india/views.py line 23, so every India page time was an hour late from 1 Nov."""
    views_22dec = "IST = dt.timezone(dt.timedelta(hours=5, minutes=30))\nTOR = dt.timezone(dt.timedelta(hours=-4))\n"
    got = P.fixed_clocks({"jarvis/india/views.py": views_22dec, "jarvis/india/ok.py": 'TOR = ZoneInfo("America/Toronto")\n'})
    assert len(got) == 1 and got[0].startswith("jarvis/india/views.py fixes Toronto's clock")
    assert P.fixed_clocks({"a.py": "IST = dt.timezone(dt.timedelta(hours=5, minutes=30))"}) == []


def test_p4_an_old_file_is_said():
    assert P.ages({"a": 30, "b": 30, "c": 30}, {"a": 0.0, "b": 100 * 3600.0, "c": None}, 100 * 3600.0) == ["a is 100 hours old (its limit is 30)", "c is missing"]


def test_p5_closed_without_proof():
    rows = [_r(511, "DONE", "Shall I correct the steps?"), _r(448, "DONE", "Your step: add it."), _r(7, "DONE", closed_by=""), _r(8, "DONE", closed_by="", updated=1)]
    got = P.proofs(rows, [[90, "ask:592", "done"], [90, "ask:529", "done"]], since=50)
    assert len(got) == 2 and "flag 511" in got[0] and "flag 7 " in got[1]


def test_p5_a_failing_test_needs_an_open_item():
    assert P.failing_tests(["T3", "T13"], [_r(515, note="T13 again"), _r(9, "DONE", note="T3")]) == ["pre-live test T3 reads FAIL and no open item names it"]


def test_p6_nothing_is_cut_or_written_over_in_silence():
    assert P.dropped(SAID) == []
    assert "shown 50 of 68" in P.dropped({**SAID, "shown": 50, "held": 68})[0]
    cut = {**SAID, "lost": {"golive_checklist": ["plan", "latest_read"], "overview": []}}
    assert P.dropped(cut, {"golive_checklist": ["plan"]}) == ["Claude's 'golive_checklist' loses latest_read at its size limit"]
    ans = [[1, "item:290", "first"]]
    assert P.dropped({**SAID, "answers": ans, "rows": [_r(209, note="20 Dec: no gap since 26 Nov.")]}), "20 Dec, 08:44: his 'do this first' was written over"
    assert P.dropped({**SAID, "answers": ans, "rows": [_r(209, note="Do this first: you asked for it in the app.")]}) == []


def test_p6_a_rehearsal_night_that_died_is_named(tmp_path):
    """22 Dec 2026 (flag 522): the nightly job returns at once (--detach), so a night killed in the middle was seen by nobody."""
    import fcntl
    night = tmp_path / "2026-12-23"
    night.mkdir()
    (night / "rehearsal.json").write_text(json.dumps({"day": "2026-12-23", "running": True, "started_at": "2026-12-23T03:38:00+00:00"}))
    assert "2026-12-23 died" in P.dead_nights(tmp_path)[0]
    with (night / "rehearsal.lock").open("a") as held:                  # its process still holds the lock: a night still on
        fcntl.flock(held, fcntl.LOCK_EX | fcntl.LOCK_NB)
        assert P.dead_nights(tmp_path) == []
    (night / "rehearsal.json").write_text(json.dumps({"day": "2026-12-23", "running": False}))
    assert P.dead_nights(tmp_path) == []
    (night / "rehearsal.json").write_text("{half")
    assert "cannot be read" in P.dead_nights(tmp_path)[0]
    assert P.dead_nights(tmp_path / "none yet") == []


def test_a_known_thing_turns_into_a_finding_when_its_item_is_closed():
    found = {"P2:steps": ["no job runs x"]}
    assert P.sort_out(found, {"P2:steps": 510}, {510}) == ([], ["P2 no job runs x (flag 510)"])
    new, old = P.sort_out(found, {"P2:steps": 510}, set())
    assert old == [] and "flag 510 is closed, and it is still so" in new[0]


def test_the_book_is_whole():
    b = json.loads((ROOT / "india/registrations/patterns_v1.json").read_text())
    assert [p["id"] for p in b["patterns"]] == ["P1", "P2", "P3", "P4", "P5", "P6", "P7"]
    assert all(p["cases"] and p["hunt"] and p["plain"] for p in b["patterns"])
    assert {k.split(":")[0] for k in b["known"]} <= {p["id"] for p in b["patterns"]}


def test_p7_only_one_phone_rings():
    assert P.too_many({"ts": "2026-12-20T18:00", "phones": 1}, 1) == []
    assert "3 phones" in P.too_many(None, 3)[0] and "no phone" in P.too_many(None, 0)[0]
    assert "went to 3 phones" in P.too_many({"ts": "2026-12-21T09:00", "phones": 3}, 1)[0]
    assert P.too_many({"ts": "2026-12-20T15:06", "phones": 3}, 1) == [], "before the fix is history"
