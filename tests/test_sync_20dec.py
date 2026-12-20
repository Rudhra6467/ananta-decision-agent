"""20 Dec 2026 (Madhav: "Everything should be up to date, connected and in sync between app, Claude and backend"). Three places where one
part did not know what another had written: the connector's latest read, the plain line of a before-live item, and Done offered on a question."""
import json

import pytest

from jarvis.service import connector, openlist, places, requests_log


def test_the_connector_gives_the_newest_read_whatever_its_name(tmp_path):
    for n in ("golive_read_2026-12-04.md", "liveready_read_2026-12-20.md", "exam_read_2026-12-21.md", "dryrun_read_404_2026-12-22.md"):
        (tmp_path / n).write_text(n)
    assert connector.newest_read(tmp_path).name == "liveready_read_2026-12-20.md"
    (tmp_path / "golive_read_2027-01-10.md").write_text("x")
    assert connector.newest_read(tmp_path).name == "golive_read_2027-01-10.md"
    assert connector.newest_read(tmp_path / "none") is None


def test_what_is_left_says_each_item_in_its_plain_line(tmp_path, monkeypatch):
    p = tmp_path / "plan.json"
    p.write_text(json.dumps({"days": [{"date": "2026-12-24", "day": "Thu 24 Dec", "what": "x", "flags": [510, 9]}]}))
    rows = {591: {"num": 591, "status": "OPEN", "text": "[Indian market · list] Found 20 Dec 2026 by the read. Nothing runs it.", "line": "Nothing yet runs the live steps."},
            90: {"num": 90, "status": "OPEN", "text": "[Indian market · list] An old item with no line.", "line": None}}
    monkeypatch.setattr(requests_log, "_select", lambda j, w, a: [rows[a[0]]])
    got = openlist.liveready(None, path=p)["open_by_day"][0]["open"]
    assert [x["line"] for x in got] == ["Nothing yet runs the live steps.", "An old item with no line."]


@pytest.mark.parametrize("line,advice,step", [
    ("Your money stops must be on from the first live options order. Shall I correct the steps?", "Yes. It changes the steps, not your rules.", False),
    ("Your step: add the connector in Duet.", "Yes, when you have two minutes.", True),
    ("Your step in early January: sell the stocks.", None, True),
    ("Shall Ananta keep this book?", "Keep it as the next step.", False)])
def test_done_is_offered_only_for_his_own_step(line, advice, step):
    it = {"key": "ask:592", "id": "flag 511", "line": line, "advice": advice, "market": "india"}
    assert places.own_step(it) is step
    ids = [a["id"] for a in places.you_rows({"you": [it]}, "india")[0]["to"]["sheet"]["answers"]]
    assert ("done" in ids) is step and ("yes" in ids) is (not step)


def test_claude_is_shown_every_open_item_india_first(monkeypatch):
    rows = [{"id": f"flag {n}", "kind": "WORK", "market": "crypto" if n < 10 else "india", "line": "x"} for n in range(1, 41)]

    class J:
        def close(self): pass
    monkeypatch.setattr(connector, "_ro", lambda: J())
    monkeypatch.setattr(openlist, "_board", lambda j, now: rows)
    monkeypatch.setattr(openlist, "_due", lambda j: [])
    got = connector.what_needs_me({})["open_list"]["work"]
    assert len(got) == 40 and got[0]["market"] == "india" and got[-1]["market"] == "crypto"


def test_claude_and_ananta_read_the_tests_with_one_reader(tmp_path, monkeypatch):
    from jarvis.india import ask
    d = tmp_path / "india" / "registrations" / "prelive"
    d.mkdir(parents=True)
    (d / "T14_2026-12-01.md").write_text("Result: FAIL. late notes")
    (d / "T14_rerun_2026-12-13.md").write_text("**T14: PASS.** all three arrived")
    monkeypatch.setattr(connector, "records", lambda: tmp_path)
    got = connector._prelive_tests()
    assert got["passed"] == ["T14"] and got["failed"] == [] and got["tests"] == ask.latest_tests(d)["prelive"]


def test_the_tests_and_the_replay_stand_before_the_long_studies(monkeypatch):
    monkeypatch.setattr(connector, "_read_model", lambda: {"research": {}})
    k = list(connector.evidence({}))
    assert max(k.index("prelive_tests"), k.index("nightly_replay")) < min(k.index("research"), k.index("notable_results"))


def test_the_old_macbook_is_back_only_when_it_answers(tmp_path, monkeypatch):
    import sqlite3

    from jarvis.service import health

    class J:
        db = sqlite3.connect(":memory:")
    said = []
    monkeypatch.setattr(health, "_note", lambda j, kind, part, title, body, push: said.append(title))
    monkeypatch.setattr(health, "crypto_frozen", lambda: False)
    r = {"ok": False, "detail": "silent", "answered": False}
    monkeypatch.setattr(health, "checks", lambda j, get=None, now=None: {"worker": dict(r)})
    for k in range(health.FAILS_TO_DOWN):
        health.watch(J, now=1000.0 + k)
    assert len(said) == 1 and "quiet" in said[0]
    r["ok"] = True                                   # just after a restart: the 2 hours of patience begin again, and it has still not answered
    health.watch(J, now=1200.0)
    assert len(said) == 1
    r["answered"] = True
    health.watch(J, now=1300.0)
    assert said[-1].startswith("Back")


def test_the_newest_stands_first_and_only_the_old_text_can_be_cut(tmp_path, monkeypatch):
    reg = tmp_path / "india" / "registrations"
    (reg / "prelive").mkdir(parents=True)
    (reg / "pass_marks_v1.md").write_text("# x\n## Going live\n" + "line. " * 5000)
    (reg / "golive_plan_v1.md").write_text("plan " * 9000)
    (reg / "prelive" / "liveready_read_2026-12-20.md").write_text("read " * 3000 + "HIS ANSWERS")
    monkeypatch.setattr(connector, "records", lambda: tmp_path)
    monkeypatch.setattr(connector, "_ro", lambda: (_ for _ in ()).throw(RuntimeError("no database in this test")))
    g = connector.golive_checklist({})
    assert list(g)[:2] == ["rule", "latest_read"] and list(g)[-1] == "plan"
    assert "HIS ANSWERS" in connector._capped(g) and connector.lost_in_the_cut(g) == ["plan"]
    assert connector.lost_in_the_cut({"a": 1}) == []
