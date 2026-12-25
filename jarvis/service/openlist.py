"""The open list: the one answer to "what is open, and what is it waiting for?" (Madhav, 10 Nov 2026: "how to completely comprehend this
into a single set, like where we don't get into this confusion" ... "yes, lets do it. we have to make it clear, simple and coherent").

Before this there were about ten places that each said what was open, in their own words, and none was closed when the work was done:
the repair board, the fix flow, the "waiting for your yes" bar, each morning page's own "Waiting for Madhav" list, the due list, and the
"still open" lists at the end of dated notes. On 10 Nov, 14 of the board's 20 "planned" items were finished, explained or repeats.

THE RULES (kept by code, not by memory)
  1. One list. Everything open is one line with a fixed name and one of four kinds:
       YOU     needs Madhav's yes, or something only he can do
       WORK    work to do
       DATE    waiting for a date or for evidence
       PARKED  parked on purpose
  2. Two kinds of source, and nothing else:
       the board (owner_requests): every item kept by hand, numbered ("flag 53"), with its kind in `waits`;
       registers that keep their own state and cannot go stale: the due list (dates, evidence, after-the-window items), India's research
       drafts, the crypto "Needs you" cards, the strategy list (what is switched off). They are read live, never copied.
  3. A dated note never holds an open list. A note says what was done and names the items it opened or closed.
  4. Seen again is not a new item: a filing with the same `topic` as an open item joins it (seen 2, seen 3 ...).
  5. A fix closes its item. The change book line of the fix names it in `closes`; apply_closes() closes it on the board and in the fix flow,
     with what closed it. Nothing is closed by words alone.
  6. Every reader reads this list: the app's bar (/v3/waiting), /v3/open, both Asks, the morning review page (printed, not written),
     the night test, and each work session.
  7. An item that has not moved in STALE_DAYS is named as stale: it is kept, parked or dropped, never left.
  8. What closed lately travels with the list (closed_lately: the last CLOSED_HOURS, newest first, each by its name with what closed it and
     the proof), so every reader can say what got done, not only what is open (11 Nov 2026, Madhav: "it also gets updates back when done
     and keeps a track of them as well").
  9. One job, one chat (23 Dec 2026, flag 555; Madhav, 22 Dec: "Are there anything that can overlap like this"). A job in hand carries the
     name of its chat in a field of its own (take, free). Another chat is refused, and told who has it. A note is written only over the words
     it was read with (write_note). On 22 Dec one job was built twice, and one fault was found twice.
 10. Nothing found is left (23 Dec 2026, flags 557 and 568; Madhav: "found something that needs attention. Do not leave it unattended"). A
     fault on the list carries its kind in the pattern book (mistake="P8"), so repeats count themselves; work past its day is overdue, as a
     date is; and a fault that comes back after its repair says so: the second time, find where it was born.

 11. When two things collide, somebody takes the call (23 Dec 2026; Madhav: "someone to take a call in case of conflicts ... so Claude can take
     decisions in that scenario which are aligned with Ananta's goal"). The chat that meets the conflict decides by CALL_LINES, in their order,
     writes the call down (call) and tells him in one line. What is his (NOT_CLAUDES) is asked, never decided. He can turn every call around,
     and how often he does is counted (call_answer): that is how we see whether the calls are his.

  collect(j)        the list
  short(j)          a few lines of it for every turn of a conversation
  close(j, ...)     close an item on the board and in the fix flow (the only way to close)
  apply_closes(j)   the change book's `closes` applied (the 15-minute loop)
  open_item(j, ...) put a new hand-kept item on the board with its kind
  set_kind(j, ...)  set an item's kind, date or topic
  take(j, ...)      a chat takes a job, or is told who has it; free(j, ...) gives it back with what is left
  write_note(j, ..) a new note, only over the words it was read with; notes_of(j, num) the older ones, which are kept
  repeats(j)        the kinds of mistake on the list, each with its flags
  call(j, ...)      a conflict decided by Claude, with the reason and the way back; call_answer(j, ...) his word on it; calls(j) the last ones
  answer(j, ...)    his answer from the app: yes, no, done, or later (clears it from his notifications for a week); logged
  clear_all(j)      everything waiting cleared from his notifications for a week; it all stays on the list
  quiet_keys(j)     what is cleared from his notifications now (the bell, Home's Needs you, the phone reminders)
  problems(j)       what is wrong with the list itself
  text(j)           the list as plain lines (python scripts/open_list.py)
Read-only except close / apply_closes / open_item / set_kind / take / free / write_note / call / call_answer / answer / clear_all. Nothing here trades or changes a rule."""
from __future__ import annotations

import json
import re
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CHANGES = ROOT / "docs" / "knowledge" / "changes.jsonl"
KINDS = ("YOU", "WORK", "DATE", "PARKED")
KIND_WORDS = {"YOU": "needs your yes", "WORK": "work to do", "DATE": "waiting for a date or for evidence", "PARKED": "parked on purpose"}
STALE_DAYS = 14
MISTAKE_FROM = 1798174800                   # Fri 25 Dec 2026, 00:00 Toronto: from then on every new India item says its kind of mistake, or none
FLOW_FINAL = ("deployed", "cancelled", "noted")
RUNNING = "ananta-agent-research"          # the folder the services run from
_APPLIED: dict = {"m": None}


def market_of(r: dict) -> str:
    about, text = str(r.get("about") or ""), str(r.get("text") or "")
    if about.endswith(":both") or text.startswith("[Both"):
        return "both"
    if about.startswith(("flag:india", "note:india", "list:india")) or text.startswith("[Indian market"):
        return "india"
    return "crypto"


def plain(text: str, n: int = 170) -> str:
    """One plain line: the bracket label goes, the first sentence or two stay, never cut inside a word."""
    s = re.sub(r"^\[[^\]]*\]\s*", "", " ".join(str(text or "").split()))
    if len(s) <= n:
        return s
    head = s[:n]
    k = head.rfind(". ")
    if k > 60:
        return head[:k + 1]
    return head.rsplit(" ", 1)[0].rstrip(" ,;:") + "…"


# 24 Dec 2026, flag 553 (one question, one place, one answer; Madhav's yes in chat, 21 Dec): a card (a YOU item) is shown whole or not
# at all. The app's sheet cut longer ones in silence. Its question fits in CARD_QUESTION characters with its question mark, its advice in
# CARD_ADVICE; its words never change once filed (close it as replaced and file a new one); at most MAX_CARDS are open at once.
CARD_QUESTION = 190
CARD_ADVICE = 240
MAX_CARDS = 3


def card_words(r: dict) -> str:
    """The question a card shows: its plain line, or its text without the bracket label, never cut."""
    return (r.get("line") or re.sub(r"^\[[^\]]*\]\s*", "", " ".join(str(r.get("text") or "").split()))).strip()


def card_misfit(question: str | None, advice: str | None) -> list[str]:
    """What keeps a card from being shown whole: empty when it fits."""
    out = []
    q = (question or "").strip()
    if len(q) > CARD_QUESTION:
        out.append(f"its question is {len(q)} characters, at most {CARD_QUESTION} fit whole")
    if advice and len(advice.strip()) > CARD_ADVICE:
        out.append(f"its advice is {len(advice.strip())} characters, at most {CARD_ADVICE} fit whole")
    return out


def open_cards(j) -> list[dict]:
    from jarvis.service import requests_log

    return [r for r in requests_log.list_(j, include_done=False) if r.get("waits") == "YOU"]


class CardRefused(ValueError):
    """A card that would not be shown whole, a fourth card, or a card's words changed: its words say what to do instead."""


def is_open_card(r: dict | None) -> bool:
    return bool(r) and r.get("waits") == "YOU" and r.get("status") in ("OPEN", "PLANNED")


def same_advice(r: dict, advice: str | None) -> None:
    """A card's advice is part of its words. 25 Dec 2026 (565, the second Claude's S12): set_kind(..., advice=...) on an open card turned "Yes, keep them."
    into "No, stop them." on his phone, and a longer one made the card vanish. Refused when it changes, or when it would not fit; a card filed without
    advice may still get one."""
    old = advice_of(r.get("note"), whole=True)
    if old and (advice or "").strip() != old:
        raise CardRefused("a card's advice never changes once filed: close it as replaced and file a new one")
    if advice and len(advice.strip()) > CARD_ADVICE:
        raise CardRefused(f"its advice is {len(advice.strip())} characters, at most {CARD_ADVICE} fit whole: shorten it")


def beside(r: dict, words: str, clip: bool = False) -> str:
    """An item's note with new words on it: in front of what stands there. On an open card they go behind its advice, which is part of the card's words.
    25 Dec 2026 (565, the second Claude's S28): a chat that gave a card back wrote "Looked at it again. Advice: No, stop them." in front, and his phone
    showed that; a hand-back of 300 letters pushed the advice off the end of the note. Round 3 (S47): after three hand-backs a card could be taken and never
    given back; so when the note is full the older words beside the advice make room (they stay with the note's history, keep_note), and there are always
    about 150 characters. clip: what is too long is cut with the sign instead of refused (a takeover on Madhav's word is never refused)."""
    old = r.get("note") or ""
    if not is_open_card(r):
        return whole_clip(words + (f" | {old}" if old else ""), 400)
    advice = advice_of(old, whole=True)
    if advice:
        head = f"Advice: {advice}"
        words = whole_clip(words, 397 - len(head)) if clip else words
        rest = " | ".join(x for x in (" ".join(old.split()).replace(head, "", 1)).split(" | ") if x.strip(" |"))
        new = " | ".join(x for x in (head, words, rest) if x)
        new = new if len(new) <= 400 else f"{head} | {words}"
        if len(new) > 400:
            raise CardRefused(f"it is a card, and beside its advice {397 - len(head)} characters fit: say it shorter")
    else:
        new = whole_clip(words + (f" | {old}" if old else ""), 400)
    if (advice_of(new, whole=True) or "") != (advice or ""):
        raise CardRefused("a card's advice never changes once filed: close it as replaced and file a new one")
    return new


def new_card(j, question: str | None, advice: str | None = None) -> None:
    """Every road by which a card comes to him (filed, turned into one, opened again): whole, and never a fourth; else CardRefused."""
    bad = card_misfit(question, advice)
    if bad:
        raise CardRefused("a card must fit whole: " + "; ".join(bad) + ". Shorten it, or file it as WORK and ask in the chat")
    if len(open_cards(j)) >= MAX_CARDS:
        raise CardRefused(f"{MAX_CARDS} cards already wait for Madhav: answer or close one first, or file this as WORK")


def advice_of(note: str | None, whole: bool = False) -> str | None:
    """The advice written on an item ("Advice: ..."), without the older note kept after it. whole: never cut (flag 553 measures it)."""
    m = re.search(r"Advice:\s*(.+?)(?:\s\|\s|$)", " ".join(str(note or "").split()))
    return (m.group(1).strip() if whole else m.group(1).strip()[:CARD_ADVICE]) if m else None


def _day(t) -> str:
    return time.strftime("%Y-%m-%d", time.gmtime(float(t or 0)))


def _his_day(t) -> str:
    """The day in Toronto. 23 Dec 2026: a due day is his day; read in UTC, an item due today was overdue from 7 pm on."""
    import datetime as dt
    from zoneinfo import ZoneInfo

    return dt.datetime.fromtimestamp(float(t or 0), ZoneInfo("America/Toronto")).date().isoformat()


_NOTE_PREFIX = re.compile(r"^(First answer[^:]*:|Morning review[^:]*:|Advice:)\s*", re.I)
_NOTE_DATE = re.compile(r"^\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\s*[:,]\s*")
_BUILT = re.compile(r"^(built|done|fixed and live|live|finished)\b", re.I)
_FIRST = re.compile(r"^do this first\b", re.I)


def whole_clip(text, n: int) -> str:
    """At most n characters, cut at the last full sentence, else the last whole word (a stored line was cut mid-word: "no sto", "stays fr")."""
    s = str(text or "")
    if len(s) <= n:
        return s
    head = s[:n]
    cut = max(head.rfind(". "), head.rfind("! "), head.rfind("? "))
    if cut >= n // 2:
        return head[: cut + 1]
    return head[: head.rfind(" ")].rstrip(",;:( ") + "…" if " " in head else head


def latest_step(note) -> str:
    """The newest step of an item's note: the first part before " | ", without its label or its date."""
    s = _NOTE_PREFIX.sub("", str(note or "").split(" | ")[0]).strip()
    return _NOTE_DATE.sub("", s).strip()


def scenario_of(kind: str, built: bool = False) -> str:
    """Where an item stands, which decides the sheet's words and buttons: DECIDE (waits for his yes), BUILDING (Ananta is doing it), CHECK
    (its latest step says it is built or done, so he looks it over), DATE (waits for a day or for evidence), PARKED."""
    return {"YOU": "DECIDE", "DATE": "DATE", "PARKED": "PARKED"}.get(kind) or ("CHECK" if built else "BUILDING")


def to_you(text) -> str:
    """The list is written for him: \"Madhav said yes\" reads \"You said yes\"."""
    s = re.sub(r"(^|[.:;|]\s+)Madhav's\b", r"\1Your", str(text or ""))
    s = re.sub(r"Madhav's\b", "your", s)
    s = re.sub(r"(^|[.:;|]\s+)Madhav\b", r"\1You", s)
    return re.sub(r"\bMadhav\b", "you", s)


def _board(j, now: float) -> list[dict]:
    from jarvis.service import requests_log

    out = []
    try:
        picks = {n for (n,) in j.db.execute("SELECT num FROM fix_flow WHERE state IN ('triaged','needs_decision') AND t >= ?", (now - 7 * 86400,))}
    except Exception:  # noqa: BLE001
        picks = set()
    for r in reversed(requests_log.list_(j, include_done=False)):
        # an item nobody gave a kind is work to do; except an old-style flag still offering him a fix this week, which the bar shows as his
        kind = r.get("waits") if r.get("waits") in KINDS else ("YOU" if r["num"] in picks and r["status"] == "OPEN" else "WORK")
        last = float(r.get("updated_t") or r.get("t") or now)
        it = {"id": r["label"], "num": r["num"], "kind": kind, "market": market_of(r), "line": r.get("line") or plain(r["text"]), "since": _day(r.get("t")),
              "days": int((now - float(r.get("t") or now)) // 86400), "source": "board", **({"own_line": True} if r.get("line") else {})}
        if int(r.get("seen") or 1) > 1:
            it["seen"] = int(r["seen"])
        if r.get("due"):
            it["due"] = r["due"]
        note = str(r.get("note") or "")
        step = latest_step(note)
        if kind == "WORK":
            if _FIRST.match(step):
                it["first"] = True
            elif _BUILT.match(step):
                it["built"] = True
        it["scenario"] = scenario_of(kind, bool(it.get("built")))
        if advice_of(note):
            it["advice"] = advice_of(note)
        if kind in ("YOU", "WORK") and now - last > STALE_DAYS * 86400:
            it["stale"] = True
        if kind != "PARKED" and r.get("due") and r["due"] < _his_day(now):          # work too, since 23 Dec 2026: two jobs stood past their day unsaid
            it["overdue"] = True
        if h := held_of(r):
            it["in_hand"] = held_words(h)
        if r.get("mistake"):
            it["mistake"] = r["mistake"]
        out.append(it)
    return out


def _due(j) -> list[dict]:
    """The due list's own rows (docs/knowledge/due_list.json): dated, waiting for evidence, and after-the-window items. Read live."""
    try:
        from jarvis.service import due_list

        rows = due_list.rows(j)
    except Exception:  # noqa: BLE001  a missing list never breaks the open list
        return []
    try:
        said = {i["id"]: i.get("plain") for i in due_list.load(j).get("items", [])}       # the item in one plain line, when the list gives one
    except Exception:  # noqa: BLE001
        said = {}
    try:                                                         # 18 Dec 2026 (flag 484): crypto is frozen since 5 Dec (Madhav)
        from jarvis.service import crypto_hold

        cold = crypto_hold.frozen()
    except Exception:  # noqa: BLE001
        cold = False
    out = []
    for r in rows:
        if r["state"] == "done":
            continue
        kind = "PARKED" if r["state"] == "post_window" else "DATE"
        if r.get("owner_decision") and r["state"] in ("overdue", "soon"):
            kind = "YOU"
        it = {"id": r["id"], "kind": kind, "market": "crypto", "line": said.get(r["id"]) or plain(r["what"], 150), "source": "due list",
              "state": {"post_window": "after the evidence window", "evidence": "waiting for evidence"}.get(r["state"], r["state"])}
        if r.get("due"):
            it["due"] = r["due"]
        if r["state"] == "overdue":
            it["overdue"] = True
        if cold:                                                 # flag 484: frozen on purpose, so nothing of crypto's is late or waits for a day
            it.update(kind="PARKED", state="paused while crypto is frozen")
            it.pop("overdue", None)
        out.append(it)
    return out


def _strategies() -> list[dict]:
    try:
        from jarvis.service import strategy_status

        st = strategy_status.load().get("strategies") or {}
    except Exception:  # noqa: BLE001
        return []
    return [{"id": f"strategy {k}", "kind": "PARKED", "market": "crypto", "line": plain(f"{v.get('name') or k}: switched off. {v.get('why') or ''}", 150),
             "source": "strategy list"} for k, v in st.items() if v.get("status") == "PARKED"]


def collect(j, now: float | None = None) -> dict:
    """The whole list. `you` is exactly what the app's bar shows (waiting.collect), so the two can never disagree."""
    from jarvis.service import waiting

    now = now or time.time()
    try:
        apply_closes(j)
    except Exception:  # noqa: BLE001  the list is still read
        pass
    board = _board(j, now)
    due = _due(j)
    w = waiting.collect(j, now)
    low = lambda t: (t[:1].lower() + t[1:]) if str(t).lower().startswith(("flag ", "request ")) else t      # noqa: E731
    you = [{"id": low(x.get("title") or x["id"]), "key": x["id"], "kind": "YOU", "market": x.get("market") or "crypto", "line": plain(x.get("line") or x.get("title") or "", 190),
            "count": int(x.get("count") or 1), "source": {"drafts": "India research drafts", "needs": "crypto Needs you"}.get(x.get("kind"), "board"),
            **({"on_yes": x["on_yes"]} if x.get("on_yes") else {}),
            **({"advice": (x.get("review") or {}).get("proposal")} if (x.get("review") or {}).get("proposal") else {})} for x in w["items"]]
    work = sorted([x for x in board if x["kind"] == "WORK"], key=lambda x: not x.get("first"))        # his "do this first" items lead
    dated = sorted([x for x in board if x["kind"] == "DATE"] + [x for x in due if x["kind"] == "DATE"], key=lambda x: (x.get("due") or "9999", str(x["id"])))
    parked = [x for x in board if x["kind"] == "PARKED"] + [x for x in due if x["kind"] == "PARKED"] + _strategies()
    nxt = next((x for x in dated if x.get("due") and x["due"] >= _his_day(now)), None)
    counts = {"YOU": sum(x["count"] for x in you), "WORK": len(work), "DATE": len(dated), "PARKED": len(parked)}
    s = lambda n, one, many: f"{n} {one if n == 1 else many}"                          # noqa: E731
    line = (f"Open list: {s(counts['YOU'], 'thing needs', 'things need')} your yes, {s(counts['WORK'], 'is', 'are')} work to do, "
            f"{s(counts['DATE'], 'waits', 'wait')} for a date or for evidence" + (f" (next: {nxt['due']})" if nxt else "")
            + f", {s(counts['PARKED'], 'is', 'are')} parked on purpose.")
    stale = [x["id"] for x in work if x.get("stale")]
    return {"as_of": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(now)), "line": line, "counts": counts, "waiting_line": w.get("line") or "",
            "you": you, "work": work, "dated": dated, "parked": parked, "stale": stale, "problems": problems(j, board=board),
            "quiet": sorted(quiet_keys(j, now)),
            "closed_lately": closed_lately(j, now=now)[:12],
            "calls": [{"id": f"call {c['num']}", "who": c["who"], "flags": c["flags"], "words": call_words(c), "when": _when(c["t"]), "his": c["his"]} for c in calls(j, now=now)],
            "kinds": KIND_WORDS,
            "how": ("This is the only place that says what is open. Say an item by its name ('flag 53', 'CHECKPOINT-30'). Something not on this "
                    "list is not open: it is done, dropped or was never filed. A dated note or the morning page is history, not the list.")}


def short(j, market: str | None = None, now: float | None = None) -> dict:
    """A few lines for every turn: the count line, what needs his yes, this market's work, the next dates, and what closed lately."""
    d = collect(j, now)
    mine = lambda x: not market or x.get("market") in (market, "both")                   # noqa: E731
    return {"line": d["line"], "as_of": d["as_of"],
            "needs_your_yes": [{k: x.get(k) for k in ("id", "market", "line", "advice") if x.get(k)} for x in d["you"]][:8],
            # 11 Nov: with each item's advice, as the crypto lookup has it ("what did the re-grade score last time?": the 6.5 is in its advice)
            "work_to_do": [{k: x.get(k) for k in ("id", "line", "seen", "stale", "advice") if x.get(k)} for x in d["work"] if mine(x)][:8],
            "next_dates": [{k: x.get(k) for k in ("id", "due", "line", "advice") if x.get(k)} for x in d["dated"] if mine(x) and x.get("due")][:5],
            "closed_lately": [{k: x.get(k) for k in ("id", "line", "result", "how", "when") if x.get(k)} for x in d["closed_lately"] if mine(x)][:6],
            "parked": d["counts"]["PARKED"], "how": d["how"],
            **({"live_ready": liveready(j, now=now)} if market == "india" else {})}


RECORDS = Path(__import__("os").getenv("ANANTA_RECORDS", str(Path.home() / "code" / "ananta-records")))


def liveready(j, now: float | None = None, path: Path | None = None) -> dict:
    """5 Dec 2026 (flags 295-297; Madhav, 4 Dec: "everything that needs to be linked and updated back ... and agent awareness of all this
    information"): where India's live-readiness stands, for "are we ready to go live?" and "what is left?". The plan is records
    india/registrations/liveready_plan_v1.json (the records copy of the live-ready plan of 4 Dec: the decided rules, no live date yet, the next
    read, the before-live items by day); which of its items are still open is read live from this list, so the answer can never be older
    than the list. Read-only."""
    from jarvis.service import requests_log

    now = now or time.time()
    try:
        plan = json.loads((path or RECORDS / "india" / "registrations" / "liveready_plan_v1.json").read_text())
    except (OSError, ValueError):
        return {"state": "the live-ready plan is not on file (records india/registrations/liveready_plan_v1.json)"}
    skip = set(plan.get("not_before_live") or [])
    today = _his_day(now)
    left, done_n, open_n, seen = [], 0, 0, set()
    # 8 Dec 2026 (readiness run, flag 428): an item the plan moved to a later day stays listed on its first day too, and was counted there:
    # asked "are we ready to go live?", Ananta said "Mon 7 Dec (overdue): done: ..." for items whose day is now Wed 9, Thu 10 or Fri 18.
    # An item counts on the LAST day that lists it (the day it now stands on).
    last = {}
    for k, d in enumerate(plan.get("days") or []):
        for f in d.get("flags") or []:
            last[f] = k
    for k, d in enumerate(plan.get("days") or []):
        still, closed = [], []
        for f in d.get("flags") or []:
            if f in seen or f in skip or last.get(f) != k:
                continue
            seen.add(f)
            rows = requests_log._select(j, "WHERE num=?", (int(f) + 81,))
            if rows and rows[0].get("status") in ("DONE", "WONT"):
                closed.append(f)
            else:
                # 20 Dec 2026: his own plain line first. The record's first sentence is its source ("Found 20 Dec by ..."), so "what is left?"
                # named five items without saying what any of them is
                still.append({"flag": f, "line": (whole_clip(rows[0].get("line") or plain(rows[0].get("text") or "", 140), 220) if rows else "not on the list")})
        done_n += len(closed)
        open_n += len(still)
        if still:
            late = bool(d.get("date") and d["date"] < today)
            left.append({"day": d.get("day"), "date": d.get("date"), "what": d.get("what"), "open": still,
                         **({"done": closed} if closed else {}), **({"overdue": True} if late else {})})
    ready = open_n == 0
    return {"ready": ready,
            "line": (f"Not live-ready yet: {open_n} before-live item{'s' if open_n != 1 else ''} still open, {done_n} done; "
                     f"the next read is {plan.get('next_read', {}).get('words', '').split(':')[0] or 'not set'}. "
                     + (plan.get("live_date_words") or "") if not ready else
                     "Every before-live item on the plan is done; the live-ready read checks every line again, and Madhav alone decides the day."),
            "rule": plan.get("rule"), "decided": plan.get("decided"), "live_date": plan.get("live_date"),
            "live_date_words": plan.get("live_date_words"), "next_read": plan.get("next_read"),
            # 5 Dec 2026 (Madhav: "the report on the abilities"): what Ananta can and cannot do, and the changes he said yes to
            **({"abilities": plan["abilities"]} if isinstance(plan.get("abilities"), dict) else {}),
            "open_by_day": left, "open_count": open_n, "done_count": done_n, "as_of": time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(now)),
            "source": "records india/registrations/liveready_plan_v1.json (the live-ready plan of 4 Dec); open or done read live from the open list"}


CLOSED_HOURS = 48


def closed_lately(j, hours: float = CLOSED_HOURS, market: str | None = None, now: float | None = None) -> list[dict]:
    """What was finished or dropped in the last `hours`, newest first (rule 8). Each item by its name, with what closed it and the proof:
    close() and the change book's `closes` write both, and the scheduled checks close their own items when they run. So "what did we finish
    today?" and "is X done?" are answered from the list, never from memory."""
    from jarvis.service import requests_log

    now = now or time.time()
    try:
        rows = requests_log.list_(j, include_done=True)
    except Exception:  # noqa: BLE001  the closed part never breaks the open list
        return []
    out = []
    for r in rows:
        if r.get("status") not in ("DONE", "WONT"):
            continue
        t = float(r.get("updated_t") or r.get("t") or 0)
        if now - t > hours * 3600:
            continue
        m = market_of(r)
        if market and m not in (market, "both"):
            continue
        out.append({"id": r["label"], "num": r["num"], "market": m, "line": plain(r["text"], 150),
                    "result": "done" if r["status"] == "DONE" else "dropped", "how": plain(r.get("note") or "", 200),
                    "proof": str(r.get("closed_by") or "")[:160], "when": time.strftime("%a %d %b %H:%M", time.localtime(t)), "t": int(t)})
    try:                       # the due list's own dates marked done (a checkpoint, the monthly cost check): due_list.mark_done keeps them
        from jarvis.service import due_list

        said = {i["id"]: i.get("plain") or plain(i.get("what") or i["id"], 150) for i in due_list.load(j).get("items", [])}
        for k, v in j.db.execute("SELECT k, v FROM engine_state WHERE k LIKE 'kb:due_done:%'").fetchall():
            t_s, _, note = str(v).partition("|")
            t = float(t_s or 0)
            if now - t > hours * 3600 or (market and market not in ("crypto", "both")):
                continue
            item = str(k).split(":")[2]
            out.append({"id": item, "num": None, "market": "crypto", "line": said.get(item) or item, "result": "done",
                        "how": plain(note, 200) or "marked done", "proof": "the due list",
                        "when": time.strftime("%a %d %b %H:%M", time.localtime(t)), "t": int(t)})
    except Exception:  # noqa: BLE001  no due list or no marks yet
        pass
    out.sort(key=lambda x: -x["t"])
    return out


# ---------------------------------------------------------------- closing: the one way
def _get(j, num: int) -> dict | None:
    from jarvis.service import requests_log

    rows = requests_log._select(j, "WHERE num=?", (int(num),))
    return rows[0] if rows else None


def close(j, num: int, how: str, done: bool = True, by: str = "", quiet: bool = False) -> dict:
    """Close one board item by its stored number: the request, and its fix flow when it has one that is not finished. `how` says in plain
    words what closed it; `by` names the proof (a commit, a change-book line, his words). quiet: no phone note and no mention (a clean-up)."""
    r = _get(j, num)
    if not r:
        raise ValueError(f"no item {num}")
    if r["status"] in ("DONE", "WONT"):
        return {**r, "already": True}
    now = int(j.now())
    status = "DONE" if done else "WONT"
    keep_note(j, num, r["note"], (how or r["note"] or "")[:400])
    j.db.execute("UPDATE owner_requests SET status=?, note=?, closed_by=?, updated_t=?, pushed=?, told=?, held=NULL WHERE id=?",
                 (status, (how or r["note"] or "")[:400], (by or "")[:240], now, 1 if quiet else 0, 1 if quiet else 0, r["id"]))
    try:
        f = j.db.execute("SELECT state, log FROM fix_flow WHERE num=?", (int(num),)).fetchone()
        if f and f[0] not in FLOW_FINAL:
            log = json.loads(f[1] or "[]") + [[now, f"closed with the item: {(how or '')[:160]}"]]
            j.db.execute("UPDATE fix_flow SET state=?, log=?, updated_t=? WHERE num=?", ("deployed" if done else "cancelled", json.dumps(log), now, int(num)))
    except Exception:  # noqa: BLE001  no fix flow table yet
        pass
    j.db.commit()
    return _get(j, num)


def apply_closes(j, path: Path | None = None, force: bool = False) -> list[int]:
    """Rule 5: the change book's `closes` close their items. Each entry is a stored number (134) or {"num": 134, "how": "...", "done": true,
    "quiet": true}. Cheap: the file is read again only when it has changed.
    Only the running folder's book closes anything (23 Dec 2026): a side copy holds lines of work that is not in yet, and reading the list from
    there closed their items before the repair existed (run note of 18 Dec)."""
    p = path or CHANGES
    if path is None and ROOT.name != RUNNING and ROOT in Path(p).parents:
        return []
    try:
        m = p.stat().st_mtime
    except OSError:
        return []
    if not force and _APPLIED["m"] == (str(p), m):
        return []
    closed = []
    for ln in p.read_text().splitlines():
        if '"closes"' not in ln:
            continue
        try:
            c = json.loads(ln)
        except ValueError:
            continue
        for e in c.get("closes") or []:
            e = e if isinstance(e, dict) else {"num": e}
            try:
                r = _get(j, int(e["num"]))
            except (KeyError, TypeError, ValueError):
                continue
            if not r or r["status"] in ("DONE", "WONT"):
                continue
            by = f"change book {c.get('date')}" + (f", commit {', '.join(str(x)[:7] for x in (c.get('commits') or [])[:2])}" if c.get("commits") else "")
            close(j, int(e["num"]), e.get("how") or f"Fixed: {str(c.get('words') or '')[:300]}", done=e.get("done", True), by=e.get("by") or by,
                  quiet=bool(e.get("quiet")))
            closed.append(int(e["num"]))
    _APPLIED["m"] = (str(p), m)
    return closed


def open_item(j, text: str, waits: str, market: str = "crypto", due: str | None = None, topic: str | None = None, advice: str | None = None,
              by: str = "claude", on_yes: str | None = None, line: str | None = None, mistake: str | None = None) -> dict:
    """A new hand-kept item on the board with its kind. The same words or the same topic as an open item join it (no second copy).
    mistake: its kind in the pattern book, "P1" to "P14" (records india/registrations/patterns_v1.json), or "none" when it is no fault but a task,
    a date or a question (flag 568, 23 Dec 2026). A fault filed again under the topic of a closed item says that it came back.
    line: the item in one plain sentence for the app (5 Dec 2026, Madhav: "What is the language used in here? Why is it still very bad"):
    `text` is the record, with its sources and codes; `line` is what he reads. An India item opened without one is named in problems()."""
    from jarvis.service import requests_log

    if waits not in KINDS:
        raise ValueError(f"kind is one of {KINDS}")
    if line and RECORD_WORDS.search(line):
        raise ValueError("the plain line carries a file path or a code: write it for Madhav, in plain words")
    mistake = _mistake(mistake)
    market = market if market in ("crypto", "india", "both") else "crypto"
    joins = bool(topic) and bool(requests_log._select(j, "WHERE topic=? AND status IN ('OPEN','PLANNED')", (topic[:120],)))
    if waits == "YOU" and not joins:                      # flag 553: a card is shown whole or not filed, and never a fourth
        new_card(j, line or card_words({"text": text}), advice)
    before = [x["num"] for x in requests_log._select(j, "WHERE topic=? AND status='DONE'", (topic[:120],))] if topic else []
    where = {"india": "[Indian market · list] ", "crypto": "[Crypto · list] ", "both": "[Both markets · list] "}[market]
    looked = requests_log.CARD_LOOKED_AT.set(True)              # the look above is the card's; add() looks at the cards that come to it straight
    try:
        r = requests_log.add(j, "idea", where + text.strip(), about=f"list:{market}", by=by, topic=topic, waits=waits, due=due)
    finally:
        requests_log.CARD_LOOKED_AT.reset(looked)
    if mistake:
        j.db.execute("UPDATE owner_requests SET mistake=? WHERE num=?", (mistake, r["num"]))
        j.db.commit()
    came_back = (f"It came back: {requests_log.label(before[0])} was closed as done. The second time, find where it was born before you repair it."
                 if before and not r.get("duplicate") else "")
    if came_back:
        r["came_back"], r["say"] = [requests_log.label(n) for n in before], f"{r['say']} {came_back}"
    if (advice or came_back) and not r.get("duplicate"):
        note = " | ".join(x for x in (f"Advice: {advice}" if advice else "", came_back) if x)
        j.db.execute("UPDATE owner_requests SET note=? WHERE num=?", (whole_clip(note, 400), r["num"]))
        j.db.commit()
    if on_yes and not r.get("duplicate"):                # "done": his yes closes it (a look, a confirmation); otherwise a yes makes it work to do
        j.db.execute("UPDATE owner_requests SET on_yes=? WHERE num=?", (on_yes, r["num"]))
        j.db.commit()
    if line and not r.get("duplicate"):
        j.db.execute("UPDATE owner_requests SET line=? WHERE num=?", (whole_clip(line, 300), r["num"]))
        j.db.commit()
    return r


def _mistake(x: str | None) -> str | None:
    if x is None:
        return None
    x = str(x).strip()
    if x.lower() == "none":
        return "none"
    if not re.fullmatch(r"P\d{1,2}", x.upper()):
        raise ValueError("the kind of mistake is its name in the pattern book (P1, P2 ...), or none")
    return x.upper()


def repeats(j) -> dict[str, list[int]]:
    """Every fault on the list by its kind in the pattern book: {"P8": [flag numbers, oldest first]}. The book's own past cases stand in the book."""
    from jarvis.service import requests_log

    out: dict[str, list[int]] = {}
    for r in requests_log._select(j, "WHERE COALESCE(mistake, 'none') != 'none'"):
        out.setdefault(r["mistake"], []).append(requests_log.flag_no(r["num"]) or r["num"])
    return {k: sorted(v) for k, v in sorted(out.items(), key=lambda x: int(x[0][1:]))}


# 5 Dec 2026: what marks a line as the record's words rather than Madhav's: a file path or name, an audit or test code, an internal name
RECORD_WORDS = re.compile(r"~/|/Users/|\.(?:md|py|json|jsonl)\b|\b[SNGRQT]-?\d{1,3}\b|\bR-\d+|\bpkg\d|\bSP1\b|\bG0\d\b|\b[a-z]+_[a-z_]+\b")


# ---------------------------------------------------------------- his answers from the app (Madhav, 10 Nov 22:33)
# "Can I add something like ... after reading I can click on that, like it's get approved straight away instead of only asking Ananta";
# "Even if I click no, like not now, it is still there in the notification ... I should be able to still clear that notifications" while
# "this thing should be saved in the log and the flags list". A YOU item in the app's sheet offers Yes (or Done for his own step), No and
# Not now. Not now clears it from his notifications (the bell, Home's Needs you, the phone reminders) for QUIET_DAYS; it stays on the open
# list and comes back once after that. Every answer is kept in owner_answers.
QUIET_DAYS = 7
ANSWER_LABEL = {"yes": "Yes", "no": "No", "done": "Done", "later": "Not now", "postpone": "Postpone",
                "first": "Do this one first", "pause": "Pause it", "drop": "Drop it", "reopen": "Not right, reopen it",
                "check": "Check it earlier", "bring_back": "Bring it back"}
ITEM_ANSWERS = ("done", "postpone", "first", "pause", "drop", "reopen", "check", "bring_back")
# 11 Nov 2026 (Madhav, 07:51: "I couldn't get to know their status or. Mark it done or postpone it. I couldn't do anything here"): every item
# on the open list can be marked done or postponed from its sheet; a postponed item waits for its date and is due again that day. 14 Dec is
# the day the crypto scorecard freeze ends, when the rule questions open again.
POSTPONE = (("tomorrow", "Tomorrow", 1), ("week", "Next week", 7), ("2026-12-14", "On 14 Dec", None))


def postpone_options(today=None) -> list[dict]:
    import datetime as dt
    d = today or dt.date.today()
    return [{"id": i, "label": lab} for i, lab, days in POSTPONE if days is not None or str(d) < i]


POSTPONE_ROW = {"tomorrow": "Postpone to tomorrow", "week": "Postpone a week", "2026-12-14": "Postpone to 14 Dec"}
# 21 Nov 2026 (Madhav: the sheet's options did not fit the item; "refine and go with scenario based"): the sheet's buttons depend on where
# the item stands. A decision is answered Yes / No / ask me again; work Ananta is doing is pushed first, paused or dropped (never "marked
# done" by him); built work is checked by him and closed or sent back; a dated item is checked earlier or moved; a parked one is brought back.
ASK_ROW = {"tomorrow": "Ask me again tomorrow", "week": "Ask me again in a week", "2026-12-14": "Ask me again on 14 Dec"}
MOVE_ROW = {"tomorrow": "Move it to tomorrow", "week": "Move it a week on", "2026-12-14": "Move it to 14 Dec"}
DECIDE_LABEL = {"yes": "Yes, go ahead", "no": "No, don't do it", "done": "I did it", "later": "Not now"}
ANSWER_ICON = {"yes": "check", "no": "close", "done": "check", "later": "pause", "postpone": "clock",
               "first": "up", "pause": "pause", "drop": "close", "reopen": "flag", "check": "eye", "bring_back": "play"}


def answer_words(said: str, kind: str = "ask", on_yes: str | None = None, due: str | None = None, today=None) -> str:
    """What one answer does, in a few plain words, for the line under its row (Madhav, 11 Nov 2026, 08:13: "upon clicking, I can select
    any action, or ... have an explanation of the action"). kind: ask (a board item waiting for him), needs (a crypto card), item (an
    open-list item he marks done or postpones), drafts."""
    import datetime as dt
    if kind == "draft" and said == "yes":
        return "Ananta writes the study down first, then tests it on past years only. Nothing trades from it. Your yes is kept with the time."
    if kind == "draft" and said == "no":
        return "The draft closes as skipped and is not raised again. Your answer is kept with the time."
    if kind == "item" and said in ("first", "pause", "drop", "reopen", "check", "bring_back"):
        return {"first": "It moves to the top of the work list with your words on it. Nothing else is dropped.",
                "pause": "It moves to Parked and Ananta stops working on it. Nothing happens until you bring it back. Nothing is lost.",
                "drop": "It closes as dropped and leaves the list. Ananta does no more work on it. Your answer is kept with the time.",
                "reopen": "It goes back to work to do, marked not right, at the top of the list. Your words stay on it.",
                "check": "It leaves its wait and goes to the top of the work list now, so Ananta looks at it before its date.",
                "bring_back": "It moves back to work to do and Ananta takes it up again."}[said]
    if said == "postpone" and kind != "item":
        d = dt.date.fromisoformat(_postpone_to(due or "tomorrow", today))
        return f"It leaves your notifications until {d:%a} {d.day} {d:%b}, then comes back to ask you again. It stays on the open list. Nothing is lost."
    if said == "yes":
        if kind == "needs":
            return "Ananta does what the card asks, on paper, as if you had said yes in Ask. Your yes is kept with the time."
        return ("It closes as done. Your yes is kept with the time." if on_yes == "done" else
                "Ananta goes ahead. It becomes work to do and stays on the open list until it is done. Your yes is kept with the time.")
    if said == "no":
        return "It closes with your no, and Ananta does nothing more about it. Your answer is kept with the time."
    if said == "done":
        return ("It closes as done, checked by you, and leaves the open list. Your answer is kept with the time." if kind == "item"
                else "Your step is marked done and the item closes. Your answer is kept with the time.")
    if said == "later":
        return (f"It leaves your notifications for {QUIET_DAYS} days: the bell, Home and the phone reminders. It stays on the open list "
                f"and comes back once after the {QUIET_DAYS} days.")
    if said == "postpone":
        d = dt.date.fromisoformat(_postpone_to(due or "tomorrow", today))
        end = " That is the day the crypto scorecard freeze ends." if d.isoformat() == "2026-12-14" else ""
        return f"It waits on the open list until {d:%a} {d.day} {d:%b}, and that day it is due again. Nothing is lost.{end}"
    return ""


LATER_LABEL = ANSWER_LABEL["later"]
DRAFT_LABEL = {"yes": "Yes, study it", "no": "Skip it"}


def answer_rows(key: str | None, step: bool = False, on_yes: str | None = None, today=None) -> list[dict]:
    """A notification's answers as the sheet's rows: id, label, icon and what it does. Postpone is one row per day (one tap does it)."""
    kind = str(key or "").split(":", 1)[0]
    rows = []
    for a in answers_for(key, step):
        if a == "postpone":
            for o in postpone_options(today)[:2]:                       # tomorrow, next week
                rows.append({"id": "postpone", "due": o["id"], "label": ASK_ROW.get(o["id"], f"Ask me again: {o['label']}"), "icon": "clock",
                             "explain": answer_words("postpone", kind=kind, due=o["id"], today=today)})
            continue
        label = DRAFT_LABEL.get(a, DECIDE_LABEL[a]) if kind == "draft" else DECIDE_LABEL.get(a, ANSWER_LABEL[a])
        rows.append({"id": a, "label": label, "icon": ANSWER_ICON[a], "explain": answer_words(a, kind=kind, on_yes=on_yes)})
    return rows


def item_answers(today=None, after: str | None = None, scenario: str = "BUILDING") -> list[dict]:
    """An open-list item's answers as rows, by where it stands (scenario_of). BUILDING (Ananta is doing it): do it first, pause it, drop it.
    CHECK (Ananta says it is built): looks right, close it / not right, reopen it. DATE (waits for a day or evidence): check it earlier, move
    it (one row per day), drop it. PARKED: bring it back, drop it. after: the day a dated item already waits for; a day not later than that
    is not offered."""
    def row(i, label, **kw):
        return {"id": i, "label": label, "icon": ANSWER_ICON[i], "explain": answer_words(i, kind="item"), **kw}
    drop = row("drop", "Drop it")
    if scenario == "CHECK":
        return [row("done", "Looks right, close it"), row("reopen", "Not right, reopen it")]
    if scenario == "DATE":
        rows = [row("check", "Check it earlier")]
        for o in postpone_options(today):
            if after and _postpone_to(o["id"], today) <= str(after)[:10]:
                continue
            rows.append({"id": "postpone", "due": o["id"], "label": MOVE_ROW.get(o["id"], f"Move it: {o['label']}"), "icon": "clock",
                         "explain": answer_words("postpone", kind="item", due=o["id"], today=today)})
        return rows + [drop]
    if scenario == "PARKED":
        return [row("bring_back", "Bring it back"), drop]
    return [row("first", "Do this one first"), row("pause", "Pause it"), drop]


def _postpone_to(when: str, today=None) -> str:
    import datetime as dt
    d = today or dt.date.today()
    for i, _lab, days in POSTPONE:
        if when == i and days is not None:
            return (d + dt.timedelta(days=days)).isoformat()
    x = dt.date.fromisoformat(str(when)[:10])                 # a date of his own
    if x <= d:
        raise ValueError("postpone to a day after today")
    return x.isoformat()


def _answer_tables(j) -> None:
    j.db.execute("CREATE TABLE IF NOT EXISTS owner_answers (t INTEGER, key TEXT, answer TEXT, by TEXT, words TEXT)")
    j.db.execute("CREATE TABLE IF NOT EXISTS notice_quiet (key TEXT PRIMARY KEY, until INTEGER, t INTEGER, by TEXT)")


def quiet_keys(j, now: float | None = None) -> set:
    """The waiting items he cleared from his notifications, until they come back."""
    try:
        _answer_tables(j)
        return {k for (k,) in j.db.execute("SELECT key FROM notice_quiet WHERE until > ?", (int(now or j.now()),))}
    except Exception:  # noqa: BLE001  a missing table never hides the list
        return set()


def answers_for(key: str | None, step: bool = False) -> list[str]:
    """What the app's sheet offers for one waiting item. 14 Nov 2026 (Madhav: "only 2 action items are shown here, isn't it minimising the
    scope?"): every waiting item takes its full list. A board item: yes (done for his own step), no, later, postpone. A crypto ladder card:
    yes, later, postpone. One research draft ("draft:<key>"): yes (study it), no (skip it), later, postpone. Anything else (a flag's fixes,
    a due-list decision) is still answered in its own place, and can be put off here: later, postpone."""
    kind = str(key or "").split(":", 1)[0]
    if kind == "ask":
        return (["done", "later", "postpone"] if step else ["yes", "no", "later", "postpone"])
    if kind == "needs":
        return ["yes", "later", "postpone"]
    if kind == "draft":
        return ["yes", "no", "later", "postpone"]
    return ["later", "postpone"] if key else []


def _when(now: float) -> str:
    try:
        import datetime as dt
        from zoneinfo import ZoneInfo

        t = dt.datetime.fromtimestamp(now, ZoneInfo("America/Toronto"))
        return f"{t:%a} {t.day} {t:%b}, {t.hour % 12 or 12}:{t:%M} {'am' if t.hour < 12 else 'pm'} Toronto"
    except Exception:  # noqa: BLE001
        return time.strftime("%Y-%m-%d %H:%M UTC", time.gmtime(now))


def answer(j, key: str, said: str, by: str = "Madhav", now: float | None = None, due: str | None = None) -> dict:
    """His answer to one waiting item (waiting.collect's id: "ask:<num>", "needs:<id>", ...). yes: a board item whose on_yes is "done" closes;
    any other turns into work to do with his yes written on it, so the work it allows stays on the list until it is done. no: closed with his
    no. done: his own step, closed. later: cleared from his notifications for QUIET_DAYS. An open-list item ("item:<num>", 11 Nov 2026) takes
    done (closed, by him) or postpone (dated: `due` is tomorrow, week or a day). Every answer is logged."""
    said = str(said or "").strip().lower()
    if said not in ANSWER_LABEL:
        raise ValueError("the answer is yes, no, done, later, postpone, first, pause, drop, reopen, check or bring_back")
    _answer_tables(j)
    now = int(now or j.now())
    when = _when(now)
    kind, _, ref = str(key or "").partition(":")
    out = {"key": key, "said": said}
    keep_quiet = False
    if said == "later":
        j.db.execute("INSERT OR REPLACE INTO notice_quiet VALUES (?,?,?,?)", (key, now + QUIET_DAYS * 86400, now, by))
        out["words"] = f"Cleared from your notifications for {QUIET_DAYS} days. It stays on your open list."
    elif said == "postpone" and key and kind != "item":
        import datetime as dt
        from zoneinfo import ZoneInfo

        tz = ZoneInfo("America/Toronto")
        d = dt.date.fromisoformat(_postpone_to(due or "tomorrow", dt.datetime.fromtimestamp(now, tz).date()))
        until = int(dt.datetime(d.year, d.month, d.day, 6, 0, tzinfo=tz).timestamp())
        j.db.execute("INSERT OR REPLACE INTO notice_quiet VALUES (?,?,?,?)", (key, until, now, by))
        out["words"] = f"Saved: it comes back on {d:%a} {d.day} {d:%b}. It stays on your open list until then."
        out["due"] = d.isoformat()
        keep_quiet = True
    elif kind == "ask" and ref.isdigit():
        num = int(ref)
        r = _get(j, num)
        if not r or r["status"] in ("DONE", "WONT"):
            raise ValueError("that one is already answered")
        if said == "no":
            close(j, num, f"You said no in the app ({when}).", done=False, by=f"{by}, in the app", quiet=True)
            out["words"] = "Saved: you said no. It is closed, and your answer is kept."
        elif said == "done" or str(r.get("on_yes") or "") == "done":
            close(j, num, f"You {'did it' if said == 'done' else 'said yes'} in the app ({when}).", done=True, by=f"{by}, in the app", quiet=True)
            out["words"] = f"Saved: {'done' if said == 'done' else 'you said yes'}. It is closed, and your answer is kept."
        else:
            note = f"You said yes in the app ({when})" + (" | " + r["note"] if r.get("note") else "")
            j.db.execute("UPDATE owner_requests SET waits='WORK', note=?, updated_t=? WHERE id=?", (note[:400], now, r["id"]))
            out["words"] = "Saved: you said yes. It is now work to do, and stays on the list until it is done."
    elif kind == "item" and ref.isdigit() and said in ITEM_ANSWERS:
        num = int(ref)
        r = _get(j, num)
        if not r or r["status"] in ("DONE", "WONT"):
            raise ValueError("that one is already closed")
        old = (" | " + r["note"]) if r.get("note") else ""

        def _note(text: str) -> None:
            j.db.execute("UPDATE owner_requests SET note=?, updated_t=? WHERE id=?", ((text + old)[:400], now, r["id"]))
        if said == "done":
            close(j, num, f"You checked it and closed it in the app ({when}).", done=True, by=f"{by}, in the app", quiet=True)
            out["words"] = "Saved: done. It is off the open list, and your answer is kept."
        elif said == "drop":
            close(j, num, f"You dropped it in the app ({when}). Ananta does no more work on it.", done=False, by=f"{by}, in the app", quiet=True)
            out["words"] = "Saved: dropped. It is off the open list, and your answer is kept."
        elif said == "pause":
            set_kind(j, num, "PARKED")
            _note(f"You paused it in the app ({when}). Nothing happens until you bring it back.")
            out["words"] = "Saved: paused. It is under Parked until you bring it back."
        elif said == "bring_back":
            set_kind(j, num, "WORK")
            _note(f"You brought it back in the app ({when}).")
            out["words"] = "Saved: it is work to do again."
        elif said in ("first", "check", "reopen"):
            set_kind(j, num, "WORK")
            j.db.execute("UPDATE owner_requests SET due=NULL WHERE id=?", (r["id"],))
            if said == "reopen":
                j.db.execute("UPDATE owner_requests SET status='OPEN' WHERE id=?", (r["id"],))
            _note({"first": f"Do this first: you asked for it in the app ({when}).",
                   "check": f"Do this first: you asked for an earlier look in the app ({when}).",
                   "reopen": f"Do this first: not right, you reopened it in the app ({when})."}[said])
            out["words"] = {"first": "Saved: it is at the top of the work list.", "check": "Saved: it is at the top of the work list now.",
                            "reopen": "Saved: it is back at the top of the work list, marked not right."}[said]
        else:
            import datetime as dt
            from zoneinfo import ZoneInfo
            d = _postpone_to(due or "tomorrow", dt.datetime.fromtimestamp(now, ZoneInfo("America/Toronto")).date())
            dd = dt.date.fromisoformat(d)
            set_kind(j, num, "DATE", due=d)
            note = f"You postponed it to {dd:%a} {dd.day} {dd:%b} in the app ({when})" + (" | " + r["note"] if r.get("note") else "")
            j.db.execute("UPDATE owner_requests SET note=?, updated_t=? WHERE id=?", (note[:400], now, r["id"]))
            out["words"] = f"Saved: postponed to {dd:%a} {dd.day} {dd:%b}. It stays on the open list and is due again that day."
            out["due"] = d
    elif kind == "draft" and said in ("yes", "no"):
        from jarvis.india import views as india_views

        try:
            india_views.decide_draft(ref, "APPROVED" if said == "yes" else "SKIPPED", "Madhav (owner)", "in the app, from the Needs-you sheet")
        except KeyError as exc:
            raise ValueError("that draft is already answered") from exc
        out["words"] = ("Saved: yes. Ananta will write the study down and test it on past years. Nothing trades from it." if said == "yes"
                        else "Saved: skipped. It is closed and will not be raised again.")
    elif kind == "needs" and said == "yes":
        from jarvis.service import needs

        out["result"] = needs.decide(j, ref, "approve", by)
        out["words"] = "Saved: you said yes."
    else:
        raise ValueError("this one is answered in its own place: tell Ananta, or open it")
    if not keep_quiet:
        j.db.execute("DELETE FROM notice_quiet WHERE key=? AND ?<>'later'", (key, said))
    j.db.execute("INSERT INTO owner_answers VALUES (?,?,?,?,?)", (now, key, said, by, out["words"]))
    j.db.commit()
    return out


def clear_all(j, by: str = "Madhav", now: float | None = None) -> dict:
    """Everything waiting for his yes, cleared from his notifications for QUIET_DAYS; it all stays on the open list."""
    from jarvis.service import waiting

    keys = [x["id"] for x in waiting.collect(j, now)["items"]]
    for k in keys:
        answer(j, k, "later", by=by, now=now)
    n = len(keys)
    return {"cleared": n, "words": (f"Cleared {n} from your notifications for {QUIET_DAYS} days. {'It stays' if n == 1 else 'They stay'} on your open list."
                                    if n else "Nothing to clear.")}


def set_kind(j, num: int, waits: str, due: str | None = None, topic: str | None = None, seen: int | None = None, advice: str | None = None,
             line: str | None = None, touch: bool = False, mistake: str | None = None) -> dict:
    """line: the item in one plain sentence. touch: it was looked at and kept today (rule 7: the 14 days start again). mistake: its kind in the
    pattern book ("P8"), or "none"."""
    if waits not in KINDS:
        raise ValueError(f"kind is one of {KINDS}")
    r = _get(j, num)
    if not r:
        raise ValueError(f"no item {num}")
    if r.get("waits") == "YOU" and line and line.strip() != (r.get("line") or "").strip():      # flag 553: a card's words never change
        raise CardRefused("a card's words never change once filed: close it as replaced and file a new one")
    if waits == "YOU" and advice and is_open_card(r):
        same_advice(r, advice)
    if waits == "YOU" and r.get("waits") != "YOU" and r.get("status") not in ("DONE", "WONT"):       # flag 553: becoming a card, whole, never a fourth
        new_card(j, line or card_words(r), advice or advice_of(r.get("note"), whole=True))
    j.db.execute("UPDATE owner_requests SET waits=?, due=COALESCE(?, due), topic=COALESCE(?, topic), seen=COALESCE(?, seen) WHERE id=?",
                 (waits, due, topic, seen, r["id"]))
    if advice:
        j.db.execute("UPDATE owner_requests SET note=? WHERE id=?", (("Advice: " + advice)[:400], r["id"]))
    if line:
        j.db.execute("UPDATE owner_requests SET line=? WHERE id=?", (whole_clip(line, 300), r["id"]))
    if touch:
        j.db.execute("UPDATE owner_requests SET updated_t=? WHERE id=?", (int(j.now()), r["id"]))
    if mistake:
        j.db.execute("UPDATE owner_requests SET mistake=? WHERE id=?", (_mistake(mistake), r["id"]))
    j.db.commit()
    return _get(j, num)


# ---------------------------------------------------------------- one job, one chat (flag 555, 23 Dec 2026)
class Held(ValueError):
    """The job is with another chat. Its words say with whom: stop, and tell Madhav."""


def held_of(r: dict | None) -> dict | None:
    """Who has this job in hand: {"who", "since", "where", "session"}; None when nobody does."""
    try:
        h = json.loads((r or {}).get("held") or "null")
    except (TypeError, ValueError):
        return None
    return h if isinstance(h, dict) and h.get("who") else None


def held_words(h: dict) -> str:
    """"Ananta project brief edits, since Wed 23 Dec, 7:50 am Toronto, in ananta-records-memory"."""
    return f"{h['who']}, since {_when(h.get('since') or 0)}" + (f", in {h['where']}" if h.get("where") else "")


def _chat_id(session: str | None) -> str:
    return re.split(r"[/_]", str(session or "").strip().rstrip("/"))[-1]


def same_chat(h: dict, who: str = "", session: str = "") -> bool:
    """By the chat's link when both sides have one, else by its name (a scheduled run has a new link every day, and one name)."""
    name = lambda x: " ".join(str(x or "").split()).casefold()                      # noqa: E731
    return bool(_chat_id(session) and _chat_id(session) == _chat_id(h.get("session"))) or bool(name(who) and name(who) == name(h.get("who")))


def _refuse(r: dict, h: dict) -> Held:
    return Held(f"{r['label']} is with {held_words(h)}. Stop and tell Madhav: he may not know that the other chat has it.")


def take(j, num: int, who: str, session: str = "", where: str = "", his_words: str = "", run: bool = False, now: float | None = None) -> dict:
    """A chat takes a job before it begins. who: the chat's name as Madhav sees it. session: its link. where: the folder or branch.
    Refused (Held) while another chat has it, except on Madhav's word (his_words, kept on the note), or for a scheduled run (run=True) when the
    job is due by today and nothing on it has moved since the day before. 22 Dec 2026: two chats built 558, and nothing on the job said so."""
    r = _get(j, num)
    if not r or r["status"] in ("DONE", "WONT"):
        raise ValueError(f"no open item {num}")
    who = " ".join(str(who or "").split())[:80]
    if len(who) < 3 or who.lower().startswith("nobody"):
        raise ValueError("say which chat takes it, by the name Madhav sees")
    now, h, note = int(now or j.now()), held_of(r), r.get("note") or ""
    mine = bool(h) and same_chat(h, who, session)
    if h and not mine:
        stood = run and r.get("due") and r["due"] <= _his_day(now) and _his_day(r.get("updated_t") or h.get("since") or now) < _his_day(now)
        if not his_words.strip() and not stood:
            raise _refuse(r, h)
        why = f'on his word: "{his_words.strip()}"' if his_words.strip() else "by the run, since it was due and had not moved since the day before"
        note = beside(r, f"Taken over from {h['who']} {why}", clip=True)
    held = {"who": who, "since": h["since"] if mine else now, "session": session or (h.get("session") if mine else "") or "",
            "where": where or (h.get("where") if mine else "") or ""}
    done = j.db.execute("UPDATE owner_requests SET held=?, note=?, updated_t=?, status='PLANNED', pushed=CASE WHEN status='OPEN' THEN 0 ELSE pushed END, "
                        "told=CASE WHEN status='OPEN' THEN 0 ELSE told END WHERE id=? AND COALESCE(held, '')=? AND COALESCE(note, '')=?",
                        (json.dumps(held, ensure_ascii=False), note, now, r["id"], r.get("held") or "", r.get("note") or "")).rowcount
    j.db.commit()
    if done == 1:
        keep_note(j, num, r.get("note"), note)
        j.db.commit()
    if done != 1:                                           # another chat was quicker by a moment: read it again and answer from what stands there now
        return take(j, num, who, session, where, his_words, run, now)
    return _get(j, num)


def free(j, num: int, who: str, left: str, session: str = "", now: float | None = None) -> dict:
    """The chat that has the job gives it back, with what is left and where the work stands (a chat that stops takes its promises with it: 564)."""
    r = _get(j, num)
    h = held_of(r)
    if not h:
        raise ValueError(f"nobody has item {num} in hand")
    if not same_chat(h, who, session):
        raise _refuse(r, h)
    if len(left.strip()) < 10:
        raise ValueError("say what is left and where the work stands")
    new = beside(r, left.strip())
    done = j.db.execute("UPDATE owner_requests SET held=NULL, note=?, updated_t=? WHERE id=? AND COALESCE(note, '')=?",
                        (new, int(now or j.now()), r["id"], r.get("note") or "")).rowcount
    if done == 1:
        keep_note(j, num, r.get("note"), new)
    j.db.commit()
    return _get(j, num) if done == 1 else free(j, num, who, left, session, now)           # the note moved in between: put it before what stands there now


def write_note(j, num: int, was: str, new: str, now: float | None = None) -> dict:
    """A new note, only over the words it was read with (20 Dec 2026: a run wrote over his "Do this first"). Nothing is cut in silence: a note
    keeps 400 characters, and a longer one is refused."""
    r = _get(j, num)
    if not r:
        raise ValueError(f"no item {num}")
    if len(new) > 400:
        raise ValueError(f"the note has {len(new)} characters and 400 are kept: shorten it, or put the rest in the item's words")
    if is_open_card(r):                                       # its advice stands in the note (flag 553; 565, S12)
        same_advice(r, advice_of(new, whole=True))
    done = j.db.execute("UPDATE owner_requests SET note=?, updated_t=? WHERE id=? AND COALESCE(note, '')=?",
                        (new, int(now or j.now()), r["id"], was or "")).rowcount
    if done == 1:
        keep_note(j, num, was, new)
    j.db.commit()
    if done != 1:
        raise ValueError(f"{r['label']}'s note changed since you read it, and nothing was written. It says now: {_get(j, num).get('note') or 'nothing'}")
    return _get(j, num)


def keep_note(j, num: int, old: str | None, new: str | None) -> None:
    """The words a new note takes the place of are kept (20 Dec 2026: a run wrote over his "Do this first"; a note holds 400 characters, so an older part
    falls off its end). notes_of() reads them back."""
    if old and old != new and old not in str(new or ""):
        j.db.execute("CREATE TABLE IF NOT EXISTS owner_notes (t INTEGER, num INTEGER, note TEXT)")
        j.db.execute("INSERT INTO owner_notes VALUES (?,?,?)", (int(j.now()), int(num), old))


def notes_of(j, num: int) -> list[dict]:
    """The older notes of an item, newest first."""
    if not j.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='owner_notes'").fetchone():
        return []
    return [{"t": t, "when": _when(t), "note": x} for t, x in j.db.execute("SELECT t, note FROM owner_notes WHERE num=? ORDER BY t DESC, rowid DESC", (int(num),))]


def held_from_note(j, r: dict, note: str) -> str | None:
    """The old way to take a job, a note "In hand: <chat>, since ..., in <folder>. ..." (22 Dec 2026), puts the name on the job too, and is refused
    like take(). "In hand: nobody" and "Free again" take the name off. Any other note leaves the name as it is."""
    if re.match(r"\s*(?:free again\b|in hand:\s*nobody\b)", note or "", re.I):
        return None
    m = re.match(r"\s*In hand:\s*([^|]+)", note or "", re.I)
    if not m:
        return r.get("held")
    first = re.split(r"\.(?:\s|$)", m.group(1).strip())[0]
    who = re.split(r",\s*(?:since|in)\b", first)[0].strip(" .,")[:80]
    where = re.search(r",\s*in\s+(.+)$", first)
    h = held_of(r)
    if h and not same_chat(h, who):
        raise _refuse(r, h)
    return json.dumps({"who": who, "since": h["since"] if h else int(j.now()), "session": (h or {}).get("session") or "",
                       "where": where.group(1).strip()[:120] if where else (h or {}).get("where") or ""}, ensure_ascii=False)


# ---------------------------------------------------------------- when two things collide (23 Dec 2026)
# The first line that tells the two apart decides. The order is what Ananta is for: first that no money and no record is harmed, then that tonight's
# session runs, then the next live-ready check; only then what is nearer to being finished, and who was there first.
CALL_LINES = {"both": "both can be kept", "safe": "it keeps the money, the record or a check safe", "tonight": "tonight's session needs it",
              "golive": "the next live-ready check needs it", "finished": "it is tested and finished, and the other is not", "first": "it was there first"}
# Madhav's, always: real money and anything at Zerodha, the locked rules and marks, the live day, accounts and sign-ins, spending, his family, and
# whatever cannot be undone. A call that reads like one of these is refused here, and asked.
NOT_CLAUDES = re.compile(r"\breal (?:money|order|trade)s?\b|\blive (?:day|date|order)s?\b|LIVE_ORDERS|ENFORCE|\bpass marks?\b|\bpaper rules?\b|\b(?:un)?lock(?:ed)?\b|"
                         r"\bZerodha account\b|\bpasswords?\b|\bpay(?:s|ing|ment)?\b|\bspend(?:s|ing)?\b|\bdelet(?:e|es|ed|ing)\b|\bfather\b|\bfamily\b", re.I)
CALL_DAYS = 7


def _call_table(j) -> None:
    j.db.execute("CREATE TABLE IF NOT EXISTS owner_calls (num INTEGER PRIMARY KEY, t INTEGER, who TEXT, session TEXT, flags TEXT, what TEXT, decided TEXT, "
                 "because TEXT, undo TEXT, his TEXT, his_words TEXT, his_t INTEGER)")


def calls(j, days: float = CALL_DAYS, now: float | None = None) -> list[dict]:
    """The calls of the last days, newest first. Reading writes nothing: before the first call there is no table, and that is no call."""
    keys = ("num", "t", "who", "session", "flags", "what", "decided", "because", "undo", "his", "his_words", "his_t")
    if not _has_calls(j):
        return []
    return [{**dict(zip(keys, r)), "flags": json.loads(r[4] or "[]")} for r in
            j.db.execute(f"SELECT {', '.join(keys)} FROM owner_calls WHERE t >= ? ORDER BY num DESC", (int((now or j.now()) - days * 86400),))]


def _has_calls(j) -> bool:
    return j.db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='owner_calls'").fetchone() is not None


def call_words(c: dict) -> str:
    return (f"{c['what'].rstrip('. ')}. Decided: {c['decided'].rstrip('. ')}, because {CALL_LINES[c['because']]}. To turn it around: {c['undo'].rstrip('. ')}.")


def call(j, who: str, what: str, decided: str, because: str, undo: str, flags=(), session: str = "", push=None, now: float | None = None) -> dict:
    """One conflict, decided by Claude. what: the two things that collided. because: a line of CALL_LINES, the first one that tells them apart.
    undo: how to turn it around; a thing with no way back is Madhav's. flags: the jobs it touches. push: his phone (one line, once)."""
    if because not in CALL_LINES:
        raise ValueError(f"because is one of {', '.join(CALL_LINES)}: the first one, in this order, that tells the two apart")
    for name, x in (("what collided", what), ("what was decided", decided), ("how to turn it around", undo)):
        if len(str(x or "").strip()) < 10:
            raise ValueError(f"say {name}, in one plain sentence" + (". What cannot be undone is Madhav's to decide" if x is undo else ""))
    if m := NOT_CLAUDES.search(f"{decided} {undo}"):
        raise ValueError(f"this is Madhav's call, not Claude's (\"{m.group(0)}\"): ask him, and leave everything as it stands until he answers")
    if len(" ".join(str(who or "").split())) < 3:
        raise ValueError("say which chat takes the call, by the name Madhav sees")
    _call_table(j)
    now = int(now or j.now())
    n = (j.db.execute("SELECT COALESCE(MAX(num), 0) FROM owner_calls").fetchone()[0] or 0) + 1
    j.db.execute("INSERT INTO owner_calls (num, t, who, session, flags, what, decided, because, undo) VALUES (?,?,?,?,?,?,?,?,?)",
                 (n, now, " ".join(who.split())[:80], session, json.dumps([int(x) for x in flags]), what.strip()[:400], decided.strip()[:400], because, undo.strip()[:300]))
    j.db.commit()
    c = calls(j, 1, now)[0]
    if push:
        c["told"] = push("Claude took a call", f"Call {n}: {call_words(c)}"[:480])
    return c


def call_answer(j, num: int, his: str, words: str = "", now: float | None = None) -> dict:
    """His word on a call: "right", or "wrong" (then it is turned around, and the reason goes into the rule)."""
    if his not in ("right", "wrong"):
        raise ValueError("his word on a call is right or wrong")
    _call_table(j)
    if j.db.execute("UPDATE owner_calls SET his=?, his_words=?, his_t=? WHERE num=?", (his, words[:300], int(now or j.now()), int(num))).rowcount != 1:
        raise ValueError(f"no call {num}")
    j.db.commit()
    return next(c for c in calls(j, 36500) if c["num"] == int(num))


def calls_score(j) -> dict:
    """How often his word was the same: the one measure of whether the calls are his."""
    n = {} if not _has_calls(j) else dict(j.db.execute("SELECT COALESCE(his, 'open'), COUNT(*) FROM owner_calls GROUP BY 1").fetchall())
    return {"all": sum(n.values()), "right": n.get("right", 0), "wrong": n.get("wrong", 0), "open": n.get("open", 0)}


# ---------------------------------------------------------------- the list checks itself
def problems(j, board: list[dict] | None = None) -> list[str]:
    """What is wrong with the list itself, in plain words (empty when it is in order)."""
    from jarvis.service import requests_log

    out = []
    now = time.time()
    board = board if board is not None else _board(j, now)
    try:
        for num, state, status in j.db.execute("SELECT f.num, f.state, r.status FROM fix_flow f JOIN owner_requests r ON r.num=f.num "
                                               "WHERE r.status IN ('DONE','WONT') AND f.state NOT IN ('deployed','cancelled','noted')").fetchall():
            out.append(f"{requests_log.label(num)} is closed but its fix flow still says '{state}'")
    except Exception:  # noqa: BLE001
        pass
    try:                                                        # flag 553: a card that cannot be shown whole is not sent; say so
        cards = open_cards(j)
        for r in cards:
            bad = card_misfit(card_words(r), advice_of(r.get("note"), whole=True))
            if bad:
                out.append(f"{r['label']} is not shown to Madhav, because {bad[0]}: close it as replaced and file a shorter one")
        if len(cards) > MAX_CARDS:
            out.append(f"{len(cards)} cards are open, at most {MAX_CARDS}: answer or close the oldest")
    except Exception:  # noqa: BLE001
        pass
    for x in board:
        if x.get("overdue"):
            out.append(f"{x['id']} was due on {x['due']} and is still open")
        if x.get("stale"):
            out.append(f"{x['id']} has not moved in {STALE_DAYS} days: keep, park or drop it")
        # 5 Dec 2026 (Madhav: "Why is it still very bad"): an India item the app shows in the record's words, not a plain line
        if x.get("market") in ("india", "both") and x.get("source") == "board" and (not x.get("own_line") or RECORD_WORDS.search(x.get("line") or "")):
            out.append(f"{x['id']} has no plain line for the app: write one (set_kind line=)")
    try:                                                        # rule 10: a new item says whether it is a fault, and of which kind
        for r in requests_log._select(j, "WHERE status IN ('OPEN','PLANNED') AND by='claude' AND t >= ? AND COALESCE(mistake, '')=''", (MISTAKE_FROM,)):
            if market_of(r) in ("india", "both"):
                out.append(f"{r['label']} does not say its kind of mistake: give it one from the pattern book, or none (set_kind mistake=)")
    except Exception:  # noqa: BLE001
        pass
    try:
        have = {r[0] for r in j.db.execute("SELECT num FROM owner_requests")}
        for ln in CHANGES.read_text().splitlines():
            if '"closes"' in ln:
                for e in json.loads(ln).get("closes") or []:
                    n = int(e["num"] if isinstance(e, dict) else e)
                    if n not in have:
                        out.append(f"the change book closes item {n}, which is not on the board")
    except Exception:  # noqa: BLE001
        pass
    return out


def text(j, now: float | None = None) -> str:
    """The list as plain lines, for the morning page and for a work session. Every item is printed (flag 555): it stopped at 40 in each part, and
    on 22 Dec 2026 a chat told Madhav that a fault was not on the list; it was the 45th."""
    d = collect(j, now)
    L = [d["line"], f"(as of {d['as_of']})", ""]

    def block(title: str, rows: list[dict]) -> None:
        L.append(f"## {title} ({len(rows)})")
        for x in rows:
            bits = [f"IN HAND: {x['in_hand']}" if x.get("in_hand") else "", f"due {x['due']}" if x.get("due") else "",
                    f"seen {x['seen']} times" if x.get("seen") else "", "STALE" if x.get("stale") else "",
                    "OVERDUE" if x.get("overdue") else "", x["mistake"] if str(x.get("mistake") or "none") != "none" else "", x.get("state") or ""]
            tail = "; ".join(b for b in bits if b)
            L.append(f"- {x['id']} [{x.get('market')}] {x['line']}" + (f" ({tail})" if tail else "") + (f" Advice: {x['advice']}" if x.get("advice") else ""))
        if not rows:
            L.append("- nothing")
        L.append("")

    block("Needs your yes", d["you"])
    block("Work to do", d["work"])
    block("Waiting for a date or for evidence", d["dated"])
    cold = [x for x in d["parked"] if x.get("market") == "crypto"]                    # crypto is frozen: each is named, in one line
    block("Parked on purpose", [x for x in d["parked"] if x not in cold])
    if cold:
        L[-1:] = [f"- crypto, {len(cold)} more: {', '.join(str(x['id']) for x in cold)}", ""]
    if d["calls"]:
        n = calls_score(j)
        L.append(f"## Calls Claude took, the last {CALL_DAYS} days ({n['all']} in all: he agreed with {n['right']}, turned {n['wrong']} around)")
        L += [f"- {c['id']} [{c['who']}, {c['when']}] {c['words']}" + (f" His word: {c['his']}." if c["his"] else "") for c in d["calls"]] + [""]
    if d["problems"]:
        L.append("## The list's own problems")
        L += [f"- {p}" for p in d["problems"]]
    return "\n".join(L)
