"""The morning hunt for the kinds of mistake that came back (Madhav, 20 Dec 2026). Each hunt is shown its own past case, and the clean state."""
import datetime as dt
import json
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import pattern_check as P  # noqa: E402

TOR = ZoneInfo("America/Toronto")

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


def test_p4_the_holiday_list_is_read_with_the_records_own_python(monkeypatch, tmp_path):
    """22 Dec 2026: started with the system python3 (no pandas), the hunt read the holiday list as empty and said so every morning."""
    import datetime as dt
    seen = []

    class _Out:
        stdout = "SHUT2026-12-25 2027-01-26"
    monkeypatch.setattr(P.subprocess, "run", lambda args, **kw: seen.append(args) or _Out())
    lake = tmp_path / "lake_python"
    lake.write_text("")
    monkeypatch.setattr(P, "LAKE_PY", lake)
    assert P._shut() == {dt.date(2026, 12, 25), dt.date(2027, 1, 26)} and seen[-1][0] == str(lake)
    monkeypatch.setattr(P, "LAKE_PY", tmp_path / "no_venv_here")
    P._shut()
    assert seen[-1][0] == sys.executable                                  # no venv on this machine: the python it was started with
    assert P.LAKE_PY.name == "no_venv_here" and "lake" in str(Path.home() / "ananta_venvs" / "lake" / "bin" / "python")


def test_a_known_thing_turns_into_a_finding_when_its_item_is_closed():
    found = {"P2:steps": ["no job runs x"]}
    assert P.sort_out(found, {"P2:steps": 510}, {510}) == ([], ["P2 no job runs x (flag 510)"])
    new, old = P.sort_out(found, {"P2:steps": 510}, set())
    assert old == [] and "flag 510 is closed, and it is still so" in new[0]


def test_the_book_is_whole():
    b = json.loads((ROOT / "india/registrations/patterns_v1.json").read_text())
    assert [p["id"] for p in b["patterns"]] == [f"P{i}" for i in range(1, 16)], "the seven of 20 Dec, the seven of 23 Dec (557), and the one of 24 Dec (593)"
    assert all(p["cases"] and p["hunt"] and p["plain"] for p in b["patterns"])
    assert {k.split(":")[0] for k in b["known"]} <= {p["id"] for p in b["patterns"]}


def test_p7_only_one_phone_rings():
    assert P.too_many({"ts": "2026-12-20T18:00", "phones": 1}, 1) == []
    assert "3 phones" in P.too_many(None, 3)[0] and "no phone" in P.too_many(None, 0)[0]
    assert "went to 3 phones" in P.too_many({"ts": "2026-12-21T09:00", "phones": 3}, 1)[0]
    assert P.too_many({"ts": "2026-12-20T15:06", "phones": 3}, 1) == [], "before the fix is history"


THREE = ("NIFTY 50", "NIFTY BANK", "INDIA VIX")


def _watch(days, official):
    """The record india.technicals keeps: the days with a close on file, and when each day's official close was first on file, per index."""
    return {"closes": {n: {d: 1.0 for d in days} for n in THREE}, "official": {n: dict(official.get(n, official.get("all", {}))) for n in THREE}}


def test_p4_a_close_that_was_not_official_by_the_note_is_said_550():
    """The past case: from 3 Nov to 21 Dec Zerodha was asked once a day, at 15:50 IST, and the note gave the day's last trade."""
    days = ["2026-12-21", "2026-12-22"]
    wed = dt.datetime(2026, 12, 23, 8, 40, tzinfo=TOR).timestamp()
    used = ": the scores, the stock book and the note used the day's last trade"
    assert P.read_again(_watch(days, {}), wed) == ["the official close of Tue 22 Dec was not on file in time for the Nifty, Bank Nifty, the fear gauge" + used]
    evening = {"2026-12-22": "2026-12-23T01:26:40+00:00"}                       # 20:26 Toronto on Tuesday
    assert P.read_again(_watch(days, {"all": evening}), wed) == []
    # the breaker's C3: the sign-in died after the Nifty, and the check looked at the Nifty alone
    assert P.read_again(_watch(days, {"NIFTY 50": evening}), wed) == ["the official close of Tue 22 Dec was not on file in time for Bank Nifty, the fear gauge" + used]
    # it came late: only those who had used the last trade by then are named (the breaker's C20: the note's own door at 08:30 in India had brought it)
    for at, who in (("01:42:30", None), ("01:46:00", "the scores"), ("02:00:40", "the scores"), ("02:20:00", "the scores"), ("02:40:00", "the scores and the stock book"), ("03:00:30", "the scores and the stock book"),
                    ("03:05:00", "the scores, the stock book and the note")):
        got = P.read_again(_watch(days, {"all": {"2026-12-22": f"2026-12-23T{at}+00:00"}}), wed)
        assert got == ([] if who is None else ["the official close of Tue 22 Dec was not on file in time for the Nifty, Bank Nifty, the fear gauge: " + who + " used the day's last trade"]), at


def test_p4_the_day_that_is_not_due_yet_and_the_quiet_days_say_nothing_550():
    evening = {"2026-12-22": "2026-12-23T01:26:40+00:00", "2026-12-24": "2026-12-25T01:26:40+00:00"}
    tue = dt.datetime(2026, 12, 22, 21, 0, tzinfo=TOR).timestamp()              # Tuesday evening: 07:30 on Wednesday in India, the note has not gone yet
    assert P.read_again(_watch(["2026-12-22"], {}), tue) == []
    sun = dt.datetime(2026, 12, 27, 8, 40, tzinfo=TOR).timestamp()              # after Christmas and into the weekend: Thursday is the last day due
    assert P.read_again(_watch(["2026-12-22", "2026-12-24"], {"all": evening}), sun) == []
    summer = dt.datetime(2027, 3, 16, 8, 40, tzinfo=TOR).timestamp()            # Toronto's summer time: 21:25 there is 06:55 in India
    assert P.read_again(_watch(["2027-03-15"], {"all": {"2027-03-15": "2027-03-16T01:26:00+00:00"}}), summer) == []
    assert P.read_again({}, tue) == P.read_again(None, tue) == ["no day with an index close is on file"]


def test_p4_a_session_with_no_close_on_file_at_all_is_said_550():
    """The breaker's C10: the 05:20 reading had failed, the newest close on file was Monday's official one, and the check had nothing to say."""
    wed = dt.datetime(2026, 12, 23, 8, 40, tzinfo=TOR).timestamp()
    mon = _watch(["2026-12-18", "2026-12-21"], {"all": {"2026-12-21": "2026-12-22T01:26:40+00:00"}})
    shut = {dt.date(2026, 12, 25)}
    assert P.read_again(mon, wed, shut) == ["no close of Tue 22 Dec is on file, though it was a session: the scores, the stock book and the note went back to Mon 21 Dec"]
    assert P.read_again(mon, wed) == []                                         # without the exchange's calendar this cannot be known
    xmas = _watch(["2026-12-24"], {"all": {"2026-12-24": "2026-12-25T01:26:40+00:00"}})
    for day in (25, 26, 27, 28):
        assert P.read_again(xmas, dt.datetime(2026, 12, day, 8, 40, tzinfo=TOR).timestamp(), shut) == [], day


def test_p1_a_word_on_the_page_that_the_facts_do_not_say_551():
    """The past case: "A good day leaves the paper account higher; a bad day nears the 5% loss stop." stood in the note and in no fact."""
    own = "Sir, this is Wednesday 23 Dec before the open.\nThe view\nNifty is up."
    ok = {"session": "2026-12-23", "words": own, "own": own, "wrong": []}
    assert P.own_words(ok) == []
    made_up = {**ok, "words": own + " A good day leaves the paper account higher."}
    assert P.own_words(made_up)[0].startswith("the morning note for 2026-12-23 is not word for word what its facts say; the first difference: \"Nifty is up. A good day")
    assert P.own_words({**ok, "words": ""}) == ["the morning note for 2026-12-23 is empty"]
    assert P.own_words({**ok, "words": "The view\nNifty is", "wrong": ["the note ends in the middle of a sentence"]})[0].endswith("the note ends in the middle of a sentence")
    assert P.own_words({**ok, "session": "2026-12-22", "words": "the model's last note"}) == []                  # written before the change
    assert "could not be read" in P.own_words({"error": "KeyError"})[0] and "could not be read" in P.own_words(None)[0]
    # the breaker's N9: the check runs after India has opened, and composed the note's first line for that hour: a false alarm every day
    assert "late=True" in P.SAID and P.SAID.index("mv.note_by_code(f))") < P.SAID.index("late=True")
    again = own.replace(" before the open", ", written after the open")
    both = {**ok, "own": [own, again]}
    assert P.own_words(both) == P.own_words({**both, "words": again}) == []
    # and a real difference is named, not the first line's hour
    assert P.own_words({**both, "words": again + " A good day leaves the paper account higher."})[0].endswith('the first difference: "Nifty is up. A good day leaves the paper account higher."')
    assert P.own_words({**both, "words": own.replace("up", "down")})[0].endswith('the first difference: "Nifty is down."')


def test_the_exchange_s_holidays_are_read_for_the_hunt(tmp_path, monkeypatch):
    """The breaker's C10 needs the calendar: the hunt reads it the way every job does, and says nothing about a missing session when it can't."""
    (tmp_path / "manifests").mkdir()
    monkeypatch.setenv("INDIA_DATA_DIR", str(tmp_path))
    assert P._shut() == set()
    (tmp_path / "manifests/nse_holidays.json").write_text(json.dumps({"CM": [{"tradingDate": "25-Dec-2026"}, {"tradingDate": "24-Nov-2026"}]}))
    assert {dt.date(2026, 12, 25), dt.date(2026, 11, 24)} <= P._shut()
    import inspect
    assert "now, _shut())" in inspect.getsource(P.look)


def test_p1_a_close_the_note_gave_as_final_is_the_official_one_550():
    """The breaker's C16: after a late sign-in the note said "The fear gauge is at 13.33", with no mark; the official close was 13.38, and no hunt saw it."""
    closes = {"NIFTY 50": {"2026-12-22": 25465.20}, "NIFTY BANK": {"2026-12-22": 62739.00}, "INDIA VIX": {"2026-12-22": 13.38}}
    good = {"Nifty": {"date": "2026-12-22", "close": 25465.20, "provisional": False}, "Bank Nifty": {"date": "2026-12-22", "close": 62739.0, "provisional": False},
            "fear gauge": {"date": "2026-12-22", "close": 13.38, "provisional": False}}
    view = {"session": "2026-12-23", "built_at": "2026-12-23T03:00:10+00:00", "overnight": {"india": good}}
    watch = {"closes": closes, "changes": []}
    assert P.note_closes(view, watch) == []
    bad = {**view, "overnight": {"india": {**good, "fear gauge": {"date": "2026-12-22", "close": 13.33, "provisional": False}}}}
    assert P.note_closes(bad, watch) == ["the morning note for 2026-12-23 gave the fear gauge at 13.33 as Tue 22 Dec's close; the official close is 13.38"]
    bad["overnight"]["india"]["fear gauge"]["provisional"] = True               # said as the day's last trade: honest
    assert P.note_closes(bad, watch) == []
    # Zerodha corrected the close after the note had gone out: the note was right when it was written
    later = {"closes": {**closes, "NIFTY 50": {"2026-12-22": 25470.0}},
             "changes": [{"index": "NIFTY 50", "date": "2026-12-22", "was": 25465.20, "now": 25470.0, "seen_at": "2026-12-23T10:21:00+00:00"}]}
    assert P.note_closes(view, later) == []
    early = {**later, "changes": [{**later["changes"][0], "seen_at": "2026-12-23T01:26:00+00:00"}]}
    assert P.note_closes(view, early)[0].startswith("the morning note for 2026-12-23 gave the Nifty at 25,465.20 as Tue 22 Dec's close; the official close is 25,470.00")
    old = {**view, "overnight": {"india": {"Nifty": {"date": "2026-11-02", "close": 1.0, "provisional": False}, "Bank Nifty": {}}}}
    assert P.note_closes(old, watch) == P.note_closes(None, watch) == P.note_closes(view, None) == []


def test_p4_a_holiday_list_that_cannot_be_read_is_said_550():
    wed = dt.datetime(2026, 12, 23, 8, 40, tzinfo=TOR).timestamp()
    fine = _watch(["2026-12-21", "2026-12-22"], {"all": {"2026-12-22": "2026-12-23T01:26:40+00:00"}})
    assert P.read_again(fine, wed, set()) == ["the exchange's holiday list could not be read, so a session with no close on file would not be seen"]
    assert P.read_again(fine, wed) == P.read_again(fine, wed, {dt.date(2026, 12, 25)}) == []


def test_every_hunt_is_run_in_the_morning():
    """Found on 22 Dec by taking the two new hunts out of look(): nothing turned red, so a hunt could be lost and nobody would know."""
    import inspect
    import re
    src = inspect.getsource(P.look)
    hunts = [n for n, f in vars(P).items() if inspect.isfunction(f) and f.__module__ == P.__name__ and re.match(r"P\d", f.__doc__ or "")]
    assert len(hunts) > 15 and {"own_words", "read_again", "closes", "gaps"} <= set(hunts)
    assert [n for n in hunts if not re.search(rf"\b{n}\(", src)] == []
    keys = set(re.findall(r'"(P\d:\w+)"', src + inspect.getsource(P.account)))
    book = json.loads((ROOT / "india/registrations/patterns_v1.json").read_text())
    assert set(book["known"]) <= keys, set(book["known"]) - keys                          # a hunt an open item stands for exists


def test_p3_a_rehearsal_backstop_at_the_price_floor_is_named_572(tmp_path):
    """23 Dec 2026 (flag 572): the first rehearsal night put the only stop of a Rs 514.55 call at 0.05; every check counted it a stop."""
    night = tmp_path / "2026-12-24"
    (night / "live_india" / "live").mkdir(parents=True)
    (night / "rehearsal.json").write_text(json.dumps({"day": "2026-12-24", "running": True, "started_at": "2026-12-24T03:38:03+00:00"}))
    cond = json.dumps({"exchange": "NFO", "tradingsymbol": "BANKNIFTY26DEC62600CE", "trigger_values": [0.05], "last_price": 514.55})
    row = {"step": "before", "what": "gtt", "method": "POST", "path": "/gtt/triggers", "data": {"type": "single", "condition": cond}}
    led = night / "live_india" / "live" / "orders.jsonl"
    led.write_text(json.dumps(row) + "\n")
    found = P.floor_stops(tmp_path, "2026-12-23T20:00:00+00:00")
    assert len(found) == 1 and "2026-12-24" in found[0] and "0.05" in found[0]
    assert P.floor_stops(tmp_path, "2026-12-24T05:00:00+00:00") == []          # a night on older code is history
    real = json.dumps({"exchange": "NFO", "tradingsymbol": "BANKNIFTY26DEC62600CE", "trigger_values": [62.95], "last_price": 514.55})
    led.write_text(json.dumps({**row, "data": {"condition": real}}) + "\n")
    assert P.floor_stops(tmp_path, None) == []
    cheap = json.dumps({"exchange": "NFO", "tradingsymbol": "X", "trigger_values": [0.05], "last_price": 0.10})
    led.write_text(json.dumps({**row, "what": "gtt_again", "data": {"condition": cheap}}) + "\n")
    assert P.floor_stops(tmp_path, None) == []                                  # an option already at its floor: nothing sits under it
    led.write_text("{half\n")
    assert "cannot be read" in P.floor_stops(tmp_path, None)[0]                 # never a pass when the record cannot be read


def test_p3_the_floor_hunt_is_run_every_morning_572():
    import inspect
    assert '"P3:floor": floor_stops(REHEARSAL, _commit_time(LIVE_REF))' in inspect.getsource(P.look)


def test_p10_a_rehearsal_backstop_far_under_the_design_is_named_578(tmp_path):
    """24 Dec 2026 (flag 578): the second rehearsal night put the backstop of a Rs 368.55 put at 7.25, near its value at two stops; the
    floor hunt passed it. The value 1.25 stops away (a share 0.1345 of the decision's price) is the stand-in's here."""
    night = tmp_path / "2026-12-24"
    (night / "live_india" / "live").mkdir(parents=True)
    (night / "rehearsal.json").write_text(json.dumps({"day": "2026-12-24", "running": True, "started_at": "2026-12-24T03:38:05+00:00"}))
    dec = {"date": "2026-12-24", "index": "BANKNIFTY", "point": "D3", "tradingsymbol": "BANKNIFTY26DEC62900PE"}
    cond = json.dumps({"exchange": "NFO", "tradingsymbol": "BANKNIFTY26DEC62900PE", "trigger_values": [7.25], "last_price": 368.55})
    row = {"step": "before", "what": "gtt", "decision": dec, "data": {"type": "single", "condition": cond}}
    led = night / "live_india" / "live" / "orders.jsonl"
    led.write_text(json.dumps(row) + "\n")
    decisions = tmp_path / "decisions.jsonl"
    decisions.write_text(json.dumps({**{k: dec[k] for k in ("date", "index", "point")},
                                     "contracts": {"option": {"tradingsymbol": dec["tradingsymbol"]}}}) + "\n")
    found = P.far_stops(tmp_path, None, decisions, value_at=lambda d: 0.1345)
    assert len(found) == 1 and "7.25" in found[0] and "49.57" in found[0]
    good = json.dumps({"exchange": "NFO", "tradingsymbol": "BANKNIFTY26DEC62900PE", "trigger_values": [49.55], "last_price": 368.55})
    led.write_text(json.dumps({**row, "data": {"condition": good}}) + "\n")
    assert P.far_stops(tmp_path, None, decisions, value_at=lambda d: 0.1345) == []
    assert P.far_stops(tmp_path, "2026-12-24T05:00:00+00:00", decisions, value_at=lambda d: 0.9) == []   # older code is history
    assert "could not be held" in P.far_stops(tmp_path, None, decisions, value_at=lambda d: None)[0]    # never a pass unread
    assert "cannot be read" in P.far_stops(tmp_path, None, tmp_path / "none.jsonl", value_at=lambda d: 0.1)[0]


def test_p10_the_far_hunt_is_run_every_morning_578():
    import inspect
    assert '"P10:far": far_stops(REHEARSAL, _commit_time(LIVE_REF))' in inspect.getsource(P.look)


# ---------------------------------------------------------------- the Mac the night runs on (flag 576)
def test_a_mac_that_may_restart_itself_at_night_is_said_and_an_unread_switch_too():
    """23 Dec 2026: automatic macOS updates on, one waiting that needs a restart; on 30 Sept one had restarted the Mac at 5:04 am Toronto."""
    assert "may restart at night" in P.own_restart("1")[0]
    assert P.own_restart("0") == []
    assert "could not be read" in P.own_restart(None)[0] and "could not be read" in P.own_restart("")[0]


def test_the_switch_is_asked_of_the_system_itself(monkeypatch):
    seen = []

    class Done:
        returncode, stdout = 0, "1\n"
    monkeypatch.setattr(P.subprocess, "run", lambda a, **k: seen.append(a) or Done())
    assert P._auto_updates() == "1" and seen[0][-1] == "AutomaticallyInstallMacOSUpdates"
    Done.returncode = 1
    assert P._auto_updates() is None
    monkeypatch.setattr(P.subprocess, "run", lambda a, **k: (_ for _ in ()).throw(OSError("no such command")))
    assert P._auto_updates() is None


def test_p10_an_exam_run_the_key_was_never_tested_on_is_named_552(tmp_path):
    """24 Dec 2026 (flag 552): four of eight exam fails were the key's; the key is now held to every old answer, and a new run's answers
    are named until they are read and added to the cases."""
    ask = tmp_path / "ask"
    ask.mkdir()
    for t in (1797714464, 1798300000):
        (ask / f"exam-{t}-1.jsonl").write_text(json.dumps({"role": "user", "text": "q"}) + "\n" +
                                                json.dumps({"role": "assistant", "answer": "a"}) + "\n")
    cases = tmp_path / "cases.json"
    cases.write_text(json.dumps({"cases": [{"t": 1797714464, "id": "u_dec"}]}))
    found = P.key_unread(cases, ask)
    assert len(found) == 1 and "exam_key_cases.py add" in found[0]
    cases.write_text(json.dumps({"cases": [{"t": 1797714464, "id": "u_dec"}, {"t": 1798300000, "id": "u_dec"}]}))
    assert P.key_unread(cases, ask) == []
    cases.write_text("{half")
    assert len(P.key_unread(cases, ask)) == 2                                     # never a pass when the cases cannot be read


def test_p10_every_saved_exam_run_is_in_the_cases_today_552():
    assert P.key_unread() == []
    import inspect
    assert '"P10:key": key_unread()' in inspect.getsource(P.look)


OLD_PAGE = """# The lock book
One page for every lock. A lock that is not on this page does not exist.
## Strict locks
| Lock | What it protects | What it does not stop | Who opens it |
|---|---|---|---|
| No real money before 60 paper sessions have passed their test | Real money | Any work on paper | Madhav |
| No early looks at the crypto measuring books' results | The crypto forward test | Counting their trades | Ends by itself on 15 Dec 2026 |
## Test locks
| Lock | Where it is kept | What it protects | What it does not stop | Ends |
|---|---|---|---|---|
| The crypto lock (10 pins) | crypto_lock.json | The crypto rules | Repairs | 14 Dec 2026 |
| The India lock (13 pins) | india_lock.json | India's paper rules | Repairs | The options line: 25 Nov 2026. The rest: about the end of January 2027 |
| The managed book's rules for 60 sessions | the India lock | The portfolio test | Repairs | About the end of January 2027 |
## No longer locks (dropped on 13 Nov 2026)
- India's feature freeze to 23 Nov 2026.
"""
DECIDED = "### Decisions of 26-29 Nov\n\n### Decision of 4 Dec: crypto frozen\n\n### Decisions of 23 Dec: nothing found is left\n"


def test_p15_a_lock_page_that_fell_behind_is_said_593():
    """Its own past case: the page as it stood on 24 Dec, with the ends that had passed and no word on which decisions it had been read against."""
    got = P.old_locks(OLD_PAGE, DECIDED, dt.date(2026, 12, 24))
    assert len(got) == 4 and "up to which day" in got[0]
    assert [x.split('"')[1][:14] for x in got[1:]] == ["No early looks", "The crypto loc", "The India lock"]
    assert P.old_locks(OLD_PAGE, DECIDED, dt.date(2026, 11, 25))[1:] == []                      # the day itself is not past; on 26 Nov the options line's end is
    assert len(P.old_locks(OLD_PAGE, DECIDED, dt.date(2026, 11, 26))) == 2


def test_p15_a_newer_decision_and_an_end_are_said_on_their_day_593():
    page = OLD_PAGE.split("## Strict")[0] + "**Read against the decisions up to 23 Dec 2026.** More words.\n| Lock | Ends |\n|---|---|\n| A freeze | when read, 9 Jan 2027 |\n"
    page += "## No longer locks\n| Lock | Ends |\n|---|---|\n| Long gone | 14 Dec 2026 |\n"                                 # history is not a lock
    assert P.old_locks(page, DECIDED, dt.date(2026, 12, 24)) == [] == P.old_locks(page, DECIDED, dt.date(2027, 1, 9))
    assert "\"A freeze\", whose end was 9 Jan" in P.old_locks(page, DECIDED, dt.date(2027, 1, 10))[0]
    later = DECIDED + "\n### Decision of 24 Dec: a pause after 20 live trades\n"
    assert "decided something on Thu 24 Dec" in P.old_locks(page, later, dt.date(2026, 12, 25))[0]
    assert "decided something on Sat 2 Jan" in P.old_locks(page, later + "### Decisions of 2 Jan\n", dt.date(2027, 1, 3))[0]      # the year turns


def test_p15_a_page_that_cannot_be_read_is_never_a_pass_593():
    assert "could not be read" in P.old_locks(None, DECIDED, dt.date(2026, 12, 24))[0] and "could not be read" in P.old_locks(OLD_PAGE, "", dt.date(2026, 12, 24))[0]
    assert "could not be held" in P.old_locks(OLD_PAGE, "no headings here", dt.date(2026, 12, 24))[0]


def test_p15_the_real_lock_page_is_read_every_morning_593():
    src = (ROOT / "scripts/pattern_check.py").read_text()
    assert '"P15:locks": old_locks(' in src and "docs/knowledge/LOCKS.md" in src
    page = "**Read against the decisions up to 1 Jan 2030.**\n| Lock | Ends |\n|---|---|\n| One | with the test |\n"
    assert P.old_locks(page, (ROOT / "docs/INDIA_LOCK.md").read_text(), dt.date(2026, 12, 24)) == []                                  # its headings are found
    assert "no lock's end was looked at" in P.old_locks(page.replace("Ends", "Until"), DECIDED, dt.date(2026, 12, 24))[0]                 # a table renamed is no pass


def test_the_hunt_asks_zerodha_nothing_in_the_hour_it_refuses_every_read_596():
    """24 Dec 2026: three evening runs of this hunt built India's pages at about 05:30 India time, each asked Zerodha twice and was refused, and Ananta's own check of
    refused reads rang over them. The page reader pauses the prices first, with the app's own window and words."""
    head = P.CUT.split("def walk(")[0]
    assert "LS._in_pause_window(time.time())" in head and "LS._PAUSE['until']" in head and "LS.gift_now" in head
    app = P.APP / "jarvis" / "india" / "livesession.py"
    if app.exists():                                                    # the names it leans on are the app's own
        src = app.read_text()
        assert all(x in src for x in ("def _in_pause_window(", "_PAUSE = {", "PAUSED_WORDS = ", "def gift_now(", "if paused():"))


def test_25_dec_a_long_call_is_dated_by_the_session_that_ends_it():
    # 25 Dec 2026: the call of 26 Nov at 20 sessions ends on Thu 24 Dec, whose close was revised that night; dated by 26 Nov it was called overdue
    found = {"calls": [["2026-11-26", 20, 1, 1, "2026-12-24"], ["2026-12-17", 5, 0, 0, "2026-12-24"]]}
    assert P.scores(found, "2026-12-25") == []
    late = {"calls": [["2026-11-26", 20, 1, 0, "2026-12-15"]]}             # ended ten days ago and still not written: a finding
    assert P.scores(late, "2026-12-25") and "daily-call score" in P.scores(late, "2026-12-25")[0]
    assert P.scores({"calls": [["2026-11-26", 20, 1, 0]]}, "2026-12-25")   # an answer without its end is still read by its start
