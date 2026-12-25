"""The read-only connector: Ananta's own records for an outside reader (Claude Duet), over MCP (11 Dec 2026; Madhav: "Build the connector").

Why: Madhav wants a morning summary from Ananta's own records, an independent daily check of the morning note against the facts it was
written from (the "five clean days" gate read by an outside reader), and a walk through the go-live checklist on the day. Claude Duet reads
remote MCP servers ("Add custom connector"), so this is one: a few tools that each return a record as it is on disk, nothing computed anew.

THE RULES (kept by code, not by memory)
  1. Read only. Nothing here can place, change or cancel an order, change a setting, a switch or a risk limit, or write a file or a table.
     The Jarvis database is opened with SQLite's read-only mode (mode=ro), so even a helper that tries to write is refused by SQLite
     itself; files are only read. tests/test_connector.py checks that every tool leaves the records and the database byte for byte the same,
     and that this file has no write call in it.
  2. Locked by a long secret in the address: https://api.livetrading247.com/mcp/<key>. The key lives only in the Agent's .env
     (ANANTA_CONNECTOR_KEY, at least 32 characters; `python -m jarvis.service.core new-secret` makes one) and never in the repository,
     which is public. No key set: the connector does not exist (every /mcp address answers 404, like any unknown page). A wrong key gets the
     same 404. The key is cut out of the service's own log (`_HideKey`).
  3. Facts are passed on as the records hold them, with where each came from. A missing record says "missing" and never guesses.

MCP (the 2025-06-18 "streamable HTTP" transport, stateless): POST a JSON-RPC message, get one JSON answer back; GET and DELETE answer 405
(no server-sent stream, no sessions). Methods: initialize, ping, tools/list, tools/call; notifications get 202.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import logging
import os
import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Callable

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response

ROOT = Path(__file__).resolve().parents[2]
NAME, VERSION = "ananta-readonly", "1.0.0"
PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")       # newest first; an older client gets its own version back
MIN_KEY = 32
MAX_CHARS = 60_000                                            # one answer stays readable: longer records are cut and say so
READ_EXT = (".md", ".json", ".jsonl", ".txt", ".csv")
READ_ROOTS = ("india/registrations", "docs")                  # read_record's reach inside the records checkout
NEVER = (("docs", "library"),)                                # 11 Dec 2026 (the outside review): the knowledge library is never read, whatever the checkout holds
MAX_BATCH = 20
MAX_LIST = 80                                                 # 20 Dec 2026: 25 cut the newest items (512-515) off what Claude was shown, unsaid
OK_ORIGINS = re.compile(r"^https://([a-z0-9-]+\.)*(claude\.ai|claude\.com|anthropic\.com|livetrading247\.com)$")
router = APIRouter()


# ------------------------------------------------------------------------------------------------------------- where the records are

_LOADED: list = []


def _env(name: str, default: str) -> str:
    if not _LOADED:                                           # the same .env the service reads (core.from_env); never overrides what is set
        _LOADED.append(1)
        try:
            from dotenv import load_dotenv

            load_dotenv()
        except Exception:  # noqa: BLE001
            pass
    return os.getenv(name, default)


def records() -> Path:
    return Path(os.path.expanduser(_env("ANANTA_RECORDS", "~/code/ananta-records")))


def india_data() -> Path:
    return Path(os.path.expanduser(_env("ANANTA_INDIA_DATA", "~/ananta_data/india")))


def db_file() -> Path:
    return Path(os.path.expanduser(_env("JARVIS_AGENT_DIR", "."))) / "jarvis.sqlite"


def key() -> str:
    return _env("ANANTA_CONNECTOR_KEY", "").strip()


class _ReadOnly:
    """What the open-list helpers expect of Jarvis (.db and .now), over a connection SQLite itself keeps read-only.
    It has no .dir on purpose (11 Dec 2026, the outside review): jarvis/feed.py's _ro(j) reads j.dir and would create universe_bars.sqlite
    when it is missing; without .dir that helper fails and is caught, so nothing is written. tests/test_connector.py keeps it so."""

    def __init__(self, path: Path):
        from jarvis.service.core import SafeDB

        if not path.exists():
            raise FileNotFoundError(f"no database at {path.name}")
        self.db = SafeDB(sqlite3.connect(f"file:{path}?mode=ro", uri=True, check_same_thread=False, timeout=10))
        self.now = time.time

    def close(self) -> None:
        self.db.con.close()


def _plan() -> Path:
    return records() / "india" / "registrations" / "liveready_plan_v1.json"


def _ro() -> _ReadOnly:
    return _ReadOnly(db_file())


def _json_file(p: Path) -> Any:
    return json.loads(p.read_text())


def _missing(p: Path, why: str = "") -> dict:
    return {"status": "missing", "source": _where(p), **({"why": why} if why else {})}


def _where(p: Path) -> str:
    """A record's name for the reader: inside the records checkout as 'records <path>', inside the India data as 'india data <path>'."""
    for base, label in ((records(), "records"), (india_data(), "india data"), (ROOT, "agent")):
        try:
            return f"{label} {p.resolve().relative_to(base.resolve())}"
        except (ValueError, OSError):
            continue
    return p.name


def _read_model() -> dict:
    p = india_data() / "readmodel" / "latest.json"
    try:
        rm = _json_file(p)
    except (OSError, ValueError) as e:
        return _missing(p, f"{type(e).__name__}; the 22:30 paper job builds it")
    try:
        b = dt.datetime.fromisoformat(str(rm.get("built_at")).replace("Z", "+00:00"))
        b = b if b.tzinfo else b.replace(tzinfo=dt.timezone.utc)
        rm["age_hours"] = round((dt.datetime.now(dt.timezone.utc) - b).total_seconds() / 3600, 1)
    except (ValueError, TypeError):
        rm["age_hours"] = None
    rm["source"] = _where(p)
    return rm


def _pick(d: Any, *keys: str) -> dict:
    return {k: d.get(k) for k in keys if isinstance(d, dict) and k in d}


def _section(text: str, heading: str) -> str | None:
    """One '## ' section of a Markdown page, heading included."""
    m = re.search(rf"^## {re.escape(heading)}.*?(?=^## |\Z)", text, re.M | re.S)
    return m.group(0).strip() if m else None


def _jobs_now(rm: dict) -> dict:
    """The India jobs as they stand now, like the app and Ananta's own answer (jarvis/india/jobsnow.py, flag 506), with how fresh the look is. 25 Dec 2026
    (565, the second Claude's S32): Claude's overview kept the morning's list ("factmap, exit 1") while the app said all 25 were clean."""
    try:
        from jarvis.india import jobsnow
        n = jobsnow.now_list(rm)
        return {"jobs": n["jobs"], "checked": n["checked"], "cleared": n["cleared"]}
    except Exception:  # noqa: BLE001  the read model's own list stands, and is said to be that
        return {"jobs": (rm.get("jobs") or {}).get("jobs") or [], "checked": "judged at the read model's build (built_at)", "cleared": []}


def _still_lost(rm: dict, jobs: list) -> list:
    """The lost runs of the morning's build whose job is a problem still. 25 Dec 2026 (565, S45): "problems none" stood beside a lost run of the same job."""
    down = [str(x.get("label")) for x in jobs if not x.get("ok")]
    lost = (rm.get("jobs") or {}).get("lost") or []
    return [x for x in lost if any(re.search(rf"\b{re.escape(d)}\b", x if isinstance(x, str) else json.dumps(x, default=str)) for d in down)]


def _safe(fn: Callable[[], Any]) -> Any:
    try:
        return fn()
    except Exception as e:  # noqa: BLE001  one missing part never hides the rest
        return {"status": "unavailable", "why": f"{type(e).__name__}: {str(e)[:160]}"}


# ------------------------------------------------------------------------------------------------------------------------------- tools

def overview(args: dict) -> dict:
    """Where Ananta stands this morning: the read model's brief and age, the market line, the jobs, the clean-session gate, what waits."""
    rm = _read_model()
    if rm.get("status") == "missing":
        return {"read_model": rm, "waiting": _safe(lambda: _waiting_line())}
    research = rm.get("research") or {}
    now = _jobs_now(rm)
    jobs = now["jobs"]
    return {"as_of": {"built_at": rm.get("built_at"), "age_hours": rm.get("age_hours"), "data_through": rm.get("data_through"),
                      "next_session": rm.get("next_session"), "source": rm.get("source")},
            "brief": rm.get("brief"),
            "market": _pick(rm.get("market"), "words", "trend_state", "nifty_close", "vix_close", "newer_closes"),
            "options_line": (rm.get("sp1") or {}).get("words"),
            "jobs": {"problems": [j for j in jobs if not j.get("ok")], "ok": sum(1 for j in jobs if j.get("ok")), "total": len(jobs),
                     "checked": now["checked"], "over_since_the_build": now["cleared"],
                     "signin": (rm.get("jobs") or {}).get("signin"), "lost": _still_lost(rm, jobs)},
            "gate": {"clean_sessions_D15": (research.get("gate_counters") or {}).get("D15"), "counters": research.get("gate_counters"),
                     "g02": research.get("gate"), "meaning": "D15 counts clean sessions in a row toward the go-live gate (G02 wants 30)"},
            "guardrails": rm.get("guardrails"),
            "waiting": _safe(lambda: _waiting_line()),
            "how_to_read": "Facts as Ananta's own records hold them. Read last_session, morning_note and dry_run for the detail behind each line."}


def last_session(args: dict) -> dict:
    """The last session as recorded: the options line's decisions and book, the stock decisions, the nightly reconstruction."""
    rm = _read_model()
    if rm.get("status") == "missing":
        return {"read_model": rm}
    sp1 = rm.get("sp1") or {}
    head = {"data_through": rm.get("data_through"), "next_session": rm.get("next_session"), "built_at": rm.get("built_at"), "source": rm.get("source")}
    parts = {"options_line": _pick(sp1, "status", "date", "words", "decisions", "book", "inputs", "errors", "left_out", "capital_inr", "source"),
             "stock_decisions": _pick(rm.get("decisions_today"), "decided_at", "data_through", "chosen", "candidates", "inputs", "sha256", "source"),
             "reconstruction": rm.get("reconstruction"),
             "learning": rm.get("learning"),
             "shadow_trader": rm.get("shadow_trader")}
    revised = ((rm.get("market") or {}).get("close_revised") or {}).get("words")
    if revised:                                            # 25 Dec 2026 (565, S10): the decisions below stand on the first read; say which one is the close
        head["nifty_close_revised"] = revised
    part = str((args or {}).get("part") or "").strip()
    if part:
        return {**head, **one_part("last_session", part, parts)}
    return fit({**head, **parts}, list(parts), "last_session")


# 21 Dec 2026 (flag 523, the pattern book's P6: cut or dropped in silence). An answer longer than MAX_CHARS was cut at its end, and the parts
# that stood last (the learning notes, the shadow trader) never reached Claude. Now the largest part is outlined first (its short fields
# whole, each long list or table by its length, and how to ask for it whole) until the answer fits, so every part arrives.
FIT_CHARS = MAX_CHARS - 4_000


def _size(x: Any) -> int:
    return len(json.dumps(_clean(x), ensure_ascii=False, default=str, indent=1))


def _outline(tool: str, name: str, x: Any, most: int = 6_000) -> dict:
    """A part too long to send whole: its short fields as they are, each long one by its length and how to ask for it. What does not fit even so is
    named, never dropped in silence (25 Dec 2026, 565, the second Claude's S11: with a large reconstruction 41 fields vanished, "ananta_missed" among them)."""
    ask = f"{tool} with part='{name}'"
    if isinstance(x, dict):
        keep = {k: (f"{len(v)} entries: ask {tool} with part='{name}.{k}'" if isinstance(v, (list, dict)) and _size(v) > 1_500 else
                    f"{len(v)} letters: ask {tool} with part='{name}.{k}'" if isinstance(v, str) and len(v) > 1_500 else v) for k, v in x.items()}
        gone = []
        for k in sorted(keep, key=lambda k: -_size(keep[k])):
            if _size(keep) <= most:
                break
            gone.append(k); keep.pop(k)
        return {"outline_only": True, "whole": ask, **keep, **({"not_shown_here": [str(k) for k in x if k in gone]} if gone else {})}
    return {"outline_only": True, "whole": ask, "entries": len(x) if isinstance(x, (list, str)) else None}


def one_part(tool: str, path: str, parts: dict) -> dict:
    """One part by its name, or a part of it with dots ("learning.league.informed"), whole when it fits; a long list or text comes in pages (":2").
    25 Dec 2026 (565, S11): the learning notes grow about 1,000 letters a session, and asked for alone they were 1,000 letters from being cut again,
    at an answer that said "ask for one part"."""
    name, page = re.fullmatch(r"(.*?)(?::(\d+))?", path, re.S).groups()
    x, seen, steps = parts, [], name.split(".")
    while steps:
        if isinstance(x, (list, tuple)) and steps[0].isdigit() and int(steps[0]) < len(x):          # one entry of a list, by its number
            seen.append(steps[0]); x = x[int(steps.pop(0))]
            continue
        inside = x if isinstance(x, dict) else {}
        n = next((n for n in range(len(steps), 0, -1) if any(str(k) == ".".join(steps[:n]) for k in inside)), 0)          # a name may hold a dot of its own
        if not n:
            return {"error": f"no part {path!r}; " + (f"in {'.'.join(seen)} there are: " if seen else "the parts are ") + (", ".join(str(k) for k in inside)[:1_500] or "no named parts")}
        key = ".".join(steps[:n])
        x = inside[next(k for k in inside if str(k) == key)]
        seen.append(key); steps = steps[n:]
    room = FIT_CHARS - 3_000                                  # what stands around it: the head, the page's own words
    if _size(x) <= room:
        return {name: x}
    if isinstance(x, dict):
        return {name: {**_outline(tool, name, x, most=room), "outline_only": "too long to send in one piece: its long parts are named with how to ask for each"}}
    if isinstance(x, (list, tuple, str)):
        pages, rows, n = [], [], 0
        if isinstance(x, str):
            pages = [x[i:i + room // 2] for i in range(0, len(x), room // 2)]
        else:
            for i, r in enumerate(x):
                if _size(r) > room:                          # one entry longer than an answer: its outline stands in its place, and it is asked for by its number
                    r = _outline(tool, f"{name}.{i}", r)
                s = _size(r) + 40 + (json.dumps(_clean(r), ensure_ascii=False, default=str, indent=1).count("\n") + 1) * 4
                if rows and n + s > room:
                    pages.append(rows); rows, n = [], 0
                rows.append(r); n += s
            pages.append(rows)
        try:
            p = min(max(int(page or 1), 1), len(pages))
        except ValueError:
            p = 1
        return {name: pages[p - 1], "page": p, "pages": len(pages), "entries": len(x),
                "how_to_read": f"page {p} of {len(pages)}, in the record's own order (the newest is on page {len(pages)}); ask {tool} with part='{name}:{min(p + 1, len(pages))}' for another"}
    return {name: x}


def fit(out: dict, parts: list[str], tool: str) -> dict:
    """The answer with its largest parts outlined, one by one, until it fits under MAX_CHARS; the order of the parts is kept."""
    while _size(out) > FIT_CHARS:
        whole = [k for k in parts if not (isinstance(out.get(k), dict) and out[k].get("outline_only"))]
        if not whole:
            break
        big = max(whole, key=lambda k: _size(out.get(k)))
        out[big] = _outline(tool, big, out[big])
    return out


def dry_run(args: dict) -> dict:
    """The live dry run (nothing is ever sent): each day's record in its morning-after and real-time forms, and any back-run."""
    folder = records() / "india" / "registrations" / "prelive" / "dryrun"
    if not folder.is_dir():
        return _missing(folder)
    days = sorted({m.group(1) for p in folder.glob("*.json") if (m := re.search(r"(\d{4}-\d{2}-\d{2})", p.name))})
    day = str(args.get("day") or (days[-1] if days else ""))
    if day and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
        raise ValueError("day must look like 2026-12-10")
    out: dict = {"day": day, "days_on_record": days[-15:], "count_of_days": len(days),
                 "meaning": "a dry run walks the live path over the paper decision and records what it would have sent; nothing_sent must be true"}
    for label, name in (("morning_after", f"dryrun_{day}.json"), ("real_time", f"dryrun_{day}_realtime.json"), ("back_run", f"backrun_{day}.json")):
        p = folder / name
        if p.exists():
            out[label] = _safe(lambda p=p: _json_file(p))
            out[label + "_source"] = _where(p)
    words = folder / f"backrun_{day}.md"
    if words.exists():
        out["back_run_page"] = words.read_text()[:8000]
    sent = [out[k].get("nothing_sent") for k in ("morning_after", "real_time") if isinstance(out.get(k), dict)]
    out["nothing_sent_everywhere"] = all(x is True for x in sent) if sent else None
    return out


SEALED_OUT = ("words", "review", "reviewer_scenarios", "words_at", "opening", "sealed", "words_as_written", "words_taken_out")    # as jarvis/india/service.py morning_words seals


def morning_note(args: dict) -> dict:
    """The morning note (Ananta's words, the reviewer's second opinion, the opening update) apart from the facts it was written from, and
    whether the seal still matches: the seal is a sha256 over the words and those facts, made before the open."""
    folder = india_data() / "paper" / "morningview"
    sessions = sorted(p.stem for p in folder.glob("20??-??-??.json")) if folder.is_dir() else []
    s = str(args.get("session") or "")
    if s and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s):
        raise ValueError("session must look like 2026-12-11")
    p = folder / (f"{s}.json" if s else "latest.json")
    try:
        f = _json_file(p)
    except (OSError, ValueError) as e:
        return {**_missing(p, type(e).__name__), "sessions_on_record": sessions[-10:]}
    facts = {k: v for k, v in f.items() if k not in SEALED_OUT}
    sealed = f.get("sealed") or {}
    check = None
    if sealed.get("sha256") and f.get("words") is not None:
        again = hashlib.sha256((f["words"] + json.dumps(facts, sort_keys=True, default=str)).encode()).hexdigest()
        check = {"matches": again == sealed.get("sha256"), "sealed_at": sealed.get("at"), "before_open": sealed.get("before_open"),
                 "meaning": "matches = the words and the facts are exactly what was sealed; a mismatch means one changed after sealing"}
    return {"session": f.get("session") or s or None, "source": _where(p), "sessions_on_record": sessions[-10:],
            "note": {k: f.get(k) for k in ("words", "review", "opening", "words_at") if k in f},
            "reviewer_scenarios": f.get("reviewer_scenarios"),
            "seal": check or {"matches": None, "why": "this note was not sealed"},
            "facts": facts,
            "how_to_check": ("Every claim in note.words should be backed by a line in facts (or by last_session for what happened after). "
                             "Flag any sentence the facts do not show, and any number that differs.")}


def _waiting_line() -> dict:
    from jarvis.service import waiting

    j = _ro()
    try:
        w = waiting.collect(j)
        return {"line": w.get("line"), "count": w.get("count")}
    finally:
        j.close()


def what_needs_me(args: dict) -> dict:
    """What waits for Madhav: everything waiting for his yes, the open list's items by kind, and the before-live items still open."""
    from jarvis.service import openlist, waiting

    j = _ro()
    try:
        now = time.time()
        w = _safe(lambda: waiting.collect(j, now))
        board = _safe(lambda: openlist._board(j, now))
        due = _safe(lambda: openlist._due(j))
        rows = (board if isinstance(board, list) else []) + (due if isinstance(due, list) else [])
        rows = sorted(rows, key=lambda r: r.get("market") == "crypto")          # India and shared first; crypto is frozen
        keep = ("id", "kind", "market", "line", "due", "since", "overdue", "stale", "advice", "source")
        by_kind = {k: [{x: r[x] for x in keep if r.get(x) is not None} for r in rows if r.get("kind") == k] for k in openlist.KINDS}
        return {"as_of": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(now)),
                "needs_your_yes": ({"line": w.get("line"), "count": w.get("count"),
                                    "items": [{k: x.get(k) for k in ("id", "market", "title", "line", "say") if x.get(k)} for x in w.get("items") or []]}
                                   if isinstance(w, dict) and "items" in w else w),
                "open_list": {"you": by_kind["YOU"], "work": by_kind["WORK"][:MAX_LIST], "dated": by_kind["DATE"][:MAX_LIST], "parked_count": len(by_kind["PARKED"]),
                              "kinds": openlist.KIND_WORDS, **({"error": board} if isinstance(board, dict) else {})},
                "live_ready": _safe(lambda: openlist.liveready(j, now=now, path=_plan()))}
    finally:
        j.close()


def paper_books(args: dict) -> dict:
    """Positions and paper status: the stock paper book, the options line's book, the next session's stock decisions, the survival rules."""
    rm = _read_model()
    if rm.get("status") == "missing":
        return {"read_model": rm}
    sp1 = rm.get("sp1") or {}
    return {"data_through": rm.get("data_through"), "source": rm.get("source"), "paper_only": True,
            "stock_book": rm.get("stock_book"),
            "options_book": {"book": sp1.get("book"), "capital_inr": sp1.get("capital_inr"), "words": sp1.get("words")},
            "factor_book": rm.get("factor_book"),
            "next_session_stock_decisions": (rm.get("decisions_today") or {}).get("chosen"),
            "guardrails": rm.get("guardrails")}


def _prelive_tests() -> dict:
    """The latest result of each pre-live test, by the Ask's own reader (jarvis/india/ask.py latest_tests), so Ananta and Claude can never say
    two different things. 20 Dec 2026: this file had its own copy, which missed the Ask's fix of 18 Dec (flag 495): it still called T14
    failed after its pass of 13 Dec."""
    from jarvis.india import ask

    d = ask.latest_tests(records() / "india" / "registrations" / "prelive")
    return {"tests": d["prelive"], "passed": d["passed"], "failed": d["failed"], "meaning": d["meaning"]}


def evidence(args: dict) -> dict:
    """The evidence behind the go-live gate: the clean-session counters, the exam, the research verdicts, the pre-live tests, the replay."""
    rm = _read_model()
    research = rm.get("research") or {} if rm.get("status") != "missing" else {}
    replay = ROOT / "docs" / "repair_shop" / "replay" / "latest.json"
    return {"read_model": {"built_at": rm.get("built_at"), "source": rm.get("source"), **({"status": "missing"} if rm.get("status") == "missing" else {})},
            "gate": {"counters": research.get("gate_counters"), "g02": research.get("gate"),
                     "meaning": "D15 is the clean-session count toward G02's 30; D16 and D32 are the gate's other rows (D32 the weekly India exam)"},
            "exam": research.get("exam"),
            # 20 Dec 2026: the short, dated parts stand first. The answer is cut at MAX_CHARS, and the tests and the replay stood last, behind
            # 80,000 characters of studies, so Claude never saw them
            "prelive_tests": _safe(_prelive_tests),
            "nightly_replay": _safe(lambda: {**(_json_file(replay).get("summary") or {}), "source": _where(replay)} if replay.exists() else _missing(replay)),
            "trials": rm.get("trials"),
            "research": _pick(research, "studies", "verdicts", "versions_tested", "ledger_result_rows", "stale_input_sessions", "exit_book"),
            "notable_results": rm.get("notable_results")}


def newest_read(folder: Path) -> Path | None:
    """The newest go-live read by the day in its name. 20 Dec 2026: the second read is called liveready_read_<day>.md, and only golive_read_*
    was looked for, so Claude was handed the read of 4 Dec as the latest on the day the new one was written."""
    found = [(m.group(1), p) for p in folder.glob("*_read_*.md") if (m := re.fullmatch(r"(?:golive|liveready)_read_(\d{4}-\d{2}-\d{2})\.md", p.name))]
    return max(found)[1] if found else None


def golive_checklist(args: dict) -> dict:
    """The go-live checklist as written (records pass_marks_v1.md, 'Going live'), the plan to get there, the live-ready items still open,
    and the latest go-live read. Nothing goes live without Madhav's written yes on the day."""
    reg = records() / "india" / "registrations"
    pm = reg / "pass_marks_v1.md"
    read = newest_read(reg / "prelive")
    from jarvis.service import openlist

    def live_ready():
        j = _ro()
        try:
            return openlist.liveready(j, path=_plan())
        finally:
            j.close()

    # 20 Dec 2026: what is newest stands first. The answer is cut at MAX_CHARS, and the newest read stood last, so its end (Madhav's own
    # answers) and the rule were what fell off; now only the old plan's text can be cut
    return {"rule": "Nothing switches on without Madhav's written yes on the day (INDIA_LOCK.md Rule A). This connector cannot switch anything.",
            "latest_read": ({"text": read.read_text()[:20000], "source": _where(read)} if read else None),
            "live_ready": _safe(live_ready),
            "checklist": ({"text": _section(pm.read_text(), "Going live"), "source": _where(pm)} if pm.exists() else _missing(pm)),
            "plan": ({"text": (reg / "golive_plan_v1.md").read_text()[:20000], "source": _where(reg / "golive_plan_v1.md")}
                     if (reg / "golive_plan_v1.md").exists() else _missing(reg / "golive_plan_v1.md"))}


def read_record(args: dict) -> dict:
    """One record file as text (records india/registrations/... or records docs/...), or, with no path or a folder, what is in it."""
    base = records()
    rel = str(args.get("path") or "").strip().lstrip("/")
    if rel.startswith("records "):
        rel = rel[len("records "):]
    if not rel:
        return {"roots": list(READ_ROOTS), "recent": _recent(base), "how": "pass a path such as india/registrations/pass_marks_v1.md"}
    if ".." in Path(rel).parts or not any(rel == r or rel.startswith(r + "/") for r in READ_ROOTS):
        raise ValueError(f"only files under {' or '.join(READ_ROOTS)} in the records can be read")
    p = (base / rel).resolve()
    inside = [(base / r).resolve() for r in READ_ROOTS]
    if not any(p == r or r in p.parents for r in inside):
        raise ValueError("that path leads outside the records")
    if _never(base, p):
        raise ValueError("that folder is not read by Ananta")
    if p.is_dir():
        items = sorted((x for x in p.iterdir() if not _never(base, x.resolve())), key=lambda x: x.name)
        return {"folder": _where(p), "folders": [x.name for x in items if x.is_dir()][:200],
                "files": [x.name for x in items if x.is_file() and x.suffix in READ_EXT][:400]}
    if not p.is_file():
        raise ValueError(f"no record at {rel}")
    if p.suffix not in READ_EXT:
        raise ValueError(f"only {', '.join(READ_EXT)} files can be read")
    text = p.read_text(errors="replace")
    return {"source": _where(p), "bytes": len(text.encode()), "modified": dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc).isoformat(timespec="seconds"),
            "text": text[:MAX_CHARS - 2000], **({"cut": True} if len(text) > MAX_CHARS - 2000 else {})}


def _never(base: Path, p: Path) -> bool:
    """True for a path in a folder Ananta never reads (the knowledge library), compared after resolving, and without regard to letter case."""
    for n in NEVER:
        no = base.joinpath(*n).resolve()
        if str(p).lower() == str(no).lower() or str(p).lower().startswith(str(no).lower() + "/"):
            return True
    return False


def _recent(base: Path, n: int = 40) -> list[dict]:
    files = []
    for r in READ_ROOTS:
        root = base / r
        if root.is_dir():
            files += [p for p in root.rglob("*") if p.is_file() and p.suffix in READ_EXT and not _never(base, p.resolve())]
    files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return [{"path": str(p.relative_to(base)), "modified": dt.datetime.fromtimestamp(p.stat().st_mtime, dt.timezone.utc).isoformat(timespec="seconds")}
            for p in files[:n]]


_DAY = {"type": "string", "pattern": r"^\d{4}-\d{2}-\d{2}$"}
NOARGS = {"type": "object", "properties": {}, "additionalProperties": False}
TOOLS: dict[str, dict] = {
    "overview": {"fn": overview, "title": "Ananta: where things stand",
                 "description": "Start here. The India read model's brief and age, the market line, the options line's one-line summary, which nightly "
                                "jobs had problems, the clean-session gate count (D15, toward 30), the survival rules and how many things wait for "
                                "Madhav's yes.", "input": NOARGS},
    "last_session": {"fn": last_session, "title": "Last session (as recorded)",
                     "description": "The last Indian session as Ananta recorded it: the options line's decisions, book and stale inputs, the stock "
                                    "decisions for the next session, the nightly reconstruction (what the market and others did, what Ananta did and "
                                    "did not do), the learning notes and the shadow trader's record. A part too long to send whole is outlined "
                                    "and named; ask for it whole with part.",
                     "input": {"type": "object", "properties": {"part": {"type": "string",
                                                                         "description": "one part: options_line, stock_decisions, reconstruction, learning or "
                                                                                        "shadow_trader; a part of it with dots, as an outline names it "
                                                                                        "(learning.league.informed); a page of a long list with a colon "
                                                                                        "(learning.league.informed.rows:2). Default: all of them"}},
                               "additionalProperties": False}},
    "dry_run": {"fn": dry_run, "title": "Live dry run records",
                "description": "The 10-session live dry run: for a day (default the latest), what the live path would have sent for each paper "
                               "decision, in the morning-after and real-time forms, any back-run, and whether nothing was sent. Lists the days on record.",
                "input": {"type": "object", "properties": {"day": {**_DAY, "description": "a session day, YYYY-MM-DD; default the latest"}},
                          "additionalProperties": False}},
    "morning_note": {"fn": morning_note, "title": "Morning note and its facts",
                     "description": "The morning note for a session (default the latest): Ananta's words, the reviewer's second opinion and the "
                                    "opening update kept apart from the facts the note was written from, and whether the seal (a sha256 made before "
                                    "the open) still matches. Use it to check each sentence of the note against the facts.",
                     "input": {"type": "object", "properties": {"session": {**_DAY, "description": "YYYY-MM-DD; default the latest"}},
                               "additionalProperties": False}},
    "what_needs_me": {"fn": what_needs_me, "title": "What needs Madhav",
                      "description": "Everything waiting for Madhav's yes, the open list by kind (needs your yes, work, waiting for a date, parked) and "
                                     "the before-live items of the live-ready plan still open, by day.", "input": NOARGS},
    "paper_books": {"fn": paper_books, "title": "Positions and paper books",
                    "description": "Paper positions and results: the stock paper book (open positions, results by campaign), the options line's "
                                   "book and capital, the long-term tilt book, the next session's stock decisions and the survival rules. Paper only.",
                    "input": NOARGS},
    "evidence": {"fn": evidence, "title": "Evidence for going live",
                 "description": "The evidence behind the go-live gate: the gate counters, the weekly exam, the research verdicts, the running trials, "
                                "the notable results, each pre-live test's latest PASS or FAIL with its file, and the nightly replay.",
                 "input": NOARGS},
    "golive_checklist": {"fn": golive_checklist, "title": "Go-live checklist",
                         "description": "The go-live checklist exactly as written in the records (pass_marks_v1.md, 'Going live'), the plan to "
                                        "get there, the before-live items still open, and the latest go-live read. For walking the checklist on the day.",
                         "input": NOARGS},
    "read_record": {"fn": read_record, "title": "Read a record file",
                    "description": "Read one file from Ananta's records (under india/registrations or docs: .md, .json, .jsonl, .txt, .csv) to check a "
                                   "claim at its source. No path: the most recently changed records. A folder: what is in it.",
                    "input": {"type": "object", "properties": {"path": {"type": "string", "description": "e.g. india/registrations/prelive/run_2026-12-10.md"}},
                              "additionalProperties": False}},
}
READ_ONLY = {"readOnlyHint": True, "destructiveHint": False, "idempotentHint": True, "openWorldHint": False}
INSTRUCTIONS = ("Ananta is Madhav's paper-trading system (India first: the Bank Nifty options line and a stock paper book). This connector is "
                "read-only: it returns Ananta's own records as they are on his Mac and cannot trade, change a setting or write anything. "
                "Start with overview. For the daily check, compare morning_note's words with its facts and with last_session, and name any "
                "sentence the records do not show. Paper only; nothing here is a recommendation to buy or sell.")


# --------------------------------------------------------------------------------------------------------------------------- the wire

def _clean(x: Any) -> Any:
    """A NaN or an infinity in a record becomes null (11 Dec 2026): strict JSON, as Claude and the response both need."""
    if isinstance(x, float) and (x != x or x in (float("inf"), float("-inf"))):
        return None
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    return x


def _capped(data: Any) -> str:
    text = json.dumps(_clean(data), ensure_ascii=False, default=str, indent=1)
    if len(text) <= MAX_CHARS:
        return text
    return text[:MAX_CHARS] + f"\n... [cut: the record is {len(text):,} characters; ask for one part, or read the file with read_record]"


def lost_in_the_cut(data: Any) -> list[str]:
    """The top-level parts of an answer that MAX_CHARS cuts into or off, so the morning hunt can say it (records scripts/pattern_check.py)."""
    if not isinstance(data, dict) or len(json.dumps(_clean(data), ensure_ascii=False, default=str, indent=1)) <= MAX_CHARS:
        return []
    keys = list(data)
    return [k for n, k in enumerate(keys) if len(json.dumps(_clean({x: data[x] for x in keys[:n + 1]}), ensure_ascii=False, default=str, indent=1)) > MAX_CHARS]


def _call(params: dict) -> dict:
    name = str((params or {}).get("name") or "")
    tool = TOOLS.get(name)
    if not tool:
        return {"content": [{"type": "text", "text": f"There is no tool called {name!r}."}], "isError": True}
    args = (params or {}).get("arguments") or {}
    if not isinstance(args, dict):
        return {"content": [{"type": "text", "text": "arguments must be an object"}], "isError": True}
    try:
        data = tool["fn"](args)
    except ValueError as e:
        return {"content": [{"type": "text", "text": str(e)}], "isError": True}
    except Exception as e:  # noqa: BLE001  a record that cannot be read says so; the service keeps running
        logging.getLogger("uvicorn.error").warning("connector %s failed: %s", name, e)
        return {"content": [{"type": "text", "text": f"{name} could not read its records: {type(e).__name__}: {str(e)[:200]}"}], "isError": True}
    text = _capped(data)
    out: dict = {"content": [{"type": "text", "text": text}], "isError": False}
    if isinstance(data, dict) and len(text) <= MAX_CHARS:
        try:                                                     # 11 Dec 2026: strict JSON only; a NaN or infinity leaves it out
            out["structuredContent"] = json.loads(json.dumps(_clean(data), default=str, allow_nan=False))
        except ValueError:
            pass
    return out


def _answer(msg: Any) -> dict | None:
    """One JSON-RPC message in, its answer out (None for a notification). 11 Dec 2026: nothing escapes as a 500."""
    try:
        return _answer_one(msg)
    except Exception as e:  # noqa: BLE001
        logging.getLogger("uvicorn.error").warning("connector message failed: %s", type(e).__name__)
        return {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None, "error": {"code": -32603, "message": "Internal error"}}


def _answer_one(msg: Any) -> dict | None:
    if isinstance(msg, dict) and msg.get("jsonrpc") == "2.0" and "method" not in msg and ("result" in msg or "error" in msg):
        return None                                              # a client's response to us: nothing to answer (202)
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return {"jsonrpc": "2.0", "id": msg.get("id") if isinstance(msg, dict) else None, "error": {"code": -32600, "message": "Invalid Request"}}
    if "id" not in msg:
        return None
    method, params, mid = msg["method"], msg.get("params") or {}, msg["id"]
    if not isinstance(params, dict):
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32602, "message": "params must be an object"}}
    if method == "initialize":
        asked = str(params.get("protocolVersion") or "")
        result: Any = {"protocolVersion": asked if asked in PROTOCOLS else PROTOCOLS[0],
                       "capabilities": {"tools": {"listChanged": False}},
                       "serverInfo": {"name": NAME, "title": "Ananta (read-only)", "version": VERSION},
                       "instructions": INSTRUCTIONS}
    elif method == "ping":
        result = {}
    elif method == "tools/list":
        result = {"tools": [{"name": n, "title": t["title"], "description": t["description"], "inputSchema": t["input"],
                             "annotations": {"title": t["title"], **READ_ONLY}} for n, t in TOOLS.items()]}
    elif method == "tools/call":
        result = _call(params)
    else:
        return {"jsonrpc": "2.0", "id": mid, "error": {"code": -32601, "message": f"Method not found: {method}"}}
    return {"jsonrpc": "2.0", "id": mid, "result": result}


def _opened(given: str) -> bool:
    k = key()
    return len(k) >= MIN_KEY and hmac.compare_digest(given.encode(), k.encode())


NOT_FOUND = {"detail": "Not Found"}                            # the same answer as any unknown address: a wrong key learns nothing


LIMIT: list = []                                               # 11 Dec 2026: at most two tool calls at once, so the app's own threads stay free


def _limiter():
    if not LIMIT:
        import anyio

        LIMIT.append(anyio.CapacityLimiter(2))
    return LIMIT[0]


def _header_key(request: Request) -> str:
    """11 Dec 2026: the key may come in a request header instead of the address (Claude's 'Request headers': Authorization: Bearer <key>,
    or x-api-key), so it never appears in a URL or a log line."""
    a = (request.headers.get("authorization") or "").strip()
    if a.lower().startswith("bearer "):
        return a[7:].strip()
    return (request.headers.get("x-api-key") or "").strip()


async def _serve(request: Request, given: str):
    if not _opened(given):
        return JSONResponse(NOT_FOUND, status_code=404)
    if request.method != "POST":
        return Response(status_code=405, headers={"Allow": "POST"})
    origin = (request.headers.get("origin") or "").strip().lower()
    if origin and not OK_ORIGINS.match(origin):                  # the transport's rule against a web page calling it from a browser
        return JSONResponse({"detail": "origin not allowed"}, status_code=403)
    raw = await request.body()
    if len(raw) > 1_000_000:
        return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Request too large"}}, status_code=413)
    try:
        body = json.loads(raw)
    except (ValueError, RecursionError):
        return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}, status_code=400)
    import anyio

    if isinstance(body, list):                                     # a batch (2025-03-26); answered as one list
        if not body or len(body) > MAX_BATCH:
            return JSONResponse({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "Invalid Request"}}, status_code=400)
        answers = [a for a in [await anyio.to_thread.run_sync(_answer, m, limiter=_limiter()) for m in body] if a is not None]
        return JSONResponse(answers) if answers else Response(status_code=202)
    out = await anyio.to_thread.run_sync(_answer, body, limiter=_limiter())
    return JSONResponse(out) if out is not None else Response(status_code=202)


ALL_METHODS = ["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"]


@router.api_route("/mcp/{given}", methods=ALL_METHODS)
async def mcp_path_key(given: str, request: Request):
    return await _serve(request, given)


@router.api_route("/mcp", methods=ALL_METHODS)
async def mcp_header_key(request: Request):
    return await _serve(request, _header_key(request))


class _HideKey(logging.Filter):
    """The access log line names the path; the key in it is replaced before the line is written."""

    def filter(self, record: logging.LogRecord) -> bool:
        if isinstance(record.args, tuple):
            record.args = tuple(re.sub(r"/mcp/[^/?\s]+", "/mcp/<key>", a, flags=re.I) if isinstance(a, str) else a for a in record.args)
        if isinstance(record.msg, str) and "/mcp/" in record.msg.lower():
            record.msg = re.sub(r"/mcp/[^/?\s\"]+", "/mcp/<key>", record.msg, flags=re.I)
        return True


for _name in ("uvicorn.access", "uvicorn.error"):
    if not any(isinstance(f, _HideKey) for f in logging.getLogger(_name).filters):
        logging.getLogger(_name).addFilter(_HideKey())
