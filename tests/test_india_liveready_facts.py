"""5 Dec 2026 (flags 295-297; Madhav, 4 Dec: "Everything that needs to be linked and updated back with the test result and findings ...
and agent awareness of all this information"): Ananta's go-live facts read the live-ready plan of 4 Dec (records
india/registrations/liveready_plan_v1.json), with its open items read live from the open list and each pre-live test's latest result from
its file. The T6 way: the questions "are we ready to go live?", "what is left?" and "what did the tests find?" are asked without the model,
and the answer must carry the right facts."""
import inspect
import json
import os
from pathlib import Path

import pytest

from jarvis.india import ask
from jarvis.service import openlist, requests_log

RECORDS = Path(os.getenv("ANANTA_RECORDS", os.path.expanduser("~/code/ananta-records")))

PLAN = {
    "rule": "Live-ready means every before-live item is done.",
    "decided": ["Options first: Bank Nifty only, exactly 1 lot, Rs 75,000."],
    "live_date": None,
    "live_date_words": "There is no live date yet. First live money is aimed at early January, after the holiday weeks, and only after the live-ready read; Madhav alone decides the day. Go-live follows readiness, not the calendar.",
    "next_read": {"date": "2026-12-21", "words": "Mon 21 Dec: the live-ready read (the second go-live read, flag 400)."},
    "days": [
        {"date": "2026-12-05", "day": "Sat 5 Dec", "what": "Ask batch 1", "flags": [153, 168]},
        {"date": "2026-12-07", "day": "Mon 7 Dec", "what": "route B's numbers; OHL1 registered", "flags": [401, 388]},
        {"date": "2026-12-09", "day": "Wed 9 Dec", "what": "route B's stops built switched off", "flags": [401, 320]},
        {"date": "2026-12-21", "day": "Mon 21 Dec", "what": "the live-ready read", "flags": [400]},
    ],
    "not_before_live": [388],
}


def _fake_rows(status: dict):
    def sel(j, where="", args=()):
        n = int(args[0]) - 81
        return [{"num": n + 81, "status": status.get(n, "PLANNED"), "text": f"[Indian market · list] Item {n} in plain words."}] if n in status or n != 999 else []
    return sel


@pytest.fixture
def plan(tmp_path):
    p = tmp_path / "liveready_plan_v1.json"
    p.write_text(json.dumps(PLAN))
    return p


def test_the_plan_is_read_and_its_items_are_open_or_done_by_the_list(plan, monkeypatch):
    monkeypatch.setattr(requests_log, "_select", _fake_rows({153: "DONE", 168: "PLANNED", 401: "PLANNED", 388: "PLANNED", 320: "WONT", 400: "PLANNED"}))
    lr = openlist.liveready(None, now=__import__("time").mktime((2026, 12, 8, 12, 0, 0, 0, 0, -1)), path=plan)
    assert lr["ready"] is False and lr["live_date"] is None
    assert lr["open_count"] == 3 and lr["done_count"] == 2           # 168, 401, 400 open; 153 done, 320 closed; 388 is not before live; 401 once
    days = {d["day"]: d for d in lr["open_by_day"]}
    assert [x["flag"] for x in days["Sat 5 Dec"]["open"]] == [168] and days["Sat 5 Dec"]["done"] == [153] and days["Sat 5 Dec"]["overdue"]
    # 8 Dec 2026 (flag 428): 401 is counted once, on the LAST day that lists it (Wed 9), not as overdue on Mon 7, where it was first planned
    assert "Mon 7 Dec" not in days and [x["flag"] for x in days["Wed 9 Dec"]["open"]] == [401] and days["Wed 9 Dec"]["done"] == [320]
    assert "Mon 21 Dec" in days and not days["Mon 21 Dec"].get("overdue")
    assert lr["line"].startswith("Not live-ready yet: 3 before-live items still open, 2 done; the next read is Mon 21 Dec.")
    assert "There is no live date yet" in lr["line"]


def test_all_done_reads_ready(plan, monkeypatch):
    monkeypatch.setattr(requests_log, "_select", _fake_rows({f: "DONE" for f in (153, 168, 401, 320, 400)}))
    lr = openlist.liveready(None, path=plan)
    assert lr["ready"] is True and lr["open_count"] == 0 and lr["open_by_day"] == []


def test_no_plan_on_file_says_so(tmp_path):
    lr = openlist.liveready(None, path=tmp_path / "missing.json")
    assert "ready" not in lr and "not on file" in lr["state"]


def test_the_india_short_list_carries_live_ready_and_crypto_does_not(monkeypatch):
    monkeypatch.setattr(openlist, "collect", lambda j, now=None: {"line": "x", "as_of": "t", "you": [], "work": [], "dated": [], "closed_lately": [],
                                                                    "counts": {"PARKED": 0}, "how": "h"})
    monkeypatch.setattr(openlist, "liveready", lambda j, now=None: {"ready": False})
    assert openlist.short(None, market="india")["live_ready"] == {"ready": False}
    assert "live_ready" not in openlist.short(None, market="crypto")


def test_latest_tests_reads_each_files_result_line_and_keeps_the_newest(tmp_path):
    (tmp_path / "T6_2026-11-27.md").write_text("# T6\n\n**Result: FAIL.** One wrong number (the next options expiry). More.\n")
    (tmp_path / "T10_2026-12-04.md").write_text("# T10\n\n## Result: PASS (the comparison is written)\n")
    (tmp_path / "T15_2026-11-29.md").write_text("**Result: FAIL.** old\n")
    (tmp_path / "T15_2026-12-02.md").write_text("**Result: PASS.** On the new daily rows, it fires on exactly the days.\n")
    (tmp_path / "T5_band_2026-11-29.md").write_text("no result line here\n")
    t = ask.latest_tests(tmp_path)
    by = {x["test"]: x for x in t["prelive"]}
    assert set(by) == {"T6", "T10", "T15"}
    assert by["T6"]["result"] == "FAIL" and by["T6"]["line"] == "One wrong number (the next options expiry)."
    assert by["T10"]["result"] == "PASS" and by["T15"]["result"] == "PASS" and by["T15"]["date"] == "2026-12-02"
    assert t["failed"] == ["T6"] and t["passed"] == ["T10", "T15"]


def _wait(lr):
    return {"open": {"live_ready": lr}}


def test_the_go_live_questions_are_answered_in_code_from_the_record(plan, monkeypatch, tmp_path):
    monkeypatch.setattr(requests_log, "_select", _fake_rows({153: "DONE", 168: "PLANNED", 401: "PLANNED", 320: "PLANNED", 400: "PLANNED"}))
    lr = openlist.liveready(None, path=plan)
    pre = tmp_path / "pre"
    pre.mkdir()
    (pre / "T2_2026-11-26.md").write_text("**Result: FAIL.** No 2027 list.\n")
    (pre / "T8_2026-11-28.md").write_text("**Result: PASS.** The table is written.\n")
    monkeypatch.setattr(ask, "latest_tests", lambda folder=None, _f=ask.latest_tests: _f(pre))
    for q in ("Are we ready to go live?", "What is left before we go live?", "When do we go live?"):
        r = ask.golive_flow(q, _wait(lr))
        a = r["answer"]
        assert a.startswith("Sir, not yet: we are not live-ready. 4 before-live items are still open and 1 is done.")
        # 8 Dec 2026 (flag 428): 401 stands on Wed 9 (the last day listing it), so Mon 7 is not named
        assert "Sat 5 Dec" in a and "flag 168" in a and "Wed 9 Dec" in a and "flags 401, 320" in a
        assert "Mon 7 Dec" not in a and "Then 1 more day of items, through the live-ready read." in a
        assert "Mon 21 Dec is the live-ready read." in a and "There is no live date yet" in a and "you alone decide the day" in a
        assert "Madhav alone" not in a and "January 4" not in a
    a = ask.golive_flow("What did the pre-live tests find?", _wait(lr))["answer"]
    assert "Pre-live tests, latest results: 1 passed, 1 failed (T2)" in a and "not live-ready" not in a


def test_other_questions_and_no_list_go_elsewhere(plan, monkeypatch):
    monkeypatch.setattr(requests_log, "_select", _fake_rows({}))
    lr = openlist.liveready(None, path=plan)
    assert ask.golive_flow("How did the Nifty close today?", _wait(lr)) is None
    assert ask.golive_flow("Are we ready to go live?", None) is None                # no list: the model answers from the same facts
    assert ask.golive_flow("Are we ready to go live?", {"open": {}}) is None


def test_the_ask_wires_it_for_the_owner_and_the_model_gets_it_per_turn():
    src = inspect.getsource(ask.ask)
    assert "(golive_flow(t, wait) if owner_here else None)" in src
    assert src.index("golive_flow(t, wait)") < src.index("health_flow(t)")
    assert 'f["live_ready"] = {**wait["open"]["live_ready"], "tests": tests' in src and '"open_list", "live_ready",' in src
    assert "Route B (4 Dec)" in ask.LIVE_RULES["words"] and "40% under its high-water mark" in ask.LIVE_RULES["words"]
    assert ask.next_read_words() in ask.go_live_facts({})["decision"] and "no live date" in ask.go_live_facts({})["decision"]


def test_the_real_plan_on_file_says_no_live_date_and_the_reads_own_day():
    p = RECORDS / "india" / "registrations" / "liveready_plan_v1.json"
    if not p.exists():
        pytest.skip("the records checkout is not on this machine")
    plan = json.loads(p.read_text())
    # 18 Dec 2026: the read moved from Mon 21 to Sun 20 Dec (Madhav, 17 Dec); the plan's own day for flag 400 is the one to agree with
    assert plan["live_date"] is None
    assert plan["next_read"]["date"] == [d["date"] for d in plan["days"] if 400 in d["flags"]][-1]
    assert all(isinstance(f, int) for d in plan["days"] for f in d["flags"])
    assert any(400 in d["flags"] for d in plan["days"]) and any(239 in d["flags"] for d in plan["days"])


ABIL = {"as_of": "2026-12-05", "report": "records india/registrations/abilities_report_2026-12-05.md",
        "strong": "Running, safety and honesty.", "thin": "Choosing the trade: shorts won 0 of 7.",
        "missing": "Tools: none for quiet days.", "changes": "Before live: three tests, adopted only with Madhav's written yes (414)."}


def test_the_abilities_travel_with_the_plan_and_are_answered_in_code(tmp_path, monkeypatch):
    p = tmp_path / "plan.json"
    p.write_text(json.dumps({**PLAN, "abilities": ABIL}))
    monkeypatch.setattr(requests_log, "_select", _fake_rows({}))
    lr = openlist.liveready(None, path=p)
    assert lr["abilities"] == ABIL
    for q in ("What are your strengths and weaknesses?", "How good is Ananta?", "What can't you do?", "Tell me the abilities report"):
        a = ask.golive_flow(q, _wait(lr))["answer"]
        assert a.startswith("Sir, from the abilities report of 5 Dec. Strong: Running, safety and honesty.") and "shorts won 0 of 7" in a
        assert "your written yes" in a and "Madhav's" not in a
    assert ask.golive_flow("What can you do for me today?", _wait(lr)) is None
    assert "abilities" not in openlist.liveready(None, path=_plain(tmp_path))


def _plain(tmp_path):
    p = tmp_path / "plain.json"
    p.write_text(json.dumps(PLAN))
    return p


def test_the_real_plan_carries_the_abilities():
    p = RECORDS / "india" / "registrations" / "liveready_plan_v1.json"
    if not p.exists() or "abilities" not in json.loads(p.read_text()):
        pytest.skip("the records checkout does not carry the abilities yet")
    a = json.loads(p.read_text())["abilities"]
    assert all(a.get(k) for k in ("as_of", "report", "strong", "thin", "missing", "changes"))
