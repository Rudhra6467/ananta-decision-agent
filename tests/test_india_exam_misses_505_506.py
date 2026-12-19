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
    assert "ended clean at Sat 19 Dec, 13:35 Toronto" in n["cleared"][0] and "16:08" in n["checked"]


def test_506_an_error_with_no_run_since_stays(tmp_path):
    n = jobsnow.now_list(_rm(("factmap", [EXIT1])), _list(factmap=1), _agents(tmp_path, factmap=BEFORE), NOW)
    assert not n["jobs"][0]["ok"] and n["jobs"][0]["problems"] == [EXIT1] and not n["cleared"]


def test_506_a_job_that_failed_after_the_build_is_a_problem_now(tmp_path):
    n = jobsnow.now_list(_rm(("nightly", [])), _list(nightly=2), _agents(tmp_path, nightly=AFTER), NOW)
    assert not n["jobs"][0]["ok"] and "exit 2" in n["jobs"][0]["problems"][0] and "13:35" in n["jobs"][0]["problems"][0]


def test_506_a_failed_sign_in_is_left_to_its_own_record(tmp_path):
    n = jobsnow.now_list(_rm(("autologin", [])), _list(autologin=1), _agents(tmp_path, autologin=AFTER), NOW)
    assert n["jobs"][0]["ok"]


def test_506_a_lost_or_half_done_run_is_never_cleared_by_an_exit_code(tmp_path):
    n = jobsnow.now_list(_rm(("evening", ["empty run: no file"])), _list(evening=0), _agents(tmp_path, evening=AFTER), NOW)
    assert not n["jobs"][0]["ok"] and n["jobs"][0]["problems"][0].startswith("empty run: no file (as judged at Sat 19 Dec, 07:20") and not n["cleared"]


def test_506_without_launchd_or_on_an_old_read_model_the_build_stands_and_says_its_time(tmp_path):
    agents = _agents(tmp_path, factmap=AFTER)
    for n in (jobsnow.now_list(_rm(("factmap", [EXIT1])), "", agents, NOW),
              jobsnow.now_list(_rm(("factmap", [EXIT1])), _list(factmap=0), agents, NOW + dt.timedelta(days=3))):
        assert not n["live"] and n["jobs"][0]["problems"] == [EXIT1] and "Sat 19 Dec, 07:20 Toronto" in n["checked"]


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
    assert "missed runs were last checked Sat 19 Dec, 17:50 IST" in a            # an exit code does not show a run that never started
