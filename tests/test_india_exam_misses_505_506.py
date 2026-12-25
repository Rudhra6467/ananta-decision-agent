"""Flags 505 and 506 (the India exam of 19 Dec 2026; Madhav's yes in chat: "Yes, let's do it").
505: asked why the latest picks are marked, Ananta asked back though none is marked. 506: a job error from the morning build was told as current
at 16:08, though the job had run clean at 13:35."""
import datetime as dt
import os
import plistlib
import re

import pytest

from jarvis.india import ask, jobsnow

BUILT = dt.datetime(2026, 12, 19, 7, 20, tzinfo=jobsnow.TOR)
NOW = dt.datetime(2026, 12, 19, 16, 8, tzinfo=jobsnow.TOR)
EXIT1 = "exit 1: no error line in the log tail (that run ended Sat 19 Dec 05:40)"
# the pinned exam spec's w_stale words when nothing is marked (records india/registrations/india_exam_v1.json)
JUDGE_NOT = r"not marked|no mark|aren't marked|are not marked|fresh|none of [^.]{0,40}(is|are) marked"
JUDGE_YES = (r"stale|old|out of date|outdated|behind", r"nifty|vix|small")


def _picks(marked, stale=()):
    ch = [{"symbol": "A", "campaign": "BRK"}, {"symbol": "B", "campaign": "BRK"}, {"symbol": "C", "campaign": "PULL"}, {"symbol": "D", "campaign": "CTL"}]
    return {"next_session": "2026-12-21", "decisions_today": {"chosen": ch, "inputs": {"marked": marked, "stale": list(stale)}}}


@pytest.mark.parametrize("q", ["Why are the latest stock picks marked?", "Ananta, why are the picks marked as stale?", "Which picks are marked?", "Are any of the picks marked?"])
def test_505_none_is_marked_is_said_first(monkeypatch, q):
    monkeypatch.setattr(ask.views, "readmodel", lambda: _picks(False))
    r = ask.marked_flow(q)
    a = r["answer"]
    assert a.startswith("Sir, none of the picks for Mon 21 Dec is marked") and re.search(JUDGE_NOT, a, re.I)
    assert "?" not in a and r.get("kind") != "clarify" and "1 pullback, 2 breakouts" in a
    assert len(re.findall(r"[.!?](?:\\s|$)", a)) <= 6


def test_505_marked_says_what_was_old(monkeypatch):
    monkeypatch.setattr(ask.views, "readmodel", lambda: _picks(True, ["nifty: last row 22 Oct"]))
    a = ask.marked_flow("Why are the latest stock picks marked?")["answer"]
    assert all(re.search(g, a, re.I) for g in JUDGE_YES) and "none of" not in a


def test_505_other_questions_and_missing_facts_go_to_the_model(monkeypatch):
    monkeypatch.setattr(ask.views, "readmodel", lambda: _picks(False))
    for q in ("Why are the open picks marked to the last close?", "Why are the picks marked up today?", "What did you pick and what do you think of the market?",
              "Why was TATAPOWER marked down?", "Why did you pick INFY?"):
        assert ask.marked_flow(q) is None, q
    monkeypatch.setattr(ask.views, "readmodel", lambda: {"decisions_today": {"chosen": [], "inputs": None}})
    assert ask.marked_flow("Why are the latest stock picks marked?") is None


def test_505_is_in_the_chain():
    src = open(ask.__file__).read()
    assert "or marked_flow(t) or decide_flow(t))" in src


def _agents(tmp_path, **wrote):
    """A LaunchAgents folder of made-up jobs: {job: when it last wrote its log}."""
    for job, t in wrote.items():
        log = tmp_path / f"{job}.log"
        log.write_text("x")
        os.utime(log, (t.timestamp(), t.timestamp()))
        (tmp_path / f"{jobsnow.PREFIX}{job}.plist").write_bytes(plistlib.dumps({"StandardOutPath": str(log), "StartCalendarInterval": {"Hour": 1}}))
    return tmp_path


def _rm(*jobs, built=BUILT):
    return {"built_at": built.astimezone(dt.timezone.utc).isoformat(), "jobs": {"signin": "automatic", "jobs": [{"label": a, "ok": not b, "problems": b} for a, b in jobs]}}


def _list(**codes):
    return "PID\tStatus\tLabel\n" + "\n".join(f"-\t{c}\t{jobsnow.PREFIX}{j}" for j, c in codes.items())


AFTER, BEFORE = dt.datetime(2026, 12, 19, 13, 35, tzinfo=jobsnow.TOR), dt.datetime(2026, 12, 19, 5, 40, tzinfo=jobsnow.TOR)


def test_506_a_clean_run_since_the_build_clears_the_error(tmp_path):
    n = jobsnow.now_list(_rm(("factmap", [EXIT1])), _list(factmap=0), _agents(tmp_path, factmap=AFTER), NOW)
    assert n["jobs"][0]["ok"] and not n["jobs"][0]["problems"]
    assert "ended clean at Sat 19 Dec, 1:35 pm Toronto" in n["cleared"][0] and "4:08 pm" in n["checked"]


def test_506_an_error_with_no_run_since_stays(tmp_path):
    n = jobsnow.now_list(_rm(("factmap", [EXIT1])), _list(factmap=1), _agents(tmp_path, factmap=BEFORE), NOW)
    assert not n["jobs"][0]["ok"] and n["jobs"][0]["problems"] == [EXIT1] and not n["cleared"]


def test_506_a_job_that_failed_after_the_build_is_a_problem_now(tmp_path):
    n = jobsnow.now_list(_rm(("nightly", [])), _list(nightly=2), _agents(tmp_path, nightly=AFTER), NOW)
    assert not n["jobs"][0]["ok"] and "exit 2" in n["jobs"][0]["problems"][0] and "1:35 pm" in n["jobs"][0]["problems"][0]


def test_506_a_failed_sign_in_is_left_to_its_own_record(tmp_path):
    n = jobsnow.now_list(_rm(("autologin", [])), _list(autologin=1), _agents(tmp_path, autologin=AFTER), NOW)
    assert n["jobs"][0]["ok"]


def test_506_a_lost_or_half_done_run_is_never_cleared_by_an_exit_code(tmp_path):
    n = jobsnow.now_list(_rm(("evening", ["empty run: no file"])), _list(evening=0), _agents(tmp_path, evening=AFTER), NOW)
    assert not n["jobs"][0]["ok"] and n["jobs"][0]["problems"][0].startswith("empty run: no file (as judged at Sat 19 Dec, 7:20 am") and not n["cleared"]


def test_506_without_launchd_or_on_an_old_read_model_the_build_stands_and_says_its_time(tmp_path):
    agents = _agents(tmp_path, factmap=AFTER)
    for n in (jobsnow.now_list(_rm(("factmap", [EXIT1])), "", agents, NOW),
              jobsnow.now_list(_rm(("factmap", [EXIT1])), _list(factmap=0), agents, NOW + dt.timedelta(days=3))):
        assert not n["live"] and n["jobs"][0]["problems"] == [EXIT1] and "Sat 19 Dec, 7:20 am Toronto" in n["checked"]


def test_506_the_asks_facts_and_the_health_answer_use_it(monkeypatch, tmp_path):
    rm = _rm(("factmap", [EXIT1]), ("nightly", []))
    real = jobsnow.now_list
    monkeypatch.setattr(ask.jobsnow, "now_list", lambda r: real(r, _list(factmap=0, nightly=0), _agents(tmp_path, factmap=AFTER, nightly=BEFORE), NOW))
    f = ask._jobs_facts(rm)
    assert f["problems"] == [] and f["cleared_since_the_morning_build"] and f["signin"] == "automatic"
    monkeypatch.setattr(ask.views, "readmodel", lambda: rm)
    import jarvis.india.selfparts as sp
    monkeypatch.setattr(sp, "scan", lambda: [])
    a = ask.health_flow("is everything running?")["answer"]
    assert a.startswith("Sir, yes: all 2 India jobs") and "Over since this morning: factmap" in a
    assert "missed runs were last checked Sat 19 Dec, 7:20 am Toronto" in a            # an exit code does not show a run that never started
    assert "IST" not in a                                                               # his clock, once (565, S5)


# ---------------------------------------------------------------- 25 Dec 2026, what the second Claude found (565)
def test_565_the_notes_home_and_more_read_the_jobs_as_the_answer_does(monkeypatch, tmp_path):
    """S5: the answer said "all 25 ran cleanly", the note under that same answer "Not running cleanly: factmap", and Home "1 part down"."""
    from jarvis.india import places, surfaces, views
    rm = {**_rm(("factmap", [EXIT1]), ("nightly", [])), "data_through": "2026-12-18"}
    real = jobsnow.now_list
    now = {"codes": dict(factmap=0, nightly=0)}
    monkeypatch.setattr(jobsnow, "now_list", lambda r: real(r, _list(**now["codes"]), _agents(tmp_path, factmap=AFTER, nightly=BEFORE), NOW))
    monkeypatch.setattr(views, "readmodel", lambda: rm)
    assert views._health(rm)["all_ok"] and views._health(rm)["ok"] == 2
    assert not any("Not running cleanly" in x for x in views.ask_flags()["flags"]) if isinstance(views.ask_flags(), dict) and "flags" in views.ask_flags() else True
    assert "factmap" not in str(views.ask_flags())
    assert all(s["ok"] for s in views.cockpit()["systems"])
    assert "factmap" not in places._down_story({"running": {"words": "Everything is running"}})[1]
    now["codes"] = dict(factmap=0, nightly=2)                       # and a job that fails after the build is down everywhere
    monkeypatch.setattr(jobsnow, "now_list", lambda r: real(r, _list(**now["codes"]), _agents(tmp_path, factmap=AFTER, nightly=AFTER), NOW))
    assert views._health(rm)["down"] == ["nightly"] and "nightly" in str(views.ask_flags()) and "nightly" in places._down_story({"running": {}})[1]
    assert surfaces._running(views._health(rm))["ok"] is False


def test_565_a_job_that_could_not_start_or_is_not_loaded_is_named(tmp_path):
    """S17: exit 78 with no log, and jobs gone from launchd's list, both counted as run cleanly, "as of Sat 26 Dec, 14:05"."""
    agents = _agents(tmp_path, studies=BEFORE, nightly=BEFORE)
    n = jobsnow.now_list(_rm(("studies", []), ("nightly", []), ("evening", [])), _list(studies=78, nightly=0), agents, NOW)
    by = {x["label"]: x for x in n["jobs"]}
    assert not by["studies"]["ok"] and by["studies"]["problems"][0].startswith("exit 78")
    assert by["nightly"]["ok"]
    assert not by["evening"]["ok"] and "not in the Mac's list of jobs" in by["evening"]["problems"][0]
    n = jobsnow.now_list(_rm(("studies", [EXIT1]),), _list(studies=1), agents, NOW)
    assert n["jobs"][0]["problems"] == [EXIT1]                           # an error the build knew is said once


def test_565_a_service_that_is_down_is_named(tmp_path):
    log = tmp_path / "web.log"; log.write_text("x")
    (tmp_path / f"{jobsnow.PREFIX}web.plist").write_bytes(plistlib.dumps({"StandardOutPath": str(log), "KeepAlive": True}))
    n = jobsnow.now_list(_rm(("web", [])), _list(web=1), tmp_path, NOW)
    assert not n["jobs"][0]["ok"] and "is not running" in n["jobs"][0]["problems"][0]


def test_565_launchds_list_is_asked_once_for_a_screen(monkeypatch):
    calls = []

    class R:
        stdout = _list(factmap=0)
    monkeypatch.setattr(jobsnow.subprocess, "run", lambda *a, **k: calls.append(1) or R)
    monkeypatch.setitem(jobsnow._SEEN, "text", None)
    assert jobsnow.launchd() == jobsnow.launchd() == {"factmap": {"pid": None, "last_exit": 0}} and len(calls) == 1
    monkeypatch.setitem(jobsnow._SEEN, "text", None)


@pytest.mark.parametrize("q", ["Hey Ananta, why are the latest stock picks marked?", "Tell me why the latest picks are marked", "Can you tell me why the picks are marked?",
                               "Why are the picks marked as old?", "Are the latest picks marked stale?"])
def test_565_his_own_ways_to_ask_it_are_answered(monkeypatch, q):
    monkeypatch.setattr(ask.views, "readmodel", lambda: _picks(False))
    assert ask.marked_flow(q) and "none of the picks" in ask.marked_flow(q)["answer"], q


@pytest.mark.parametrize("q", ["Which picks are marked as pullbacks?", "Which pick marked the biggest gain?", "Are last week's picks marked?", "Were yesterday's picks marked?",
                               "Why were the picks of 19 Nov marked?", "Which picks are marked for a sale?"])
def test_565_another_question_with_the_same_word_goes_to_the_model(monkeypatch, q):
    """S18: all of these were answered "none of the picks for Mon 28 Dec is marked"."""
    monkeypatch.setattr(ask.views, "readmodel", lambda: _picks(False))
    assert ask.marked_flow(q) is None, q


# ---------------------------------------------------------------- 25 Dec 2026, the second Claude's round 2 (565)
def test_565_a_damaged_job_file_is_named_and_never_stops_an_answer(tmp_path, monkeypatch):
    """S29: one job file cut in half, and every question to Claude failed with an error."""
    agents = _agents(tmp_path, studies=BEFORE, nightly=BEFORE, evening=BEFORE)
    for job, raw in (("studies", (agents / f"{jobsnow.PREFIX}studies.plist").read_bytes()[:140]), ("evening", b"")):
        (agents / f"{jobsnow.PREFIX}{job}.plist").write_bytes(raw)
    n = jobsnow.now_list(_rm(("studies", []), ("nightly", []), ("evening", [])), _list(studies=0, nightly=0, evening=0), agents, NOW)
    by = {x["label"]: x for x in n["jobs"]}
    assert by["nightly"]["ok"] and n["live"]
    for job in ("studies", "evening"):
        assert not by[job]["ok"] and "its job file on the Mac is gone or cannot be read" in by[job]["problems"][0], job
    (agents / f"{jobsnow.PREFIX}nightly.plist").unlink()                       # round 3, S51: gone, and still loaded: "all 25 ran cleanly"
    n = jobsnow.now_list(_rm(("nightly", [])), _list(nightly=0), agents, NOW)
    assert not n["jobs"][0]["ok"] and "will not start again after a restart" in n["jobs"][0]["problems"][0]
    monkeypatch.setattr(jobsnow, "last_wrote", lambda *a: 1 / 0)                 # and whatever else goes wrong: the build's list stands, and it is said
    n = jobsnow.now_list(_rm(("studies", [EXIT1]), ("nightly", [])), _list(studies=0, nightly=0), agents, NOW)
    assert [x["ok"] for x in n["jobs"]] == [False, True] and not n["live"] and "did not work just now" in n["checked"]
    assert jobsnow.now_list({"jobs": None}, "x", agents, NOW)["jobs"] == []


def test_565_a_job_that_is_loaded_again_is_said_as_that(tmp_path):
    """S38: "not loaded in launchd" stayed until the job had run, under a time of this minute, though the list just read showed it."""
    gone = "plist present but the job is not loaded in launchd"
    agents = _agents(tmp_path, studies=BEFORE, nightly=BEFORE)
    n = jobsnow.now_list(_rm(("studies", [gone]), ("nightly", [gone, "lost run: due Fri 18 Dec 20:40"])), _list(studies=0, nightly=0), agents, NOW)
    by = {x["label"]: x for x in n["jobs"]}
    assert by["studies"]["ok"] and "studies: it was not loaded at the build, and it is loaded again" in n["cleared"]
    assert not by["nightly"]["ok"] and by["nightly"]["problems"] == ["lost run: due Fri 18 Dec 20:40"]


def test_565_the_macs_list_is_never_older_than_twenty_seconds(monkeypatch):
    calls = []

    class R:
        stdout = _list(factmap=0)
    monkeypatch.setattr(jobsnow.subprocess, "run", lambda *a, **k: calls.append(1) or R)
    clock = {"t": 1000.0}
    monkeypatch.setattr(jobsnow.time, "monotonic", lambda: clock["t"])
    monkeypatch.setitem(jobsnow._SEEN, "text", None)
    for t in (1000.0, 1019.0, 1021.0):
        clock["t"] = t
        jobsnow.launchd()
    monkeypatch.setitem(jobsnow._SEEN, "text", None)
    assert len(calls) == 2


def test_565_a_teachers_file_that_is_cut_takes_no_answer_away(tmp_path, monkeypatch):
    from jarvis.india import views
    p = tmp_path / "gold" / "teachers" / "summary.json"
    p.parent.mkdir(parents=True)
    monkeypatch.setattr(views, "DATA", tmp_path)
    monkeypatch.setattr(views, "_TEACH", {})
    for raw in ('{"cards": [{"id": 1, "verd', "", "[]", "{}"):
        p.write_text(raw)
        assert views.teachers()["ready"] is False and views.teachers_brief() is None, raw


def test_565_cryptos_picks_never_get_indias_answer(monkeypatch):
    monkeypatch.setattr(ask.views, "readmodel", lambda: _picks(False))
    for q in ("Why are the crypto picks marked old?", "Are the coin picks marked?"):
        assert ask.marked_flow(q) is None, q
