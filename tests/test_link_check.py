"""The daily link check (Madhav, 19 Dec 2026). Each past slip is a case here; a clean state says nothing."""
import copy
import datetime as dt
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import link_check as L  # noqa: E402

TODAY = dt.date(2026, 12, 20)
REG = Path(__file__).resolve().parents[1] / "india" / "registrations"


def _r(flag, due, kind="WORK", status="OPEN", note="", market="india"):
    return {"flag": flag, "status": status, "kind": kind, "due": due, "market": market, "text": f"item {flag}.", "note": note}


def _state():
    rows = {r["flag"]: r for r in (_r(505, "2026-12-26", note="Built on app branch india-ask-1226 (worktree x)."), _r(279, "2026-12-26", "DATE"), _r(406, "2027-01-11"))}
    plan = {"days": [{"date": "2026-12-26", "day": "Sat 26 Dec", "flags": [505]}], "not_before_live": [406]}
    cards = {"before_live_until": "2027-01-10", "only_one": ["exam", "restart", "land"], "standing": {"279": "restart"}, "not_ananta": {"trig_brief": "brief"},
             "tasks": [{"id": "trig_a", "name": "readiness run", "ends": "2027-01-31", "carries_the_list": True, "updated_at": "2026-12-19T21:00:00Z",
                        "duties": [{"date": "2026-12-26", "do": "land", "branch": "india-ask-1226", "flags": [505]}, {"date": "2026-12-26", "do": "restart", "flags": [279]}]}]}
    return rows, plan, "| Sat 26 Dec | lands | 505 |", cards, {"india-ask-1226": {"ahead": 2, "last": "2026-12-19"}}


def _all(rows, plan, md, cards, br, seen=None):
    return L.check_plan(rows, plan, md, cards, TODAY) + L.check_branches(rows, br, TODAY) + L.check_tasks(rows, cards, TODAY, seen)


def _one(words, *state, seen=None):
    bad = _all(*state, seen=seen)
    assert any(words in x for x in bad), bad


def test_a_state_that_agrees_says_nothing():
    assert _all(*_state()) == []
    assert _all(*_state(), seen=[{"id": "trig_a", "enabled": True, "updated_at": "2026-12-19T21:00:00.1Z"}, {"id": "trig_brief", "enabled": True}]) == []


def test_19_dec_a_restart_day_no_task_does():
    s = _state(); s[3]["tasks"][0]["duties"].pop()
    _one("no scheduled task is set to do it", *s)


def test_19_dec_a_branch_no_task_lands():
    s = _state(); s[3]["tasks"][0]["duties"].pop(0)
    _one("no scheduled task is set to land it that day", *s)


def test_17_dec_one_exam_planned_by_two_tasks():
    s = _state()
    s[3]["tasks"][0]["duties"].append({"date": "2026-12-26", "do": "exam"})
    s[3]["tasks"].append({"name": "extra exam", "duties": [{"date": "2026-12-26", "do": "exam"}]})
    _one("planned twice: readiness run and extra exam", *s)


def test_504_a_before_live_item_on_no_day():
    s = _state(); s[0][504] = _r(504, "2026-12-21", market="both")
    _one("flag 504 (item 504) is open before the live day and is on no day of the plan", *s)


def test_days_that_differ_or_have_passed_or_closed_work_still_planned():
    s = _state(); s[0][505]["due"] = "2026-12-28"
    _one("is due Mon 28 Dec on the open list and Sat 26 Dec in the plan", *s)
    _one("the open list says Mon 28 Dec", *s)
    s = _state(); s[0][505]["due"] = "2026-12-18"
    _one("was due Fri 18 Dec and is still open", *s)
    s = _state(); s[0][505]["status"] = "DONE"
    _one("is closed, and the plan still has it", *s)
    _one("that item is not open", *s)
    s = _state()
    _one("does not name flag 505", s[0], s[1], "| Sat 26 Dec | lands | 5 |", *s[3:])


def test_a_range_on_the_page_names_every_flag_in_it():
    assert {471, 472, 473, 474} <= L.named("| Sat 19 Dec | done | 468, 471-474, 482 |") and 475 not in L.named("471-474")


def test_branches_gone_landed_or_left_behind():
    s = _state(); _one("which does not exist", *s[:4], {})
    _one("has already landed", *s[:4], {"india-ask-1226": {"ahead": 0, "last": "2026-12-19"}})
    br = {**s[4], "forgotten-1218": {"ahead": 1, "last": "2026-12-18"}, "old-1012": {"ahead": 1, "last": "2026-10-12"}}
    bad = _all(*s[:4], br)
    assert len(bad) == 1 and "forgotten-1218" in bad[0]                # an old one is housekeeping, not a daily line


def test_a_task_changed_stopped_or_without_a_card():
    s = _state()
    _one("was changed after its card was written", *s, seen=[{"id": "trig_a", "enabled": True, "updated_at": "2026-12-20T10:00:00Z"}])
    _one("has a card and is not running", *s, seen=[{"id": "trig_a", "enabled": False, "updated_at": "2026-12-19T21:00:00Z"}])
    _one("with no card: 'new one'", *s, seen=[{"id": "trig_a", "enabled": True, "updated_at": "2026-12-19T21:00:00Z"}, {"id": "trig_z", "name": "new one", "enabled": True}])


def test_585_a_list_older_than_the_card_cannot_call_its_task_missing():
    # 24 Dec 2026: the tasks were listed at 14:35 UTC; build 32's task was set up at 14:48; the afternoon read that list and filed 585
    s = _state(); s[3]["tasks"][0]["updated_at"] = "2026-12-24T14:48:39"
    at = dt.datetime(2026, 12, 24, 14, 35, tzinfo=dt.timezone.utc)
    bad = L.check_tasks(s[0], s[3], TODAY, [], at)
    assert not any("not running" in x for x in bad), bad
    assert any("set up after the tasks were listed" in x for x in bad), bad
    # a list made after the card still says a missing task is missing
    bad = L.check_tasks(s[0], s[3], TODAY, [], at + dt.timedelta(hours=1))
    assert any("has a card and is not running" in x for x in bad), bad


def test_22_dec_a_one_off_that_fired_on_its_day_is_not_stopped():
    s = _state(); s[3]["tasks"][0]["once"] = TODAY.isoformat()
    fired = [{"id": "trig_a", "enabled": False, "ended_reason": "run_once_fired", "updated_at": "2026-12-19T21:00:00Z"}]
    assert not any("not running" in x for x in _all(*s, seen=fired))
    _one("has a card and is not running", *s, seen=[{"id": "trig_a", "enabled": False, "updated_at": "2026-12-19T21:00:00Z"}])
    _one("has a card and is not running", *s, seen=[])                  # gone before its day ended, and not fired: still said


def test_22_dec_a_duty_on_its_own_day_whose_item_closed_was_done():
    s = _state(); s[3]["tasks"][0]["duties"].append({"date": TODAY.isoformat(), "do": "build", "flags": [406]}); s[0][406]["status"] = "DONE"
    assert not any("that item is not open" in x for x in _all(*s))
    s[3]["tasks"][0]["duties"][-1]["date"] = "2026-12-21"                 # a later day: it is said
    _one("that item is not open", *s)


def test_an_item_after_every_runs_last_day_is_said_in_time():
    s = _state(); s[0][454] = _r(454, "2027-02-01", "DATE"); s[3]["tasks"][0]["ends"] = "2026-12-31"
    assert not any("454" in x for x in _all(*s))                       # too early to say
    s[0][454]["due"] = "2027-01-12"
    _one("after the last day of every run that works the list", *s)


def test_a_check_that_could_not_read_never_passes(monkeypatch, capsys):
    monkeypatch.setattr(L, "read_rows", lambda: (_ for _ in ()).throw(RuntimeError("the open list could not be read")))
    assert L.main([]) == 2 and "NOT DONE" in capsys.readouterr().out


def test_the_real_cards_are_whole():
    cards = json.loads((REG / "scheduled_tasks_v1.json").read_text())
    ids = [t["id"] for t in cards["tasks"] if t.get("id")]
    assert len(ids) == len(set(ids)) and not set(ids) & set(cards["not_ananta"])
    for t in cards["tasks"]:
        assert t["name"] and all(L.d(x["date"]) and x["do"] for x in t["duties"]) and (t.get("updated_at") or not t.get("id"))
        assert t.get("once") or t.get("when"), t["name"]
    assert copy.deepcopy(cards)["standing"] == {"279": "restart"}


def test_a_branch_made_this_morning_has_not_landed(tmp_path):
    """23 Dec 2026: four jobs were taken in hand on a branch with no commit yet, and the check said of each that its branch had already landed."""
    import subprocess

    rows = {566: {"flag": 566, "status": "PLANNED", "text": "Three loose ends", "note": "In hand, on branch memory-1223"}}
    at = dt.date(2026, 12, 23)
    says = lambda b: [x for x in L.check_branches(rows, {"memory-1223": b}, at) if "landed" in x]          # noqa: E731
    assert says({"ahead": 0, "last": "2026-12-23", "begun": False}) == []
    assert "has already landed" in says({"ahead": 0, "last": "2026-12-23", "begun": True})[0] and says({"ahead": 0, "last": "2026-12-22"}), "a landed one is still said"
    git = lambda *a: subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", *a], capture_output=True, text=True, check=True)     # noqa: E731
    git("init", "-q", "-b", "jarvis-4")
    git("commit", "-q", "--allow-empty", "-m", "home")
    git("branch", "memory-1223")
    git("checkout", "-q", "-b", "times-1226")
    git("commit", "-q", "--allow-empty", "-m", "work")
    got = L.read_branches(tmp_path)
    assert got["memory-1223"]["begun"] is False and got["times-1226"]["begun"] is True and got["times-1226"]["ahead"] == 1
