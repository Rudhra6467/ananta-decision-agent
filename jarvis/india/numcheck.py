"""Every figure Ananta says must come from its facts (3 Nov 2026, the outside trader's grade).

In the 3 Nov re-test Ananta said a Bank Nifty lot's premium was "about Rs 53,500"; it was Rs 24,699 (823.3 x 30). The number was the model's
own arithmetic. Fixing that one field did not fix the class, so every rupee amount and every number of 100 or more in an answer is looked
for in the facts the answer was given (and the question). A figure counts as found when a fact number is within 2% of it, or when it is
a round figure (to the nearest 10, 50, 100 or 1,000) of a fact number. Times (09:15), dates and years are not checked.
11 Nov 2026 (R-042): "the index rose 624 points" passed, because a points figure was looked for among every number in the facts. A move
said in points (10 or more) is now looked for only among the moves the facts hold: the differences between an index row's own levels (last,
close, open, high, low, previous close), the numbers kept under a move-like key (expected_move_points, change, range) and the figures the
facts write before "points"; within 1% or 2 points, or rounded to the nearest 10.

  check(answer, facts, question)  -> list of problem lines (empty when every figure is found)
  scrub(answer, figures)          -> the answer without the sentences that carry an unfound figure
"""
from __future__ import annotations

import json
import re

NUM = re.compile(r"(?<![\d:/.-])(?:(?:rs\.?|₹)\s*)?(\d{1,3}(?:,\d{2,3})+|\d+)(?:\.(\d+))?(?![\d:/-])", re.I)
YEAR = range(1990, 2036)


def _val(m: re.Match) -> float:
    whole = m.group(1).replace(",", "")
    return float(whole + ("." + m.group(2) if m.group(2) else ""))


def numbers_in(text: str) -> set[float]:
    return {_val(m) for m in NUM.finditer(text or "")}


def _wanted(answer: str) -> list[tuple[str, float]]:
    """(the figure as written, its value) for the figures to check: rupee amounts, and other numbers of 100 or more that are not years."""
    out = []
    for m in NUM.finditer(answer or ""):
        v = _val(m)
        rupee = bool(re.match(r"(?:rs\.?|₹)", m.group(0), re.I))
        tail = answer[m.end():m.end() + 12].lower()
        if not rupee and (v < 100 or (v in YEAR and "." not in m.group(0)) or re.match(r"\s*(?:%|percent|ist|am|pm|bp|basis)", tail)):
            continue
        if re.match(r"\s*(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)", tail):
            continue
        out.append((m.group(0).strip(), v))
    return out


POINTS = re.compile(r"\s*(?:points?|pts)\b", re.I)
POINTS_TXT = re.compile(r"(\d{1,3}(?:,\d{3})+|\d+)(?:\.(\d+))?\s*(?:points?|pts)\b", re.I)
LEVELS = ("last", "close", "open", "high", "low", "prev_close")


POINT_KEY = re.compile(r"point|move|swing|range|atr|gap|change", re.I)


def point_pool(facts) -> list[float]:
    """The index moves in points that the facts hold: level differences, numbers under a move-like key, figures written before "points"."""
    out: set[float] = set()

    def walk(o, key=""):
        if isinstance(o, dict):
            lv = [float(o[k]) for k in LEVELS if isinstance(o.get(k), (int, float)) and not isinstance(o.get(k), bool)]
            out.update(round(abs(a - b), 2) for a in lv for b in lv if a != b)
            for k, v in o.items():
                walk(v, str(k))
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
        elif isinstance(o, (int, float)) and not isinstance(o, bool):
            if POINT_KEY.search(key):
                out.add(abs(float(o)))
        elif isinstance(o, str):
            for m in POINTS_TXT.finditer(o):
                out.add(float(m.group(1).replace(",", "") + ("." + m.group(2) if m.group(2) else "")))
    walk(facts)
    return sorted(x for x in out if x)


def _found_points(v: float, pool: list[float]) -> bool:
    return any(abs(v - p) <= max(2.0, 0.01 * p) or (v % 10 == 0 and abs(v - p) < 10) for p in pool)


def _points_wanted(answer: str) -> list[tuple[str, float]]:
    return [(m.group(0).strip(), _val(m)) for m in NUM.finditer(answer or "") if _val(m) >= 10 and POINTS.match(answer[m.end():m.end() + 8])]


def _found(v: float, pool: list[float]) -> bool:
    for p in pool:
        if p == 0:
            continue
        if abs(v - p) <= 0.02 * abs(p):
            return True
        for r in (10, 50, 100, 1000):
            if v % r == 0 and abs(v - p) < r and v >= r:
                return True
    return False


RUPEE_KEY = re.compile(r"inr|rs\b|rupee|value|pnl|p&l|price|premium|paid|cost|amount|cash|capital|crore|net|gain|loss|_cr\b|suggest|book", re.I)
RUPEE_TXT = re.compile(r"(?:rs\.?|₹)\s*-?\s*(\d{1,3}(?:,\d{2,3})+|\d+)(?:\.(\d+))?", re.I)


def rupee_pool(facts) -> set[float]:
    """Numbers that are rupees in the facts: values under a money-like key, and figures written after Rs or ₹ in any text."""
    out: set[float] = set()

    def walk(o, key=""):
        if isinstance(o, dict):
            for k, v in o.items():
                walk(v, str(k))
        elif isinstance(o, list):
            for v in o:
                walk(v, key)
        elif isinstance(o, (int, float)) and not isinstance(o, bool):
            if RUPEE_KEY.search(key):
                out.add(abs(float(o)))
        elif isinstance(o, str):
            for m in RUPEE_TXT.finditer(o):
                out.add(float(m.group(1).replace(",", "") + ("." + m.group(2) if m.group(2) else "")))
    walk(facts)
    return out


# 3 Dec 2026 (pre-live T7, flag 300): IA79's Rs 63,766 (the model's own sum, Rs 58,355 + Rs 5,411) passed because any rupee figure within 2%
# of a fact figure passed (Rs 62,576 and Rs 64,797 were in the facts for other reasons). A rupee figure said to the rupee (not round, not
# 'about') must now equal a fact figure; when it equals the sum or difference of two fact figures it is named as worked out.
ABOUT = re.compile(r"(?:about|around|roughly|nearly|almost|approximately|close to|some|~|≈)\s*$", re.I)


def _to_the_rupee(answer: str, start: int, w: str, v: float) -> bool:
    """A rupee figure said precisely: not a multiple of 10 (or with paise), and not after 'about', 'around', 'roughly'..."""
    if ABOUT.search(answer[max(0, start - 16):start]):
        return False
    return "." in w.split()[-1] or v % 10 != 0


def _exact(v: float, pool: list[float]) -> bool:
    return any(abs(v - p) <= 0.5 + 1e-9 for p in pool)          # a fact in paise said to the rupee is the same figure


def _worked_out(v: float, pool: list[float]) -> str | None:
    """'A + B' or 'A - B' when v is the sum or difference of two fact figures (each at least Rs 100), else None."""
    big = sorted({p for p in pool if p >= 100})
    s = set(round(p, 2) for p in big)
    for a in big:
        for b in (round(v - a, 2), round(a - v, 2)):
            if b >= 100 and b in s:
                return f"Rs {a:,.0f} {'+' if abs(a + b - v) < 0.5 else '-'} Rs {b:,.0f}"
    return None


def check(answer: str, facts: dict, question: str = "") -> list[str]:
    allnums = sorted(numbers_in(json.dumps(facts, default=str, ensure_ascii=False)) | numbers_in(question))
    pool = [abs(x) for x in allnums if x]
    rpool = sorted(rupee_pool(facts) | {abs(x) for x in numbers_in(question)})
    bad, worked = [], {}
    pts = _points_wanted(answer)
    said_in_points = {w for w, _ in pts}
    starts = {}
    for m in NUM.finditer(answer or ""):
        starts.setdefault(m.group(0).strip(), m.start())
    for w, v in _wanted(answer):
        if w in said_in_points:
            continue
        rupee = bool(re.match(r"(?:rs\.?|₹)", w, re.I))
        if rupee and _to_the_rupee(answer, starts.get(w, 0), w, v):
            if not _exact(v, rpool):
                bad.append(w)
                how = _worked_out(v, rpool)
                if how:
                    worked[w] = how
            continue
        if not _found(v, rpool if rupee else pool):
            bad.append(w)
    if pts:
        ppool = sorted(set(point_pool(facts)) | {abs(x) for x in numbers_in(question)})
        bad += [w for w, v in pts if not _found_points(v, ppool)]
    return [f"the figure {w} is not in the facts (Ananta may not work numbers out itself; quote a fact or leave it out)"
            + (f"; it looks worked out ({worked[w]})" if w in worked else "") for w in dict.fromkeys(bad)]


MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()
WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY_DATE = re.compile(r"\b(?P<wd>mon|tue|wed|thu|fri|sat|sun)[a-z]*\.?,?\s+(?:the\s+)?(?P<d>\d{1,2})(?:st|nd|rd|th)?\s+(?P<m>jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?"
                      r"(?:,?\s+(?P<y>20\d\d))?\b", re.I)
ISO_DAY = re.compile(r"\b(20\d\d)-(\d{2})-(\d{2})")
DM_DAY = re.compile(r"\b(\d{1,2})\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b(?:,?\s+(20\d\d))?", re.I)


def _year_for(month: int, today) -> int:
    """A day said without a year is the nearest one: this year, or next year's Jan-Feb said in Nov-Dec, or last year's Nov-Dec said in Jan-Feb."""
    if today.month >= 11 and month <= 2:
        return today.year + 1
    if today.month <= 2 and month >= 11:
        return today.year - 1
    return today.year


def date_pool(facts, question: str = "", today=None) -> set:
    """Every calendar day the facts (and the question) name, as dates: YYYY-MM-DD and '25 Nov' forms."""
    import datetime as _dt
    today = today or _dt.date.today()
    txt = json.dumps(facts, default=str, ensure_ascii=False) + " " + (question or "")
    out = set()
    for y, m, d in ISO_DAY.findall(txt):
        try:
            out.add(_dt.date(int(y), int(m), int(d)))
        except ValueError:
            pass
    for d, mon, y in DM_DAY.findall(txt):
        mi = MONTHS.index(mon[:3].lower()) + 1
        try:
            out.add(_dt.date(int(y) if y else _year_for(mi, today), mi, int(d)))
        except ValueError:
            pass
    return out


def check_days(answer: str, facts: dict, question: str = "", today=None) -> list[str]:
    """Flag 301 (pre-live T7, 27 Nov: IA28 'the options review on Thu 26 Nov', it was Wed 25 Nov; IA23 Wednesday's picks put on Monday
    night): every weekday-and-date said must agree with the calendar, and the date must be one the facts or the question name."""
    import datetime as _dt
    today = today or _dt.date.today()
    pool = None
    bad = []
    for m in DAY_DATE.finditer(answer or ""):
        mi = MONTHS.index(m.group("m")[:3].lower()) + 1
        try:
            day = _dt.date(int(m.group("y")) if m.group("y") else _year_for(mi, today), mi, int(m.group("d")))
        except ValueError:
            bad.append(f"the day {m.group(0).strip()} is not a real date")
            continue
        said = WEEKDAYS.index(m.group("wd")[:3].lower())
        if day.weekday() != said:
            bad.append(f"the day {m.group(0).strip()} is wrong: {day.day} {MONTHS[mi - 1].title()} {day.year} is a {day.strftime('%A')}")
            continue
        if day == today:
            continue
        if pool is None:
            pool = date_pool(facts, question, today)
        if day not in pool:
            bad.append(f"the day {m.group(0).strip()} is not in the facts (a day must come from the facts, not be worked out)")
    return list(dict.fromkeys(bad))


NUMWORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10}
COUNT_LIST = re.compile(r"\b(?P<n>\d{1,2}|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?P<what>[a-z][a-z -]{1,30}?)\s*(?:\([^)]*\))?:\s*"
                        r"(?P<list>[^:.!?]+)", re.I)


# 18 Dec 2026 (flag 459, the rest of pre-live T7's misses): a weekday said with no date. IA23 (23 Nov, the day before an NSE holiday): "the
# practice book's picks ... the next run is tonight (Monday)"; the next run was Tuesday night Toronto, for Wednesday's session.
_WD = r"(?P<wd>monday|tuesday|wednesday|thursday|friday|saturday|sunday)"
NEXT_DAY = re.compile(r"\bnext\s+(?:(?:nse|trading|market|morning|practice|set of|batch of)\s+)?(?P<what>session|open|run|picks?|daily call|card)\b(?P<mid>[^.;!?]{0,60}?)\b"
                      + _WD + r"\b(?!'s)(?P<tail>\)?)", re.I)
NEXT_JOBS = re.compile(r"practice book|\bpicks?\b|daily call|morning view|reconstruction|options plan", re.I)
OTHER_JOBS = re.compile(r"\bexam\b|\breplay\b|fact map|\breview\b|\bsign-?in\b|evening run|\bbackup\b|\bfetch\b", re.I)
NOT_THE_DAY = re.compile(r"\b(?:after|since|from|before|until|till|not|was|were|on from)\s*(?:the\s+)?\(?$", re.I)


def check_next_days(answer: str, facts: dict) -> list[str]:
    """Flag 459: "the next session/open/run/picks ... <weekday>" with no date must be the day today's clock gives (today_live.clock): the next
    session's own weekday, or for the morning's jobs also its Toronto evening. Only these phrases are read, so a weekday said about anything
    else is never questioned; with no clock in the facts nothing is said."""
    import datetime as _dt
    clk = (((facts or {}).get("today_live") or {}).get("clock") or {}) if isinstance((facts or {}).get("today_live"), dict) else {}

    def day(k):
        try:
            return _dt.date.fromisoformat(str(clk.get(k) or "")[:10])
        except ValueError:
            return None
    ses, run = day("next_session"), day("next_morning_run")
    today = day("today_india")
    if not ses:
        return []
    bad = []
    for sent in re.split(r"(?<=[.!?])\s+", answer or ""):
        for m in NEXT_DAY.finditer(sent):
            if NOT_THE_DAY.search(m.group("mid")) or re.search(r"\b(?:and|but|while|because)\b", m.group("mid"), re.I) or OTHER_JOBS.search(sent):
                continue
            what = m.group("what").lower()
            ok = {ses}
            if today and clk.get("state") in ("before_open", "pre_open"):
                ok.add(today)                                        # before the open, today's own session is the next one to trade
            if what not in ("session", "open"):
                if not run or (what == "run" and not NEXT_JOBS.search(sent)):
                    continue
                ok |= {run, run - _dt.timedelta(days=1)}             # 08:00 IST is the evening before in Toronto
            said = WEEKDAYS.index(m.group("wd")[:3].lower())
            if said not in {d.weekday() for d in ok}:
                right = f"the next session is {ses:%A} {ses.day} {ses:%b}" + (
                    f"; the next morning run is {run:%A} {run.day} {run:%b} 08:00 IST, the evening before in Toronto" if run and what not in ("session", "open") else "")
                bad.append(f"the day {m.group(0).strip()} is wrong: {right}")
    return list(dict.fromkeys(bad))


WAIT_NONE = re.compile(r"\b(?:nothing|no (?:research )?drafts?|none)\s+(?:is|are|were)?\s*(?:waiting|waits?)\b(?![^.!?]{0,30}\bexcept)", re.I)
COUNT_SAID = re.compile(r"\b(\d{1,4}|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:research\s+)?(open items?|before-live items?|drafts?|items? waiting|questions? for you)\b", re.I)
CHANGED = re.compile(r"\b(?:earlier|before|since (?:then|you|my)|was|were|now|changed|i said|no longer|closed|more than|correct(?:ion|ed)?|down (?:to|from)|up (?:to|from))\b", re.I)


def counts_said(answer: str) -> dict[str, set[int]]:
    """Each countable thing and the counts said of it, whole counts only ("2 of 5 drafts" and "the first 3 drafts" are parts, not the count)."""
    out: dict[str, set[int]] = {}
    for m in COUNT_SAID.finditer(answer or ""):
        if re.search(r"\b(?:of|out of|in|last|first|next|after|for|these|those|other|another|oldest|newest|about|over)\s*$", answer[max(0, m.start() - 12):m.start()], re.I):
            continue
        if re.match(r"\s+(?:of (?:them|these|those)|from|on|about|came|filed|you approved|approved|you skipped|last)\b", answer[m.end():m.end() + 20], re.I):
            continue                                                 # "3 drafts from last night" is a part too
        n = int(m.group(1)) if m.group(1).isdigit() else NUMWORDS[m.group(1).lower()]
        out.setdefault(re.sub(r"s$", "", m.group(2).lower()), set()).add(n)
    if WAIT_NONE.search(answer or ""):
        out.setdefault("draft", set()).add(0)
    return out


def check_counts_earlier(answer: str, earlier: list[str], facts: dict | None = None) -> list[str]:
    """Flag 459 (pre-live T7: "Nothing is waiting" two answers after "3 drafts wait"): a count must agree with the same thing's count in the last
    two answers, unless the answer says it changed or the facts hold the new count (the drafts queue has its own count in the facts)."""
    now = counts_said(answer)
    if not now:
        return []
    known = {"draft": ((facts or {}).get("drafts_waiting_total") or {}).get("count") if isinstance((facts or {}).get("drafts_waiting_total"), dict) else None}
    bad = []
    for old in reversed([x for x in earlier or [] if x][-2:]):
        for key, was in counts_said(old).items():
            vals = now.get(key)
            if not vals or vals & was or (known.get(key) is not None and vals == {known[key]}):
                continue
            if any(CHANGED.search(s) for s in re.split(r"(?<=[.!?])\s+", answer) if counts_said(s).get(key)):
                continue
            a, b = sorted(vals)[0], sorted(was)[0]
            bad.append(f"the count of {key}s ({a}) differs from your own earlier answer ({b}): give the facts' count and say it changed, or correct it")
            now.pop(key, None)
    return list(dict.fromkeys(bad))


def check_counts(answer: str) -> list[str]:
    """Flag 302 (pre-live T7, 27 Nov: a count said two ways, a stated count against the items listed): a count followed by its list must
    match the list, and one thing counted in one answer must not be given two different counts."""
    bad = []
    for m in COUNT_LIST.finditer(answer or ""):
        w = m.group("what").strip().lower()
        if not w.endswith("s") or w[:3] in MONTHS:
            continue
        n = int(m.group("n")) if m.group("n").isdigit() else NUMWORDS.get(m.group("n").lower())
        items = [x for x in re.split(r",\s*(?:and\s+)?|;\s*|\s+and\s+", m.group("list").strip()) if x.strip()]
        if n and len(items) >= 2 and len(items) != n:
            bad.append(f"the count {m.group('n')} {m.group('what').strip()} does not match the {len(items)} listed after it")
    seen = {}
    for m in re.finditer(r"\b(\d{1,4})\s+(open items?|before-live items?|drafts?|flags?|items? waiting|questions? for you)\b", answer or "", re.I):
        key = re.sub(r"s$", "", m.group(2).lower())
        before = (answer[max(0, m.start() - 12):m.start()]).lower()
        if re.search(r"\b(?:of|out of|in|last|first|next|after|for)\s*$", before):
            continue
        seen.setdefault(key, set()).add(int(m.group(1)))
    for key, vals in seen.items():
        if len(vals) > 1:
            bad.append(f"the count of {key}s is said two ways ({' and '.join(str(v) for v in sorted(vals))})")
    return bad


def figures(problems: list[str]) -> list[str]:
    out = [m.group(1) for p in problems for m in [re.match(r"the figure (.+?) is not in the facts", p)] if m]
    out += [m.group(1) for p in problems for m in [re.match(r"the day (.+?) is (?:wrong|not)", p)] if m]
    return out


def scrub(answer: str, figs: list[str]) -> str:
    sents = re.split(r"(?<=[.!?])\s+", answer or "")
    keep = [s for s in sents if not any(f in s for f in figs)]
    return " ".join(keep).strip() or answer
