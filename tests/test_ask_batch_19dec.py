"""Built Fri 18 Dec 2026, landing Sat 19: flags 459 (a weekday with no date; a count against an earlier answer), 474 and 482 (Ananta knows the
open-high / open-low paper line), 458 (the weekly loss review), 472 (a ban list kept from the day before), 320 (which results held again)."""
import json
import time

from jarvis.india import ask, factmap, knowledgemap, neveragain, numcheck

# Mon 23 Nov 2026, 19:30 IST: Tue 24 Nov was an NSE holiday, so the next session and the next morning run are Wed 25 Nov (Tue night Toronto)
CLOCK = {"today_live": {"clock": {"state": "closed", "today_india": "2026-11-23", "next_session": "2026-11-25", "next_morning_run": "2026-11-25"}}}
IA23 = ("Sir, the practice book's picks are written at 08:00 IST, which is 9:30 pm Toronto, so the next run is tonight (Monday) at 9:30 pm your time. "
        "Tomorrow, Tuesday 24 Nov, is an NSE holiday (Prakash Gurpurb), so those picks would be for Wednesday 25 Nov, the next session, with buys at its 09:15 IST open.")


def test_459_ia23_as_it_was_said_is_caught_and_scrubbed():
    p = numcheck.check_next_days(IA23, CLOCK)
    assert len(p) == 1 and "Wednesday 25 Nov" in p[0]
    left = numcheck.scrub(IA23, numcheck.figures(p))
    assert "tonight (Monday)" not in left and "Wednesday 25 Nov" in left


def test_459_a_next_session_on_the_wrong_day():
    assert numcheck.check_next_days("The next session is Tuesday.", CLOCK)
    assert numcheck.check_next_days("The next picks come on Thursday.", CLOCK)


def test_459_right_days_and_other_weekdays_are_left_alone():
    for ok in ("The next session is Wednesday.", "The practice book's next run is Tuesday night, 9:30 pm Toronto.", "The next picks are for Wednesday.",
               "The next session after Monday's close is Wednesday.", "The next exam run is Saturday.", "Monday's session closed higher.",
               "The next session is Wednesday, and the RBI meets on Friday.", "GIFT Nifty trades before the next session, and Sunday is quiet.", "The next run of the practice book is not Monday but Tuesday night."):
        assert numcheck.check_next_days(ok, CLOCK) == [], ok
    assert numcheck.check_next_days("The next session is Tuesday.", {}) == []                          # no clock, nothing said
    pre = {"today_live": {"clock": {"state": "before_open", "today_india": "2026-11-25", "next_session": "2026-11-26", "next_morning_run": "2026-11-26"}}}
    assert numcheck.check_next_days("The next session is Wednesday, today.", pre) == []


def test_459_a_count_that_disagrees_with_an_earlier_answer():
    old = ["Sir, 3 drafts are waiting for your yes.", "The Nifty closed at 25,663."]
    assert numcheck.check_counts_earlier("Nothing is waiting for you.", old)                              # pre-live T7, the replay of 4 Nov
    assert numcheck.check_counts_earlier("Five drafts wait for your yes.", old)
    assert numcheck.check_counts_earlier("Three drafts wait for your yes.", old) == []
    assert numcheck.check_counts_earlier("There is 1 draft left now; there were 3 earlier.", old) == []      # it says it changed
    assert numcheck.check_counts_earlier("5 drafts wait.", old, {"drafts_waiting_total": {"count": 5}}) == []   # the facts hold the new count
    assert numcheck.check_counts_earlier("2 of 3 drafts are about exits.", old) == []                      # a part, not the count
    assert numcheck.check_counts_earlier("Nothing is waiting.", ["a", "3 drafts wait.", "b", "c"]) == []         # only the last two answers


def test_459_the_guard_in_the_ask_runs_both(monkeypatch):
    src = open(ask.__file__).read()
    assert "_nc.check_next_days(a, f)" in src and "_nc.check_counts_earlier(a, said_before, f)" in src


def test_459_never_again_holds_the_holiday_case(monkeypatch):
    import datetime as dt
    from jarvis.india import livesession
    monkeypatch.setattr(livesession, "_holidays", lambda: {dt.date(2026, 11, 24)})          # Prakash Gurpurb, NSE's own list on the Mac
    c = next(x for x in neveragain.CASES if x["id"] == "23nov-before-a-holiday")
    live = neveragain.live_at(c["when"], c["table"])
    assert live["clock"]["next_morning_run"] == "2026-11-25"
    assert numcheck.check_next_days(IA23, {"today_live": live})


def _scored(folder, day, a=40, b=9, dry=False):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{day}_scored.json").write_text(json.dumps({"date": day, "dry": dry, "counts": {"line_a_entered": a, "line_b_entered": b, "short": 30, "missed": 1, "unscored": 0},
                                                           "trades": [{"net_measured": 0.01}]}))


def test_474_the_open_high_low_line_is_known_and_counted_from_its_scored_files(tmp_path):
    _scored(tmp_path, "2026-12-15", 35, 7)
    _scored(tmp_path, "2026-12-16", 31, 1)
    (tmp_path / "summary.json").write_text(json.dumps({"sessions": 0}))                    # the hand-written summary is behind and is never quoted
    f = ask.ohl1_facts(tmp_path)
    assert f["sessions_scored"] == 2 and f["trades_line_a"] == 66 and f["trades_line_b"] == 8
    said = json.dumps(f)
    for w in ("FAILED", "trades nothing", "13 Jan 2027", "12 Feb 2027", "measuring line"):
        assert w in said, w
    assert "net_measured" not in said and "0.01" not in said                               # no running result before its read date
    assert ask.ohl1_facts(tmp_path / "none")["sessions_scored"] == 0


def test_458_the_newest_loss_review_is_read(tmp_path):
    for day, n in (("2026-12-11", 24), ("2026-12-18", 9)):
        (tmp_path / f"lossreview_{day}.json").write_text(json.dumps({
            "end": day, "losing_trades": n, "groups": {"FOLLOWED": n - 3, "SLIP": 1, "PATTERN": 2},
            "pattern_counts": {"x": {"words": "trades against the trend", "losing_in_window": 4}},
            "rows": [{"what": "ABC BRK (stop)", "exit_day": day, "net_inr": -100.0, "group": "SLIP"}]}))
    f = ask.loss_review_facts(tmp_path)
    assert f["week_ending"] == "2026-12-18" and "9 practice trades lost: 6 followed their plan" in f["words"] and len(f["slips"]) == 1
    assert "No weekly loss review" in ask.loss_review_facts(tmp_path / "none")["words"]


def test_472_a_list_kept_from_the_day_before_is_said(tmp_path):
    p = tmp_path / "surveillance_stale.json"
    p.write_text(json.dumps({"date": "2026-12-18", "stale": {}}))
    assert ask.surveillance_facts(p)["stale"] is False
    p.write_text(json.dumps({"date": "2026-12-18", "stale": {"asm": "NSE refused twice (HTTPError); kept the ASM list of 2026-12-17, at most one session old"}}))
    f = ask.surveillance_facts(p)
    assert f["stale"] is True and "ASM list of 2026-12-17" in f["words"]
    assert "no paper book or rule uses them" in f["words"]                                 # checked 18 Dec: recorded only (records india/surveil.py)
    assert "cannot say" in ask.surveillance_facts(tmp_path / "none.json")["words"]


def test_the_facts_carry_all_three():
    src = open(ask.__file__).read()
    for k in ('"surveillance_lists": surveillance_facts()', '"open_high_low_paper_line": ohl1_facts()', '"weekly_loss_review": loss_review_facts()'):
        assert k in src


def test_482_the_new_files_have_a_route(tmp_path, monkeypatch):
    monkeypatch.setattr(factmap, "DATA", tmp_path)
    live = ["paper/ohl1/2026-12-18_scored.json", "paper/lossreview/lossreview_2026-12-18.json", "manifests/surveillance_stale.json"]
    inside = ["paper/ohl1/2026-12-18_signals.json", "paper/ohl1/2026-12-18_scored.sha256", "paper/ohl1/hashes.jsonl",
              "paper/ohl1/bars/2026-12-18.json.gz", "paper/ohl1/dry/2026-12-14_scored.json", "paper/ohl1/dry/bars/2026-12-14.json.gz",
              "paper/lossreview/lossreview_2026-12-18.md", "paper/shadow/sf1/scores.jsonl"]
    for rel in live + inside + ["paper/ohl1/new_book.json"]:
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("{}")
    rows = {r["example"]: r["route"] for r in factmap.routes(factmap.producers(time.time()))}
    assert {rows[x] for x in live} == {"live"}, rows
    assert {rows[x] for x in inside} == {"internal"}, rows
    assert rows["paper/ohl1/new_book.json"] == "NONE"                                        # a new kind of file there still fails


def _row(s, v, verdict, rule=None):
    return {"kind": "result", "study": s, "variant": v, "verdict": verdict, "dev": [0.01, 4.0, 30], "val": [0.01, 4.0, 20], **({"rule": rule} if rule else {})}


def test_320_a_result_that_held_up_says_whether_it_held_again():
    led = [_row("OC1", "STOCKS|k15|E1|X1|vs_base", "VALIDATED"), _row("W500", "OC1|STOCKS|k15|E1|X1|vs_base", "VALIDATED"),
           _row("T-TWT-H12", "good|fail5", "VALIDATED"), _row("T-TWT-H12F", "good|p5net20", "REJECTED"), _row("T-TWT-H12F", "good|p5net60", "OPPOSITE"),
           _row("NC1", "A|results|edge", "VALIDATED"), _row("NC1", "A|x", "REJECTED"), _row("SP1", "holdout", "VALIDATED", "holdout")]
    m = knowledgemap.latest_main(led)
    assert knowledgemap.later_look("OC1", "STOCKS|k15|E1|X1|vs_base", m) == knowledgemap.HELD_AGAIN
    assert knowledgemap.later_look("T-TWT-H12", "good|fail5", m) == knowledgemap.NOT_HELD
    assert knowledgemap.later_look("NC1", "A|results|edge", m) == knowledgemap.ONE_LOOK
    assert knowledgemap.later_look("NC1", "A|x", m) is None and knowledgemap.later_look("W500", "OC1|STOCKS|k15|E1|X1|vs_base", m) is None
    c = knowledgemap.later_look_counts(m)
    assert (c["held_again"], c["one_look"], c["did_not_hold"]) == (1, 1, 1) and "not yet trusted" in c["words"]
    assert knowledgemap._top([_row("NC1", "A|results|edge", "VALIDATED")], main=m)[0]["later_look"] == knowledgemap.ONE_LOOK


def test_495_the_go_live_facts_follow_the_plan_on_file(tmp_path, monkeypatch):
    """Found 18 Dec: the facts still gave the read's old day (Mon 21 Dec) and "stocks a week later", decided otherwise on 17 and 12 Dec."""
    (tmp_path / "india" / "registrations").mkdir(parents=True)
    plan = tmp_path / "india" / "registrations" / "liveready_plan_v1.json"
    plan.write_text(json.dumps({"next_read": {"date": "2026-12-20", "words": "Sun 20 Dec: the live-ready read (the second)"}}))
    monkeypatch.setattr(ask, "RECORDS", tmp_path)
    said = json.dumps(ask.go_live_facts({}))
    assert "live-ready read (Sun 20 Dec; flag 400)" in said and "21 Dec" not in said
    assert "a week later" not in said and "to be built" not in said
    for w in ("wait until the options test is settled", "Rs 1,00,000 in all", "Rs 40,000 is left"):
        assert w in said, w
    plan.unlink()
    assert "its day is not on file" in json.dumps(ask.go_live_facts({}))


def test_146_the_facts_name_a_holding_at_an_older_close(tmp_path, monkeypatch):
    from jarvis.india import compare
    (tmp_path / "paper" / "account").mkdir(parents=True)
    (tmp_path / "paper" / "account" / "view.json").write_text(json.dumps({"benchmark": {"frozen_older_close": {"LICI": "2026-12-16"}, "frozen_stale": ["IEX"]}}))
    monkeypatch.setattr(ask, "DATA", tmp_path)
    monkeypatch.setattr(compare, "same_window", lambda: {"ready": True})
    f = ask._books_benchmark()
    assert f["holdings_at_an_older_close"] == {"LICI": "2026-12-16"} and f["holdings_with_no_close_on_file"] == ["IEX"]


def test_495_a_re_run_replaces_the_tests_older_result(tmp_path, monkeypatch):
    """Found 18 Dec: T14 passed on 13 Dec, and "what did the tests find?" still said it had failed."""
    (tmp_path / "T14_2026-12-01.md").write_text("# T14\n\n## Result: FAIL\n")
    (tmp_path / "T14_rerun_2026-12-13.md").write_text("# T14 re-run: PASS\n\n## Result\n\nAll three notes were sent at 18:57.\n\n**T14: PASS.** All three arrived at once.\n")
    (tmp_path / "T5_2026-11-27.md").write_text("**Result: FAIL.** One band.\n")
    (tmp_path / "T5_band_2026-11-29.md").write_text("**Result: PASS.** Fine.\n")
    t = ask.latest_tests(tmp_path)
    assert {x["test"]: x["result"] for x in t["prelive"]} == {"T5": "FAIL", "T5 band": "PASS", "T14": "PASS"}
    assert next(x for x in t["prelive"] if x["test"] == "T14")["line"].startswith("All three arrived")
