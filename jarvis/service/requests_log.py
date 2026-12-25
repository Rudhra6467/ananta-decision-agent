"""Requests for the repair shop, logged from Ask Ananta or voice ("add this to the repair shop", "that was wrong", "track this").

Madhav (2026-10-03): when Jarvis finds something it cannot answer or do, it should keep track of it and bring it back, so the next
work session fixes it. And it should REPORT BACK: "flagged as number 4, I'll tell you when it's fixed", then a phone note and a
mention in the next conversation when the work session changes its status.

Each request has a number (#1, #2, ... easy to say), a kind (data, feature, bug, idea), the words, where it came up, and a status
the work session updates (OPEN -> PLANNED -> DONE or WONT, with a note). Shown on the Evidence page's repair board and in the Home feed;
readable at /v3/requests. The work session starts by reading the OPEN ones (docs/BACKLOG.md says so).

  add()          log one (returns its number and the sentence to say)
  set_status()   the work session moves it on; the next 15-minute job pushes the news to the phone (notify)
  news()         status changes Madhav has not heard about yet in a conversation; Ananta mentions them once (mark_told)
"""
from __future__ import annotations

import re
import uuid

KINDS = ("data", "feature", "bug", "idea")
EXAM_THREAD = "exam-"      # jarvis/service/exam.py names its threads exam-<time>-<n>; on Oct 11 its questions left #16-#25 as "from you"
EXAM_NOTE = "Made by the agent exam (a test question), not by Madhav."
STATUSES = ("OPEN", "PLANNED", "DONE", "WONT")
STATUS_WORDS = {"OPEN": "on the list", "PLANNED": "planned for the next work session", "DONE": "fixed", "WONT": "closed without a change"}
COLS = ("id", "num", "t", "by", "kind", "text", "about", "thread", "status", "note", "updated_t", "pushed", "told",
        # 10 Nov 2026 (the open list, jarvis/service/openlist.py): what the item is about (a repeat with the same topic joins it), how many
        # times it was seen, the last sightings, its kind (YOU | WORK | DATE | PARKED), its date, and what closed it
        "topic", "seen", "sightings", "waits", "due", "closed_by", "line",       # line: the item in one plain sentence, when its first words are not one
        "on_yes",                    # 11 Nov 2026: what his yes in the app does to a YOU item: "done" closes it; empty turns it into work to do
        # 23 Dec 2026 (flags 555 and 568): which chat has the job in hand (openlist.take), and its kind in the pattern book ("P8"), so repeats count themselves
        "held", "mistake")
# The flag numbers restart after the 23 Oct reset (Madhav, 25 Oct: "the flag number is 90 plus. didn't we discuss to update the number?"):
# request 82 is flag 1, 96 is flag 15. The stored number never changes (the repair ledger and the locks cite it); people see and say
# the flag number, and every lookup takes either.
RESET_AFTER = 81


def label(num) -> str:
    try:
        n = int(num)
    except (TypeError, ValueError):
        return f"request {num}"
    return f"flag {n - RESET_AFTER}" if n > RESET_AFTER else f"request {n}"


def num_of_flag(no) -> int:
    """The stored number of a flag number as My flags shows it ("flag 15" is request 96). 11 Nov 2026 (R-026): every reader uses this or
    label(), so a change of numbering is made here once."""
    return int(no) + RESET_AFTER


def flag_no(num) -> int | None:
    try:
        n = int(num)
    except (TypeError, ValueError):
        return None
    return n - RESET_AFTER if n > RESET_AFTER else None


def _table(j) -> None:
    j.db.execute("CREATE TABLE IF NOT EXISTS owner_requests (id TEXT PRIMARY KEY, t INTEGER, by TEXT, kind TEXT, text TEXT, about TEXT, "
                 "thread TEXT, status TEXT, note TEXT)")
    have = {r[1] for r in j.db.execute("PRAGMA table_info(owner_requests)")}
    for c, typ in (("num", "INTEGER"), ("updated_t", "INTEGER"), ("pushed", "INTEGER"), ("told", "INTEGER"), ("topic", "TEXT"), ("seen", "INTEGER"),
                   ("sightings", "TEXT"), ("waits", "TEXT"), ("due", "TEXT"), ("closed_by", "TEXT"), ("line", "TEXT"), ("on_yes", "TEXT"),
                   ("held", "TEXT"), ("mistake", "TEXT")):
        if c not in have:
            j.db.execute(f"ALTER TABLE owner_requests ADD COLUMN {c} {typ}")
    if "num" not in have:                                    # number the requests logged before numbers existed, oldest first
        for n, (rid,) in enumerate(j.db.execute("SELECT id FROM owner_requests ORDER BY t, rowid").fetchall(), start=1):
            j.db.execute("UPDATE owner_requests SET num=?, pushed=1, told=1 WHERE id=?", (n, rid))
    j.db.commit()


def _row(r) -> dict:
    d = dict(zip(COLS, r))
    d["status_words"] = STATUS_WORDS.get(d["status"], d["status"])
    d["no"], d["label"] = flag_no(d["num"]), label(d["num"])
    return d


def _select(j, where: str = "", args: tuple = ()) -> list[dict]:
    _table(j)
    return [_row(r) for r in j.db.execute(f"SELECT {', '.join(COLS)} FROM owner_requests {where} ORDER BY t DESC, rowid DESC", args)]


def get(j, ref: str | int) -> dict | None:
    """By id, by flag number ("flag 15", "15") or by stored number ("request 96", "96"). A small number is a flag number when that
    flag exists (every request before the reset is closed). "flag 551" is flag 551 and no other job (flag 555, 23 Dec 2026): from flag 82 on
    it was read as a stored number and gave flag 470, so a chat's name or his comment could land on somebody else's job."""
    s = str(ref).strip().lower().lstrip("#")
    rows = _select(j, "WHERE id=?", (s,))      # 5 Nov 2026: an id can be all digits ("08332008"); an exact id is never read as a number
    if rows:
        return rows[0]
    m = re.fullmatch(r"(flag|request)?\s*#?\s*(\d+)", s)
    if m:
        n = int(m.group(2))
        if m.group(1) == "flag" and n > RESET_AFTER:
            rows = _select(j, "WHERE num=?", (n + RESET_AFTER,))
            return rows[0] if rows else None
        if m.group(1) != "request" and n <= RESET_AFTER:
            rows = _select(j, "WHERE num=?", (n + RESET_AFTER,))
            if rows:
                return rows[0]
        rows = _select(j, "WHERE num=?", (n,))
        return rows[0] if rows else None
    return None


CHECKS = ("ananta-auto", "claude")   # who files without Madhav: Ananta's own checks, and Claude
NAMED_CRYPTO = ("flag:crypto", "note:crypto", "list:crypto")
OF_NO_MARKET = ("ledger check",)     # Ananta's own checks that are about neither market
INDIA_WORDS = re.compile(r"\b(?:nifty|sensex|indian?|nse|zerodha|rupees?)\b|₹", re.I)      # an item that names India is never taken for crypto's (565)


def parked_while_frozen(by: str, about: str | None, text: str, waits: str | None, check: bool = False) -> str | None:
    """23 Dec 2026 (flag 563, found in the clean-up of 22 Dec): while crypto is frozen (since 5 Dec, Madhav), a new crypto item from
    Ananta's own checks or from Claude arrives parked, as the due list's own rows have since 18 Dec (flag 484): the due list's copies (475,
    476), the missed moves (499), the officer and paper-against-backtest checks (411, 410) had filed work to do on a frozen market. Madhav's
    own items keep the kind they are filed with. A frozen state that cannot be read changes nothing.
    25 Dec 2026 (565, the second Claude's S9): the officer check, the night test and the reconstruction file under his name (fixflow.flag, by "owner"), so
    they still arrived as work: check says that a check files it. And an item of Claude's that names no market counted as crypto, so a fault of the
    phone app or the Mac was parked: from Claude only what is named crypto is."""
    if waits == "PARKED" or not (check or by in CHECKS):
        return waits
    try:
        from jarvis.service import crypto_hold
        from jarvis.service.openlist import market_of
        a = str(about or "")
        named = a.startswith(NAMED_CRYPTO) or str(text or "").startswith("[Crypto")
        ours = (check or by == "ananta-auto") and a not in OF_NO_MARKET and market_of({"about": about, "text": text}) == "crypto" and not INDIA_WORDS.search(f"{a} {text}")
        if (named or ours) and crypto_hold.frozen():
            return "PARKED"
    except Exception:  # noqa: BLE001
        return waits
    return waits


def add(j, kind: str, text: str, about: str | None = None, by: str = "owner", thread: str | None = None, topic: str | None = None,
        waits: str | None = None, due: str | None = None, check: bool = False) -> dict:
    """check (25 Dec 2026): one of Ananta's own checks files it, whatever name stands in by. topic (10 Nov 2026): what the item is about, in a few fixed words. A filing with the topic of an item that is still open joins that
    item (seen 2, seen 3 ...) and keeps its latest words; it is never a second item. On 10 Nov the board held the idle-cash check three
    times and one other-traders finding four times."""
    _table(j)
    kind = kind if kind in KINDS else "feature"
    text = (text or "").strip()[:900]
    if not text:
        raise ValueError("say what is missing or wrong")
    if topic:
        same = j.db.execute("SELECT id, num, seen, sightings FROM owner_requests WHERE status IN ('OPEN','PLANNED') AND topic=? ORDER BY num LIMIT 1",
                            (topic[:120],)).fetchone()
        if same:
            import json as _json

            seen = int(same[2] or 1) + 1
            try:
                log = _json.loads(same[3] or "[]")[-4:]
            except ValueError:
                log = []
            j.db.execute("UPDATE owner_requests SET seen=?, sightings=? WHERE id=?", (seen, _json.dumps(log + [[int(j.now()), text[:300]]]), same[0]))
            j.db.commit()
            return {"id": same[0], "num": same[1], "status": "OPEN", "duplicate": True, "joined": True, "seen": seen,
                    "say": f"That's already on the list as {label(same[1])}; this is the {seen}{'nd' if seen == 2 else 'rd' if seen == 3 else 'th'} time it was seen."}
    dup = j.db.execute("SELECT id, num FROM owner_requests WHERE status IN ('OPEN','PLANNED') AND lower(text)=lower(?)", (text,)).fetchone()
    if dup:                                                  # the same words again: no second copy
        return {"id": dup[0], "num": dup[1], "status": "OPEN", "duplicate": True,
                "say": f"That's already on the list as {label(dup[1])}. I'll tell you when it's fixed."}
    num = (j.db.execute("SELECT COALESCE(MAX(num), 0) FROM owner_requests").fetchone()[0] or 0) + 1
    rid = uuid.uuid4().hex[:8]
    exam = str(thread or "").startswith(EXAM_THREAD)        # the agent exam asks through the live path: kept, but closed and labelled
    asked = waits
    waits = parked_while_frozen(by, about, text, waits, check)
    j.db.execute(f"INSERT INTO owner_requests ({', '.join(COLS)}) VALUES ({', '.join('?' * len(COLS))})",
                 (rid, num, int(j.now()), "exam" if exam else by, kind, text, (about or "")[:120], thread,
                  "WONT" if exam else "OPEN", EXAM_NOTE if exam else "", int(j.now()), 1, 1,
                  (topic or "")[:120] or None, 1, None, waits, due, None, None, None, None, None))
    j.db.commit()
    if waits == "PARKED" and asked != "PARKED":             # never in silence (565, S9)
        return {"id": rid, "num": num, "kind": kind, "status": "OPEN", "waits": waits, "parked": True,
                "say": f"Filed as {label(num)} and PARKED, because crypto is frozen. If it is not about crypto, file it with its market (india or both)."}
    return {"id": rid, "num": num, "kind": kind, "status": "OPEN",
            "say": f"Flagged as {label(num)}. It's on your flags list, and I'll tell you when it's fixed."}


def list_(j, include_done: bool = True) -> list[dict]:
    return _select(j, "" if include_done else "WHERE status IN ('OPEN','PLANNED')")


def set_status(j, ref: str | int, status: str, note: str = "") -> dict:
    """The work session moves a request on. Pushing the news to the phone is left to notify() (every 15 minutes), so it works
    whoever changes the status: the app, a script, or a work session."""
    if status not in STATUSES:
        raise ValueError(f"status is one of {STATUSES}")
    r = get(j, ref)
    if not r:
        raise ValueError(f"no request {ref}")
    from jarvis.service import openlist

    held = openlist.held_from_note(j, r, note) if note else r["held"]                 # "In hand: <chat>, ..." puts the name on the job, or is refused
    if status in ("DONE", "WONT"):
        held = None
    changed = r["status"] != status or (note and note != r["note"])
    if note:
        openlist.keep_note(j, r["num"], r["note"], note[:400])
    j.db.execute("UPDATE owner_requests SET held=? WHERE id=?", (held, r["id"]))
    j.db.execute("UPDATE owner_requests SET status=?, note=?, updated_t=?, pushed=?, told=? WHERE id=?",
                 (status, (note or r["note"] or "")[:400], int(j.now()), 0 if changed and status != "OPEN" else r["pushed"],
                  0 if changed and status != "OPEN" else r["told"], r["id"]))
    if status in ("DONE", "WONT"):                 # 10 Nov 2026 (the open list): whoever closes a request, its fix flow closes with it
        try:
            j.db.execute("UPDATE fix_flow SET state=?, updated_t=? WHERE num=? AND state NOT IN ('deployed','cancelled','noted')",
                         ("deployed" if status == "DONE" else "cancelled", int(j.now()), r["num"]))
        except Exception:  # noqa: BLE001  no fix flow table in this database
            pass
    j.db.commit()
    return get(j, r["id"])


def _sentence(r: dict) -> str:
    what = r["text"].split(". ")[0][:140]
    s = f"{label(r['num']).capitalize()} ({what}) is {r['status_words']}"
    return s + (f": {r['note']}" if r.get("note") else ".")


def own_item(r: dict) -> bool:
    """An item the builder or Ananta itself filed ('claude', 'ananta-auto', 'exam', 'morning review'), not Madhav ('owner') (16 Nov, G-61)."""
    by = str(r.get("by") or "").strip().lower()
    return not (by == "owner" or by.startswith("madhav"))


def notify(j, push=None) -> list[dict]:
    """Phone notes for status changes not pushed yet (called by the 15-minute job)."""
    rows = _select(j, "WHERE COALESCE(pushed, 1)=0 AND status IN ('PLANNED','DONE','WONT')")
    out = []
    for r in rows:
        title = {"DONE": f"Fixed: {label(r['num'])}", "PLANNED": f"Planned: {label(r['num'])}", "WONT": f"Closed: {label(r['num'])}"}[r["status"]]
        try:
            # 16 Nov 2026 (audit repair 7, G-61): the builder's own to-do items pinged his phone (36 of 45 notes in 17 hours were
            # "Fixed / Planned: flag N", 41 of the 44 items filed by the builder). A status change reaches the phone only for an item he
            # filed himself; the builder's own stay on the open list and in the app, and are marked as told by the phone.
            if push and not own_item(r):
                push(title, _sentence(r))
            j.db.execute("UPDATE owner_requests SET pushed=1 WHERE id=?", (r["id"],))
            out.append({"num": r["num"], "status": r["status"]})
        except Exception:  # noqa: BLE001  try again next time
            pass
    j.db.commit()
    return out


def news(j, market: str | None = None, limit: int | None = 3) -> list[dict]:
    """Status changes Madhav has not heard about in a conversation yet (newest first, at most `limit`; None = all).
    market (26 Oct): 'crypto' leaves out the Indian market's flags (the India Ananta tells those) and 'india' keeps only them; on 26 Oct the
    crypto voice drained yesterday's India fixes three at a time onto the end of every answer."""
    rows = _select(j, "WHERE COALESCE(told, 1)=0 AND status IN ('PLANNED','DONE','WONT')")
    if market:
        is_india = lambda r: str(r.get("about") or "").startswith(("flag:india", "note:india", "list:india")) or str(r.get("text") or "").startswith("[Indian market")   # noqa: E731
        rows = [r for r in rows if is_india(r) == (market == "india")]
    rows = rows if limit is None else rows[:limit]
    return [{"num": r["num"], "status": r["status"], "text": r["text"][:160], "note": r["note"], "say": _sentence(r)} for r in rows]


def mark_told(j, nums: list[int]) -> None:
    for n in nums:
        j.db.execute("UPDATE owner_requests SET told=1 WHERE num=?", (n,))
    j.db.commit()


def feed_items(j, since: int) -> list[dict]:
    """Home feed: requests logged and requests that changed status."""
    items = []
    for r in _select(j, "WHERE (t >= ? OR COALESCE(updated_t, 0) >= ?) AND COALESCE(by, '') != 'exam'", (since, since)):
        if r["t"] >= since:
            items.append({"t": r["t"], "kind": "request", "title": f"Flagged: {label(r['num'])}",
                          "body": r["text"][:200]})
        if r["status"] != "OPEN" and (r.get("updated_t") or 0) >= since:
            items.append({"t": r["updated_t"], "kind": "request", "good": r["status"] == "DONE",
                          "title": f"{label(r['num']).capitalize()}: {r['status_words']}", "body": (r["note"] or r["text"])[:200]})
    return items
