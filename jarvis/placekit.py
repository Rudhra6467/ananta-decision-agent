"""The redesign's shared kit (Madhav, 10 Nov 2026: "yes for all your recommendations. lets complete it and test it as planned").

A place (Home, Markets, Activity, More) or a page under it is a short list of PARTS, and every part is one of the twelve building blocks
the design canvas drew: hero number, summary box, row, section with a chevron, chip line, tile grid, information page, receipt, notice
card, the bell, bottom sheet, floating tab bar. The server writes the parts in plain words; the app only draws them. So a wording fix
needs no new app build, and the eight rules of the redesign are checked here, on the payload, by problems() (tests/test_places.py):

  1. one number and one sentence at the top of a screen       5. colour only for meaning (a tone is "good", "bad" or "warn")
  2. a row is a name, a grey label and a number               6. one main button, pinned, on a page
  3. three rows per section on an overview, then a chevron    7. a locked thing says what unlocks it
  4. a card has at most three points of ten words             8. every label can be read by a first-time reader

Nothing here reads a market or changes anything: it is shapes and counting only."""
from __future__ import annotations

import re

OVERVIEWS = ("home", "markets", "more")          # rules 3 and 4 are for these first layers
TONES = (None, "good", "bad", "warn")
PART_TYPES = ("hero", "today", "boxes", "peek", "rows", "chips", "tiles", "pill", "heading", "line", "points", "trust", "kv", "notices",
              "bars", "split", "chart", "link", "identity", "counts", "needs", "pricechart", "ba", "watchmanage", "watchadd", "watchnew")     # needs: the app fills it from /v3/place/needs (the open list)
# word budgets (rule 2 to 4 and 8). row_sub: an overview's grey label; row_sub_page (flag 533): on any other page it may be a whole short sentence
MAX = {"row_title": 6, "row_sub": 9, "row_sub_page": 24, "row_sub_letters": 110, "row_title_letters": 60, "row_right": 4, "today_line": 9, "today_sub": 13, "notice": 11, "point_overview": 10, "points_overview": 3,
       "rows_overview": 3, "tile_label": 3, "tile_value": 4, "chip": 4, "box_label": 3, "box_caption": 6, "foot": 16, "page_line": 22,
       "home_words": 150, "markets_words": 200, "more_words": 110, "ba_label": 8, "ba_value": 14, "ba_rows": 4}


def split_outside(pattern: str, text: str) -> list[str]:
    """re.split, but never inside a bracket that closes further on. 23 Dec 2026 (flag 566): the Nifty page said "Closed at 25,459.95 on Wed 23 Dec
    (-0.0%" and, as a line of its own, "Not final yet: ... close)"; a change's full record was cut in the middle of Madhav's own words."""
    text, out, start = str(text or ""), [], 0
    for m in re.finditer(pattern, text):
        head = text[start:m.start()]
        if head.count("(") > head.count(")") and ")" in text[m.end():]:
            continue
        out.append(head)
        start = m.end()
    return [*out, text[start:]]


def nwords(s) -> int:
    return len(str(s or "").split())


SMALL = {"a", "an", "the", "of", "to", "and", "or", "on", "at", "in", "for", "with", "its", "is", "are", "was", "by", "from", "as", "that", "when", "but", "it"}


def clip(s, words: int = 8, chars: int = 46) -> str:
    """The first words of a sentence, whole words only, never past a full stop; "…" when something was left out."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    first = re.split(r"(?<=[^0-9])\.\s|(?<=\d)\.\s(?=[A-Z])", s, maxsplit=1)[0].rstrip(".")
    out = []
    for w in first.split():
        if len(out) >= words or len(" ".join(out + [w])) > chars:
            break
        out.append(w)
    while len(out) > 2 and out[-1].lower().strip(",;:") in SMALL and len(" ".join(out)) < len(first):
        out.pop()
    t = " ".join(out).rstrip(",;:·(—-")
    return t + ("…" if len(t) < len(first) else "")


# 21 Dec 2026 (flag 533; Madhav's photo of words run off the screen, "Some places  has these type of issues in wordings here and there"): from app
# build 31 a row's grey line takes up to three lines, so the server sends it whole instead of cutting it to 46 letters
_LEAD_CLAUSE = re.compile(r"(?i)(when|if|while|after|before|once|only|on|asked|unless|since|with|though|although|until|from|as)\b")
_BREAK = re.compile(r"; |: | \(|, (?=(?:and|so|instead|which|in build)\b)")          # ", with" and ", to" broke a sentence off: "only a pass" lost ", with your yes, changes the live rule" (565, S34)

_BAD_NEWS = re.compile(r"(?i)\b(fail\w*|lost|loses?|losing|loss(?:es)?|worse|wrong|broke\w*|miss\w*|too (?:few|little|small|late|long)|trail\w*|(?:did|does|do|could|can|was|were|is|are|would|might|may|has|have|had) ?n[o']t|"
                       r"cannot|nothing|no|never|not|none|refus\w*|skip\w*|late|delay\w*|contradict\w*|halt\w*|stopp\w*|wait\w*|still|only|risk\w*|fell|fall\w*|drop\w*|less|down|unproven)\b")
_FAULT = re.compile(r"(?i)\b(fail\w*|lost|losing|worse|wrong|broke\w*|miss\w*|skipp\w*|refus\w*|(?:did|could|would|was|were) ?n[o']t|cannot)\b")
# 25 Dec 2026 (565, the second Claude's S7): what follows an "and", a semicolon or a colon is a thought of its own ("... picking which holding to cut" lost
# ", and no way of picking a replacement stock beat simply buying the index fund"), so where one is left out the line ends in "…"
_OWN_THOUGHT = re.compile(r"; |: |, and\b")


def whole(s, chars: int = 76) -> str:
    """The first sentence, whole when it is at most `chars` letters (about two lines of a row; 100 is under three). A longer one stops where a
    whole thought ends (a semicolon, a colon, a bracket, ", so ...", ", and ..."): never inside a leading "When ..." or "If ...", never inside
    a list, never before a "but", and never so that a failure or a loss is left out in silence. A second thought that is left out is marked with
    "…"; only an explanation of the first (", so ...", ", which ...", a bracket) falls off without. Failing that the line is cut between words
    with "…", as clip does, so the reader sees there is more. A second sentence is left out as well, with the "…" when it holds bad news."""
    s = re.sub(r"\s+", " ", str(s or "")).strip()
    first, *rest = re.split(r"(?<=[^0-9])\.\s|(?<=\d)\.\s(?=[A-Z])", s, maxsplit=1)
    first = first.rstrip(".")
    # a second sentence that holds something he should know is marked too ("Still switched off until the live day." fell off without a sign), and so is
    # what became of a fault the first one tells (565, S34)
    more = "…" if rest and (_BAD_NEWS.search(rest[0]) or _FAULT.search(first)) else ""
    if len(first) <= chars:
        return first + more
    lead = first.find(", ") if _LEAD_CLAUSE.match(first) else -1
    for m in reversed(list(_BREAK.finditer(first))):
        t = first[:m.start()]
        listed = first.startswith(", and", m.start()) and ", " in t[max(lead + 2, len(t) - 45):]
        if 12 <= len(t) <= chars and t.count("(") == t.count(")") and m.start() > lead and (lead >= 0 or not _LEAD_CLAUSE.match(first)) and not listed \
                and ", but " not in first[m.start():] and not _BAD_NEWS.search(first[m.start():]):
            return t + ("…" if _OWN_THOUGHT.match(first, m.start()) else more)
    return clip(first, 40, chars)


def short_sub(r: dict) -> dict:
    """A row of Activity shown on an overview: its grey line short again (rule 2)."""
    return {**r, "sub": clip(r["sub"], 8, 46)} if r.get("sub") and nwords(r["sub"]) > 9 else r


def title_sub(line: str, title_words: int = 6, sub_words: int = 8) -> tuple[str, str]:
    """An open-list line written as "Title: the rest." gives a row its name and its grey label; a line with no colon is cut by words."""
    s = re.sub(r"\s+", " ", str(line or "")).strip()
    m = re.match(r"^([^:.]{3,44}):\s+(.+)$", s)
    if m and nwords(m.group(1)) <= title_words:
        rest = m.group(2).strip()
        return m.group(1).strip(), clip(rest[:1].upper() + rest[1:], sub_words, 44)
    sents = [x for x in re.split(r"(?<=[a-z0-9)])\.\s+(?=[A-Z])", s) if x.strip()]
    t = clip(sents[0], title_words, 34) if sents else ""
    rest = sents[1] if len(sents) > 1 else ""
    return t, clip(rest, sub_words, 44) if rest else ""


def _drop(d: dict) -> dict:
    return {k: v for k, v in d.items() if v is not None and v != [] and v != ""}


# ---- where a tap goes
def tab(name: str) -> dict:
    return {"tab": name}


def place(name: str) -> dict:
    return {"place": name}


def ask(q: str) -> dict:
    return {"ask": q}


def route(path: str) -> dict:
    return {"route": path}


def to_page(p: dict | None) -> dict | None:
    return {"page": p} if p else None


def sheet(title: str, text: str, advice: str | None = None, icon: str = "you", primary: dict | None = None, secondary: str = "Not now",
          key: str | None = None, answers: list | None = None, status: str | None = None, label: str | None = None, cards: list | None = None) -> dict:
    """answers (11 Nov 2026): what he can answer right there, [{"id": "yes"|"no"|"done"|"later"|"postpone", "label": ..., "options": [...]}],
    sent with the item's key to /v3/openlist/answer. status, label and cards (Madhav, 11 Nov 07:51, the Usage sheet): one plain line on where
    it stands, the sheet's small top title, and cards [{"label", "value", "sub", "progress": [done, of]}]. An older app shows primary and
    secondary as before."""
    return {"sheet": _drop({"icon": icon, "title": title, "text": text, "advice": advice, "primary": primary, "secondary": secondary, "key": key,
                            "answers": answers or None, "status": status, "label": label, "cards": cards or None})}


# ---- the parts
def hero(label, value, change=None, tone=None, since=None, status=None) -> dict:
    return _drop({"t": "hero", "label": label, "value": value, "change": change, "tone": tone, "since": since, "status": status})


def today(label, line, sub, to=None) -> dict:
    return _drop({"t": "today", "label": label, "line": line, "sub": sub, "to": to})


def box(label, value, change=None, tone=None, since=None, spark=None, bar=None, caption=None, to=None) -> dict:
    return _drop({"label": label, "value": value, "change": change, "tone": tone, "since": since, "spark": spark, "bar": bar, "caption": caption, "to": to})


def paged(pages) -> dict | None:
    """One box, several numbers swiped up inside it (Madhav, 10 Nov 14:46: "like we use to show banknifty and nift 50 in one box")."""
    ps = [p for p in pages if p]
    if not ps:
        return None
    return {**ps[0], "pages": ps} if len(ps) > 1 else ps[0]


def boxes(items) -> dict:
    return {"t": "boxes", "items": [x for x in items if x]}


def peek(items, note=None, tags=None) -> dict:
    return _drop({"t": "peek", "items": [x for x in items if x], "note": note, "tags": tags})


def row(title, sub=None, right=None, tone=None, icon=None, tint=None, to=None, right_sub=None, right_tone=None, chip=None, tag=None, letter=None, grade=None) -> dict:
    return _drop({"title": title, "sub": sub, "right": right, "tone": tone, "icon": icon, "tint": tint, "to": to, "right_sub": right_sub,
                  "right_tone": right_tone, "chip": chip, "tag": tag, "letter": letter, "grade": grade})


def rows(title, items, count=None, more=None, foot=None, badge=False, sub=None, tags=None, plain=False, whole=None) -> dict:
    """whole (14 Dec 2026, flag 460): a section Madhav asked to see whole on an overview, by his own words, so rule 3's three rows do not
    apply to it; it says why, and it is never longer than WHOLE_MAX rows."""
    return _drop({"t": "rows", "title": title, "rows": [x for x in items if x], "count": count, "more": more, "foot": foot, "badge": badge or None,
                  "sub": sub, "tags": tags, "plain": plain or None, "whole": whole})


WHOLE_MAX = 8


def chips(items, sort=None, on=None) -> dict:
    """sort (14 Nov 2026, Madhav's YouTube screenshot "Recents ⌄"): [{"id", "label"}], the orders a dated list can be read in; the app draws
    a chip with the first label and a down arrow ahead of the filters, and a sheet with a tick to pick another. The first is the default."""
    # on (14 Nov 2026, Madhav: "the default selected in Activity is Trades; the user can see others if he needs"): the chip selected first
    return _drop({"t": "chips", "items": [_drop(x) for x in items], "sort": [_drop(x) for x in sort] if sort else None, "on": on})


SORT_DATED = [{"id": "recent", "label": "Recents"}, {"id": "oldest", "label": "Oldest first"}, {"id": "az", "label": "A-Z"}, {"id": "za", "label": "Z-A"}]


def tile(label, value=None, icon="dot", tint=None, to=None, quiet=False) -> dict:
    return _drop({"label": label, "value": value, "icon": icon, "tint": tint, "to": to, "quiet": quiet or None})


def tiles(title, items) -> dict:
    return {"t": "tiles", "title": title, "items": [x for x in items if x]}


def pill(text, tone=None, icon=None) -> dict:
    return _drop({"t": "pill", "text": text, "tone": tone, "icon": icon})


def heading(text) -> dict:
    return {"t": "heading", "text": text}


def line(text) -> dict:
    return {"t": "line", "text": text}


def points(items, title=None) -> dict:
    return _drop({"t": "points", "title": title, "items": [({"text": x} if isinstance(x, str) else _drop(x)) for x in items if x]})


def trust(text) -> dict:
    return {"t": "trust", "text": text}


def kvrow(k, v, k_sub=None, v_sub=None, tone=None, bold=False) -> dict:
    return _drop({"k": k, "v": v, "k_sub": k_sub, "v_sub": v_sub, "tone": tone, "bold": bold or None})


def kv(items, title=None, foot=None, cols=None) -> dict:
    """cols (14 Dec 2026, flag 460; Wealthsimple's asset page): 2 draws the rows in two columns; an older app draws them as one list."""
    return _drop({"t": "kv", "title": title, "rows": [x for x in items if x], "foot": foot, "cols": cols})


def notice_sheet(title: str, text: str, nid: str, actions: list | None = None, status: str | None = None, cards: list | None = None,
                 ask_q: str | None = None, label: str = "Heads-up") -> dict:
    """What a Heads-up notice opens (14 Nov 2026, Madhav: "when I click on them, only option I have is ask Ananta about it; do you think
    that's enough?"): the whole story, then what he can do: each action a row that goes somewhere ({"id", "label", "icon", "to",
    "explain"}), Hide this (it leaves Home until something new comes up), and Ask Ananta last."""
    rows = [_drop(a) for a in actions or [] if a]
    rows.append({"id": "hide", "label": "Hide this", "icon": "close", "close_notice": nid, "explain": "It leaves Home. A new heads-up still shows when something changes."})
    return sheet(title, text, icon="info", status=status, label=label, cards=cards or None, answers=rows,
                 primary={"label": "Ask Ananta about it", "to": ask(ask_q or f"Tell me about this: {title}. {text}"),
                          "explain": "Opens Ask with this, so you can ask what it means and what to do."} )


def act(aid: str, label: str, to: dict, explain: str, icon: str = "chev") -> dict:
    """One action row in a sheet that goes somewhere (a place, a page, a question for Ask)."""
    return {"id": aid, "label": label, "icon": icon, "to": to, "explain": explain}


def notices(items, title=None) -> dict:
    return _drop({"t": "notices", "items": [_drop(x) for x in items if x], "title": title})


def notice(nid, text, to=None) -> dict:
    return {"id": nid, "line": text, "to": to}


def bars(items, title=None) -> dict:
    return _drop({"t": "bars", "title": title, "items": [_drop(x) for x in items if x]})


def bar(name, done, need, right=None, note=None) -> dict:
    return {"name": name, "done": done, "need": need, "right": right, "note": note}


def split(parts, title=None) -> dict:
    return _drop({"t": "split", "title": title, "parts": [_drop(p) for p in parts if p]})


def chart(lines, left=None, right=None, legend=None, caption=None, label=None, baseline=None) -> dict:
    """lines: [{"values": [...], "style": "main" | "dash" | "dot", "color": "ink" | "bronze" | "dim", "last_dash": n}]; one shared scale."""
    return _drop({"t": "chart", "lines": [_drop(x) for x in lines if x and x.get("values")], "left": left, "right": right, "legend": legend,
                  "caption": caption, "label": label, "baseline": baseline})


def pricechart(sym: str, name: str, kind: str = "candles", rng: str | None = None, tf: str | None = None, private: bool = False, caption: str | None = None) -> dict:
    """A chart the app fetches itself (/v3/candles/<sym>?range=&tf=) with its range and timeframe chips (jarvis/chartkit.py). kind: candles for
    a price, line for a history of the account; private: the amounts hide with the hide button."""
    return _drop({"t": "pricechart", "sym": sym, "name": name, "kind": kind, "range": rng, "tf": tf, "private": private or None, "caption": caption})


def ba(rows, title=None) -> dict:
    """Before and after (11 Nov 2026): rows of {"label", "before", "after"}, drawn as two short columns with an arrow between."""
    return _drop({"t": "ba", "title": title, "rows": [_drop(r) for r in rows if r and r.get("before") and r.get("after")]})


def barow(label, before, after) -> dict:
    return {"label": label, "before": str(before), "after": str(after)}


def link(label, to) -> dict:
    return {"t": "link", "label": label, "to": to}


def identity(text) -> dict:
    return {"t": "identity", "line": text}


def counts(title, items, to=None) -> dict:
    return _drop({"t": "counts", "title": title, "items": items, "to": to})


def page(title: str, parts: list, ask_q: str | None = None, second: dict | None = None, bar_kind: str = "back", sheet: str | None = None) -> dict:
    """A page one tap down: its own short list of parts, one main button pinned (rule 6), and at most one quiet second button.
    sheet (11 Dec 2026, Madhav): "mini" lets the app's sheet minimise it to a bar above the tabs; only trade detail pages ask for it."""
    return _drop({"kind": "page", "title": title, "bar": bar_kind, "parts": [p for p in parts if p],
                  "pinned": _drop({"ask": ask_q, "second": second}) if (ask_q or second) else None, "sheet": sheet})


def surface(name: str, market: str, parts: list, bell: int = 0, title: str | None = None, ask_q: str | None = None, second: dict | None = None, **more) -> dict:
    out = {"ready": True, "kind": "place", "name": name, "market": market, "title": title, "bell": {"count": int(bell or 0)},
           "parts": [p for p in parts if p], "paper": True}
    if ask_q or second:
        out["pinned"] = _drop({"ask": ask_q, "second": second})
    out.update(more)
    return _drop(out)


def thin(values, n: int = 30) -> list:
    """A long series as about n points, the last one kept (a small chart needs no more)."""
    v = [x for x in (values or []) if isinstance(x, (int, float))]
    if len(v) <= n:
        return [round(x, 2) for x in v]
    k = len(v) / n
    out = [v[min(len(v) - 1, int(i * k))] for i in range(n - 1)] + [v[-1]]
    return [round(x, 2) for x in out]


# ---- the rules, checked on the payload
def _texts(x):
    """Every string a person would read in a payload (labels, values, lines), for counting."""
    if isinstance(x, dict):
        for k, v in x.items():
            if k in ("t", "icon", "tint", "tone", "right_tone", "tag", "tags", "id", "to", "more", "kind", "bar", "name", "market", "letter", "grade", "style", "color", "page", "pages"):   # a paged box shows one page at a time: its first is counted where it sits
                continue
            yield from _texts(v)
    elif isinstance(x, list):
        for v in x:
            yield from _texts(v)
    elif isinstance(x, str):
        yield x


def words_on(payload: dict) -> int:
    return sum(nwords(s) for s in _texts(payload.get("parts") or []))


def words_shown(payload: dict) -> int:
    """The words on the screen as it opens (11 Dec 2026): a page with chips opens on its first chip, so a part tagged only for another chip
    (Markets' full Holdings list, a watchlist's full list) is not on the screen until that chip is tapped, and is not counted here."""
    parts = payload.get("parts") or []
    chips = next((p for p in parts if p.get("t") == "chips"), None)
    if not chips:
        return words_on(payload)
    first = ((chips.get("items") or [{}])[0] or {}).get("id") or "all"
    on = chips.get("on") or first
    shown = [p for p in parts if not p.get("tags") or on in p["tags"] or (on == first and "all" in p["tags"])]
    return words_on({"parts": shown})


def pages_in(x):
    """Every page reachable by one tap from a payload (they ride inside it)."""
    if isinstance(x, dict):
        if isinstance(x.get("page"), dict):
            yield x["page"]                      # problems() goes into it; its own pages are found there
        for k, v in x.items():
            if k != "page":
                yield from pages_in(v)
    elif isinstance(x, list):
        for v in x:
            yield from pages_in(v)


def problems(name: str, payload: dict, _depth: int = 0) -> list[str]:
    """What breaks the eight rules in one place or page. An empty list is a pass."""
    out: list[str] = []
    over = name in OVERVIEWS
    parts = payload.get("parts") or []
    say = lambda why, what="": out.append(f"{name}: {why}" + (f": {str(what)[:70]}" if what else ""))   # noqa: E731
    if sum(1 for p in parts if p.get("t") == "hero") > 1:
        say("more than one hero number (rule 1)")
    for p in parts:
        t = p.get("t")
        if t not in PART_TYPES:
            say("a part that is not one of the building blocks", t)
        for k in ("tone",):
            if p.get(k) not in TONES:
                say("a tone that is not good, bad or warn (rule 5)", p.get(k))
        if t == "today":
            if nwords(p.get("line")) > MAX["today_line"]:
                say("today's line is too long (rule 1)", p.get("line"))
            if nwords(p.get("sub")) > MAX["today_sub"]:
                say("today's second line is too long (rule 1)", p.get("sub"))
        if t == "rows":
            rs = p.get("rows") or []
            filtered = bool(p.get("tags")) and "all" not in p["tags"]      # a chip's own list is the whole list, shown only when that chip is on
            whole = bool(p.get("whole")) and len(rs) <= WHOLE_MAX
            if p.get("whole") and len(rs) > WHOLE_MAX:
                say(f"a whole section of {len(rs)} rows, over {WHOLE_MAX}", p.get("title"))
            if over and not filtered and not whole and len(rs) > MAX["rows_overview"]:
                say(f"{len(rs)} rows in one section on an overview (rule 3)", p.get("title"))
            if over and len(rs) >= MAX["rows_overview"] and p.get("count") and p["count"] > len(rs) and not p.get("more"):
                say("more rows exist and no chevron opens them (rule 3)", p.get("title"))
            if nwords(p.get("foot")) > MAX["foot"]:
                say("a section's small print is too long", p.get("foot"))
            for r in rs:
                if nwords(r.get("title")) > MAX["row_title"]:
                    say("a row's name is too long (rule 2)", r.get("title"))
                if nwords(r.get("sub")) > MAX["row_sub" if over else "row_sub_page"] or re.search(r"[a-z]\. [A-Z]", str(r.get("sub") or "")):
                    say("a row's grey label is a sentence (rule 2)", r.get("sub"))
                for k, most in (("title", MAX["row_title_letters"]), ("sub", MAX["row_sub_letters"])):       # flag 533: more than the lines the phone gives it
                    if len(str(r.get(k) or "")) > most:
                        say("a row's words are longer than the phone shows", r.get(k))
                if nwords(r.get("right")) > MAX["row_right"]:
                    say("a row's right side is not a number or a word (rule 2)", r.get("right"))
                for k in ("tone", "right_tone"):
                    if r.get(k) not in TONES:
                        say("a tone that is not good, bad or warn (rule 5)", r.get(k))
        if t == "points" and over:
            its = p.get("items") or []
            if len(its) > MAX["points_overview"]:
                say("more than three points on an overview (rule 4)")
            for i in its:
                if nwords(i.get("text")) > MAX["point_overview"]:
                    say("a point of more than ten words on an overview (rule 4)", i.get("text"))
        if t == "notices":
            for n in p.get("items") or []:
                if nwords(n.get("line")) > MAX["notice"]:
                    say("a notice of more than one short line", n.get("line"))
        if t == "tiles":
            for x in p.get("items") or []:
                if nwords(x.get("label")) > MAX["tile_label"] or nwords(x.get("value")) > MAX["tile_value"]:
                    say("a tile with too many words", f"{x.get('label')} / {x.get('value')}")
                if x.get("quiet") and not x.get("to"):
                    say("a thing not set up yet that does not say what sets it up (rule 7)", x.get("label"))
        if t == "chips":
            for c in p.get("items") or []:
                if nwords(c.get("label")) > MAX["chip"]:
                    say("a chip with too many words", c.get("label"))
        if t in ("boxes", "peek"):
            if t == "boxes" and len(p.get("items") or []) > 2:
                say("more than two boxes in a row", len(p["items"]))
            for b in [x for it in p.get("items") or [] for x in (it.get("pages") or [it])]:
                if nwords(b.get("label")) > MAX["box_label"] or nwords(b.get("caption")) > MAX["box_caption"]:
                    say("a box with too many words", f"{b.get('label')} / {b.get('caption')}")
        if t == "ba":
            if len(p.get("rows") or []) > MAX["ba_rows"]:
                say("more than four before-and-after rows", len(p["rows"]))
            for r in p.get("rows") or []:
                if nwords(r.get("label")) > MAX["ba_label"] or max(nwords(r.get("before")), nwords(r.get("after"))) > MAX["ba_value"]:
                    say("a before-and-after row with too many words", r.get("label"))
        if t == "line" and nwords(p.get("text")) > MAX["page_line"]:
            say("a page's one line is too long", p.get("text"))
    if over and words_shown(payload) > MAX.get(name + "_words", 10 ** 6):
        say(f"{words_shown(payload)} words on the screen, over the budget of {MAX[name + '_words']}")
    if payload.get("kind") == "page":
        if not (payload.get("pinned") or {}).get("ask"):
            say("a page with no main button (rule 6)", payload.get("title"))
    if _depth < 3:
        for pg in pages_in(parts):
            out += problems(f"{name} › {pg.get('title') or 'page'}", pg, _depth + 1)
    return out



# 16 Nov 2026 (audit repair 7, G-74): Activity sent the phone 468 KB (crypto) and more for India, 96% of it the full sheet behind each row.
# The rows of the newest days keep their sheets; an older row opens its sheet by name ("activity:<key>"), built when it is tapped.
LAZY_AFTER_DAYS = 2


def row_key(day: str, r: dict, i: int = 0) -> str:
    """Its outside check: many rows of a day share a title ('Rules', 'Self-check'), so the key carries the row's place in its day and its
    words. An older day's rows do not move; a row that did opens nothing rather than another row's sheet."""
    import hashlib

    return hashlib.sha1(f"{day}|{i}|{r.get('title')}|{r.get('sub')}|{r.get('tag')}".encode()).hexdigest()[:12]


def lazy_days(days: dict, keep: int = LAZY_AFTER_DAYS) -> dict:
    """The day groups with each older row's inline sheet swapped for a link to it (a copy; the caller's rows are not changed)."""
    out = {}
    for i, (d, rows) in enumerate(days.items()):
        if i < keep:
            out[d] = rows
            continue
        out[d] = [({**r, "to": place("activity:" + row_key(d, r, i))} if isinstance(r.get("to"), dict) and "page" in r["to"] else r)
                  for i, r in enumerate(rows)]
    return out


def find_sheet(days: dict, key: str) -> dict:
    """The sheet behind an Activity row, by its key; KeyError when it has gone (the row aged out of the three weeks)."""
    for d, rows in days.items():
        for i, r in enumerate(rows):
            if row_key(d, r, i) == key and isinstance(r.get("to"), dict) and "page" in r["to"]:
                return r["to"]["page"]
    raise KeyError("activity:" + key)
