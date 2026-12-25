"""The morning view's words, by code (flag 551; Madhav in chat, 21 Dec 2026: "Yes to all your recommendations, let's lock them"), the second
reader's own odds put on the record, and the opening update after the first hour.

  python scripts/india_morningview.py morning     (launchd com.ananta.india.morningview, 08:30 Indian time, after the facts are built; jarvis/india/schedule.py keeps it there across Toronto's clock changes)
  python scripts/india_morningview.py opening     (launchd com.ananta.india.openingview, 10:20 Indian time)

Both run through ~/ananta_runs/svc_env_run.py (the service's environment holds the model key and the phone-push topic). They read the facts from
the India service over loopback (GET /v3/morning/facts), never the lake.

Why no model writes the note any more. From 23 Oct to 21 Dec 2026 Claude rewrote Ananta's facts into a note. Its brief asked for things no fact held
(what a good day or a bad day would look like for the account), so it made them up on 31 of 35 mornings; its reviewer objected to the last 22 notes
in a row; nine notes came back cut off and one empty. Ananta's own lines (records india/morningview.py lines()) already said the same from the files.
The note is now those lines, whole, with company names in full: nothing in it can be made up, it does not wait for Claude's credit, and what does not
fit is named, never cut in silence.

The second reader stays: one model call gives its own bull / bear / neutral odds from the same facts. They go to the forecast ledger as "reviewer"
(a prediction with a deadline) and are scored beside the rule and the coin flip. It no longer judges a note, and its odds are shown with their
record. Nothing trades on them. Paper only, never advice.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import time
import urllib.request
from pathlib import Path

INDIA = "http://127.0.0.1:8110"
MODEL = os.getenv("MORNING_MODEL", "claude-sonnet-5-5")          # the opening update's, only when docs/knowledge/india_cadence.json does not say "code"
REVIEW_MODEL = os.getenv("MORNING_REVIEW_MODEL", "claude-sonnet-5-5")

REVIEWER = """You are an independent reader of the FACTS Ananta has before the Nifty session of {session}.
Give YOUR OWN odds for that session as probabilities for "bull" (closes more than 0.3% up), "bear" (more than 0.3% down) and "neutral" that sum to 1,
with a one-line basis drawn only from the facts (the base rates are in the facts; shift them only for a reason the facts support, and say by how much and why).
Reply with JSON only, the keys in this order:
{{"scenarios": {{"bull": 0.0, "bear": 0.0, "neutral": 0.0}}, "basis": "<one line>"}}

FACTS:
{facts}"""

OPENING = """You are Ananta, writing Madhav's opening update after the first hour of the NSE session (it is about 10:20 Indian time). From the FACTS only, in 2-3 short sentences,
address him as "sir" once: where the Nifty and Bank Nifty are now against the previous close (opening_decisions.index_now), what the options line decided at its
decision points (opening_decisions.options_today: quote it; it is the line's own ledger), and what the morning view said to watch. If second_look is in the facts, say
its points in one sentence: how the first hour went against the pre-open's indicated open, and, only when it says the options line read a different row than the
pre-open, that too. An option's price is said once, as the facts label it (a quote at the decision, or the fill after scoring). Only if opening_decisions says a part could
not be read, say that in one clause; never say there is "no record" when options_today lists decisions. Paper only, never advice, no internal codes.

FACTS:
{facts}"""


def _get(path: str) -> dict:
    with urllib.request.urlopen(INDIA + path, timeout=30) as r:
        return json.loads(r.read().decode())


def _post(url: str, body: dict, headers: dict | None = None, timeout: int = 30) -> dict:
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={"content-type": "application/json", **(headers or {})}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def claude(prompt: str, model: str, max_tokens: int = 3000) -> str:   # the model thinks inside this budget too: keep it roomy
    key = os.getenv("ANTHROPIC_API_KEY", "")
    if not key:
        raise RuntimeError("no model key")
    r = _post("https://api.anthropic.com/v1/messages", {"model": model, "max_tokens": max_tokens, "messages": [{"role": "user", "content": prompt}]},
              {"x-api-key": key, "anthropic-version": "2023-06-01"}, timeout=120)
    if r.get("error"):
        raise RuntimeError(str(r["error"])[:200])
    try:                                                   # 16 Nov 2026 (audit repair 7, G-67): every India AI call keeps its cost
        from jarvis.india import costlog
        costlog.record("morning view (" + str(max_tokens) + ")", model, r)
    except Exception:  # noqa: BLE001
        pass
    return "".join(c.get("text", "") for c in r.get("content") or [] if c.get("type") == "text")


def _facts_for_prompt(f: dict) -> str:
    # 9 Nov 2026: with the holdings' lines and the options line's plan the facts passed 14,000 characters and the cut fell inside "lines"
    # (the last key), so the writer lost the watch list. The plain lines go first now and the room is 24,000.
    # 15 Dec 2026 (flag 453): the kind-of-market block goes right after the plain lines, so the writer and the reviewer both see it whole
    keep = {k: f.get(k) for k in ("session", "data_through", "lines", "kind_of_market", "overnight", "setup", "plan", "scorecard", "yesterday")}
    return json.dumps(keep, default=str)[:24000]


def _flat(s: str) -> str:
    return re.sub(r"\s+", " ", (s or "").replace("’", "'").replace("‘", "'")).strip()


def kind_of_market_check(note: str, facts: dict) -> str:
    """15 Dec 2026 (flag 453; Madhav's "Yes to all", 11 Dec): the note carries the facts' kind-of-market sentence word for word (background only,
    no new claim). By code, beside the reviewer: '' when it does, or when the facts have no such sentence; otherwise what is wrong, in one line."""
    want = _flat(((facts or {}).get("kind_of_market") or {}).get("words") or "")
    if not want:
        return ""
    got = _flat(note)
    if want in got or _flat(_on_page(want)) in got:          # as written, or as the page keeps it (its dates in words)
        return ""
    if "Today's market" in got:
        return "the note's kind-of-market sentence is not the facts' sentence word for word"
    return "the note leaves out the kind-of-market sentence"


def _numbers(s: str) -> set[str]:
    return {x.replace(",", "").rstrip(".") for x in re.findall(r"\d[\d,]*\.?\d*", s)}


def stray_numbers(note: str, facts: dict) -> list[str]:
    """15 Nov 2026 (audit repair 6, G-68): the check fired on every note (18 of 18), so nobody read it: a figure the note rounds (Rs 2,53,346
    from 253346.12; 14.1% from 14.07) and a number ending a sentence ("100.") were taken for figures not in the facts. A figure counts as
    found when a fact rounds to it."""
    have: set = set()
    for x in _numbers(json.dumps(facts, default=str, ensure_ascii=False)):   # flag 551: "\\u20b9390,001" was read as 9390001, so every rupee figure looked made up
        have.add(x)
        try:
            v = float(x)
        except ValueError:
            continue
        have |= {str(round(v)), str(int(v)), f"{v:.1f}", f"{v:.2f}", f"{v / 1000:.1f}", f"{v / 100000:.2f}", f"{v / 10000000:.2f}"}
    plain = {x.rstrip('0').rstrip('.') if '.' in x else x for x in have}
    return [n for n in sorted(_numbers(note)) if n not in have and (n.rstrip('0').rstrip('.') if '.' in n else n) not in plain and len(n) > 2]   # "0.8" is checked, as before (its outside check, find 6)


def _parse_odds(raw: str) -> dict | None:
    """The second reader's JSON object, read tolerantly: code fences, smart quotes and trailing commas are repaired; a bare quote inside a string
    (the 29 Oct failure) is caught by trying every closing brace from the end. None when nothing parses."""
    s = raw.strip()
    s = re.sub(r"^```(?:json)?\s*|\s*```$", "", s)
    s = s.replace("“", "'").replace("”", "'").replace("‘", "'").replace("’", "'")  # quotes inside strings become apostrophes, never JSON quotes
    start = s.find("{")
    if start < 0:
        return None
    ends = [i for i, ch in enumerate(s) if ch == "}"]
    for end in reversed(ends):
        cand = re.sub(r",\s*([}\]])", r"\1", s[start:end + 1])
        try:
            obj = json.loads(cand)
        except ValueError:
            continue
        if isinstance(obj, dict) and isinstance(obj.get("scenarios"), dict):
            return obj
    return None


def _salvage(raw: str) -> dict:
    """What can still be read from a reviewer's answer that is not whole JSON (9 Nov 2026: on 4 and 6 Nov the answer ran out of room inside
    its list of corrections, so the reviewer's odds were lost for the day; with one note a session there is no later run to make up for it).
    The odds and their basis come first in the answer now, and are read from it even when the rest is cut off."""
    out: dict = {}
    m = re.search(r'"scenarios"\s*:\s*(\{[^{}]*\})', raw)
    if m:
        try:
            sc = json.loads(m.group(1))
            if all(isinstance(sc.get(k), (int, float)) for k in ("bull", "bear", "neutral")):
                out["scenarios"] = sc
        except ValueError:
            pass
    for key in ("basis",):
        m = re.search(rf'"{key}"\s*:\s*"((?:[^"\\]|\\.)*)"', raw)
        if m:
            out[key] = m.group(1).replace('\\"', "'")
    return out


def _ist_now() -> dt.datetime:
    """The day and the time in India."""
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).replace(tzinfo=None)


def _ist_today() -> str:
    return _ist_now().date().isoformat()


# ------------------------------------------------------------------------------------------------------------------------ the note, by code (flag 551)

ROOM = 3900          # characters of a note as the page keeps it: jarvis/india/service.py morning_words holds 4,000
PARTS = (("The view", "view"), ("What Ananta is doing today", "plan"), ("Our chances, honestly", "chances"), ("Watch today", "watch"))
# the same sentence said shorter where the reader loses nothing; the full line stays in the facts and on Home's cards
SHORTER = ((re.compile(r"(filing (?:since [^:]+ )?from the other \d+[^:]*): [^.]+\.$"), r"\1."), (re.compile(r"^(None of your \d+ stocks has filed [^:]+): [^.]+\.$"), r"\1."),
           (re.compile(r"is indicated [+-]0\.0% \(flat\)"), "is indicated flat"),
           (re.compile(r" \([\d,]+ at \d\d:\d\d IST [^)]*close\)(?=: it points to)"), ""),
           (re.compile(r" It was planned with .+?\.(?= No input was stale\.)"), ""))
# when a morning has more to say than the page holds, these wait first, in this order, and the note names what it left out
CAN_WAIT = (("what I cannot see before the open", re.compile(r"^What Ananta cannot see")), ("recent events", re.compile(r"^Recent event")),
            ("the F&O ban list", re.compile(r"^F&O ban list")), ("results due today", re.compile(r"^Results today")),
            ("results that came out since the close", re.compile(r"^Results came out")), ("the pull of the US close", re.compile(r"^The Nasdaq moved")),
            ("closes that Zerodha corrected", re.compile(r"^Zerodha revised ")))


def _day(d, short: bool = False) -> str:
    x = dt.date.fromisoformat(str(d)[:10])
    return f"{x:%a} {x.day} {x:%b}" if short else f"{x:%A} {x.day} {x:%b}"


def _on_page(s: str) -> str:
    """The words as the service will keep them (jarvis/india/plain.py), so the room is measured on what the page holds."""
    from jarvis.india import plain
    return plain.text(s)


CODE = re.compile(r"(?<![\w/.:-])([A-Z0-9][A-Z0-9&-]+)(?![\w/&-]|[.:]\w)")            # an exchange code standing on its own, LT and 360ONE too
NO_NAMES = "The list of company names could not be read this morning, so the stocks stand under their exchange codes."


def _strings(o):
    if isinstance(o, dict):
        for v in o.values():
            yield from _strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from _strings(v)
    elif isinstance(o, str):
        yield o


def _cased(said: str, full: str) -> str:
    """The exchange's own capitals: "Dr Reddy", where the voice's list has "DR Reddy". Where the exchange shouts its whole name, an ordinary short word is
    not taken for initials ("TATA Consumer Products" is Tata Consumer Products); GMR, IIFL and a name of one word stay as they are."""
    own = {re.sub(r"\W", "", w).lower(): re.sub(r"[.,()]", "", w) for w in full.split()}
    words = said.split()
    for i, w in enumerate(words):
        if not w.isupper() or len(w) < 2:
            continue
        if not full.isupper():
            words[i] = own.get(re.sub(r"\W", "", w).lower(), w)
        elif len(words) > 1 and re.fullmatch(r"[B-DF-HJ-NP-TV-Z](?=[A-Z]*[AEIOU])[A-Z]{3,4}", w):
            words[i] = w.capitalize()
    return " ".join(words)


def stock_names(f: dict) -> dict:
    """Exchange code -> company name, for the note. The voice's list, and the exchange's own name where that list has none (LT, 360ONE) or
    leaves a bare or broken word (M&M was "Mahindra", OIL was "Oil"). {} when no list could be read."""
    from jarvis.india import askwords, views
    out = dict(askwords.company_names())
    try:                          # where India's data lives is said in one place, jarvis/india/views.py (flag 566: the firewall's scan names a second one)
        raw = json.loads((Path(os.getenv("ANANTA_INDIA_DATA") or views.DATA) / "manifests" / "quotebook_names.json").read_text())
    except (OSError, ValueError):
        return out
    for code in {s for s in _strings({k: v for k, v in f.items() if k != "lines"}) if CODE.fullmatch(s)}:
        r = raw.get(code) or {}
        if r.get("kind") not in (None, "stock"):
            out.pop(code, None)
            continue
        full = re.sub(r"[\s,.]+(limited|ltd)\.?$", "", str(r.get("name") or "").strip(), flags=re.I).replace("(", "").replace(")", "")
        if re.fullmatch(r"[A-Z]{6,}", full):
            full = full.title()
        short = out.get(code)
        if full and (short is None or (not short.isupper() and (("&" in full and "&" not in short) or (" " not in short and len(full.split()) <= 3)))):
            out[code] = full
        if out.get(code):
            out[code] = _cased(out[code], str(r.get("name") or ""))
    return out


def _said(line: str, names: dict | None = None) -> str:
    s = str(line).strip()
    for pat, rep in SHORTER:
        s = pat.sub(rep, s)
    return CODE.sub(lambda m: (names or {}).get(m[1], m[1]), s)


def note_by_code(f: dict, names: dict | None = None, late: bool = False) -> str:
    """The morning note: the facts' own lines, whole, each on its own line under the page's headings. No model writes or changes a word. late: it is
    written again on purpose after India's open. Only the run that writes it knows that: the same facts give the same note at any hour, so the morning
    hunt can put this beside the page (the breaker's N9)."""
    L = f.get("lines") or {}
    names = stock_names(f) if names is None else names
    hold = [_said(x, names) for x in L.get("holdings") or [] if str(x).strip()]
    first = f"Sir, this is {_day(f['session'])}{', written after the open' if late else ' before the open'}. Your holdings first."
    blocks = [["", [first] + (hold or ["What your stocks filed since the last close could not be read this morning."])]]
    for title, key in PARTS:
        rows = [str(x).strip() for x in L.get(key) or [] if str(x).strip()]
        blocks.append([title, [_said(x, names) for x in rows] or ["Nothing on file for this part this morning."]])
    left: list[str] = []

    def text() -> str:
        body = "\n\n".join("\n".join(([t] if t else []) + rows) for t, rows in blocks if rows)
        return (body + (f"\n\nLeft out here for room: {', '.join(left)}. Ask me and I will say it." if left else "") + ("" if names else f"\n\n{NO_NAMES}"))

    for name, pat in CAN_WAIT:
        if len(_on_page(text())) <= ROOM:
            break
        for b in blocks:
            keep = [x for x in b[1] if not pat.search(x)]
            if len(keep) < len(b[1]):
                b[1] = keep
                left.append(name)
    while len(_on_page(text())) > ROOM:                      # still too long: whole lines from the end of the longest part, named too
        b = max(blocks, key=lambda x: sum(len(r) for r in x[1]) if len(x[1]) > 1 else 0)
        can = [i for i, r in enumerate(b[1]) if i and not r.startswith("Today's market: ")]          # the kind of market is said every day (Madhav, 11 Dec)
        if not can:
            break
        b[1].pop(can[-1])
        what = f"the end of \"{b[0] or 'your holdings'}\""
        if what not in left:
            left.append(what)
    return text()


def note_problems(note: str, f: dict) -> list[str]:
    """What is wrong with a note, checked by code before it goes out; [] when it is whole and every figure in it is in the facts."""
    s = (note or "").strip()
    if not s:
        return ["the note is empty"]
    out = []
    if s[-1] not in ".!?)":
        out.append("the note ends in the middle of a sentence")
    if len(_on_page(s)) > ROOM:
        out.append("the note is longer than the page holds")
    if (km := kind_of_market_check(s, f)):
        out.append(km)
    if (bad := stray_numbers(s, f)):
        out.append("figures the facts do not hold: " + ", ".join(bad[:5]))
    names = stock_names(f)
    inside = {w for c in CODE.findall(" ".join(_strings({k: v for k, v in f.items() if k != "lines"}))) for w in str(names.get(c) or "").split()}
    if (codes := sorted({c for c in CODE.findall(s) if names.get(c, c) != c and c not in inside})):
        out.append("a stock stands under its exchange code: " + ", ".join(codes[:5]))
    return out


def push_words(f: dict, room: int = 220) -> str:
    """The phone's banner, whole sentences only. The first one carries the three things he needs, the Nifty's close, where GIFT Nifty points and
    what the options line plans, in 140 characters: the banner waits for the night digest, and the digest keeps one sentence of each note."""
    L = f.get("lines") or {}
    view = [str(x) for x in L.get("view") or []]
    out = []
    n = next((x for x in view if x.startswith("Nifty closed at ")), "")
    m = re.match(r"Nifty closed at ([\d,]+) on ([^(]+?)( \((?:not final yet|provisional)[^)]*\))? \(([^)]*)\)(?:, [^:]+)?:", n)
    parts = []
    if m:
        day = m[2].strip()
        try:                                                 # "22 Dec" as the facts write it; his phone gets the weekday too
            day = _day(((f.get("overnight") or {}).get("india") or {}).get("Nifty", {}).get("date"), True)
        except (TypeError, ValueError):
            pass
        lead = "Nifty's last trade was" if m[3] else "Nifty closed at"
        behind = ((f.get("overnight") or {}).get("since_last_session") or {}).get("missing_sessions")          # said by the page too
        newest = f"Nifty's newest price is {day}'s last trade, {m[1]}" if m[3] else f"Nifty's newest close is {day}'s, {m[1]}"
        parts.append(newest if behind else f"{lead} {m[1]} on {day} ({m[4]})")
    g = next((x for x in view if x.startswith("GIFT Nifty")), "")
    m = re.search(r"it points to (an open higher|an open lower|a flat open)", g)
    if m:
        parts.append("GIFT Nifty points " + {"an open higher": "higher", "an open lower": "lower"}.get(m[1], "to a flat open"))
    plan = str((((f.get("plan") or {}).get("options_line") or {}).get("plan") or {}).get("short") or "").strip()
    if plan:
        parts.append("the options line plans no trade at the open" if re.search(r":\s*no trade\b", plan) else "the options line may trade at the open")
    if parts:
        s = parts[0] if len(parts) == 1 else ", ".join(parts[:-1]) + ", and " + parts[-1]
        out.append(s[:1].upper() + s[1:] + ".")
    if plan and out:                                         # its own sentence too, when there is room for all of it
        out.append(plan)
    if not out:
        out = [re.split(r"(?<=[.!?])\s+(?=[A-Z])", str(L.get("headline") or "The morning view is on the page."))[0]]
    while len(" ".join(out)) > room and len(out) > 1:
        out.pop()
    return " ".join(out)


def second_reader(f: dict) -> tuple[dict | None, str, str]:
    """(its odds, adding up to 1; its reason in one line, for the ledger; why there are none)."""
    prompt = REVIEWER.format(session=f.get("session"), facts=_facts_for_prompt(f))
    try:
        raw = claude(prompt, REVIEW_MODEL, 4000)
        got = _parse_odds(raw)
        if got is None:                                      # 29 Oct audit: one malformed answer lost the whole reading; asked once more, JSON only
            raw = claude(prompt + "\n\nReply with one valid JSON object and nothing else; escape any double quote inside a string.", REVIEW_MODEL, 4000)
            got = _parse_odds(raw) or _salvage(raw)
    except Exception as exc:  # noqa: BLE001  the note never waits for the model
        print(f"morning view: the second reader could not run ({type(exc).__name__}: {str(exc)[:100]})")
        return None, "", "the second reader could not run"
    sc = _odds(got.get("scenarios"))
    return (sc, str(got.get("basis") or ""), "") if sc else (None, "", "the second reader's answer could not be read")


def _odds(sc) -> dict | None:
    """The three odds, adding up to 1, or None when they are no odds: all three are numbers from 0 up, and they add up to about 1 (or 100). 22 Dec 2026: an
    answer of 1.4, -0.2 and -0.2 was shown as "up 140%, down -20%"."""
    keys = ("bull", "bear", "neutral")
    v = [sc.get(k) for k in keys] if isinstance(sc, dict) else []
    if any(isinstance(x, bool) or not isinstance(x, (int, float)) or not 0 <= x <= 100 for x in v):
        return None
    tot = sum(v)
    if not (0.95 <= tot <= 1.05 or 95 <= tot <= 105):
        return None
    out = {k: round(x / tot, 4) for k, x in zip(keys, v)}
    out["neutral"] = round(1 - out["bull"] - out["bear"], 4)
    return out


def second_words(sc: dict | None, why: str, f: dict) -> str:
    """The second opinion as the page shows it: its odds beside their own record, by code (chances are never said without their baseline)."""
    if not sc:
        return f"No second opinion this morning: {why}."
    fc = (f.get("scorecard") or {}).get("forecasts") or {}
    r, flip = fc.get("reviewer") or {}, fc.get("coin_flip_brier_mean")
    s = (f"A separate reader of the same facts gives this session: up {100 * sc['bull']:.0f}%, down {100 * sc['bear']:.0f}%, flat {100 * sc['neutral']:.0f}%. ")
    if r.get("n"):
        s += f"Its record so far: right on {r.get('hits')} of {r['n']} sessions"
        if r.get("brier_mean") is not None and flip is not None:
            s += f", an error score of {r['brier_mean']} against {flip} for a coin flip (lower is better)"
        s += ". "
    return s + "It is written down before the open and scored after the close; nothing trades on it."


WAITS = (15, 30, 60)             # seconds between the tries while the India service does not answer (it may be starting)


def _patient(call, what: str):
    """The answer of `call`, asked again for up to about two minutes; None when it never came."""
    for wait in (*WAITS, 0):
        try:
            return call()
        except Exception as exc:  # noqa: BLE001
            print(f"morning view: {what} did not go ({type(exc).__name__}: {str(exc)[:80]})" + (f"; tried again in {wait} s" if wait else ""))
            if wait:
                time.sleep(wait)
    return None


def _put(body: dict) -> dict | None:
    """The note on the page, once. When the answer to a post is lost, the page is read before it is posted again: the second reader's odds go into a
    ledger that is never edited, and a second post would count one session twice (the breaker's N5)."""
    want = _on_page(body["words"]).strip()
    for wait in (*WAITS, 0):
        try:
            return _post(INDIA + "/v3/morning/words", body) or {}
        except Exception as exc:  # noqa: BLE001
            print(f"morning view: putting the note on the page got no answer ({type(exc).__name__}: {str(exc)[:80]})")
        if wait:
            time.sleep(wait)
        try:
            if str(_get("/v3/morning/facts").get("words") or "").strip() == want:
                print("morning view: the page holds the note all the same")
                return {}
        except Exception:  # noqa: BLE001  asked again below
            pass
    return None


def _trades(day: str) -> bool:
    """India's market opens that day, by the exchange's own list. When the list cannot be read: False, because a holiday must not ring the phone."""
    from jarvis.india import livesession
    shut = livesession._holidays()
    return bool(shut) and livesession.is_session(dt.date.fromisoformat(day), shut)


def morning() -> int:
    f = _patient(lambda: _get("/v3/morning/facts"), "reading the facts")
    if f is None:
        _push("Morning view · not written", "This morning's note could not be written: Ananta's India service did not answer.")
        return 1
    session, today = f.get("session"), _ist_today()
    if (not session or session < today) and _trades(today):      # 22 Dec 2026 (flag 551): the run that makes the facts did not finish
        print(f"morning view: not written, the newest view is for {session or 'no session at all'}, and India trades today ({today})")
        _push("Morning view · not written", "No morning note today: last night's data did not come in"
              + (f", and the newest view is for {_day(session, True)}." if session else "."))
        return 1
    if not session:
        print("morning view: no facts yet")
        return 0
    # 24 Oct 2026: a "morning view" for a session that has already traded is not a morning view (the read model ran a session late
    # until the nightly timing fix; on 24 Oct it wrote "This morning · 23 Oct" on a Saturday). Skip and say why in the log.
    if session < today:
        print(f"morning view: skipped, the newest view is for {session}, before today in India ({today}): no session this morning")
        return 0
    # 9 Nov 2026 (the outsider readiness review; Madhav: "yes, lets complete"): the note for Monday 9 Nov was written and pushed on Saturday,
    # Sunday and Monday. One note and one phone push, on the session's own morning in India; --again rewrites it on purpose.
    if session > today:
        print(f"morning view: skipped, the note for {session} is written on its own morning in India (today there is {today})")
        return 0
    if f.get("words_at") and "--again" not in sys.argv:
        print(f"morning view: skipped, the note for {session} was already written at {f.get('words_at')}; one note and one push a session")
        return 0
    late = _ist_now().time() >= dt.time(9, 15)
    if late and "--again" not in sys.argv:                   # the Mac woke late: a note about the open is no use after it
        print(f"morning view: not written, India opened at 09:15 and it is {_ist_now():%H:%M} there")
        _push("Morning view · not written", "No morning note today: it was due before India's open, and this Mac was late.")
        return 1
    note = note_by_code(f, late=late)
    wrong = note_problems(note, f)
    sc, basis, why = second_reader(f)
    review = second_words(sc, why, f)
    if wrong:                                                # 29 Nov 2026 (flag 151): said where the note is read, and on the phone
        review = f"Held back from the phone (only the headline went): {'; '.join(wrong)}. " + review
    body = {"session": session, "words": note, "review": review, "reviewer_scenarios": sc, "reviewer_basis": basis}
    res = _put(body)
    if res is None:
        _push(f"Morning view · {_day(session, True)}", "The note is written, but the page did not take it. " + push_words(f, 160))
        return 1
    print(f"morning view {session}: by code, {len(note.split())} words, {len(note)} characters; facts {len(_facts_for_prompt(f))} characters")
    print(f"morning view {session}: second reader's odds {sc}; ledger {res.get('reviewer_scenarios', {}).get('written') if res.get('reviewer_scenarios') else 'none'}")
    # the whole journey: what the page holds is read back, so a note cut on its way is said, never passed over
    try:
        kept = str(_get("/v3/morning/facts").get("words") or "")
        if kept.strip() != _on_page(note).strip():
            wrong.append("the page does not hold the note as it was written")
    except Exception as exc:  # noqa: BLE001
        print(f"morning view {session}: the page could not be read back ({type(exc).__name__})")
    head = push_words(f)
    if wrong:
        print(f"morning view {session}: held back from the phone ({'; '.join(wrong)})")
        _push(f"Morning view · {_day(session, True)}", f"Note held back ({wrong[0]}). " + head)
        return 0
    _push(f"Morning view · {_day(session, True)}", head)
    return 0


def opening() -> int:
    f = _get("/v3/morning/facts")
    if not f.get("session"):
        print("opening update: no morning view")
        return 0
    if f["session"] != _ist_today():     # only on the session's own morning (it ran on Saturday 24 Oct and said "sign-in worked this time")
        print(f"opening update: skipped, today in India is {_ist_today()} and the morning view is for {f['session']}")
        return 0
    try:
        from jarvis.india import views as _v  # noqa: F401 - only to confirm the service package is importable in this env
    except Exception:  # noqa: BLE001
        pass
    facts = {"session": f["session"], "watch": (f.get("lines") or {}).get("watch"), "options_line_plan": (f.get("plan") or {}).get("options_line"),
             "opening_decisions": _opening_rows(f["session"]), "scenario_levels": (f.get("setup") or {}).get("scenario_levels")}
    try:        # 9 Nov 2026: the 10:20 second look (what changed since the pre-open; the options line's read of the open against the pre-open's)
        from jarvis.india import preopen as _po
        look = _po.opening_look(_get("/v3/live"))
        if look:
            facts["second_look"] = {"changed": look.get("changed"), "points": look.get("points")}
    except Exception as exc:  # noqa: BLE001
        print(f"opening update: second look skipped ({exc})")
    if _opening_by_code():
        # 23 Nov 2026 (Madhav's cost review, "why are we not depending on the code to extract the answers"): the 10:20 update is numbers the
        # code already has, so the code writes it, every day, with no model call.
        words = opening_from_facts(facts, by_code=True)
        _post(INDIA + "/v3/morning/words", {"session": f["session"], "words": "", "opening": words})
        _push(f"Opening · {f['session'][5:]}", words[:220])
        print(f"opening update {f['session']} (by code): {words[:120]}")
        return 0
    try:
        words = claude(OPENING.format(facts=json.dumps(facts, default=str)[:6000]), MODEL, 1500)
    except Exception as exc:  # noqa: BLE001
        # 23 Nov 2026 (India morning review): with the Claude credit empty the 10:20 update crashed (HTTP 400) and no update was written
        # for Monday's session. The facts still go out, in their own words, and the note says the model could not write it.
        words = opening_from_facts(facts, str(exc))
        print(f"opening update: the model could not run ({str(exc)[:80]}); sent the facts only")
        _post(INDIA + "/v3/morning/words", {"session": f["session"], "words": "", "opening": words})
        _push(f"Opening · {f['session'][5:]}", words[:220])
        print(f"opening update {f['session']}: {words[:120]}")
        return 0
    # 2 Nov 2026: the same check the Ask runs - nothing goes out that contradicts today's clock, prices or the options line's ledger
    try:
        from jarvis.india import livesession as _ls
        live = _get("/v3/live")
        probs = _ls.check(words, live, "opening update today")
        if probs:
            words = claude(OPENING.format(facts=json.dumps(facts, default=str)[:6000]) + "\n\n" + _ls.correction_note(probs, live), MODEL, 1500)
            if _ls.check(words, live, "opening update today"):
                words = _ls.scrub(words, live)
            print("opening update: guard caught", probs)
    except Exception as exc:  # noqa: BLE001
        print(f"opening update: guard skipped ({exc})")
    _post(INDIA + "/v3/morning/words", {"session": f["session"], "words": "", "opening": words})
    _push(f"Opening · {f['session'][5:]}", words[:220])
    print(f"opening update {f['session']}: {words[:120]}")
    return 0


def _opening_by_code() -> bool:
    try:
        p = Path(__file__).resolve().parents[1] / "docs" / "knowledge" / "india_cadence.json"
        return json.loads(p.read_text()).get("opening") == "code"
    except (OSError, ValueError):
        return False


def opening_from_facts(facts: dict, why: str = "", by_code: bool = False) -> str:
    """The 10:20 update without the model: today's clock, the index now and the options line's own words, as the live block gives them."""
    rows = facts.get("opening_decisions")
    rows = rows if isinstance(rows, dict) else {}
    parts = [str(rows.get(k)).strip() for k in ("clock", "index_now", "options_today", "managed_today") if rows.get(k)]
    look = facts.get("second_look") or {}
    pts = look.get("points") if isinstance(look.get("points"), list) else []
    for p in pts[:3]:
        w = p if isinstance(p, str) else (p.get("words") or p.get("what")) if isinstance(p, dict) else None
        if w:
            parts.append(str(w).strip())
    if not parts:
        parts = ["today's live block could not be read, so I have no opening prices to give"]
    if by_code:
        return "Sir, the open: " + " ".join(p.rstrip(".") + "." for p in parts)
    head = "Sir, the model that writes this update could not run" + (" (Claude's API credit has run out)" if "400" in why or "credit" in why.lower() else "")
    return head + ", so here are the facts as they stand: " + " ".join(p.rstrip(".") + "." for p in parts)


def _opening_rows(session: str) -> list[dict] | dict:
    """Today's session as it is now (2 Nov 2026: this update said "no record of what it decided" although the options line's ledger held the
    decisions from 09:15 IST, because it read the nightly read model): the clock, the live index and the options line's own ledger, read
    through the India service's /v3/live."""
    try:
        t = _get("/v3/live")
        return {"clock": (t.get("clock") or {}).get("words"), "index_now": (t.get("index_now") or {}).get("words"),
                "options_today": (t.get("options_today") or {}).get("words"), "decisions": (t.get("options_today") or {}).get("taken"),
                "holdings_today": (t.get("holdings_today") or {}).get("words"), "managed_today": (t.get("managed_today") or {}).get("words")}
    except Exception as exc:  # noqa: BLE001
        return [{"note": f"today's live block could not be read: {str(exc)[:80]}"}]


def _push(title: str, body: str) -> None:
    try:
        from src.intelligence.paper_watch import push_phone

        print("push:", push_phone(title, body, level="EVENT"))
    except Exception as exc:  # noqa: BLE001
        print(f"push skipped: {exc}")


if __name__ == "__main__":
    sys.exit(opening() if (sys.argv[1:] or ["morning"])[0] == "opening" else morning())
