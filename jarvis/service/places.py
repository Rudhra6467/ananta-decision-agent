"""Crypto's places for the redesign (Madhav, 10 Nov 2026: "yes for all your recommendations. lets complete it and test it as planned").

Five places replace the five tabs that mixed levels: Home, Markets, Ask (unchanged), Activity, More. Each place, and each page one tap
under it, is a short list of parts written here in plain words (jarvis/placekit.py has the parts and the eight rules). Everything is
read from what the surfaces already read (jarvis/service/surfaces.py): the $500 book, the dial, the setups scan, the nightly note, the
change book and the one open list. Nothing is lost: the old first-layer cards are now pages one tap down, in the same words.
Read-only. Nothing here trades, writes a rule or changes the book."""
from __future__ import annotations

import datetime as dt
import json
import re

from jarvis import placekit as K
from jarvis.service import surfaces as S

NAMES = {**S.COIN_NAME, "ADA": "Cardano", "DOGE": "Dogecoin", "AVAX": "Avalanche", "BCH": "Bitcoin Cash", "LINK": "Chainlink", "LTC": "Litecoin", "XRP": "XRP"}
AREA = {"app": "The app", "approvals": "Your decision", "ask": "Ask", "briefings": "Briefings", "crypto_books": "The book", "crypto_dial": "The dial",
        "data": "Data", "jobs": "Night jobs", "managed_book": "The managed book", "notes_and_flags": "Notes and the list", "options": "Options",
        "other": "A change", "people": "People", "reconstruction": "The evidence", "research": "Research", "rules": "Rules", "safety": "Safety",
        "self_knowledge": "Self-check", "signin": "Sign-in", "stocks": "Stocks", "today_screen": "Screens", "voice": "Voice", "watchdog": "The watchdog"}
STATUS = {"decided": "Your yes", "live": "Live", "built": "Built", "parked": "Parked", "reverted": "Undone"}
DAYS_BACK = 21


def _name(c) -> str:
    return NAMES.get(str(c), str(c))


def _day(t) -> str:
    """The Toronto day of a moment. 12 Nov 2026 (audit repair 3, G-28): a fill at 00:06 UTC on 6 Nov was 'Fri 6 Nov' on Activity; it was
    Thursday evening in Toronto, where Madhav lives."""
    return dt.datetime.fromtimestamp(float(t), S.TOR).strftime("%Y-%m-%d")


def _sold_day(cl: dict, fills: list[dict], side: str = "SELL") -> str:
    """A closed trade's Toronto day (its sale's, or with side BUY its buy's): the fill's own time when the fills have it; else the UTC day
    of the step, which ran just after the 00:00 UTC close, so the evening before in Toronto."""
    out = str(cl.get("out" if side == "SELL" else "in") or "")
    t = next((f["t"] for f in reversed(fills) if f["side"] == side and f["coin"] == cl.get("coin") and _utc_day(f["t"]) == out), None)
    if t is not None:
        return _day(t)
    try:
        return (dt.date.fromisoformat(out[:10]) - dt.timedelta(days=1)).isoformat()
    except ValueError:
        return out


def _utc_day(t) -> str:
    return dt.datetime.fromtimestamp(float(t), S.UTC).strftime("%Y-%m-%d")


def _ctx(j) -> dict:
    """One read of everything the places share."""
    from jarvis.service import discipline, feed, health, openlist
    now = dt.datetime.now(S.TOR)
    b, dial = S._book(j), S._dial(j)
    return {"now": now, "b": b, "dial": dial, "pos": S._positions(b), "brake": S._brake(b, now), "open": (dial.get("dial") or 0) > 0,
            "closes": S._safe(feed.last_closes, j, default={}) or {}, "health": S._safe(health.status, j, default={}) or {},
            "plan": S._safe(discipline.plan_line, j, default={}) or {}, "list": S._safe(openlist.collect, j, default={}) or {}}


# ------------------------------------------------------------------------------------------------ what waits for Madhav (the open list)
def _rest(line, title: str) -> str:
    """An open-list line without the title the sheet already shows."""
    s = str(line or "").strip()
    if title and s.lower().startswith(title.lower().rstrip("…")):
        r = s[len(title.rstrip("…")):].lstrip(" :.,")
        return (r[:1].upper() + r[1:]) if r else s
    return s


KIND_WORDS = {"YOU": ("Needs you", "Waiting for your yes"), "WORK": ("Work to do", "Ananta's work to do"),
              "DATE": ("Waiting for a date", "Waiting for its date"), "PARKED": ("Parked", "Parked on purpose")}


def _board(j, num) -> dict:
    from jarvis.service import requests_log
    try:
        return requests_log.get(j, f"request {int(num)}") or {}
    except Exception:  # noqa: BLE001
        return {}


def item_sheet_parts(it: dict, row: dict | None = None, today=None) -> dict:
    """11 Nov 2026 (Madhav, 07:51, with the Usage sheet as the example): where an open-list item stands, said plainly, as a status line and
    small cards: how long it has been open, when it comes back (a dated one), its latest step, and a progress bar when its note says
    "N of M"."""
    import datetime as dt
    from jarvis.service import openlist
    row = row or {}
    kind = str(it.get("kind") or row.get("waits") or "WORK").upper()
    short, long_ = KIND_WORDS.get(kind, ("Open", "Open"))
    d0 = today or dt.date.today()
    try:
        since = dt.date.fromisoformat(str(it.get("since") or "")[:10])
    except ValueError:
        since = None
    days = (d0 - since).days if since else None
    cards = []
    if since:
        cards.append({"label": "Open since", "value": S._dw(since), "sub": ("today" if days == 0 else "1 day" if days == 1 else f"{days} days")})
    due = it.get("due") or row.get("due")
    if kind == "DATE" and due:
        try:
            dd = dt.date.fromisoformat(str(due)[:10])
            left = (dd - d0).days
            cards.append({"label": "Comes back", "value": S._dw(dd), "sub": "today" if left <= 0 else ("tomorrow" if left == 1 else f"in {left} days")})
        except ValueError:
            pass
    note = re.sub(r"^(First answer[^:]*:|Morning review[^:]*:|Advice:)\s*", "", str(row.get("note") or ""), flags=re.I).strip()
    note = re.sub(r"\s*\((?:[0-9a-f]{7,40}|commit [0-9a-f]{7,40})\)", "", note)          # a commit's code is for the record, not the sheet
    hand = openlist.held_of(row)                          # 23 Dec 2026 (flag 555): which chat has the job, so he sees it when he is about to ask another
    if hand:
        cards.append({"label": "In hand", "value": hand["who"], "sub": "since " + openlist._when(hand.get("since") or 0).split(",")[0]})
    note = re.sub(r"^In hand:[^|]*?\.\s+", "", note)          # the old way to say it, in the note
    note = note.split(" | ")[0].strip()                                                     # the newest step comes first; older ones are history
    if "Proposal:" in note:                                                                  # a review's first answer is a label; the proposal says what happens
        note = note.split("Proposal:", 1)[1].strip()
    note = openlist.to_you(note)
    when = re.match(r"^(\d{1,2} (?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec))\s*[:,]\s*", note)
    if when:
        note = note[when.end():]
    m = re.search(r"\b(\d+) of (\d+) (?:parts?|steps?)\b", note)
    step = S._sentences(note)[0] if note else ""
    if step:
        card = {"label": "Latest", "value": K.clip(step[:1].upper() + step[1:], 40, 240), "sub": when.group(1) if when else None}
        if m and int(m.group(2)) > 0:
            card["progress"] = [int(m.group(1)), int(m.group(2))]
        cards.append({k: v for k, v in card.items() if v is not None})
    scen = str(it.get("scenario") or openlist.scenario_of(kind, bool(it.get("built"))))
    status = {"DECIDE": "Ananta needs your answer. Nothing changes until you give it.",
              "BUILDING": ("You asked for this one first. Ananta is working on it and you don't need to act." if it.get("first")
                           else "Ananta is working on this. You don't need to act."),
              "CHECK": "Ananta says this is done. Look it over, then close it or send it back.",
              "DATE": (f"Nothing to do until {S._dw(due)}. That day Ananta checks it." if due
                       else "Waiting for evidence, not for a date. Ananta checks it when the data is in."),
              "PARKED": "Parked on purpose. Nothing happens until you bring it back."}.get(scen, "")
    return {"label": short, "status": status, "cards": cards}


_SOURCE_LABEL = re.compile(r"^From the [^:()]{3,50}(?:\s*\([^)]*\))?:\s*")


def _plain_title(line: str) -> tuple[str, str]:
    """A sheet's title from an item's line, and the title as the line begins (to cut it from the text; empty when the whole line should show):
    a clause, never a cut-off fragment. A label naming where the item came from ("From the builder's register (R-217): ...") is not a title.
    The first clause up to a colon or full stop; a long bracket in it is left out of the title (then the whole line shows); else the first
    nine words (and the whole line shows)."""
    s = _SOURCE_LABEL.sub("", re.sub(r"\s+", " ", str(line or "")).strip())
    first = re.split(r"(?<=[a-z0-9)\"'])[.;]\s+|:\s+|\s+[—–]\s+", s, maxsplit=1)[0].strip() or s
    raw = first
    if len(first) > 56:
        short = re.sub(r"\s*\([^)]*\)?", "", first).strip()
        if short and short != first:
            first, raw = short, ""
    if len(first) > 80 or len(first.split()) > 14:
        first = " ".join(first.split()[:9]).rstrip(",;:(")
        raw = ""
    first = first.rstrip(". ")
    return (first[:1].upper() + first[1:]) if first else "An open item", raw


def _norm(x: str) -> str:
    return re.sub(r"[^a-z0-9 ]+", "", str(x or "").lower()).strip()


def _item_sheet(j, it: dict, icon: str, today=None) -> dict:
    from jarvis.service import openlist
    line = openlist.to_you(it.get("line") or "")
    t, raw = _plain_title(line)
    if _SOURCE_LABEL.match(line):                       # the label stays in the text; the title came from what follows it
        raw = ""
    num = it.get("num")
    row = _board(j, num) if num and str(num).isdigit() else {}
    parts = item_sheet_parts(it, row, today)
    adv = openlist.to_you(it.get("advice") or "")
    latest = next((c.get("value") for c in parts["cards"] if c.get("label") == "Latest"), "")
    if adv and latest and (_norm(adv) in _norm(latest) or _norm(latest) in _norm(adv)):        # the advice said it twice (14 Nov, flags 97 and 124)
        adv = ""
    scen = str(it.get("scenario") or openlist.scenario_of(str(it.get("kind")), bool(it.get("built"))))
    answers = None
    key = None
    if str(it.get("kind")) != "YOU" and num and str(num).isdigit() and it.get("source") == "board":
        key = f"item:{int(num)}"
        answers = openlist.item_answers(today, after=it.get("due") if str(it.get("kind")) == "DATE" else None, scenario=scen)
    full = openlist.to_you(" ".join(str(row.get("line") or "").split()) or openlist.plain(row.get("text") or it.get("line") or "", 420))   # the sheet has room for all of it
    show = (_rest(full, raw) if raw else full) or full
    check = scen == "CHECK"
    return K.sheet(t, show, advice=(adv[:1].upper() + adv[1:]) if adv else None, icon=icon,
                   primary={"label": "Ask Ananta to show me" if check else "Ask Ananta about it",
                            "to": K.ask(f"Show me what was done for {it.get('id')} on the open list, and how I can check it." if check
                                        else f"Tell me about {it.get('id')} on the open list."),
                            "explain": ("Opens Ask so Ananta can show you what was built and how to check it." if check
                                        else "Opens Ask with this item, so you can ask what it is, where it stands and what happens next.")},
                   key=key, answers=answers, status=parts["status"], label=f"{parts['label']} · {it.get('id')}", cards=parts["cards"])


def _draft_rows(quiet: set) -> list[dict]:
    """One row and one sheet per India research draft (14 Nov 2026, Madhav: the bundle's sheet had a title cut mid-word, a text that began
    mid-sentence, said nothing of what the draft was, and offered no yes or skip). Each says what Ananta noticed and takes his answer."""
    from jarvis.india import views as india_views
    from jarvis.service import openlist

    out = []
    for d in (S._safe(india_views.drafts, default={}) or {}).get("drafts") or []:
        key = f"draft:{d['key']}"
        if key in quiet:
            continue
        w = india_views.draft_plain(d)
        out.append(K.row(w["title"], f"Research idea · {S._dw(d.get('day'))}" if d.get("day") else "Research idea", right="Your yes", icon="you", tint="bronze", tag="you",
                         to=K.sheet(w["title"], w["noticed"], advice=None, icon="you",
                                    primary={"label": "Ask Ananta about it", "to": K.ask(f"About the research draft '{w['title']}': {w['noticed']} What would the study test, and what happens after my yes or my skip?"),
                                             "explain": "Opens Ask with this draft, so you can ask what the study would test before you answer."},
                                    key=key, answers=openlist.answer_rows(key), status="It waits for your yes or skip. Nothing trades from it either way.",
                                    label="Needs you · a research idea")))
    return out


def _sheet_title(line: str, short: str) -> tuple[str, str]:
    """A sheet's title and text from an open-list line: a title never cut mid-word (the row's own short name may be), and the whole line
    under it when the title was a cut of it (14 Nov 2026)."""
    s = re.sub(r"\s+", " ", str(line or "")).strip()
    if not short.endswith("…"):
        return short, _rest(s, short)
    first = re.split(r"(?<=[a-z0-9)])[.:;]\s+|\s+\(", s)[0].strip()
    if 3 <= len(first.split()) <= 9 and len(first) <= 60:
        return first, s
    return "A question for you", s


def own_step(it: dict) -> bool:
    """Is this his own step (Done), or a question for him (Yes, No)? Only its plain line says so ("your step"). 20 Dec 2026: the word
    "steps" anywhere in the advice also counted, so a question about the live day's steps (flag 511) offered Done and no Yes; he tapped it,
    and the item closed with nothing corrected."""
    return bool(re.search(r"\byour (?:own )?step\b", str(it.get("line") or ""), re.I))


def you_rows(col: dict, market: str = "crypto") -> list[dict]:
    """The open list's "needs your yes" as rows; a tap opens a bottom sheet with the whole line, the advice and his answers (Yes, No, Not
    now, Postpone: 11 and 14 Nov 2026). What he cleared from his notifications is left out here (the bell, Home, Notices) and stays on the
    open list page. India's research drafts come one row each (_draft_rows)."""
    from jarvis.service import openlist

    quiet = set(col.get("quiet") or [])
    out = []
    for it in col.get("you") or []:
        if it.get("market") not in (market, "both", None) or it.get("key") in quiet:
            continue
        if it.get("key") == "india:drafts":
            out += _draft_rows(quiet)
            continue
        t, sub = K.title_sub(it.get("line") or "")
        adv = str(it.get("advice") or "")
        step = own_step(it)
        ans = openlist.answer_rows(it.get("key"), step, it.get("on_yes"))
        parts = item_sheet_parts(it)
        st, text = _sheet_title(it.get("line") or "", t)
        own_place = str(it.get("key") or "").split(":", 1)[0] not in ("ask", "needs")
        out.append(K.row(t, sub, right="Your step" if step else "Your yes", icon="you", tint="bronze", tag="you",
                         to=K.sheet(st, text, advice=(adv[:1].upper() + adv[1:]) if adv else None, icon="you",
                                    primary={"label": "Ask Ananta about it", "to": K.ask(f"About {it.get('id')}: {t}. What do I need to do, and what happens after?"),
                                             "explain": "Opens Ask with this, so you can ask what it means and what happens after each answer."},
                                    key=it.get("key"), answers=ans,
                                    status=("It waits for your answer. This one is answered by telling Ananta; you can put it off here." if own_place else parts["status"]),
                                    label=f"{'Your step' if step else 'Needs you'} · {K.clip(str(it.get('id')), 5, 30)}",
                                    cards=parts["cards"])))
    return out


def openlist_page(j, c: dict | None = None, market: str = "crypto") -> dict:
    from jarvis.service import openlist
    col = (c or {}).get("list") or S._safe(openlist.collect, j, default={}) or {}
    you = you_rows({**col, "quiet": []}, market)

    def sec(title, key, right):
        items = [x for x in col.get(key) or [] if x.get("market") in (market, "both", None)]
        rs = []
        for it in items[:40]:
            t, sub = K.title_sub(_SOURCE_LABEL.sub("", openlist.to_you(it.get("line") or "")))
            if key == "you":                       # his answers live in the Needs-you rows' sheets
                rs.append(next((r for r in you if r.get("title") == t), None) or K.row(t, sub, right=str(it.get("id") or ""), icon=right))
                continue
            rs.append(K.row(t, sub, right=(S._dm(it["due"]) if it.get("due") else "On evidence" if key == "dated" else "First" if it.get("first") else "Built" if it.get("built") else str(it.get("id") or "")), icon=right,
                            to=_item_sheet(j, it, right)))
        return K.rows(title, rs, count=len(items)) if rs else None
    # 10 Dec 2026 (Madhav's screenshot: More's tile said "0 need you", this page "1 need you"): the counts are this market's, as the rows
    # below and the tile (needs, per market) are; the other market's item was counted here too
    mine = lambda key: sum(1 for x in col.get(key) or [] if x.get("market") in (market, "both", None))  # noqa: E731
    parts = [K.hero("The open list", f"{mine('you')} need you", since=f"{mine('work')} to do · {mine('dated')} wait for a date · {mine('parked')} parked"),
             sec("Needs you", "you", "you"), sec("Work to do", "work", "tool"), sec("Waiting for a date", "dated", "clock"), sec("Parked on purpose", "parked", "pause"),
             K.trust("This is the only place that says what is open. Something not on it is done or dropped.")]
    return K.page("The open list", parts, ask_q="What is on the open list today, and what needs me first?")


# ------------------------------------------------------------------------------------------------ the information page: why buying is on or off
def why(j, c: dict | None = None) -> dict:
    c = c or _ctx(j)
    dial, now, is_open = c["dial"], c["now"], c["open"]
    pts = S._dial_points(dial, c["closes"], now)
    n = S._dial_numbers(dial)
    items = [{"text": p, "tone": ("bad" if " below its" in p else "good" if " above its" in p else None)} for p in pts[:4]]
    under = [k for k in ("50", "200") if n.get("side" + k) == "below"]
    one = (f"Bitcoin closed under its {' and '.join(u + '-day' + (' exponential' if u == '50' else '') for u in under)} average{'s' if len(under) > 1 else ''}, so cash is the position."
           if not is_open and under else "Bitcoin closed above both its averages, so buying is allowed." if is_open else "Buying is off: cash is the position.")
    ch = S._safe(S.coin_chart, j, "BTC", default={}) or {}
    cc = ch.get("chart") or {}
    lines = [{"values": K.thin((cc.get("sma200") or [])[-60:], 12), "style": "dot", "color": "dim"},
             {"values": K.thin((cc.get("sma50") or [])[-60:], 20), "style": "dash", "color": "dim"},
             {"values": K.thin((cc.get("closes") or [])[-60:], 60), "style": "main", "color": "ink"}]
    parts = [K.chart(lines, legend=[{"label": "Bitcoin", "style": "main"}, {"label": "50-day exponential", "style": "dash"}, {"label": "200-day", "style": "dot"}],
                     label="Bitcoin's daily closes for 60 days with its 50-day exponential and 200-day averages") if cc.get("closes") else None,
             K.pill("Buying is on" if is_open else "Buying is off", icon="play" if is_open else "pause", tone="good" if is_open else None),
             K.heading("Why Ananta may buy" if is_open else "Why Ananta is not buying"),
             K.line(one), K.points(items),
             K.points([c["brake"][:1].upper() + c["brake"][1:]], title="Also") if c.get("brake") else None,
             K.trust(f"Checked again at the daily close, {S._next_close_words(now)}. Prices are in US dollars.")]
    state = "open" if is_open else "closed"
    return K.page("The dial", parts, bar_kind="close",
                  ask_q=f"Explain the dial in detail: what it reads, why it is {state} today, how close Bitcoin is to changing it, and what the $500 book does in each state.",
                  second={"label": "What would close it?" if is_open else "What would reopen it?",
                          "ask": "What exactly would close the dial, and how close is Bitcoin to it?" if is_open else "What exactly would reopen the dial, and how close is Bitcoin to it?"})


def coin_page(j, coin: str) -> dict:
    """Ethereum or Solana from Markets: the chart and the last close in a few lines (Bitcoin opens the dial's page)."""
    ch = S._safe(S.coin_chart, j, coin, default={}) or {}
    cc = ch.get("chart") or {}
    name = _name(coin)
    closes = cc.get("closes") or []
    last = closes[-1] if closes else None
    d1 = 100 * (closes[-1] / closes[-2] - 1) if len(closes) > 1 and closes[-2] else None
    pts = [S._plain(x) for x in S._sentences(ch.get("words") or "")][:4]
    # 12 Nov 2026 (the keen audit, G-29): one tap from Home's box (the live price, its move since the 7 pm close) this page led with the
    # last close and that day's move in red (-2.1% "at the 10 Nov close") while the price was up. It now leads with Home's own figure
    # (surfaces._coin_pages: one place) and says the last close on a line of its own.
    live = next((p for p in (S._safe(S._coin_pages, j, S._safe(S._dial, j, default={}) or {}, dt.datetime.now(S.TOR), default=[]) or [])
                 if p.get("coin") == coin and str(p.get("sub2") or "").startswith("Live")), None)
    close_words = (f"The {ch.get('as_of')}: ${last:,.2f}" if isinstance(last, (int, float)) and last < 1000 else
                   f"The {ch.get('as_of')}: ${last:,.0f}" if isinstance(last, (int, float)) else "") + (f", {S._pct(d1)} on that day." if d1 is not None else ".")
    if live:
        chg, _, since = str(live.get("sub") or "").partition(" ")
        hero = K.hero(name, live["value"], change=chg if chg[:1] in "+−-" else None, tone=live.get("tone"), since=" · ".join(x for x in (since, live.get("sub2")) if x))
    else:
        hero = K.hero(name, f"${last:,.2f}" if isinstance(last, (int, float)) and last < 1000 else f"${last:,.0f}" if isinstance(last, (int, float)) else "—",
                      change=S._pct(d1) if d1 is not None else None, tone=S._tone(d1), since=f"at the {ch.get('as_of')}" if ch.get("as_of") else None)
    parts = [hero, K.line(close_words) if live and ch.get("as_of") and isinstance(last, (int, float)) else None,
             K.pricechart(coin, name),
             K.heading("What it says"), K.points(pts) if pts else K.line("No daily closes on file for this coin yet."),
             K.trust(str(ch.get("note") or "Daily closes in US dollars."))]
    return K.page(name, parts, bar_kind="close", ask_q=f"How is {name} doing, and does Ananta have a setup on it?",
                  second={"label": "Why is buying off?" if coin == "BTC" else "Bitcoin's chart", "to": K.place("why") if coin == "BTC" else K.place("coin:BTC")})


# ------------------------------------------------------------------------------------------------ trades: rows and receipts
def _fills(j) -> list[dict]:
    try:
        rows = j.db.execute("SELECT t, coin, side, sleeve, qty, px, fee, why FROM book500_fills ORDER BY t").fetchall()
    except Exception:  # noqa: BLE001
        return []
    return [dict(zip(("t", "coin", "side", "sleeve", "qty", "px", "fee", "why"), tuple(r))) for r in rows]


def _buy_why(f: dict) -> str:
    w = str(f.get("why") or "")
    if str(f.get("sleeve") or "").upper() == "CORE" or w.startswith("core"):
        return "First buy of the core" if "tranche 1" in w else "The dial opened" if w == "dial open" else "A buy for the core"
    if "RSI" in w or "short dip" in S._plain(w):
        return "A short dip in an uptrend"
    return K.clip(S._tidy(S._why(w)), 6, 40)


def _sell_why(why) -> str:
    w = S._why(why)
    if re.match(r"^\d+ days$", w):
        return f"Held {w}"
    if "RSI" in w:
        return "Its exit rule fired"
    if w.startswith("a daily close under its own 50-day"):
        return "Closed under its own 50-day average"
    return K.clip(S._tidy(w), 7, 40)


def receipt(cl: dict, fills: list[dict]) -> dict:
    coin, name = cl.get("coin"), _name(cl.get("coin"))
    buys = [f for f in fills if f["coin"] == coin and f["side"] == "BUY" and _utc_day(f["t"]) == cl.get("in")]     # the book's days are UTC
    sells = [f for f in fills if f["coin"] == coin and f["side"] == "SELL" and _utc_day(f["t"]) == cl.get("out")]
    if cl.get("sleeve"):
        buys = [f for f in buys if str(f.get("sleeve")) == str(cl["sleeve"])] or buys
        sells = [f for f in sells if str(f.get("sleeve")) == str(cl["sleeve"])] or sells
    amt = lambda fs: sum((f.get("qty") or 0) * (f.get("px") or 0) for f in fs)   # noqa: E731
    pnl, pct = cl.get("pnl_cad"), cl.get("pct")
    tone = S._tone(pnl)
    # 12 Nov 2026 (the outside check of audit repair 3, G-28): the page named the sale by its UTC day while Activity said the Toronto evening
    bday, sday = _sold_day(cl, fills, "BUY"), _sold_day(cl, fills)
    g1 = []
    if buys:
        g1.append(K.kvrow("Bought", S._cad(amt(buys)), k_sub=S._dw(bday), v_sub=f"at {S._cad(buys[-1]['px'])}"))
    else:
        g1.append(K.kvrow("Bought", S._dw(bday)))
    if sells:
        g1.append(K.kvrow("Sold", S._cad(amt(sells)), k_sub=S._dw(sday), v_sub=f"at {S._cad(sells[-1]['px'])}"))
    else:
        g1.append(K.kvrow("Sold", S._dw(sday)))
    if buys and sells:
        g1.append(K.kvrow("Fees", S._cad(sum((f.get("fee") or 0) for f in buys + sells))))
    g1.append(K.kvrow("Result", S._cad(pnl), tone=tone, bold=True))
    g2 = [K.kvrow("Amount", f"{sum(f.get('qty') or 0 for f in buys):.8f}".rstrip("0").rstrip(".") + f" {coin}") if buys else None,
          K.kvrow("Why bought", _buy_why(buys[-1])) if buys else None,
          K.kvrow("Why sold", _sell_why(cl.get("why")))]
    parts = [K.hero(f"Sold {name} · {S._dw(sday)}", S._cad(pnl), change=(S._pct(pct, 2) if isinstance(pct, (int, float)) else None), tone=tone, since="on paper"),
             K.kv(g1), K.kv(g2),
             K.points([f"Ananta bought {name} because: {_buy_why(buys[-1]).lower()}." if buys else f"Ananta bought {name} on {S._dw(bday)}.",
                       f"It sold because: {_sell_why(cl.get('why')).lower()}.",
                       f"Result: {S._cad(pnl)} after fees, on paper." if isinstance(pnl, (int, float)) else "The result is not known yet."], title="What happened"),
             K.points(["One trade changes no rule. The book is judged over its whole evidence window."], title="What happens next"),
             K.rows("What you can do", [
                 K.row("Why this trade?", "What Ananta saw then", icon="ask", to=K.ask(f"In plain words, why did the $500 book buy {name}, and why did it sell it on {S._dw(sday)}?")),
                 K.row("What did it teach?", "The lesson, if any", icon="note", to=K.ask(f"What did the {name} trade closed on {S._dw(sday)} teach, and does it change anything?")),
                 K.row("Flag this trade", "Tell Ananta what looks wrong", icon="flag", to=K.ask(f"I want to flag a problem with the {name} trade closed on {S._dw(sday)}. Ask me what looks wrong before you file it.")),
                 K.row("Why did the dial close?", "What closed it", icon="info", to=K.place("why")) if S._why(cl.get("why")) == "the dial closed" else None]),
             K.trust("Paper only, at real NDAX prices.")]
    return K.page("Trade", parts, ask_q=f"Tell me about the {name} trade the $500 book closed on {S._dw(sday)}: why it was bought, why it was sold, and what it taught.")


def trade_rows(j, c: dict) -> list[tuple]:
    """(day, order, row) for every sale (with its receipt) and every buy of the $500 book."""
    fills = _fills(j)
    out = []
    for cl in c["b"].get("closed") or []:
        pnl = cl.get("pnl_cad")
        out.append((_sold_day(cl, fills), 2, K.row(f"Sold {_name(cl.get('coin'))}", _sell_why(cl.get("why")), right=S._cad(pnl), right_tone=S._tone(pnl), icon="down",
                                                tag="trade", to=K.to_page(receipt(cl, fills)))))
    for f in fills:
        if f["side"] == "BUY":
            out.append((_day(f["t"]), 3, K.row(f"Bought {_name(f['coin'])}", _buy_why(f), right=S._cad((f.get("qty") or 0) * (f.get("px") or 0)), icon="up", tag="trade")))
    return out


# ------------------------------------------------------------------------------------------------ changes and notes
KEEP_CAPS = {"NDAX", "NIFTY", "BTC", "ETH", "SOL", "NSE", "TCS", "LICI", "IRFC", "JIOFIN"}


def _calm(s: str) -> str:
    """A line from the change book as a screen shows it: a word in capitals is said in small letters, a file name is left out."""
    s = re.sub(r"\b[A-Z][A-Z_]{4,}\b", lambda m: m.group(0) if m.group(0) in KEEP_CAPS else m.group(0).lower().replace("_", " "), str(s or ""))
    s = re.sub(r"\(?\b[\w./-]+\.(py|tsx|ts|json|jsonl|md)\b\)?", "", s)
    return re.sub(r"\s{2,}", " ", s).strip()


LEAD = re.compile(r"^(Decided( on Madhav's yes( to)?)?|Fixed|Repaired|Corrected|A fix)\s*[:,]?\s*", re.I)
MONTHS = r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)"


def _in_short(ch: dict, words: str) -> list[str]:
    """The change in one to three short sentences: the line's own plain words when it has them, else its first two sentences."""
    pl = ch.get("plain")
    pl = [pl] if isinstance(pl, str) else [str(x) for x in (pl or []) if str(x).strip()]
    if pl:
        return pl[:3]
    ss = S._sentences(words)
    if not ss:
        return [words] if words else []
    first = LEAD.sub("", ss[0]).strip() or ss[0]
    return [first[:1].upper() + first[1:]] + ss[1:2]


def _why_points(why: str) -> list[str]:
    """The change book's why as the page says it (11 Nov 2026): his own words first, quoted, with the day he said them; then the rest in
    short points. Register and board numbers are left to the full record."""
    why, out = str(why or "").strip(), []
    m = re.match(r'\s*Madhav[^"]{0,40}?(\d{1,2} ' + MONTHS + r')[^"]*?:\s*(?:"([^"]{3,400})"|\'(.{3,400}?)\'(?=[\s.,;)]|$))\s*(.*)$', why, re.S)
    if m:
        said, why = f"You said on {m.group(1)}: \u201c{(m.group(2) or m.group(3)).strip().rstrip('.')}\u201d", m.group(4).lstrip(" .;,")
        pm = re.match(r"\(([^)]{3,160})\)\.?\s*(.*)$", why, re.S)
        if pm:
            said, why = f"{said} ({pm.group(1).strip()})", pm.group(2)
        out.append(said)
    else:                                                   # "Madhav, 2 Nov: yes", "Madhav, 1 Nov", "Madhav, 3 Nov: clarity over features"
        ss = S._sentences(why)
        m2 = re.match(r"\s*Madhav,?\s*(?:on\s+)?(\d{1,2} " + MONTHS + r")(?:\s+\d{1,2}:\d\d(?:\s+Toronto)?)?\s*(?::\s*(.+?))?\s*[.;]?\s*$", ss[0]) if ss else None
        if m2:
            said = (m2.group(2) or "").strip()
            out.append(f"Your yes on {m2.group(1)}." if said.lower().rstrip(".") == "yes" else
                       f"You said on {m2.group(1)}: {said}." if said else f"You asked for it on {m2.group(1)}.")
            why = " ".join(ss[1:])
    why = re.sub(r"\s*\b(?:Register|Open list board|Board)\s+[A-Z]?-?\d+[^.]*\.?", "", why)
    for s in S._sentences(why):
        for part in K.split_outside(r";\s+", s):
            part = _calm(part).strip(" .")
            if len(part.split()) >= 3:
                out.append(part[:1].upper() + part[1:] + ".")
    return out[:3]


def _split_top(text: str, sep: str = ";") -> list[str]:
    """Split at sep, but not inside brackets."""
    out, depth, cur = [], 0, ""
    for c in str(text or ""):
        depth += (c == "(") - (c == ")")
        if c == sep and depth <= 0:
            out.append(cur)
            cur = ""
        else:
            cur += c
    return [x.strip() for x in out + [cur] if x.strip()]


def _checked_points(text) -> list[str]:
    """How a change was checked, as points: a test file says what it checks (its brackets); a bare test file and a path on the Mac are
    left out of the words, and a change checked only by tests says so once."""
    out, tests = [], 0
    # 25 Dec 2026 (flag 533, found by 565's second Claude): "test_x.py (11): the trail file run with node (...)" read "A test: 11): the trail file ...", and
    # two files in one part read "A test: app) and (records": the first bracket is the one that closes, its number is a count, and each file is its own
    for part in [y for x in _split_top(text) for y in re.split(r"(?:,| and)\s+(?=tests/[\w/.*-]+\.py)", x)]:
        m = re.match(r"tests/[\w/.*-]+\.py\s*(?:\(((?:[^()]|\([^()]*\))*)\))?\s*(?::\s+(.+))?$", part, re.S)
        if m:
            said, n = (m.group(1) or "").strip(), 1
            k = re.match(r"(\d+)(?:\s+(?:new\s+)?(?:tests?|checks?))?(?:\s*[:,;]\s*|$)", said)
            if k:
                said, n = said[k.end():], int(k.group(1))
            tests += n
            x = _calm(re.sub(r"\s*\(?~/[^\s)]+\)?", "", "; ".join(y for y in (said, m.group(2)) if y))).strip(" .:,;")
            if len(x.split()) >= 3:
                out.append(f"{'A test' if n == 1 else f'{n} tests'}: {x}")
            continue
        part = re.sub(r"\s*\(?~/[^\s)]+\)?", "", part)
        part = _calm(part).strip(" .;,")
        while part.count(")") > part.count("(") and ")" in part:            # a bracket opened inside a file name that was left out
            i = part.rfind(")")
            part = (part[:i] + part[i + 1:]).strip(" .;,")
        if len(part.split()) >= 3:
            out.append(part[:1].upper() + part[1:])
    if tests and not any(re.match(r"(?:A|\d+) tests?: ", x) for x in out):
        out.insert(0, "A test of the change" if tests == 1 else f"{tests} tests of the change")
    return out[:4]


# 14 Nov 2026 (Madhav, with five screenshots: "what do you think of the language used ... what should we do to make it better and easy?").
# A change page read like the builder's notebook: "Why" held who checked it ("the keen outside audit ... G-01 (S1)", "C1 to C5", a pinned
# line's code name), his own yes quoted back, and sentences cut at a bracket. Now every page says, in this order: what changed, what was
# wrong before (the reason), who asked for it, what happens next, and what he can do. Codes and audit names stay in the full record.
JARGON = re.compile(r"\b[A-Z]{1,2}-?\d{1,3}\b|~/|\b[a-z0-9]+_[a-z0-9_]+\b|\.(?:py|md|json)\b|\bflag \d+|read model|\brepair \d|confirm check|"
                    r"outside (?:check|read|audit)|\bcommit\b|\bsha\b", re.I)
NEXT_WORDS = {"live": "It is live now. Nothing is needed from you.", "decided": "Decided. Ananta builds it next, and it shows here when it is live.",
              "built": "Built and tested, not switched on yet.", "parked": "Parked. Nothing happens until it is opened again.",
              "reverted": "Undone. Things work as they did before."}


def _before_points(ch: dict, words: str) -> list[str]:
    """What was wrong before the change, from the change's own words: the sentences between its headline and its "Now ...", told in the
    past, without any that carry a code, a file or a check's name. A line with no "Now ..." sentence has no before to tell."""
    ss = S._sentences(words)[1:]
    if not any(re.match(r"\s*Now\b", x) for x in ss):
        return []
    out = []
    for x in ss:
        if re.match(r"\s*Now\b", x):
            break
        if JARGON.search(x) or len(x.split()) > 45 or x.count("(") != x.count(")") or re.search(r"\bnow\b", x, re.I):
            continue
        if not re.search(r"\b(was|were|said|counted|read|held|came|ran|showed|had|did|sold|spent|left|rounds?|could)\b", x):
            continue
        x = _calm(x).strip().rstrip(".")
        out.append(x[:1].upper() + x[1:] + ".")
    return out[:2]


def _asked_points(why: str) -> list[str]:
    """Who asked for the change, in one or two plain lines: a review that found it, and his own word for it with its day."""
    why, out = str(why or ""), []
    if re.search(r"audit|outside (?:check|read)|confirm", why, re.I):
        out.append("Found in an outside review of Ananta's work.")
    m = re.search(r"Madhav[^\"“]{0,60}?(\d{1,2} " + MONTHS + r")", why)
    if m:
        q = re.search(r'Madhav[^"“]{0,90}["“]([^"”]{2,400})["”]', why)
        said = (q.group(1).strip().rstrip(".") if q else "")
        tail = re.search(r"Madhav,?\s*(?:on\s+)?\d{1,2} " + MONTHS + r"[^:\"“]{0,30}:\s*([^\"“.;]{4,120})", why) if not q else None
        if said and not re.match(r"(?i)yes\b", said) and len(said.split()) <= 24:
            out.append(f"You asked for it on {m.group(1)}: \u201c{said}\u201d")
        elif tail and not JARGON.search(tail.group(1)):
            out.append(f"You said on {m.group(1)}: {tail.group(1).strip()}.")
        else:
            out.append(f"You approved it on {m.group(1)}.")
    return out


def change_actions(what: str, day: str, full: dict | None = None) -> dict:
    """What he can do from a change's page (14 Nov 2026, Madhav: "why don't we have options on what to do with that")."""
    return K.rows("What you can do", [
        K.row("Ask why it was needed", "Ananta explains it in plain words", icon="ask", to=K.ask(f"In plain words, why was this change of {day} needed, and what does it change for me? {what}")),
        K.row("Flag a problem with it", "Tell Ananta what looks wrong", icon="flag",
              to=K.ask(f"I want to flag a problem with this change of {day}: {what} Ask me what looks wrong before you file it.")),
        K.row("See the full record", "Every detail, word for word", icon="list", to=K.to_page(full)) if full else None])


def change_page(ch: dict) -> dict:
    """One change, the way Madhav asked on 11 Nov 2026 (07:51, "simple language, simple points ... or any other structures") and again on
    14 Nov: what changed, before and after when a number or a screen changed, what was wrong before, who asked, what happens next, what he
    can do, and the full record one tap down."""
    words = _calm(S._plain(str(ch.get("words") or "")))
    title = str(ch.get("title") or AREA.get(ch.get("area"), "A change"))
    day = S._dw(ch.get("date"))
    ba = [K.barow(x.get("label"), x.get("before"), x.get("after")) for x in (ch.get("before_after") or []) if isinstance(x, dict)]
    short = _in_short(ch, words)
    before = _before_points(ch, words)
    asked = _asked_points(ch.get("why"))
    if not asked and not before:                           # an older line with a short why of its own keeps it, when it carries no code
        asked = [x for x in _why_points(ch.get("why")) if not JARGON.search(x)][:2]
    commits = [str(c) for c in ch.get("commits") or [] if c]
    full = K.page("The full record", [
        K.heading(title),
        K.points(S._sentences(words)),
        K.points(_checked_points(ch.get("checked")), title="How it was checked") if _checked_points(ch.get("checked")) else None,
        K.points([_calm(x) for x in S._sentences(str(ch.get("why") or ""))], title="Why, in full") if ch.get("why") else None,
        K.kv([K.kvrow("Day", day), K.kvrow("Market", {"india": "India", "crypto": "Crypto", "both": "Both"}.get(ch.get("market"), str(ch.get("market")))),
              K.kvrow("Status", STATUS.get(ch.get("status"), str(ch.get("status") or ""))), K.kvrow("Commits", ", ".join(commits)) if commits else None],
             title="The record"),
        K.trust("Word for word from the change book, the record Ananta reads about itself.")],
        ask_q=f"Tell me everything about this change of {day}: {K.clip(words, 16, 110)}")
    nxt = NEXT_WORDS.get(str(ch.get("status")), "") + " On paper only: no real money is involved."
    gist = short[0] if short else K.clip(words, 16, 110)
    return K.page(title, [K.pill(f"{STATUS.get(ch.get('status'), str(ch.get('status') or ''))} · {day}", icon="check"), K.heading(title),
                          K.points([{"text": x, "icon": "dot"} for x in short], title="What changed"),
                          K.ba(ba, title="Before and after") if ba else None,
                          K.points([{"text": x, "icon": "info"} for x in before], title="What was wrong before") if before else None,
                          K.points([{"text": x, "icon": "person" if x.startswith("You") else "info"} for x in asked],
                                   title="Who asked for it" if _asked_points(ch.get("why")) else "Why it was needed") if asked else None,      # a reason is not a person (533, 565)
                          K.points([{"text": nxt.strip(), "icon": "check"}], title="What happens next"),
                          change_actions(gist, day, full),
                          K.trust(f"From the change book · {day}")],
                  ask_q=f"Tell me about this change of {day}: {K.clip(words, 16, 110)}")


def change_rows(market: str, since: str) -> list[tuple]:
    from jarvis import selfknow
    out = []
    for i, ch in enumerate(selfknow.changes()):
        if str(ch.get("date") or "") < since or ch.get("market") not in (market, "both"):
            continue
        words = _calm(S._plain(str(ch.get("words") or "")))
        fix = bool(re.match(r"(?i)\s*(fixed|repaired|corrected|a fix)\b", words))
        title = str(ch.get("title") or AREA.get(ch.get("area"), "A change"))
        gist = _in_short(ch, words)[0] if ch.get("plain") else (LEAD.sub("", words).strip() or words)
        out.append((str(ch.get("date")), 1 - i / 100000.0, K.row(title, K.whole(gist[:1].upper() + gist[1:], 100), right="Fixed" if fix and ch.get("status") == "live" else STATUS.get(ch.get("status")),
                                                                icon="pencil" if fix else "check",
                                                                tag="fix" if fix else "change", to=K.to_page(change_page(ch)))))
    return out


def note_rows(j, c: dict) -> list[tuple]:
    from jarvis.service import nightcheck, officer
    out = []
    notes = S._safe(officer.latest, j, 7, default=[]) or []
    late = S._safe(S._repairs, j, default=[]) or []
    for i, n in enumerate(notes):
        text = re.sub(r"^(Good (morning|evening|afternoon),\s*)?[Ss]ir,\s*", "", str(n.get("note") or "")).strip()
        text = text[:1].upper() + text[1:]
        pts = [S._plain(x) for x in S._sentences(text)]
        b = c["b"]
        if i == 0 and isinstance(b.get("value_cad"), (int, float)) and [r for r in late if str(r.get("day") or "") >= str(n.get("day"))]:
            pts.insert(0, f"Corrected after this note was written: the account is {S._cad(b['value_cad'])} ({S._pct(b.get('return_pct'))}), not the figure in the note")
        ev = n.get("evening") or S._dw(n.get("day"))          # 12 Nov (G-28): the Toronto evening it was written on
        pg = K.page("Nightly note", [K.heading(f"Ananta's nightly note · {ev}"), K.points(pts), K.trust("Written by Ananta after the daily close, from the book's own facts.")],
                    ask_q=f"Walk me through your nightly note of {ev}.")
        out.append((_day(n["t"]) if n.get("t") else str(n.get("day")), 0, K.row("Nightly note", K.clip(next((x for x in pts if not x.startswith("Corrected")), ""), 7, 44),
                                               icon="note", tag="note", to=K.to_page(pg))))
    nt = S._safe(nightcheck.latest, default=None)
    if nt and nt.get("asked"):
        card = S._safe(S._night_test, default=None) or {}
        pg = K.page("Night test", [K.heading("Night test · Ananta asked and marked"), K.points(card.get("points") or []), K.trust(str(card.get("foot") or ""))],
                    ask_q="What did last night's test ask you, and what did you get wrong?")
        out.append((_day(nt["t"]) if nt.get("t") else str(nt.get("day")), 0.5, K.row("Night test", f"{nt.get('right')} of {nt.get('asked')} answers right", right=("All right" if not nt.get("wrong") else f"{len(nt['wrong'])} wrong"),
                                                  right_tone=None if not nt.get("wrong") else "warn", icon="moon", tag="note", to=K.to_page(pg))))
    return out


def _events(j, c: dict, market: str = "crypto") -> list[tuple]:
    since = (c["now"].date() - dt.timedelta(days=DAYS_BACK)).isoformat()
    ev = [e for e in (S._safe(trade_rows, j, c, default=[]) or []) if e[0] >= since]
    ev += S._safe(change_rows, market, since, default=[]) or []
    ev += [e for e in (S._safe(note_rows, j, c, default=[]) or []) if e[0] >= since]
    ev.sort(key=lambda e: (e[0], -e[1]), reverse=True)
    return ev


def activity(j, c: dict | None = None) -> dict:
    c = c or _ctx(j)
    ev = _events(j, c)
    you = you_rows(c["list"])
    parts = [K.chips([{"id": "all", "label": "All"}, {"id": "trade", "label": "Trades"}, {"id": "change", "label": "Changes"}, {"id": "note", "label": "Notes"},
                      {"id": "fix", "label": "Fixes"}, {"id": "you", "label": "For you", "count": len(you) or None}], sort=K.SORT_DATED, on="trade" if any(r.get("tag") == "trade" for _d, _o, r in ev) else None)]   # 14 Nov (Madhav): Recents ⌄; opens on Trades when there are any
    if you:
        parts.append(K.rows("Waiting for you", you, tags=["you"]))
    days = _activity_days(ev)
    for d, rows in K.lazy_days(days).items():                 # 16 Nov (G-74): an older row's sheet is fetched when it is tapped
        parts.append(K.rows(S._dw(d), rows))
    if not ev:
        parts.append(K.line("Nothing has happened in the last three weeks."))
    return K.surface("activity", "crypto", parts, bell=len(you), title="Activity")


def _activity_days(ev: list[tuple]) -> dict:
    days: dict[str, list] = {}
    for d, _o, r in ev:
        days.setdefault(d, []).append(r)
    return {d: days[d][:25] for d in list(days)[:14]}


def activity_sheet(j, key: str) -> dict:
    """The sheet behind an older Activity row (16 Nov 2026, G-74)."""
    c = _ctx(j)
    return K.find_sheet(_activity_days(_events(j, c)), key)


# ------------------------------------------------------------------------------------------------ Home
def _headline(c: dict) -> tuple[str, str]:
    h = S.headline(c["dial"], c["pos"], c["brake"])
    a, _, b2 = h.partition(": ")
    line = (a + (". " + b2[:1].upper() + b2[1:] if b2 else "")).rstrip(".") + "."
    if c["brake"]:
        sub = K.clip(c["brake"][:1].upper() + c["brake"][1:], 12, 80) + "."
    elif not c["open"]:
        sub = "The coins held stay until their own rules sell." if c["pos"] else "Buying is off until Bitcoin closes above both its averages."
    else:
        sub = "Buying is on: Bitcoin closed above both its averages."
    return line, sub


def home_notices(j, c: dict) -> list[dict]:
    """Home's Heads-up, each notice opening a sheet with its story and what he can do (14 Nov 2026, Madhav, the same as India's)."""
    from jarvis.service import nightcheck
    out = []
    day = c["now"].strftime("%Y-%m-%d")
    run = S._running(c["health"])
    if not run.get("ok"):
        nid = "run:" + day
        out.append(K.notice(nid, K.clip(run.get("words"), 10, 70), K.notice_sheet(
            K.clip(run.get("words"), 10, 70), f"{run.get('words')}. Ananta's own check found it; it says so here until it runs cleanly again.", nid,
            status=(str(run.get("checked") or "").capitalize() + ".") if run.get("checked") else None,
            actions=[K.act("status", "What runs, and when", K.place("proof"), "The clocks and checks behind Ananta, and when each runs.", icon="clock")],
            ask_q="Is everything running? What is down, since when, and what does it affect?")))
    gap = S.book_gap_checked(j, c["b"])                    # 12 Nov (G-43, audit repair 6): an error is said, never read as "no gap"
    if gap is None:
        nid = "gap:" + day
        out.append(K.notice(nid, "The book's holdings could not be checked just now", K.notice_sheet(
            "The book's holdings could not be checked just now", S.GAP_UNCHECKED + ".", nid,
            actions=[K.act("coins", "See the coins it holds", K.place("coins"), "Each coin, how much, and what it is worth.", icon="bars")],
            ask_q="Why could the book's holdings not be checked against its trades?")))
    under = S.gap_words(gap) if gap else None
    if under:
        nid = "gap:" + day
        out.append(K.notice(nid, "The book's trades and its coins do not agree", K.notice_sheet(
            "The book's trades and its coins do not agree", f"{under[:1].upper() + under[1:]}" if isinstance(under, str) else "The coins the book holds and the trades it made do not add up.", nid,
            actions=[K.act("coins", "See the coins it holds", K.place("coins"), "Each coin, how much, and what it is worth.", icon="bars")],
            ask_q="The book's trades and holdings do not agree. What is the difference, and does it matter?")))
    nt = S._safe(nightcheck.latest, default=None)
    if nt and nt.get("asked"):
        nid = "nt:" + str(nt.get("day"))
        wrong = len(nt.get("wrong") or [])
        out.append(K.notice(nid, f"Night test: {nt.get('right')} of {nt.get('asked')} answers right", K.notice_sheet(
            f"Night test: {nt.get('right')} of {nt.get('asked')} right",
            "Each night Ananta asks itself questions about its own book and checks the answers against the record. "
            + ("It got every one right." if not wrong else f"It got {wrong} wrong; each wrong answer is looked at the next day."), nid,
            actions=[K.act("activity", "See the test in Activity", K.tab("activity"), "The questions, the answers and what was wrong.", icon="moon")],
            ask_q="What did last night's test ask you, and what did you get wrong?")))
    else:
        nid = "nt:first"
        when = S._next_close_words(c["now"]).replace(" Toronto", "")
        out.append(K.notice(nid, f"Night test: first run tonight, after {when}", K.notice_sheet(
            "Night test: the first run is tonight", f"After {when} Toronto, Ananta asks itself questions about its own book and checks the answers against the record. "
            "The result shows here in the morning.", nid,
            actions=[K.act("proof", "See how Ananta is checked", K.place("proof"), "Every test Ananta runs on itself.", icon="exam")])))
    note = S._officer_note(j)
    late = [r for r in (S._safe(S._repairs, j, default=[]) or []) if note and str(r.get("day") or "") >= str(note["day"])]
    if late:
        nid = "fix:" + str(note["day"])
        out.append(K.notice(nid, "A figure in last night's note was corrected", K.notice_sheet(
            "A figure in last night's note was corrected", "A number in Ananta's nightly note was wrong when it was written and has been corrected. "
            "The note in Activity now says the right figure.", nid,
            actions=[K.act("activity", "See the corrected note", K.tab("activity"), "The note with the corrected figure beside it.", icon="note")],
            ask_q="Which figure in last night's note was corrected, and why was it wrong?")))
    fails = [x for x in (c["plan"].get("checks") or []) if x.get("state") == "FAIL"]
    if fails:
        nid = "chk:" + day
        out.append(K.notice(nid, f"{len(fails)} check{'s' if len(fails) != 1 else ''} fail{'' if len(fails) != 1 else 's'} tonight", K.notice_sheet(
            f"{len(fails)} check{'s' if len(fails) != 1 else ''} fail{'' if len(fails) != 1 else 's'} tonight",
            "Before the book can act, its own checks must pass. These fail tonight: " + "; ".join(K.clip(str(x.get("name") or x.get("words") or "a check"), 8, 60) for x in fails[:3]) + ".", nid,
            actions=[K.act("why", "Why Ananta waits", K.place("why"), "What the book is waiting for, check by check.", icon="list")],
            ask_q="Which of your checks fail today, and why?")))
    return out[:3]


def _coin_boxes(j, pages: list[dict]) -> list[dict]:
    """Home's first box: the three coins, each with its price now, its move since the daily close and its last 60 closes."""
    out = []
    for p in pages:
        chg, _, since = str(p.get("sub") or "").partition(" ")
        ok = chg[:1] in "+−-"
        cc = (S._safe(S.coin_chart, j, p.get("coin") or "BTC", default={}) or {}).get("chart") or {}
        out.append(K.box(p.get("label"), p.get("value") or "—", change=chg if ok else None, tone=p.get("tone"), since=since if ok else None,
                         caption=None if ok else K.clip(p.get("sub"), 4, 24), spark=K.thin((cc.get("closes") or [])[-60:], 30),
                         to=K.place("coin:" + str(p.get("coin") or "BTC"))))
    return out


def home(j) -> dict:
    c = _ctx(j)
    b, pos, now = c["b"], c["pos"], c["now"]
    value, ret = b.get("value_cad"), b.get("return_pct")
    start = S._start_cad()
    run = S._running(c["health"])
    line, sub = _headline(c)
    pages = S._coin_pages(j, c["dial"], now, c["closes"])
    coins = sum(p["value"] or 0 for p in pos)
    you = you_rows(c["list"])
    ev = _events(j, c)
    did, seen = [], set()
    for _d, _o, r in ev:                                  # the newest note, change and trade: one of each kind
        if r.get("tag") in ("note", "change", "fix", "trade") and r["tag"] not in seen and not (r["tag"] == "fix" and "change" in seen):
            seen.add("change" if r["tag"] == "fix" else r["tag"])
            did.append({**r, "right": r.get("right") if r.get("tag") == "trade" else None, "right_sub": None})
        if len(did) == 3:
            break
    parts = [K.hero("Your paper account", S._cad(value), change=(f"{S._cad(value - start)} ({S._pct(ret)})" if isinstance(value, (int, float)) and isinstance(ret, (int, float)) else None),
                    tone=S._tone(ret), since=f"since {S._dw(b.get('started'))}" if b.get("started") else None,
                    status={"ok": bool(run.get("ok")), "words": "Running" if run.get("ok") else "Needs a look"}),
             K.boxes([K.paged(_coin_boxes(j, pages)),
                      K.paged([K.box("In coins", S._cad(coins, 0), bar=[round(coins / value, 3) if value else 0],
                                     caption="All in cash" if not pos else f"{len(pos)} coin{'s' if len(pos) != 1 else ''}", to=K.place("coins")),
                               K.box("Cash", S._cad(b.get("cash_cad"), 0), bar=[0, round((b.get("cash_cad") or 0) / value, 3) if value else 0],
                                     caption=f"{round(100 * (b.get('cash_cad') or 0) / value)}% of the book" if value else None, to=K.place("cash"))])]),
             # 14 Nov 2026 (Madhav): the two boxes first, under the big number; the Today card second
             K.today("Today", line, sub, to=K.place("why")),
             K.rows("Needs you", you[:3], count=len(you), badge=True, more=K.place("notices")) if you else None,
             K.notices(home_notices(j, c), title="Heads-up"),            # 14 Nov 2026: a titled section, as India's
             K.rows("What Ananta did", [K.short_sub(r) for r in did], more=K.tab("activity")) if did else None]
    return K.surface("home", "crypto", parts, bell=len(you), title="Home")


# ------------------------------------------------------------------------------------------------ Markets
def _setups(parts: dict) -> dict:
    s = str(parts.get("Setups") or "")
    m = re.match(r"Scanned (\d+) coins: (\d+) setups? fired, (\d+) one step away", s)
    best = re.findall(r"\b([A-Z0-9]{2,12}) \(([^)]+)\)", s.split("Best:", 1)[-1]) if "Best:" in s else []
    hb = str(parts.get("Held back") or "")
    held = [re.sub(r"\s+(H07|BRK|PULL|RBD|ZONE_TOUCH)$", "", x.strip().rstrip(".")) for x in hb.rsplit(": ", 1)[-1].split(",")] if ": " in hb else []
    held_why = {x.strip().rstrip(".").split(" ")[0]: S.CODE_WORDS.get(x.strip().rstrip(".").split(" ")[-1], "") for x in hb.rsplit(": ", 1)[-1].split(",")} if ": " in hb else {}
    touched = re.findall(r"\b([A-Z0-9]{2,12}) \(([A-Z0-9_]+)\)", str(parts.get("Touched") or ""))
    st = str(parts.get("Strongest") or "")
    strong = [x.strip().rstrip(".") for x in st.rsplit(": ", 1)[-1].split(",")] if ": " in st else []
    days = (re.search(r"over (\d+) days", st) or [None, "20"])[1]
    return {"scanned": int(m.group(1)) if m else None, "fired": int(m.group(2)) if m else None, "near": int(m.group(3)) if m else None,
            "best": best, "held": [h for h in held if h], "held_why": held_why, "touched": touched, "strong": [x for x in strong if x], "days": days}


def markets(j) -> dict:
    c = _ctx(j)
    now, is_open = c["now"], c["open"]
    pages = S._coin_pages(j, c["dial"], now, c["closes"])
    cards = []
    for p in pages:
        chg, _, _since = str(p.get("sub") or "").partition(" ")
        cards.append(K.box(p.get("label"), p.get("value"), change=chg if chg[:1] in "+−-" else None, tone=p.get("tone"), caption=None if chg[:1] in "+−-" else K.clip(p.get("sub"), 4, 24),
                           to=K.place("coin:" + str(p.get("coin") or "BTC"))))
    day, close_at = S._last_close(c["dial"])
    since = f"Since {S._clock(close_at)} Toronto" if close_at and (now - close_at) < dt.timedelta(hours=24, minutes=30) else (f"Since {S._dw(day)}" if day else "")
    n = S._dial_numbers(c["dial"])
    gap = lambda k: 100 * (n["close"] / n[k] - 1) if n.get("close") and n.get(k) else None   # noqa: E731
    g50, g200 = gap("avg50"), gap("avg200")
    worst = min([(g, k) for g, k in ((g50, "50-day exponential"), (g200, "200-day")) if g is not None], default=(None, ""))   # G-41
    state_sub = ((f"Bitcoin is {abs(worst[0]):.1f}% under its {worst[1]} average" if worst[0] is not None and worst[0] < 0 else "Bitcoin is under one of its averages") if not is_open
                 else (f"Bitcoin is {abs(worst[0]):.1f}% above its {worst[1]} average" if worst[0] is not None else "Bitcoin is above both its averages"))
    su = _setups(S._plan_parts(c["plan"].get("line") or ""))
    held = set(su["held"])
    chip = "Held back" if not is_open else None
    best = [K.row(sym, K.clip(S._tidy(S._plain(w).replace(" to the 20-day average", "")), 6, 40), letter=sym[:1], chip=chip if (sym in held or not is_open) else None) for sym, w in su["best"]]
    held_rows = [K.row(sym, S._tidy(su["held_why"].get(sym) or "A setup") + (" in an uptrend" if su["held_why"].get(sym) in ("short dip", "pullback") else ""), letter=sym[:1], chip="Held back") for sym in su["held"]]
    movers = [K.row(sym, f"Touched its {S.CODE_WORDS.get(code, 'trigger')} trigger today", letter=sym[:1]) for sym, code in su["touched"]]
    movers += [K.row(sym, ("Strongest" if i == 0 else "Strong") + f" against Bitcoin, {su['days']} days", letter=sym[:1]) for i, sym in enumerate(x for x in su["strong"] if x not in {s for s, _ in su["touched"]})]
    setup_pts = S._setup_points(S._plan_parts(c["plan"].get("line") or ""))
    all_setups = K.page("Coins being watched", [K.heading("Coins being watched"), K.points(setup_pts),
                                                 K.trust("Held back means seen and noted. Nothing is bought while buying is off." if not is_open else "A setup is a reason to look, never an order.")],
                        ask_q="Which coins show a buy setup today, which are one step away, and what would you do with them?") if setup_pts else None
    you = you_rows(c["list"])
    parts = [K.chips([{"id": "all", "label": "Watched"}, {"id": "setups", "label": "Buy setups", "count": su["fired"]},
                      {"id": "held", "label": "Held back", "count": len(su["held"]) or None}, {"id": "movers", "label": "Movers"}]),
             K.peek(cards, note=" · ".join(x for x in (since, "prices in US dollars") if x), tags=["all"]),
             {**K.rows(None, [K.row("Buying is on" if is_open else "Buying is off", state_sub, to=K.place("why"))], plain=True), "tags": ["all"]},
             K.rows("Buy setups", best[:3], count=su["fired"], more=K.to_page(all_setups), tags=["all", "setups"],
                    foot="Held back: seen and noted. Nothing is bought while buying is off." if not is_open else None) if best else None,
             K.rows("Held back", held_rows[:12], count=len(held_rows), tags=["held"], foot="The brain looks at these again when buying turns on.") if held_rows else None,
             K.rows("Movers", movers[:3], more=K.to_page(all_setups) if len(movers) > 3 else None, tags=["all", "movers"],
                    foot=f"{su['scanned']} coins checked today" if su["scanned"] else None) if movers else None]
    return K.surface("markets", "crypto", parts, bell=len(you), title="Markets", search={"hint": "Search a coin", "route": "/coin/"})


# ------------------------------------------------------------------------------------------------ the account page
def account(j) -> dict:
    c = _ctx(j)
    b, pos, now = c["b"], c["pos"], c["now"]
    m = S.money(j)
    value, ret, start = b.get("value_cad"), b.get("return_pct"), S._start_cad()
    ac = (S._safe(S.account_chart, j, default={}) or {}).get("chart") or {}
    yours = [x for x in (ac.get("yours") or []) if isinstance(x, (int, float))]
    corrected = bool(yours) and isinstance(value, (int, float)) and abs(yours[-1] - value) > 0.5
    lines = [{"values": [x for x in (ac.get("untouched") or []) if isinstance(x, (int, float))], "style": "dash", "color": "dim"},
             {"values": yours + ([round(value, 2)] if corrected else []), "style": "main", "color": "bronze", "last_dash": 1 if corrected else None}]
    fills = _fills(j)
    closed = list(b.get("closed") or [])[::-1]
    won = sum(1 for x in closed if (x.get("pnl_cad") or 0) > 0)
    # 12 Nov 2026 (the confirm check of audit repair 3, G-28): the list named each trade by its UTC days, the page it opens by Toronto's
    crow = lambda cl: K.row(_name(cl.get("coin")), f"{S._dm(_sold_day(cl, fills, 'BUY'))} to {S._dm(_sold_day(cl, fills))}",   # noqa: E731
                            right=S._cad(cl.get("pnl_cad")), right_tone=S._tone(cl.get("pnl_cad")), letter=str(cl.get("coin"))[:1], to=K.to_page(receipt(cl, fills)))
    all_closed = K.page("Closed trades", [K.hero("Closed trades", str(len(closed)), since=f"{won} won, {len(closed) - won} lost"), K.rows(None, [crow(x) for x in closed], plain=True),
                                          K.trust("Paper only, at real NDAX prices.")], ask_q="Walk me through the $500 book's closed trades: what worked, what did not, and why.") if closed else None
    coin_rows = [K.row(_name(p["symbol"]), K.clip(str(p.get("chip") or "held"), 7, 44), right=p.get("value_words"), right_sub=(S._pct(p.get("pnl_pct")) if p.get("pnl_pct") is not None else None),
                       right_tone=S._tone(p.get("pnl_pct")), letter=str(p["symbol"])[:1]) for p in pos]
    if not pos:
        coin_rows = [K.row("No coins held", "The whole book is cash")]
    coin_rows.append(K.row("Buying is on" if c["open"] else "Buying is off", f"Next check at {S._next_close_words(now)}", to=K.place("why")))
    win = S._window(now.date())
    books = m.get("books") or []
    parts = [K.hero("The $500 book · on paper", S._cad(value), change=(f"{S._cad(value - start)} ({S._pct(ret)})" if isinstance(value, (int, float)) and isinstance(ret, (int, float)) else None),
                    tone=S._tone(ret), since=f"since {S._dw(b.get('started'))}" if b.get("started") else None),
             K.chart(lines, left=f"{S._dm((ac.get('dates') or [None])[0])} · {S._cad(start, 0)}" if ac.get("dates") else None, right="Today" if corrected else S._dm((ac.get("dates") or [None])[-1]),
                     legend=[{"label": "The $500 book", "style": "main", "color": "bronze"}, {"label": "Bitcoin, just held", "style": "dash"}],
                     caption="One point a night." + (" Corrected on " + S._dw(now.date()) + "." if corrected else ""), baseline=start,
                     label="The account's value each night against Bitcoin just held") if yours else None,
             K.kv([K.kvrow(x.get("label"), S._pct(x.get("ret_pct")), tone=S._tone(x.get("ret_pct")), bold=(i == 0)) for i, x in enumerate(books)], title="How it compares",
                  foot=((S._safe(S.like_for_like, j, default="") or "") + "Nothing is read into the gap before 14 Dec.").strip()),   # 11 Nov (R-149)
             K.rows("Your coins", coin_rows, plain=True),
             K.points([m["under_check"]], title="Being checked") if m.get("under_check") else None,
             K.rows("Closed trades", [crow(x) for x in closed[:3]], count=len(closed), sub=f"{won} won, {len(closed) - won} lost", more=K.to_page(all_closed)) if closed else None,
             K.bars([K.bar("Evidence window", win["day"], win["of"], right=f"Day {win['day']} of {win['of']}", note=f"No rule changes before {S._dw(S.RULE_B_END)}")])]
    return K.page("Your account", parts, ask_q=m.get("books_ask"), second={"label": "What happens at the next close?", "ask": "What will the $500 book do at the next daily close, and why?"})


# ------------------------------------------------------------------------------------------------ Proof, People, the bell, More
def proof(j) -> dict:
    p = S.proof(j)
    now = dt.datetime.now(S.TOR)
    win = S._window(now.date())
    # 12 Nov (G-50): a "clean night" checks only that the book, the note and the candle agree, so the bar says that
    short = {"The evidence window (Rule A and B)": "Evidence window", "Clean nights in a row (book, note and candle agree)": "Nights book, note, candle agree"}
    fin = lambda x: S._tidy(K.clip(str(x.get("finish_words") or "").replace("; counted", " · counted"), 9, 60))   # noqa: E731
    bars = [K.bar(short.get(x.get("name"), K.clip(x.get("name"), 5, 30)), x.get("done") or 0, x.get("need") or 1, right=("done" if x.get("complete") else f"{x.get('done')} of {x.get('need')}"),
                  note=fin(x)) for x in p.get("clocks") or []]
    def explain(title, ex, q):
        if not ex or not ex.get("points"):
            return K.ask(q)
        return K.to_page(K.page(title, [K.heading(str(ex.get("title") or title)), K.points(ex["points"]), K.trust(f"From {ex.get('source')}" if ex.get("source") else "Written from the facts on file.")], ask_q=ex.get("ask") or q))
    st, ex = p.get("studies") or {}, p.get("exam") or {}
    rows = [K.row("Strategies", K.clip(str(st.get("sub") or "").replace(" only", ""), 9, 46), right=str(st.get("big") or "—"), icon="flask", tint="blue", to=explain("Strategies", st.get("explain"), st.get("ask") or S.STRAT_Q)),
            K.row("Weekly exam", K.clip(str(ex.get("words") or "Not run yet").split(" · ")[0].replace("/", " of ") + ((" · " + str(ex.get("words")).split(" · ")[-1]) if ex.get("words") else ""), 9, 46),
                  right=ex.get("grade") or "—", right_tone=("good" if ex.get("grade") == "Pass" else "bad" if ex.get("grade") == "Fail" else None), icon="exam", tint="blue",
                  to=explain("Weekly exam", ex.get("explain"), ex.get("ask") or S.EXAM_Q))]
    from jarvis.service import nightcheck
    nt = S._safe(nightcheck.latest, default=None)
    if nt and nt.get("asked"):
        card = S._safe(S._night_test, default=None) or {}
        rows.append(K.row("Night test", f"{nt.get('right')} of {nt.get('asked')} answers right · {S._dm(nt.get('day'))}", right="All right" if not nt.get("wrong") else f"{len(nt['wrong'])} wrong",
                          right_tone=None if not nt.get("wrong") else "warn", icon="moon", tint="blue",
                          to=K.to_page(K.page("Night test", [K.heading("Night test · Ananta asked and marked"), K.points(card.get("points") or []), K.trust(str(card.get("foot") or ""))],
                                              ask_q="What did last night's test ask you, and what did you get wrong?"))))
    else:
        rows.append(K.row("Night test", f"First run tonight, after {S._next_close_words(now).replace(' Toronto', '')}", right="Not yet", icon="moon", tint="blue"))
    try:
        sc = json.loads((S.REPO / "docs" / "knowledge" / "crypto_scorecard.json").read_text())
        lines = [str(x.get("line") or x.get("words") or x.get("name") or x) if isinstance(x, dict) else str(x) for x in (sc.get("lines") or [])]
        rows.append(K.row("Scorecard", f"{len(lines)} lines, read on review day", icon="list", tint="blue",
                          to=K.to_page(K.page("Scorecard", [K.heading("The crypto scorecard"), K.line(K.clip(sc.get("what"), 22, 150)), K.points(lines),
                                                            K.trust(f"Days are counted from {S._dw(sc.get('freeze_from'))}. {sc.get('clean_nights_needed')} clean nights in a row are needed. "
                                                                    + (str(sc.get("clean_night") or "") + " A clean night checks that the records agree; it does not grade the trades.").strip())],
                                              ask_q="Explain the crypto scorecard: what the review day will read, and where each line stands today."))))
    except Exception:  # noqa: BLE001
        pass
    if p.get("missed"):
        # 12 Nov (G-50): "29 big moves · 0 missed" read as if Ananta had been in them all; the row says who held them and who only saw them
        mi = p["missed"]
        rows.append(K.row("Big moves, 7 days", f"{mi.get('held', 0)} held by paper books, {mi.get('seen', 0)} only seen" if "held" in mi else "The last 7 days",
                          right=f"{mi.get('missed', 0)} missed" if "missed" in mi else None, icon="eye", tint="blue", to=K.route("/missed")))
    links = [K.row(K.clip(x.get("label"), 5, 30), None, to=K.route(x.get("route"))) for x in p.get("links") or [] if x.get("route") != "/missed"]
    parts = [K.hero("The evidence window", f"Day {win['day']} of {win['of']}", since=f"No rule changes before {S._dw(S.RULE_B_END)}."),
             K.bars(bars), K.rows("Checks", rows), K.rows(None, links, plain=True) if links else None,
             K.points([S._plain(p["last_night"]["words"])], title="Last night's card") if p.get("last_night") else None]
    return K.page("Proof", parts, ask_q=p.get("clocks_ask") or "Explain every crypto clock: what each counts, where it stands, and what would count as a pass.")


def people(j, is_owner: bool = True) -> dict:
    p = S.people(j, is_owner=is_owner)
    rows = [K.row(x.get("name"), K.clip(x.get("can"), 8, 46), right=K.clip(x.get("relation"), 3, 18) or None, letter=str(x.get("name") or "?")[:1]) for x in p.get("people") or []]
    parts = [K.hero("People", f"{len(rows)}", since="Only Madhav decides. Everyone else can ask."), K.rows(None, rows, plain=True), K.trust(str(p.get("invite") or ""))]
    return K.page("People", parts, ask_q="Who can talk to you, and what can each of them do?", second={"label": "Invite someone", "route": "/people"})


def _nothing_new(c: dict) -> str:
    """"Nothing needs you right now" only when nothing does: an item he put off with Not now still counts on the open list, so say so."""
    held = int(((c.get("list") or {}).get("counts") or {}).get("YOU") or 0)
    if not held:
        return "Nothing needs you right now."
    return f"Nothing new. {held} {'item is' if held == 1 else 'items are'} on hold from your notifications and still on the open list."


# 10 Dec 2026 (flag 438; Madhav in chat: "Yes please add and do necessary changes", after another app's Notifications / What's new): the
# Notices page in two tabs. "For you" is what it always was (what needs him, the latest, the open list); "What's new" is what changed in
# Ananta, one row a change from the change book's own plain sentence (docs/knowledge/changes.jsonl, jarvis/selfknow.recent), grouped
# "This week" and "Earlier", with how long ago on the right; a tap opens the whole of it.
AREA_WORDS = {"voice": "Voice", "ask": "Answers", "app": "The app", "today_screen": "Home", "options": "Options", "stocks": "Stocks",
              "managed_book": "Managed book", "research": "Research", "reconstruction": "Nightly review", "data": "Data", "jobs": "Running",
              "signin": "Zerodha sign-in", "notes_and_flags": "Notes and flags", "approvals": "Your answers", "safety": "Safety", "people": "People",
              "crypto_books": "Crypto books", "crypto_dial": "Crypto dial", "briefings": "Briefings", "watchdog": "Watchdog", "rules": "Rules",
              "self_knowledge": "What Ananta knows", "other": "Ananta"}
NEW_TABS = [{"id": "you", "label": "For you"}, {"id": "new", "label": "What's new"}]


def _ago(d: dt.date, today: dt.date) -> str:
    n = (today - d).days
    return "Today" if n <= 0 else "Yesterday" if n == 1 else f"{n} days ago"


def whats_new(market: str, today: dt.date | None = None, days: int = 30, per_group: int = 12) -> list[dict]:
    """The What's new tab's parts: 'This week' and 'Earlier', newest first, each row one change."""
    from jarvis import selfknow
    today = today or dt.date.today()
    week, earlier = [], []
    for r in reversed(S._safe(selfknow.recent, days, market, None, 400, default=[]) or []):
        try:
            d = dt.date.fromisoformat(str(r.get("date") or "")[:10])
        except ValueError:
            continue
        plain = [str(x) for x in (r.get("plain") or []) if str(x).strip()]
        text = " ".join(plain) or str(r.get("words") or "").strip()
        if not text:
            continue
        area = AREA_WORDS.get(str(r.get("area") or ""), "Ananta")
        row = K.row(area, K.clip(text, 9, 60), right=_ago(d, today), icon="bell",
                    to=K.sheet(area, text + ("\n\n" + str(r["words"]).strip() if plain and r.get("words") else ""), icon="bell", secondary="Close",
                               label=f"What's new · {d:%a} {d.day} {d:%b}",
                               primary={"label": "Ask Ananta about it", "to": K.ask(f"Tell me about this change of {d:%-d %b}: {text}"),
                                        "explain": "Opens Ask with this change, so you can ask what it means for you."}))
        (week if (today - d).days < 7 else earlier).append(row)
    parts = [K.rows("This week", week[:per_group], count=len(week), tags=["new"]) if week else None,
             K.rows("Earlier", earlier[:per_group], count=len(earlier), tags=["new"]) if earlier else None]
    if not week and not earlier:
        parts = [{**K.line("Nothing new in Ananta in the last 30 days."), "tags": ["new"]}]
    return [p for p in parts if p]


def _for_you(parts: list) -> list:
    return [{**p, "tags": ["you"]} for p in parts if p]


def notices(j, market: str = "crypto", c: dict | None = None) -> dict:
    c = c or _ctx(j)
    if market != "crypto":
        you = you_rows(c["list"], market)
        n = c["list"].get("counts") or {}
        mine = _for_you([K.rows("For you", you, count=len(you), badge=True) if you else K.line(_nothing_new(c)),
                         K.link("Clear all from notifications", {"action": "clear_needs"}) if you else None,
                         K.counts("The open list", [{"n": n.get("YOU", 0), "label": "Need you", "accent": True}, {"n": n.get("WORK", 0), "label": "To do"},
                                                    {"n": n.get("DATE", 0), "label": "Wait for a date"}, {"n": n.get("PARKED", 0), "label": "Parked"}], to=K.place("openlist"))])
        return K.page("Notices", [K.chips(NEW_TABS)] + mine + whats_new(market), bar_kind="close", ask_q="What needs me today, in order?")
    you = you_rows(c["list"], market)
    new = [K.row(K.clip(n["line"].split(":")[0], 5, 30), K.clip(n["line"].split(": ", 1)[-1] if ": " in n["line"] else "", 8, 44) or None, right="Today", icon="bell", to=n.get("to")) for n in home_notices(j, c)] if market == "crypto" else []
    ev = [r for _d, _o, r in _events(j, c)[:3]]
    n = c["list"].get("counts") or {}
    parts = _for_you([K.rows("For you", you, count=len(you), badge=True) if you else K.line(_nothing_new(c)),
                      K.link("Clear all from notifications", {"action": "clear_needs"}) if you else None,
                      K.rows("New", new) if new else None,
                      K.rows("Latest", ev, more=K.tab("activity")) if ev else None,
                      K.counts("The open list", [{"n": n.get("YOU", 0), "label": "Need you", "accent": True}, {"n": n.get("WORK", 0), "label": "To do"},
                                                 {"n": n.get("DATE", 0), "label": "Wait for a date"}, {"n": n.get("PARKED", 0), "label": "Parked"}], to=K.place("openlist"))])
    return K.page("Notices", [K.chips(NEW_TABS)] + parts + whats_new(market), bar_kind="close", ask_q="What needs me today, in order?")


def more(j) -> dict:
    c = _ctx(j)
    p = S.proof(j)
    now = c["now"]
    win = S._window(now.date())
    from jarvis.service import nightcheck
    nt = S._safe(nightcheck.latest, default=None)
    n = c["list"].get("counts") or {}
    ex = p.get("exam") or {}
    mi = p.get("missed") or {}
    ev = p.get("last_night") or {}                       # P5-N8: the evening the card was made, as Proof names it, never its UTC day
    ev_day = ev.get("evening") or (S._dm(ev.get("day")) if ev.get("day") else None)
    ppl = S.people(j, is_owner=True)
    you = you_rows(c["list"])
    push = next((r for r in you if "phone notes" in str(r.get("title")).lower()), None)
    parts = [K.identity("Paper only. It never places an order."),
             K.tiles("Proof", [K.tile("Strategies", f"{(p.get('studies') or {}).get('big', '—')} on record", "flask", "blue", K.place("proof")),
                               K.tile("Weekly exam", " · ".join(x for x in (ex.get("grade"), S._dm(ex.get("day")) if ex.get("day") else None) if x) or "Not run yet", "exam", "blue", K.place("proof")),
                               K.tile("Night test", (f"{nt.get('right')} of {nt.get('asked')} right" if nt and nt.get("asked") else "Starts tonight"), "moon", "blue", K.place("proof")),
                               K.tile("Clocks", f"Day {win['day']} of {win['of']}", "clock", "blue", K.place("proof")),
                               # 12 Nov (G-50): "Missed 0 of 29 moves" for a week the account held nothing; the tile says only what the rule
                               # checks (a move noticed or not), and the evidence tile its last night, never a constant "Live"
                               K.tile("Big moves", f"{mi['big'] - mi.get('missed', 0)} of {mi['big']} noticed" if "big" in mi else "Last 7 days", "eye", "blue", K.route("/missed")),
                               K.tile("The evidence", f"Updated {ev_day}" if ev_day else "Not run yet", "bars", "blue", K.route("/reconstruction"))]),
             K.tiles("You and others", [K.tile("People", f"{len(ppl.get('people') or [])} on the list", "people", "violet", K.place("people")),
                                        K.tile("The open list", f"{n.get('YOU', 0)} need you", "list", "violet", K.place("openlist")),
                                        K.tile("Repair board", f"{n.get('WORK', 0)} to do", "flag", "violet", K.route("/flags"))]),
             K.tiles("Settings", [K.tile("Phone notes", "Not set up yet", "phone", None, push.get("to") if push else K.ask("How do I turn on phone notes?"), quiet=True) if push else K.tile("Phone notes", "Ask how", "phone", None, K.ask("Are phone notes on for my iPhone?")),
                                  K.tile("Password", "Change it", "lock", None, K.route("/password")),
                                  K.tile("All settings", "Voice, sign-out", "person", None, K.route("/more"))])]
    return K.surface("more", "crypto", parts, bell=len(you), title="More")


# ------------------------------------------------------------------------------------------------ charts behind a tap
# Madhav, 10 Nov 2026 19:09 Toronto: the numbers in Home's two boxes open their charts, with ranges 1D 5D 1M 3M 6M and timeframes 5M 15M
# 30M 1H 4H 1D (jarvis/chartkit.py); the second box's numbers open their own history with the portfolio one tap away and Ask Ananta.
def _tz_min() -> int:
    from zoneinfo import ZoneInfo
    return int(dt.datetime.now(ZoneInfo("America/Toronto")).utcoffset().total_seconds() // 60)


def coin_candles(j, coin: str, rng: str | None = None, tf: str | None = None) -> dict:
    """A coin's Binance candles in US dollars: 5- to 30-minute ones from the 14-day store, hourly and 4-hour from Binance's own, daily from
    the daily store (jarvis/service/feed.py). Complete candles only."""
    import time

    from jarvis import chartkit as CK
    from jarvis.service import feed
    r, t, ok = CK.pick("crypto", rng, tf)
    now = time.time()
    since = now - CK.DAYS[r] * 86400
    if t == "1D":
        allb = [list(x[:5]) for x in feed.daily(j, coin)]
        bars = allb[-CK.DAYS[r]:]
    else:
        allb = [list(x[:5]) for x in feed.bars(j, coin, t.lower(), CK.count("crypto", r, t) + 2)]
        bars = [b for b in allb if b[0] >= since]
    step = CK.TF_MIN[t] * 60
    live = bool(bars) and now - bars[-1][0] < 3 * step
    return CK.shape(S.COIN_NAME[coin], "crypto", r, t, ok, bars, ccy="$", tz_min=_tz_min(), live=live, base=CK.before(allb, bars),
                    note="Binance candles in US dollars; times in Toronto. The book trades on NDAX in Canadian dollars.")


def book_points(j, what: str) -> list[tuple[str, float]]:
    """The $500 book at each night's close as the nightly facts recorded it (the same record as the account chart), and now: its value, its
    cash, or what it held in coins (value less cash). The night before its first buy it was C$500 in cash."""
    c = _ctx(j)
    b = c["b"]
    rec: dict[str, tuple] = {}
    try:  # 12 Nov 2026 (audit repair 3, G-37): the nights as repaired (13 of the last 14 were C$26-28 low), from the account chart's reader
        for day, n in S.night_book(j).items():
            if n["cash_cad"] is not None:
                rec[(dt.date.fromisoformat(day) - dt.timedelta(days=1)).isoformat()] = (n["value_cad"], n["cash_cad"])
    except Exception:  # noqa: BLE001
        pass
    started = str(b.get("started") or "")[:10]
    start = S._start_cad()
    pts = []
    if re.fullmatch(r"20\d\d-\d\d-\d\d", started):
        pts.append(((dt.date.fromisoformat(started) - dt.timedelta(days=1)).isoformat(), (start, start)))
    pts += sorted((d, v) for d, v in rec.items() if not pts or d > pts[0][0])
    if isinstance(b.get("value_cad"), (int, float)) and isinstance(b.get("cash_cad"), (int, float)):
        today = c["now"].date().isoformat()
        pts = [p for p in pts if p[0] < today] + [(today, (b["value_cad"], b["cash_cad"]))]
    pick = {"ACCOUNT": lambda v: v[0], "CASH": lambda v: v[1], "COINS": lambda v: max(0.0, v[0] - v[1])}[what]
    return [(d, round(pick(v), 2)) for d, v in pts]


BOOK_LINES = {"COINS": ("In coins", "What the book held in coins at each night's close, and now. A buy moves cash into coins; a sale moves it back."),
              "CASH": ("Cash", "The book's cash at each night's close, and now."),
              "ACCOUNT": ("The $500 book", "The book's value at each night's close, and now.")}


def candles(j, sym: str, rng: str | None = None, tf: str | None = None, is_owner: bool = True) -> dict:
    """/v3/candles/<sym>: BTC, ETH or SOL (candles), COINS, CASH or ACCOUNT (the $500 book's history, the owner only)."""
    from jarvis import chartkit as CK
    key = str(sym or "").upper().strip()
    if key in BOOK_LINES:
        if not is_owner:
            raise PermissionError("This chart shows Madhav's account.")
        name, note = BOOK_LINES[key]
        return CK.history(name, "crypto", book_points(j, key), rng, ccy="C$", per="night", tz_min=_tz_min(), note=note + " Paper only.", neutral=key != "ACCOUNT")
    coin = S.CHART_ALIAS.get(key, key)
    if coin not in S.COIN_NAME:
        raise KeyError(sym)
    return coin_candles(j, coin, rng, tf)


def coins_page(j) -> dict:
    """Home's In coins box: what the book holds in coins, how that moved, and the whole account one tap away."""
    c = _ctx(j)
    b, pos = c["b"], c["pos"]
    held = sum(p["value"] or 0 for p in pos)
    rows = [K.row(_name(p["symbol"]), K.clip(str(p.get("chip") or "held"), 7, 44), right=p.get("value_words"), right_sub=(S._pct(p.get("pnl_pct")) if p.get("pnl_pct") is not None else None),
                  right_tone=S._tone(p.get("pnl_pct")), letter=str(p["symbol"])[:1]) for p in pos] or [K.row("No coins held", "The whole book is cash", to=K.place("why"))]
    parts = [K.hero("In coins · on paper", S._cad(held, 0), since=f"of {S._cad(b.get('value_cad'))}, the whole book" if b.get("value_cad") else None),
             K.pricechart("COINS", "In coins", kind="line", private=True),
             K.rows("Your coins", rows, plain=True),
             K.trust("Paper only, at real NDAX prices, in Canadian dollars.")]
    return K.page("In coins", parts, ask_q="What does the $500 book hold in coins, why, and what would make it buy or sell?",
                  second={"label": "Show the portfolio", "to": K.place("account")})


def cash_page(j) -> dict:
    """Home's Cash box: the book's cash, how it moved, and why it sits in cash now."""
    c = _ctx(j)
    b, pos = c["b"], c["pos"]
    cash, value = b.get("cash_cad"), b.get("value_cad")
    held = sum(p["value"] or 0 for p in pos)
    parts = [K.hero("Cash · on paper", S._cad(cash), since=f"{round(100 * cash / value)}% of the book" if isinstance(cash, (int, float)) and value else None),
             K.pricechart("CASH", "Cash", kind="line", private=True),
             K.kv([K.kvrow("Cash", S._cad(cash)), K.kvrow("In coins", S._cad(held)), K.kvrow("The whole book", S._cad(value), bold=True)]),
             K.rows(None, [K.row("Buying is on" if c["open"] else "Buying is off", "Why the book holds this cash", to=K.place("why"))], plain=True),
             K.trust("Paper only, in Canadian dollars.")]
    return K.page("Cash", parts, ask_q="Why is the $500 book holding this much cash, and when would it buy?",
                  second={"label": "Show the portfolio", "to": K.place("account")})


PLACES = {"home": home, "markets": markets, "activity": activity, "more": more, "account": account, "proof": proof, "why": why, "notices": notices,
          "openlist": openlist_page, "people": people, "coins": coins_page, "cash": cash_page}


def needs(j, market: str = "crypto") -> dict:
    """/v3/place/needs: the open list's "needs your yes" for one market, for the bell, Home's "Needs you" and More's tiles (both markets ask
    the sign-in service, where the open list lives)."""
    from jarvis.service import openlist
    col = S._safe(openlist.collect, j, default={}) or {}
    you = you_rows(col, market)
    push = next((r for r in you if "phone notes" in str(r.get("title")).lower() or "push" in str(r.get("sub")).lower()), None)
    n = col.get("counts") or {}
    return {"ready": True, "market": market, "count": len(you), "rows": you, "counts": n,
            "push": {"on": push is None, "to": (push or {}).get("to")}, "list_value": f"{len(you)} need you", "board_value": f"{n.get('WORK', 0)} to do"}


def get(j, name: str, is_owner: bool = True, market: str = "crypto") -> dict:
    if name == "needs":
        return needs(j, market)
    if name == "notices":
        return notices(j, market)
    if name == "openlist":
        return openlist_page(j, None, market)
    if name.startswith("activity:"):
        return activity_sheet(j, name.split(":", 1)[1])
    if name.startswith("coin:"):
        coin = name.split(":", 1)[1].upper()
        if coin not in S.COIN_NAME:
            raise KeyError(name)
        return coin_page(j, coin)
    if name not in PLACES:
        raise KeyError(name)
    if name == "people":
        return people(j, is_owner=is_owner)
    return PLACES[name](j)
