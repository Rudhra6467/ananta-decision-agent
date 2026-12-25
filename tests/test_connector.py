"""11 Dec 2026: the read-only connector for Claude Duet (jarvis/service/connector.py). It is off without a key, a wrong key learns nothing,
it speaks MCP, every tool reads Ananta's records, and nothing it does changes a byte of the records, the India data or the database."""
import hashlib
import json
import logging
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from jarvis.service import connector, core, requests_log

KEY = "k" * 20 + "Ab3_x-Yz9" * 4                                   # a test key, 56 characters
SESSION, DAY = "2026-12-11", "2026-12-10"


def _tree_hash(*roots: Path) -> str:
    h = hashlib.sha256()
    for root in roots:
        for p in sorted(root.rglob("*")):
            if p.is_file():
                h.update(str(p.relative_to(root)).encode())
                h.update(p.read_bytes())
    return h.hexdigest()


@pytest.fixture
def world(tmp_path, monkeypatch):
    rec, data, agent = tmp_path / "records", tmp_path / "india_data", tmp_path / "agent"
    reg = rec / "india" / "registrations"
    (reg / "prelive" / "dryrun").mkdir(parents=True)
    (rec / "docs").mkdir(parents=True)
    agent.mkdir()
    (tmp_path / "outside.md").write_text("not a record")
    rm = {"built_at": "2026-12-11T03:30:00+00:00", "data_through": DAY, "next_session": SESSION, "brief": ["Options line: no trade."],
          "market": {"words": "Nifty closed flat.", "trend_state": "range"},
          "sp1": {"status": "ok", "date": DAY, "words": "No trade: the signal was not there.", "decisions": [], "book": {"sessions": 12},
                  "capital_inr": 500000},
          "stock_book": {"open_positions": 2, "positions": [{"symbol": "TCS", "units": 3}]},
          "decisions_today": {"chosen": [{"symbol": "INFY"}]},
          "research": {"gate_counters": {"D15": 4, "D16": 1, "D32": 0}, "gate": {"g02": "4 of 30"}},
          "jobs": {"jobs": [{"label": "paper", "ok": True}, {"label": "news", "ok": False, "problems": ["late"]}]},
          "guardrails": {"max_loss_inr": 5000}, "reconstruction": {"words": "a quiet day"}, "learning": [], "notable_results": []}
    (data / "readmodel").mkdir(parents=True)
    (data / "readmodel" / "latest.json").write_text(json.dumps(rm))
    facts = {"session": SESSION, "nifty": 24000, "plan": "no trade"}
    words = "Nifty at 24000; no trade planned."
    sha = hashlib.sha256((words + json.dumps(facts, sort_keys=True, default=str)).encode()).hexdigest()
    mv = {**facts, "words": words, "review": "agrees", "words_at": "08:10", "sealed": {"sha256": sha, "at": "08:11", "before_open": True}}
    (data / "paper" / "morningview").mkdir(parents=True)
    for n in (SESSION, "latest"):
        (data / "paper" / "morningview" / f"{n}.json").write_text(json.dumps(mv))
    dr = {"day": DAY, "decisions": [{"index": "BANKNIFTY", "dry_run": {"done": True, "would_send": {"qty": 15}}}], "nothing_sent": True}
    (reg / "prelive" / "dryrun" / f"dryrun_{DAY}.json").write_text(json.dumps(dr))
    (reg / "prelive" / "dryrun" / f"dryrun_{DAY}_realtime.json").write_text(json.dumps(dr))
    (reg / "prelive" / "T3_2026-12-09.md").write_text("# T3\nResult: **PASS**. The order path held.\n")
    (reg / "prelive" / "T4_2026-12-09.md").write_text("# T4\nResult: FAIL: the margin read was late.\n")
    (reg / "prelive" / "golive_read_2026-12-04.md").write_text("# Go-live read\nNot yet.\n")
    (reg / "pass_marks_v1.md").write_text("# Pass marks\n\n## Before\nx\n\n## Going live (Madhav, 23 Nov 2026)\n1. Kite signed in.\n2. Cap set.\n\n## After\ny\n")
    (reg / "golive_plan_v1.md").write_text("# Plan\nTen sessions of dry run.\n")
    (reg / "liveready_plan_v1.json").write_text(json.dumps({"next_read": {"words": "21 Dec: the live-ready read"}, "live_date_words": "No live date yet.",
                                                            "days": [{"date": "2026-12-12", "day": "Sat 12 Dec", "what": "restart check", "flags": [5]}]}))
    j = core.Jarvis(agent, owner_email="owner@x.com", password_hash=core.hash_password("correct horse 1"), secret="s" * 40)
    requests_log.add(j, "data", "Check the Saturday restart.", waits="YOU")
    j.db.con.close()
    monkeypatch.setenv("ANANTA_RECORDS", str(rec))
    monkeypatch.setenv("ANANTA_INDIA_DATA", str(data))
    monkeypatch.setenv("JARVIS_AGENT_DIR", str(agent))
    monkeypatch.setenv("ANANTA_CONNECTOR_KEY", KEY)
    from jarvis.service import app as crypto_app

    return {"rec": rec, "data": data, "agent": agent, "client": TestClient(crypto_app.app), "tmp": tmp_path}


def rpc(client, method, params=None, mid=1, key=KEY, **kw):
    return client.post(f"/mcp/{key}", json={"jsonrpc": "2.0", "id": mid, "method": method, **({"params": params} if params else {})}, **kw)


def call(client, name, args=None):
    r = rpc(client, "tools/call", {"name": name, "arguments": args or {}})
    assert r.status_code == 200, r.text
    res = r.json()["result"]
    return res, json.loads(res["content"][0]["text"]) if not res["isError"] else res["content"][0]["text"]


def test_off_without_a_key_and_a_wrong_key_learns_nothing(world, monkeypatch):
    c = world["client"]
    unknown = c.post("/no-such-page", json={})
    wrong = rpc(c, "tools/list", key="x" * len(KEY))
    assert wrong.status_code == 404 and wrong.json() == unknown.json()
    assert c.post("/mcp", json={}).status_code in (404, 405)
    monkeypatch.setenv("ANANTA_CONNECTOR_KEY", "")
    assert rpc(c, "tools/list").status_code == 404
    monkeypatch.setenv("ANANTA_CONNECTOR_KEY", "short")
    assert rpc(c, "tools/list", key="short").status_code == 404           # a key under 32 characters never opens it


def test_speaks_mcp(world):
    c = world["client"]
    r = rpc(c, "initialize", {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "t", "version": "1"}})
    assert r.status_code == 200
    res = r.json()["result"]
    assert res["protocolVersion"] == "2025-06-18" and "tools" in res["capabilities"] and res["serverInfo"]["name"] == "ananta-readonly"
    assert rpc(c, "initialize", {"protocolVersion": "2024-11-05"}).json()["result"]["protocolVersion"] == "2024-11-05"
    note = c.post(f"/mcp/{KEY}", json={"jsonrpc": "2.0", "method": "notifications/initialized"})
    assert note.status_code == 202
    assert rpc(c, "ping").json()["result"] == {}
    assert rpc(c, "resources/list").json()["error"]["code"] == -32601
    assert c.get(f"/mcp/{KEY}").status_code == 405
    assert c.delete(f"/mcp/{KEY}").status_code == 405
    assert c.post(f"/mcp/{KEY}", content=b"{not json").status_code == 400
    tools = rpc(c, "tools/list").json()["result"]["tools"]
    assert {t["name"] for t in tools} == set(connector.TOOLS)
    for t in tools:
        a = t["annotations"]
        assert a["readOnlyHint"] is True and a["destructiveHint"] is False and t["inputSchema"]["type"] == "object"


def test_a_web_page_cannot_call_it(world):
    c = world["client"]
    assert rpc(c, "tools/list", headers={"Origin": "https://evil.example"}).status_code == 403
    assert rpc(c, "tools/list", headers={"Origin": "https://claude.ai"}).status_code == 200


def test_every_tool_reads_and_nothing_changes(world):
    c = world["client"]
    roots = (world["rec"], world["data"], world["agent"])
    before = _tree_hash(*roots)

    _, o = call(c, "overview")
    assert o["as_of"]["data_through"] == DAY and o["gate"]["clean_sessions_D15"] == 4
    assert [j["label"] for j in o["jobs"]["problems"]] == ["news"] and o["jobs"]["total"] == 2

    _, s = call(c, "last_session")
    assert s["options_line"]["words"].startswith("No trade") and s["stock_decisions"]["chosen"] == [{"symbol": "INFY"}]

    _, d = call(c, "dry_run")
    assert d["day"] == DAY and d["nothing_sent_everywhere"] is True and d["morning_after"]["decisions"][0]["index"] == "BANKNIFTY"
    res, _ = call(c, "dry_run", {"day": "../../etc"})
    assert res["isError"]

    _, m = call(c, "morning_note")
    assert m["note"]["words"].startswith("Nifty at 24000") and m["facts"]["nifty"] == 24000
    assert m["seal"]["matches"] is True and "words" not in m["facts"]
    _, m2 = call(c, "morning_note", {"session": SESSION})
    assert m2["seal"]["matches"] is True

    _, w = call(c, "what_needs_me")
    assert any("Saturday restart" in x["line"] for x in w["open_list"]["you"]), w
    assert "Not live-ready yet" in w["live_ready"]["line"]

    _, b = call(c, "paper_books")
    assert b["paper_only"] is True and b["stock_book"]["open_positions"] == 2 and b["options_book"]["capital_inr"] == 500000

    _, e = call(c, "evidence")
    tests = {t["test"]: t["result"] for t in e["prelive_tests"]["tests"]}
    assert tests == {"T3": "PASS", "T4": "FAIL"} and e["gate"]["counters"]["D15"] == 4

    _, g = call(c, "golive_checklist")
    assert g["checklist"]["text"].startswith("## Going live") and "Cap set" in g["checklist"]["text"] and "## After" not in g["checklist"]["text"]
    assert g["latest_read"]["source"].endswith("golive_read_2026-12-04.md") and "live-ready" in g["live_ready"]["line"]

    _, r = call(c, "read_record", {"path": "india/registrations/pass_marks_v1.md"})
    assert "Going live" in r["text"]
    _, top = call(c, "read_record")
    assert top["recent"]
    _, folder = call(c, "read_record", {"path": "india/registrations/prelive"})
    assert "T3_2026-12-09.md" in folder["files"]

    assert _tree_hash(*roots) == before                                  # not one byte changed


def test_morning_note_seal_catches_a_change(world):
    p = world["data"] / "paper" / "morningview" / "latest.json"
    mv = json.loads(p.read_text())
    mv["nifty"] = 25000
    p.write_text(json.dumps(mv))
    _, m = call(world["client"], "morning_note")
    assert m["seal"]["matches"] is False


@pytest.mark.parametrize("path", ["../outside.md", "india/registrations/../../../outside.md", "/etc/passwd", "secrets/x.md",
                                  "india/registrations/liveready_plan_v1.py", "india/../india/registrations/../../../outside.md"])
def test_read_record_stays_inside_the_records(world, path):
    res, text = call(world["client"], "read_record", {"path": path})
    assert res["isError"], (path, text)


def test_read_record_does_not_follow_a_link_out(world):
    link = world["rec"] / "docs" / "out.md"
    link.symlink_to(world["tmp"] / "outside.md")
    res, _ = call(world["client"], "read_record", {"path": "docs/out.md"})
    assert res["isError"]


def test_missing_records_say_missing(world):
    (world["data"] / "readmodel" / "latest.json").unlink()
    _, o = call(world["client"], "overview")
    assert o["read_model"]["status"] == "missing"


def test_a_tool_cannot_write_the_database(world):
    j = connector._ro()
    try:
        with pytest.raises(Exception, match="readonly"):
            j.db.execute("INSERT INTO failed_logins (t) VALUES (1)")   # the real table has (t, email): name the column
    finally:
        j.close()


def test_the_key_never_reaches_the_log():
    rec = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                            ("1.2.3.4:5", "POST", f"/mcp/{KEY}", "1.1", 200), None)
    connector._HideKey().filter(rec)
    assert KEY not in rec.getMessage() and "/mcp/<key>" in rec.getMessage()


def test_the_connector_has_no_write_call():
    src = Path(connector.__file__).read_text()
    code = "\n".join(line.split("#")[0] for line in src.splitlines())
    sql = [r"\bINSERT\s+INTO\b", r"\bUPDATE\s+\w+\s+SET\b", r"\bDELETE\s+FROM\b", r"\b(CREATE|DROP|ALTER)\s+TABLE\b"]
    assert not [b for b in sql if re.search(b, code)], "SQL that writes"
    banned = [r"\.write_text\(", r"\.write_bytes\(", r"open\([^)]*['\"][wa]", r"\.commit\(",
              r"\.unlink\(", r"\.mkdir\(", r"rmtree", r"apply_closes", r"openlist\.collect", r"openlist\.short", r"requests_log\.(add|set_status)",
              r"orders", r"kite", r"subprocess"]
    found = [b for b in banned if re.search(b, code, re.I)]
    assert not found, found


# ---------------------------------------------------------------------------------------- 11 Dec 2026: the check and the outside review

def test_the_library_is_never_read(world):
    lib = world["rec"] / "docs" / "library"
    lib.mkdir()
    (lib / "book.md").write_text("sealed reading")
    for path in ("docs/library/book.md", "docs/library", "docs/Library/book.md"):
        r = rpc(world["client"], "tools/call", {"name": "read_record", "arguments": {"path": path}}).json()["result"]
        assert r["isError"], path
    listed = call(world["client"], "read_record", {"path": "docs"})[1]
    assert "library" not in listed["folders"]
    recent = call(world["client"], "read_record")[1]["recent"]
    assert not any("library" in x["path"] for x in recent)


def test_a_nan_in_a_record_is_null_not_a_500(world):
    p = world["data"] / "readmodel" / "latest.json"
    p.write_text(p.read_text().replace('"capital_inr": 500000', '"capital_inr": NaN'))
    r = rpc(world["client"], "tools/call", {"name": "last_session", "arguments": {}})
    assert r.status_code == 200
    res = r.json()["result"]
    assert not res["isError"] and "NaN" not in res["content"][0]["text"]


def test_bad_input_gets_a_json_rpc_error(world):
    c = world["client"]
    r = c.post(f"/mcp/{KEY}", json={"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": [1]})
    assert r.status_code == 200 and r.json()["error"]["code"] == -32602
    deep = "[" * 100000 + "]" * 100000
    r = c.post(f"/mcp/{KEY}", content=deep, headers={"content-type": "application/json"})
    assert r.status_code in (400, 413)
    assert c.post(f"/mcp/{KEY}", json=[]).status_code == 400
    assert c.post(f"/mcp/{KEY}", json=[{"jsonrpc": "2.0", "id": i, "method": "ping"} for i in range(21)]).status_code == 400
    assert c.post(f"/mcp/{KEY}", json={"jsonrpc": "2.0", "id": 3, "result": {}}).status_code == 202


def test_a_wrong_key_gets_404_whatever_the_method(world):
    c = world["client"]
    for m in ("GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"):
        assert c.request(m, "/mcp/" + "x" * 50).status_code == 404, m
        assert c.request(m, "/mcp").status_code == 404, m
    assert c.put(f"/mcp/{KEY}").status_code == 405


def test_the_key_can_come_in_a_header(world, monkeypatch):
    from jarvis.service import app as crypto_app

    class _Main:                                                    # the app's sign-in check: a connector key is no sign-in token
        def check(self, token, touch=False):
            raise core.AuthError("bad token")
    monkeypatch.setattr(crypto_app, "_main", lambda: _Main())
    c = world["client"]
    ok = {"jsonrpc": "2.0", "id": 1, "method": "ping"}
    assert c.post("/mcp", json=ok, headers={"Authorization": f"Bearer {KEY}"}).json() == {"jsonrpc": "2.0", "id": 1, "result": {}}
    assert c.post("/mcp", json=ok, headers={"x-api-key": KEY}).json()["result"] == {}
    assert c.post("/mcp", json=ok, headers={"Authorization": "Bearer " + "y" * 56}).status_code == 404
    assert c.post("/mcp", json=ok).status_code == 404


def test_the_log_filter_masks_any_letter_case():
    rec = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d',
                            ("1.2.3.4:5", "POST", f"/MCP/{KEY}", "1.1", 404), None)
    connector._HideKey().filter(rec)
    assert KEY not in rec.getMessage()


def test_the_read_only_stand_in_has_no_dir():
    assert not hasattr(connector._ReadOnly, "dir"), "jarvis/feed.py would create universe_bars.sqlite through j.dir"


def test_the_filter_is_on_uvicorns_access_logger():
    assert any(isinstance(f, connector._HideKey) for f in logging.getLogger("uvicorn.access").filters)


def test_523_a_long_last_session_reaches_claude_whole_with_its_largest_part_outlined(world):
    """21 Dec 2026 (flag 523, P6): the answer was cut at MAX_CHARS and its last two parts (learning, shadow trader) never arrived."""
    p = world["data"] / "readmodel" / "latest.json"
    rm = json.loads(p.read_text())
    rm["reconstruction"] = {"words": "a busy day", "trips": [{"symbol": f"S{i}", "why": "x" * 400} for i in range(300)]}
    rm["learning"] = [{"note": "the learning note stands"}]
    rm["shadow_trader"] = {"words": "the shadow trader's record stands"}
    p.write_text(json.dumps(rm))
    out = connector.last_session({})
    assert connector.lost_in_the_cut(out) == []
    assert out["learning"] == rm["learning"] and out["shadow_trader"] == rm["shadow_trader"]
    assert out["reconstruction"]["outline_only"] and out["reconstruction"]["words"] == "a busy day"
    assert "part='reconstruction'" in out["reconstruction"]["whole"]
    whole = connector.last_session({"part": "reconstruction"})
    assert connector.lost_in_the_cut(whole) == [] and "learning" not in whole and "part='reconstruction.trips'" in whole["reconstruction"]["trips"]
    trips = [connector.last_session({"part": f"reconstruction.trips:{n}"}) for n in (1, 2, 3)]         # 120,000 letters: three pages, each whole (565, S11)
    assert trips[0]["pages"] == 3 and sum((x["reconstruction.trips"] for x in trips), []) == rm["reconstruction"]["trips"]
    assert all(connector.lost_in_the_cut(x) == [] for x in trips)
    assert "error" in connector.last_session({"part": "nothing"})
    _, s = call(world["client"], "last_session", {"part": "learning"})
    assert s["learning"] == rm["learning"]


# ---------------------------------------------------------------- 25 Dec 2026, what the second Claude found (565, S11)
def test_565_a_part_that_outgrows_the_limit_still_arrives(monkeypatch):
    """The learning notes grow about 1,000 letters a session: asked for alone, they would have been cut again after one or two more."""
    rows = [{"day": f"2026-12-{i % 28 + 1:02d}", "who": f"trader {i}", "words": "x" * 180} for i in range(400)]
    rm = {"data_through": "2026-12-28", "learning": {"line": "short", "league": {"informed": {"rows": rows, "note": "kept"}}}, "reconstruction": {f"f{i}": ["y" * 60] * 20 for i in range(60)},
          "market": {"close_revised": {"words": "Zerodha revised Nifty's 2026-12-24 close: 25,280.40, not 25,263.65 as first read"}}}
    monkeypatch.setattr(connector, "_read_model", lambda: rm)
    out = connector.last_session({"part": "learning"})
    assert connector._size(out) <= connector.MAX_CHARS and not connector.lost_in_the_cut(out)
    assert "part='learning.league'" in out["learning"]["league"] and out["learning"]["line"] == "short"
    assert "revised" in out["nifty_close_revised"]                                    # S10: the decisions stand on the first read
    got, p = [], 1
    while True:                                                                      # every row arrives, page by page, none twice
        o = connector.last_session({"part": f"learning.league.informed.rows:{p}"})
        assert connector._size(o) <= connector.MAX_CHARS, connector._size(o)
        got += o["learning.league.informed.rows"]
        if p == o["pages"]:
            break
        p += 1
    assert got == rows and p >= 2 and o["entries"] == 400
    assert connector.last_session({"part": "learning.league.informed.note"})["learning.league.informed.note"] == "kept"
    assert "informed" in connector.last_session({"part": "learning.league.nothing"})["error"]


def test_565_an_outline_names_what_it_leaves_out(monkeypatch):
    """With a large reconstruction 41 fields vanished from the outline without a word."""
    big = {f"f{i}": ["y" * 60] * 20 for i in range(60)}
    o = connector._outline("last_session", "reconstruction", {**big, "ananta_missed": ["z" * 70] * 19, "headline": "one line"})
    named = set(o) | set(o.get("not_shown_here") or [])
    assert set(big) | {"ananta_missed", "headline"} <= named and connector._size(o) < 9_000


def test_565_claude_may_ask_for_every_piece_an_outline_names():
    """A list of allowed names in the tool's own form would refuse 'learning.league.informed' and 'learning.league.informed.rows:2'."""
    from jarvis.service import connector as C

    part = C.TOOLS["last_session"]["input"]["properties"]["part"]
    assert part["type"] == "string" and "enum" not in part and "learning.league.informed" in part["description"] and ":2" in part["description"]


def test_565_long_texts_and_long_entries_come_whole_in_pieces():
    """Round 2: a long text sent whole was cut again and no test saw it; one entry of 70,514 letters was cut; a name with a dot or a colon could not be asked for."""
    from jarvis.service import connector as C

    text = "".join(f"{i:06d} " for i in range(20_000))
    parts = {"learning": {"note": text, "rows": [{"n": 0}, {"long": "x" * 70_514, "short": 1}, {"n": 2}], "a.b": {"c": 5}, "16:30": [1, 2]}}
    got, p = "", 1
    while True:
        r = C.one_part("last_session", f"learning.note:{p}", parts)
        assert C._size(r) < C.MAX_CHARS and r["page"] == p
        got += r[next(iter(r))]
        if p == r["pages"]:
            break
        p += 1
    assert got == text and p > 1
    r = C.one_part("last_session", "learning.rows", parts)
    row = r["learning.rows"][1]
    assert C._size(r) < C.MAX_CHARS and row["outline_only"] and row["short"] == 1 and "learning.rows.1.long" in row["long"] and r["learning.rows"][2] == {"n": 2}
    whole = "".join(C.one_part("last_session", f"learning.rows.1.long:{i}", parts)["learning.rows.1.long"] for i in range(1, C.one_part("last_session", "learning.rows.1.long", parts)["pages"] + 1))
    assert whole == "x" * 70_514
    assert C.one_part("last_session", "learning.a.b.c", parts) == {"learning.a.b.c": 5} and C.one_part("last_session", "learning.16:30", parts)
    assert "error" in C.one_part("last_session", "learning.rows.9", parts)


def test_565_the_overview_reads_the_jobs_as_the_app_does(monkeypatch):
    """S32: Claude's daily check heard of a failure that a clean run had already cleared."""
    import sys
    import types as T

    from jarvis.service import connector as C

    rm = {"built_at": "2026-12-25T10:20:00+00:00", "jobs": {"jobs": [{"label": "factmap", "ok": False, "problems": ["exit 1"]}], "signin": "automatic"}}
    fresh = T.SimpleNamespace(now_list=lambda r: {"jobs": [{"label": "factmap", "ok": True, "problems": []}], "checked": "read at 4:05 pm", "cleared": ["factmap: ran again"], "live": True})
    monkeypatch.setitem(sys.modules, "jarvis.india.jobsnow", fresh)
    monkeypatch.setattr(sys.modules["jarvis.india"], "jobsnow", fresh, raising=False)
    monkeypatch.setattr(C, "_read_model", lambda: rm)
    o = C.overview({})["jobs"]
    assert o["problems"] == [] and o["ok"] == o["total"] == 1 and o["checked"] == "read at 4:05 pm" and o["over_since_the_build"] == ["factmap: ran again"]
    fresh.now_list = lambda r: 1 / 0
    o = C.overview({})["jobs"]
    assert [x["label"] for x in o["problems"]] == ["factmap"] and "at the read model's build" in o["checked"]


def test_565_what_went_wrong_and_is_no_jobs_fault_reaches_claude(monkeypatch):
    """S57: a repair kept only the lines of the morning's list that named a job that is down, and a full disk, a backup with holes and a failed replay fell
    out of Claude's overview in silence. Whoever filters this list next: what is not about a job stays."""
    from jarvis.service import connector as C

    others = ["disk: only 12 GB free (the floor is 30 GB); clear space before the recorder fills it", "backup: 41 files missing in R2, 2 with a different size",
              "SP1 nightly replay 2026-12-24: FAIL (the live choice was D2, the same bars give D3)", "missed movers: no manifest for 2026-12-24"]
    monkeypatch.setattr(C, "_read_model", lambda: {"built_at": "2026-12-25T10:20:00+00:00", "jobs": {"jobs": [], "lost": others + ["nightly: lost run: due 05:20"]}})
    monkeypatch.setattr(C, "_jobs_now", lambda r: {"jobs": [{"label": "nightly", "ok": False, "problems": ["exit 1"]}], "checked": "now", "cleared": []})
    got = C.overview({})["jobs"]["lost"]
    assert [x for x in others + ["nightly: lost run: due 05:20"] if x not in got] == []
