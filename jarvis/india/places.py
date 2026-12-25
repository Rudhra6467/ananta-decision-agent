"""India's places for the redesign (Madhav, 10 Nov 2026: "yes for all your recommendations"; India screens included, his word on the 2 Nov
freeze for screens only: no new India feature or data file comes with this).

The same five places as crypto (Home, Markets, Ask, Activity, More) and the same building blocks (jarvis/placekit.py), written from what
India's screens already read (jarvis/india/surfaces.py: the managed book, the morning view, the account, the options line, the trials).
"Needs you" and the bell come from the one open list, which lives with the sign-in service: the app asks for it there (/v3/place/needs).
Read-only. Nothing here trades or writes a file."""
from __future__ import annotations

import datetime as dt
import json
import re

from jarvis import placekit as K
from jarvis.india import surfaces as IS
from jarvis.india import views

DAYS_BACK = 21
IDX = {"NIFTY": "Nifty", "BANKNIFTY": "Bank Nifty"}
ACTION = {"hold": "Hold", "watch": "Watch", "trim": "Trim", "reduce": "Reduce", "tidy": "Tidy up", "add": "Add"}
GRADE_TONE = {"A": "good", "C": "warn", "D": "bad"}


def _name(sym) -> str:
    try:
        from jarvis.india import askwords
        return askwords.spoken_names(str(sym)) or str(sym)
    except Exception:  # noqa: BLE001
        return str(sym)


def _jsonl(p) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    except Exception:  # noqa: BLE001
        return []


def _rs(v, sign: bool = False) -> str:
    if not isinstance(v, (int, float)):
        return "—"
    s = IS._inr(abs(v)) if hasattr(IS, "_inr") else f"₹{abs(v):,.0f}"
    s = s if s.startswith("₹") else "₹" + s.lstrip("₹")
    return ("−" if v < 0 else "+" if sign and v > 0 else "") + s


def _pct(p, nd: int = 2) -> str:
    return "—" if not isinstance(p, (int, float)) else f"{'+' if p > 0 else '−' if p < 0 else ''}{abs(p):.{nd}f}%"


def _tone(x):
    return None if not isinstance(x, (int, float)) or abs(x) < 1e-9 else "good" if x > 0 else "bad"


def _clk() -> dict:
    try:
        from jarvis.india import livesession
        return livesession.clock(views.readmodel().get("data_through"))
    except Exception:  # noqa: BLE001
        return {}


# ------------------------------------------------------------------------------------------------ pages
def holding_page(h: dict) -> dict:
    g = _letter(h)                                   # 12 Nov 2026 (G-17): "not graded" is said in words, never as a grade letter
    ungraded = not g and bool(h.get("grade"))
    act = ACTION.get(str(h.get("action") or "").lower(), str(h.get("action") or "").title())
    why = [IS._tidy(x) for x in re.split(r"(?<=[.:])\s+(?=[A-Z])", str(h.get("why") or "")) if x.strip()]
    pts = []
    if h.get("weight_pct") is not None:
        pts.append(f"It is {h['weight_pct']:.0f}% of your stocks")
    if h.get("suggest_inr") and str(h.get("action")).lower() not in ("hold", "watch"):
        pts.append(f"Ananta suggests: {act.lower()} about {_rs(h['suggest_inr'])}")
    if h.get("wrong_if"):
        # 12 Nov 2026 (audit repair 4, G-21; Madhav's yes: plainer words now, a stop rule waits for the review): "Ananta is wrong if it
        # closes under Rs X" read as a stop, while the holdings the managed book started with have none and leave only through the grade
        pts.append({"text": "Ananta's view changes if " + str(h["wrong_if"]).rstrip(".") + ". That is not a stop: in the managed book a "
                            "holding it started with leaves only through its grade", "icon": "info"})
    parts = [K.pill(f"Grade {g} · {act.lower()}" if g else (f"Not graded · {act.lower()}" if ungraded else act), tone=GRADE_TONE.get(g)),
             K.hero(_name(h.get("symbol")), _rs(h.get("value_inr")), change=_pct(h.get("pnl_pct"), 1) if h.get("pnl_pct") is not None else None,
                    tone=_tone(h.get("pnl_pct")), since="on what you paid"),
             K.line(K.clip(why[0], 20, 140) if why else "Graded by Ananta from its own studies."),
             K.points([why[0]]) if why and K.nwords(why[0]) > 20 else None,
             K.points(why[1:3] + pts),
             K.kv([K.kvrow("Share of your stocks", f"{h['weight_pct']:.1f}%" if h.get("weight_pct") is not None else "—"),
                   K.kvrow("Ananta's grade", g or ("not graded" if ungraded else "—")), K.kvrow("Suggestion", f"{act} {_rs(h['suggest_inr'])}" if h.get("suggest_inr") else act)]),
             K.trust("A suggestion is advice. The managed book acts on it on paper; nothing is placed.")]
    why_q = f"why grade {g}" if g else ("why it is not graded" if ungraded else "why grade —")
    return K.page(_name(h.get("symbol")), parts, bar_kind="close", ask_q=f"Tell me about {_name(h.get('symbol'))} in my holdings: {why_q}, and what would change your mind?",
                  second={"label": "What replaces it?", "ask": f"If {_name(h.get('symbol'))} is cut, what replaces it, and why?"} if str(h.get("action")).lower() in ("trim", "reduce", "tidy") else None)


def _letter(h: dict) -> str:
    """A grade letter, or "" for a holding Ananta does not grade (12 Nov 2026, G-17: no price study, so "not graded" and never cut)."""
    g = str(h.get("grade") or "").upper()
    return g if len(g) == 1 else ""


def holding_row(h: dict) -> dict:
    g = _letter(h)
    act = ACTION.get(str(h.get("action") or "").lower(), str(h.get("action") or "").title())
    return K.row(_name(h.get("symbol")), act if g or h.get("grade") is None else "Not graded · " + act.lower(), right=_rs(h.get("value_inr")),
                 grade=g or None, to=K.to_page(holding_page(h)))


def holdings_page(hs: list[dict]) -> dict:
    # 12 Nov 2026 (audit repair 4, G-06): these are the holdings in your Zerodha account as you have them, graded; the managed book's own
    # positions are a different list, at the book's own sizes (book_page)
    by = sorted(hs, key=lambda h: -(h.get("value_inr") or 0))
    return K.page("Your Zerodha holdings", [K.hero("Your Zerodha holdings", str(len(by)), since="As you have them, graded by Ananta, biggest first"),
                                            K.rows(None, [holding_row(h) for h in by], plain=True),
                                            K.trust("Your real account, read only. Ranked by Ananta's grade; a suggestion is advice, and the managed book acts on it on "
                                                    "paper, at its own sizes.")],
                  ask_q="Go through my holdings: which are strong, which are weak, and what would you change?")


def book_row(x: dict) -> dict:
    """One position of the managed book, at the book's own size (12 Nov 2026, G-06)."""
    # G-21: a replacement carries a stop; a holding the book started with has none and leaves only through its grade
    return K.row(_name(x.get("symbol")), f"{x.get('qty')} share{'s' if x.get('qty') != 1 else ''}"
                 + (" · bought on paper, with a stop" if x.get("source") == "replacement" else " · no stop, leaves by its grade"),
                 right=_rs(x.get("value_inr")), right_sub=_pct(x.get("pnl_pct"), 1) if x.get("pnl_pct") is not None else None, right_tone=_tone(x.get("pnl_pct")))


def book_page(own: list[dict], marks: list[dict] | None = None) -> dict:
    """The managed book's own positions (12 Nov 2026, G-06: they were shown nowhere), with the marks on its past rows (G-07, G-17)."""
    pts = [IS._tidy(str(x.get("mark") or "")) for x in marks or [] if x.get("mark")]
    return K.page("In the managed book", [K.hero("In the managed book", str(len(own)), since="On paper, at the book's own sizes, biggest first"),
                                          K.rows(None, [book_row(x) for x in own], plain=True),
                                          K.points(pts) if pts else None,
                                          K.trust("Paper only. The book started from your account's positions and changes them by its own rules.")],
                  ask_q="What does the managed book hold now, and how is each position doing?")


# 18 Dec 2026 (flag 497; Madhav's two screenshots: "It repeats the points ... Can we make it more sharp and on point. Simple, easy but not
# bragging things"; "We expected banknifty to raise. It went againest us - from ... to ... We lost ... What's next ... Want to know about it more
# ... instead what you can do"; his yes the same morning): the plan page and the India trade pages say each thing once, as "we", in short lines.
# A dot marks a line, not a tick: a tick beside a loss read as if it had gone well.
def _said(lines: list, title: str | None = None) -> dict:
    return K.points([{"text": x, "icon": "dot"} for x in lines if x], title=title)


def _why_no_cut(plan: dict) -> list[str]:
    """Why nothing is sold, from the record: the lowest-graded stock the book holds, and the reason it stays when its grade does ask for a cut.
    The page said "None is graded weak enough to cut" on 18 Dec with Jio Financial at 31 of 100 and a suggestion to reduce it: it stayed because
    it had been trimmed on 3 Dec, and a stock is not cut again within 20 sessions (paper_config books.managed.reentry_sessions)."""
    from jarvis.india import livesession as L

    st = IS._json(IS.DATA / "paper" / "managed" / "state.json", {}) or {}
    al = IS._json(IS.DATA / "paper" / "allocation_view.json", {}) or {}
    pos, quiet = st.get("positions") or {}, ["No stock is due for a sale."]
    try:                                                        # only the grades this plan was written from
        gap = (dt.datetime.fromisoformat(str(plan.get("written_at"))) - dt.datetime.fromisoformat(str(al.get("built_at")))).total_seconds()
    except (TypeError, ValueError):
        gap = None
    held = [h for h in al.get("holdings") or [] if h.get("symbol") in pos and (pos[h["symbol"]] or {}).get("source") != "replacement" and isinstance(h.get("score"), (int, float))]
    if gap is None or not 0 <= gap < 12 * 3600 or not held:
        return quiet
    low = min(held, key=lambda h: h["score"])
    if str(low.get("action") or "").upper() not in ("REDUCE", "TRIM"):
        return quiet
    first = f"{_name(low['symbol'])} is our lowest-graded stock, {low['score']:.0f} out of 100."
    cut, day = (st.get("cut_days") or {}).get(low["symbol"]), str(plan.get("written_day") or "")[:10]
    wait = (((IS._json(views.REG.parent / "paper_config.json", {}) or {}).get("books") or {}).get("managed") or {}).get("reentry_sessions")
    try:
        d, end, n = dt.date.fromisoformat(str(cut)[:10]), dt.date.fromisoformat(day), 0
        while d < end and isinstance(wait, int) and n < wait:
            d += dt.timedelta(days=1)
            n += L.is_session(d)
        recent = isinstance(wait, int) and n < wait
    except (TypeError, ValueError):
        recent = False
    if recent:
        return [f"{first} We trimmed it on {IS._dw(cut).split(' ', 1)[1]}, so we leave it for now."]
    return [f"{first} Our rule for selling it is not met yet, so we keep it."]


def _day_word(fs) -> str:
    """'today' when the session's date is today in Toronto, else 'on Mon 21 Dec'."""
    from jarvis.india import schedule
    return "today" if str(fs)[:10] == dt.datetime.now(schedule.TOR).date().isoformat() else f"on {IS._dw(fs)}"


def plan_page(money: dict | None = None, today: dict | None = None) -> dict:
    """The next session's plan. 14 Nov 2026 (Madhav's screenshot: one line, then "fills at the open · nothing is placed. Session 9 of 60:
    nothing is judged before session 60" and an empty screen): it now says what was checked, what happens next, and what he can do."""
    t = today or IS.today()
    m = money or IS.money()
    plan = m.get("plan") or {}
    mb = IS._managed()
    raw = mb.get("plan") or {}
    pts = [IS._tidy(x) for x in IS._split_points(str(plan.get("words") or ""))] if plan.get("words") else []
    card = next((c for c in t.get("cards") or [] if c.get("kind") == "plan"), None)
    if card:
        pts = card.get("points") or pts
    none = bool(plan.get("no_change"))
    n = mb.get("positions")
    fs, wd = plan.get("for_session"), raw.get("written_day")
    why = []
    if none:
        why = IS._safe(_why_no_cut, raw) or ["No stock is due for a sale."]
        named = "lowest-graded" in why[0]
        if isinstance(n, int) and n > 1:
            why.append(f"We keep the other {n - 1} as they are." if named else f"We keep all {n} as they are.")
    when = _day_word(fs) if fs else ""
    after = "We check again after " + ("today's close." if when == "today" else f"the close {when}." if when else "the next close.")
    nxt = [after] if none else [f"We buy and sell at the open {when}, on paper.".replace("  ", " ").replace(" ,", ","), after]
    parts = [K.pill("No change" if none else f"{IS.counted(plan.get('cuts') or 0, 'cut')} · {IS.counted(len(plan.get('buys') or []), 'buy')}", icon="check"),
             K.heading(f"Nothing to buy or sell {when}".rstrip() if none else f"What we change {when}".rstrip() if fs else "The next session's plan"),
             None if none else K.line(str(plan.get("brief") or t.get("decision") or "No plan is written yet.").split(" (")[0].rstrip(".") + "."),
             _said(why) if why else None,
             _said(pts[:6], title="The plan") if pts and not none else None,
             _said(nxt, title="What's next") if fs else None,
             _actions([_act("Why no change?" if none else "Why these?", None, "ask",
                            K.ask("Why is there no change for the next session? What was checked?" if none else "Why these cuts and replacements? What else passed the filters?")),
                       _act("See what we hold", None, "bars", K.place("account")),
                       _act("Suggest a change", None, "pencil",
                            K.ask("I want to suggest a change to the paper book for the next session. Ask me what I have in mind, then tell me what you think of it."))]),
             K.trust((f"Written {IS._dw(wd)}. " if wd else "") + "On paper only: no real order is placed.")]
    return K.page("The plan", parts, bar_kind="close", ask_q="What will you change in my portfolio next session, and why?")


def morning_page(m: dict | None = None) -> dict:
    m = m or views.morning()
    pts = IS._view_points(m.get("view") or []) if m.get("view") else []
    ch = IS._split_points(" ".join(m.get("chances") or [])) if m.get("chances") else []
    w = IS._watch_points(m.get("watch") or []) if m.get("watch") else []
    parts = [K.heading(f"The morning view · before the {m.get('session_words') or 'last'} open"), K.points(pts),
             K.points(ch, title="Our chances, honestly" + (f" · {views.as_of_words(m.get('built_at'), 'view')}" if views.as_of_words(m.get("built_at"), "view") else ""))
             if ch else None, K.points(w, title="What to watch") if w else None,     # 3 Dec 2026 (flag 303): its time, said
             K.trust("Written before the open from the evening's data. Base rates, never a forecast.")]
    return K.page("Morning view", parts, ask_q="Walk me through this morning's view: what matters most, and what would change it?")


def _split_row(p: str) -> dict:
    s = str(p).strip().rstrip(".").replace("India VIX", "Fear gauge")      # the screens' own word for it (plain.scrub)
    if ": " in s[:24]:
        a, b = s.split(": ", 1)
    elif " · " in s:
        a, b = s.split(" · ", 1)
    else:
        a, b = K.title_sub(s)
    return K.row(K.clip(a[:1].upper() + a[1:], 6, 38), K.clip(b[:1].upper() + b[1:], 8, 44) if b else None)   # 5: plain words can lengthen a name (VIX: the fear gauge)


# ------------------------------------------------------------------------------------------------ activity
# 14 Nov 2026 (Madhav, with screenshots of a trade, the plan and three changes: "why don't we have options on what to do with that"): a page
# one tap down says what happened in plain words, what happens next, and ends with what he can do from there.
def _actions(rows: list) -> dict:
    return K.rows("Want to know more?", [r for r in rows if r])             # 18 Dec 2026 (flag 497): was "What you can do"


def _act(title: str, sub: str | None, icon: str, to: dict) -> dict:
    return K.row(title, sub, icon=icon, to=to)


def _option_story(r: dict, name: str, what: str) -> list[str]:
    """An options trade told in three short lines: what we expected, what the index did, what our option did. The result itself is the page's big
    number, so it is not said again (flag 497)."""
    opt = (r.get("legs") or {}).get("option") or {}
    ip = r.get("index_proxy") or {}
    up = r.get("dir") == 1
    out = [f"We expected {name} to {'rise' if up else 'fall'}."]
    a, b = ip.get("entry"), ip.get("exit_px")
    if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a:
        out.append(f"It barely moved, from {a:,.0f} to {b:,.0f}." if abs(b / a - 1) < 0.0005 else
                   f"It went {'our way' if (b > a) == up else 'against us'}, from {a:,.0f} to {b:,.0f}.")
    p_in, p_out, lot, result = opt.get("entry_realistic"), opt.get("exit"), opt.get("lot"), opt.get("net_rs_realistic")
    if all(isinstance(x, (int, float)) for x in (p_in, p_out, lot, result)):
        went_our_way = any("our way" in x for x in out)
        if p_out == p_in:
            out.append(f"Our option ended where it started, at {_rs(p_in)}.")
        elif p_out > p_in:
            out.append(f"Our option rose from {_rs(p_in)} to {_rs(p_out)}" + (", less than the costs." if result <= 0 else "."))
        else:
            out.append(f"Our option {'still ' if went_our_way else ''}fell from {_rs(p_in)} to {_rs(p_out)}.")
    return out


def _mini(build):
    """11 Dec 2026 (Madhav, 10 Dec: "doesn't need minimise, when dragged down, it closes. Not everything needs that action"): only a
    trade's own page can be minimised in the app's sheet; every other page closes when dragged down."""
    def wrapped(*a, **k):
        p = build(*a, **k)
        if isinstance(p, dict):
            p["sheet"] = "mini"
        return p
    wrapped.__name__, wrapped.__doc__ = build.__name__, build.__doc__
    return wrapped


@_mini
def managed_trade_page(r: dict) -> dict:
    """One managed-book buy or sell, its own page (10 Dec 2026: Activity and Trade history both open it)."""
    day = str(r.get("for_session") or "")[:10]
    nm = _name(r.get("symbol"))
    side = "Bought" if r.get("side") == "BUY" else "Sold"
    return K.page("Trade", [K.hero(f"{side} {nm} · {IS._dw(day)}", _rs(r.get("value_inr")), since="the managed book, on paper"),
                          K.kv([K.kvrow("Quantity", str(r.get("qty"))), K.kvrow("Price", _rs(r.get("price"))), K.kvrow("Costs", _rs(r.get("cost_inr"))),
                                K.kvrow("Opened", f"{r['gap_pct']:+.1f}% from the close" if isinstance(r.get("gap_pct"), (int, float)) else "—"),
                                K.kvrow("Safety stop", _rs(r.get("stop")))]),
                          _said([IS._tidy(str(r.get("why")))], title="Why") if r.get("why") else None,
                          _said([("We hold it on paper" + (f", with a safety stop at {_rs(r.get('stop'))}" if r.get("stop") else "") + ".") if r.get("side") == "BUY"
                                 else "The money stays in our paper book."], title="What's next"),
                          _actions([_act(f"Why did we {'buy' if r.get('side') == 'BUY' else 'sell'} it?", None, "ask",
                                         K.ask(f"In plain words, why did the managed book {'buy' if r.get('side') == 'BUY' else 'sell'} {nm} on {IS._dw(day)}?")),
                                    _act("How is it doing now?", None, "bars", K.ask(f"How has {nm} done since the managed book {'bought' if r.get('side') == 'BUY' else 'sold'} it on {IS._dw(day)}?")),
                                    _act("Something looks wrong", None, "flag",
                                         K.ask(f"I want to flag a problem with the paper trade in {nm} on {IS._dw(day)}. Ask me what looks wrong before you file it."))]),
                          K.trust("Paper only, at the NSE open.")],
                 ask_q=f"Why did the managed book {'buy' if r.get('side') == 'BUY' else 'sell'} {nm} on {IS._dw(day)}, and how is it doing?")


@_mini
def option_trade_page(r: dict) -> dict:
    """One closed options trade, its own page (10 Dec 2026: Activity and Trade history both open it)."""
    day = str(r.get("date") or "")
    opt = (r.get("legs") or {}).get("option") or {}
    net = opt.get("net_rs_realistic")
    name = IDX.get(str(r.get("index")), str(r.get("index")))
    what, detail = _option_bought(r)
    late = bool(r.get("scored_late"))
    ended = {"ATRSTOP": "Its stop", "ORSTOP": "The range stop", "NEXTOPEN": "At the next open"}.get(str(r.get("exit")), str(r.get("exit") or "—"))
    if late and str(r.get("exit")) == "NEXTOPEN":
        ended = "At the next regular open, scored late"
    return K.page("Options trade", [K.hero(f"Bought a {what} · {IS._dw(day)}", _rs(round(net), sign=True), tone=_tone(net),
                                         since="one lot, on paper, after costs" + (f"; {detail}" if detail else "")),
                                  K.kv([K.kvrow("Option", str(opt.get("tradingsymbol") or "—")), K.kvrow("In", _rs(opt.get("entry_realistic"))), K.kvrow("Out", _rs(opt.get("exit"))),
                                        K.kvrow("Lot", f"{opt.get('lot'):.0f}" if isinstance(opt.get("lot"), (int, float)) else "—"),
                                        K.kvrow("How it ended", ended),
                                        K.kvrow("Result", _rs(round(net), sign=True), tone=_tone(net), bold=True)]),
                                  _said(_option_story(r, name, what), title="What happened"),
                                  K.points([IS._tidy(str(r.get("late_why") or ""))], title="Scored late") if late and r.get("late_why") else None,
                                  _said([f"One {'loss' if net < 0 else 'win' if net > 0 else 'trade'} doesn't change our rules. We look again at every open."], title="What's next"),
                                  _actions([_act("Why did we take it?", None, "ask",
                                                 K.ask(f"In plain words, why did the options line buy a {what} on {IS._dw(day)}? What did it see that morning?")),
                                            _act("What did we learn?", None, "note", K.ask(f"What did the options trade on {name} on {IS._dw(day)} teach, and does it change anything?")),
                                            _act("Something looks wrong", None, "flag",
                                                 K.ask(f"I want to flag a problem with the options trade on {name} on {IS._dw(day)}. Ask me what looks wrong before you file it.")),
                                            _act("All options trades", None, "list", K.place("options"))]),
                                  K.trust("Paper only: no real money is involved.")],
                 ask_q=f"Tell me about the options trade on {name} on {IS._dw(day)}: why, how it ended, and what it taught.")


def _events(full: bool = True) -> list[tuple]:
    since = (dt.date.today() - dt.timedelta(days=DAYS_BACK)).isoformat()
    out = []
    for r in _jsonl(IS.DATA / "paper" / "managed" / "ledger.jsonl"):
        day = str(r.get("for_session") or "")[:10]
        if day < since:
            continue
        nm = _name(r.get("symbol"))
        if r.get("filled"):
            side = "Bought" if r.get("side") == "BUY" else "Sold"
            sub = f"For the {_name(r.get('for_cut'))} cut" if r.get("for_cut") else K.clip(IS._tidy(r.get("why")), 6, 40)
            to = _page_or(managed_trade_page, r, None) or _no_page(f"{side} {nm}")         # 12 Dec (flag 457): one odd record never empties Activity
            out.append((day, 2, K.row(f"{side} {nm}", sub, right=_rs(r.get("value_inr")), icon="up" if r.get("side") == "BUY" else "down", tag="trade", to=to) | {"kind": "stocks"}))
        else:
            out.append((day, 2, K.row(f"Skipped {nm}", K.clip(IS._tidy(r.get("skipped") or "Not filled"), 7, 44), icon="pause", tag="trade")))
    for r in IS._safe(IS._sp1_outcomes) or []:              # 12 Nov (G-01): one row per trade, a late score marked
        day = str(r.get("date") or "")
        opt = (r.get("legs") or {}).get("option") or {}
        net = opt.get("net_rs_realistic")
        if day < since or net is None:
            continue
        name = IDX.get(str(r.get("index")), str(r.get("index")))
        what, detail = _option_bought(r)                    # 12 Nov (G-23): a bought put or call, its strike, month and premium
        late = bool(r.get("scored_late"))
        to = _page_or(option_trade_page, r, None) or _no_page(f"Options · {what}")
        out.append((day, 1.5, K.row(f"Options · {what}", "Bought, closed on paper" + (", scored late" if late else ""), right=_rs(round(net)), right_tone=_tone(net),
                                    icon="down" if net < 0 else "up", tag="trade", to=to) | {"kind": "options"}))
    for p in _jsonl(IS.DATA / "paper" / "managed" / "plans.jsonl"):
        day = str(p.get("written_day") or "")[:10]
        if day < since:
            continue
        sub = "No change" if p.get("no_change") else f"{IS.counted(len(p.get('cuts') or []), 'cut')} · {IS.counted(len(p.get('buys') or []), 'buy')}"
        pg = K.page("The plan", [K.heading(f"The plan for {IS._dw(p.get('for_session'))}"), K.points([IS._tidy(x) for x in IS._split_points(str(p.get("words") or ""))]),
                                 K.trust(f"Written {IS._dw(day)} · {p.get('rules') or ''} · fills at the open · nothing is placed")],
                    ask_q=f"Tell me about the plan for {IS._dw(p.get('for_session'))}.")
        out.append((day, 0.5, K.row(f"Plan for {IS._dw(p.get('for_session'))}", sub, icon="check", tag="note", to=K.to_page(pg))))
    try:
        from jarvis.service import places as CP
        out += CP.change_rows("india", since)
    except Exception:  # noqa: BLE001
        pass
    out.sort(key=lambda e: (e[0], -e[1]), reverse=True)
    return out


TRADE_KINDS = [{"id": "all", "label": "All trades"}, {"id": "options", "label": "Options"}, {"id": "stocks", "label": "Stocks"},
               {"id": "practice", "label": "Practice"}]


def activity(full: bool = True) -> dict:
    ev = _events(full)
    chips = K.chips([{"id": "all", "label": "All"}, {"id": "trade", "label": "Trades"}, {"id": "change", "label": "Changes"}, {"id": "note", "label": "Plans"},
                     {"id": "fix", "label": "Fixes"}, {"id": "you", "label": "For you"}], sort=K.SORT_DATED, on="trade" if any(r.get("tag") == "trade" for _d, _o, r in ev) else None)   # 14 Nov (Madhav): Recents ⌄; opens on Trades when there are any
    chips["sub"] = {"trade": TRADE_KINDS}                     # 10 Dec 2026 (Madhav): Trades gets a sub-filter by trade type; rows carry 'kind'
    parts = [chips,
             {"t": "needs", "title": "Waiting for you", "tags": ["you"]}]
    if full:                                                  # 5 Dec 2026 (flag 385): what is open now, and the practice trades' box
        try:
            on = open_now_rows()
            parts.append(K.rows("Open now", on, count=len(on), tags=["all", "trade"]) if on else K.rows("Open now", [K.row("Nothing open", "No options lot or stock held")], tags=["all", "trade"]))
        except Exception:  # noqa: BLE001  Activity still builds
            pass
        try:
            pr = _practice_raw()
            n_open = sum(1 for _d, k, _p in pr if k == "open")
            parts.append(K.rows("Practice trades", [_practice_row(k, p) for _d, k, p in pr[:3]], count=len(pr), more=K.place("practice"),
                                sub=f"{n_open} open · {len(pr) - n_open} closed · not your money", tags=["all", "trade"]))
        except Exception:  # noqa: BLE001
            pass
    days = _activity_days(ev)
    for d, rows in K.lazy_days(days).items():                 # 16 Nov (G-74): an older row's sheet is fetched when it is tapped
        parts.append(K.rows(IS._dw(d), rows))
    if not ev:
        parts.append(K.line("Nothing has happened in the last three weeks."))
    return K.surface("activity", "india", parts, title="Activity")


def _activity_days(ev: list[tuple]) -> dict:
    days: dict[str, list] = {}
    for d, _o, r in ev:
        days.setdefault(d, []).append(r)
    return {d: days[d][:25] for d in list(days)[:14]}


def activity_sheet(key: str, full: bool = True) -> dict:
    """The sheet behind an older Activity row (16 Nov 2026, G-74). Madhav's own, like Activity itself."""
    if not full:
        return {"ready": False, "kind": "place", "name": "activity", "words": "This page shows Madhav's account. A guest's own book is on the practice screens."}
    return K.find_sheet(_activity_days(_events(full)), key)


# ------------------------------------------------------------------------------------------------ Home
def _index_box(t: dict, name: str = "Nifty 50"):
    pages = (t.get("tiles") or [{}])[0].get("pages") or []
    p = next((x for x in pages if x.get("label") == name), pages[0] if pages else {})
    m = re.search(r"\(([+−-]?[\d.]+%)\)", str(p.get("sub") or ""))
    return p, (m.group(1).replace("-", "−") if m else None)


def _spark(key: str) -> list:
    try:
        j = json.loads((views.DATA / "manifests" / "technicals.json").read_text())
        return K.thin((((j.get("indices") or {}).get(key) or {}).get("chart") or {}).get("closes", [])[-60:], 30)
    except Exception:  # noqa: BLE001
        return []


def _box_since(p: dict) -> str | None:
    """Home's box is half a screen wide and gives this one line, with the change before it: about 19 letters in all. 25 Dec 2026 (565, S2): "+0.1% Mon 28 Dec,
    not final yet" was cut to "+0.1% Mon 28 Dec, ..." by the phone, so the one thing he had to know never reached him. Here the box says "not final yet" or
    "not checked" (its day stands beside its name, _box_name), and else the day. S33: "Live · 09:40 Indian time" lost its last two words, so nobody could
    tell whose 9:40 it was: it is his clock now ("live, 11:10 pm"). Why prices stand still is said on Markets."""
    if IS.final_mark(p):
        return IS.final_mark(p)
    s = str(p.get("sub2") or "").split(" · live prices paused")[0].replace(" close", "")
    m = re.match(r"(Live|Pre-open) · (\d{1,2}):(\d\d)", s)
    if m:
        from zoneinfo import ZoneInfo
        from jarvis.india import livesession as L
        t = dt.datetime.now(L.IST).replace(hour=int(m[2]), minute=int(m[3]), second=0, microsecond=0).astimezone(ZoneInfo("America/Toronto"))
        return "pre-open" if m[1] == "Pre-open" else f"live, {t:%-I:%M} {t:%p}".replace("AM", "am").replace("PM", "pm")
    return s or None


def _box_name(name: str, p: dict) -> str:
    """The index's name, with its own weekday while its close is not proven ("Nifty 50 · Mon"). 25 Dec 2026 (565, S25): the day was left to Home's first
    line, and that is the account's day, which moves at about 8:50 pm: Monday's Nifty stood under "Thu, 24 Dec · Close" from 5 am to 8:25 pm."""
    return f"{name} · {dt.date.fromisoformat(p['day']):%a}" if IS.final_mark(p) and p.get("day") else name


def _index_boxes(t: dict) -> list[dict]:
    """Home's first box: the Nifty 50 and Bank Nifty, each with its day's change and its last 60 closes."""
    out = []
    for name, key in (("Nifty 50", "NIFTY 50"), ("Bank Nifty", "NIFTY BANK")):
        p, chg = _index_box(t, name)
        if p.get("label") != name:
            continue
        out.append(K.box(_box_name(name, p), p.get("value") or "—", change=chg, tone=p.get("tone"), since=_box_since(p),
                         spark=_spark(key), to=K.place({"NIFTY 50": "nifty", "NIFTY BANK": "banknifty"}[key])))
    return out


def _options_caption(t: dict, m: dict) -> str:
    """The old Options page's words: an open trade, or none, and the last one closed."""
    pages = ((t.get("tiles") or [{}, {}])[1:2] or [{}])[0].get("pages") or []
    p = next((x for x in pages if x.get("label") == "Options"), {})
    ob = m.get("options_book") or {}
    return K.clip(p.get("sub") or ("No open trade" if not ob.get("open") else f"{len(ob['open'])} open"), 6, 30)


def _toronto(day: str, hhmm: str = "09:15") -> str:
    """An India-time moment as Toronto reads it ('Sun 10:45 pm')."""
    try:
        from zoneinfo import ZoneInfo
        h, mi = (int(x) for x in hhmm.split(":"))
        d = dt.date.fromisoformat(str(day)[:10])
        at = dt.datetime(d.year, d.month, d.day, h, mi, tzinfo=ZoneInfo("Asia/Kolkata")).astimezone(ZoneInfo("America/Toronto"))
        return f"{at:%a} {at.hour % 12 or 12}:{at:%M} {'am' if at.hour < 12 else 'pm'}"
    except Exception:  # noqa: BLE001
        return ""


def _down_story(t: dict) -> tuple[str, str, str]:
    """What is down, in plain words: (title, story, when it was checked). The Zerodha sign-in gets its own story (14 Nov 2026: the notice
    said only '1 part down')."""
    run = t.get("running") or {}
    try:
        jobs = (views.readmodel().get("jobs") or {}).get("jobs") or []
    except Exception:  # noqa: BLE001
        jobs = []
    bad = [x for x in jobs if not x.get("ok")]
    probs = " ".join("; ".join(x.get("problems") or []) for x in bad)
    checked = str(run.get("checked") or "")
    if re.search(r"token|sign-in|signin|NeedLogin", probs, re.I):
        nxt = re.search(r"next sign-in automatic at ([^;(]+?)(?:\s*\(|;|$)", probs)
        story = ("A job that saves the evening's market data found the Zerodha sign-in expired, so it saved nothing that run. "
                 + "On a day with no market, nothing is lost. "
                 + (f"Ananta signs in to Zerodha again by itself ({nxt.group(1).strip()}). " if nxt else "Ananta signs in to Zerodha again by itself before the next session. ")
                 + "You only need to sign in by hand if that fails, and Ananta will tell you.")
        return "Zerodha sign-in: one job missed", story, checked
    names = ", ".join(str(x.get("label") or "a job").replace("_", " ") for x in bad[:3])
    story = (f"{run.get('words') or 'A part is down'}. " + (f"The job{'s' if len(bad) != 1 else ''} affected: {names}. " if names else "")
             + "Ananta's own check found it; it says so here until the job runs cleanly again.")
    return str(run.get("words") or "A part is down"), story, checked


def home_notices(t: dict, m: dict, clk: dict) -> list[dict]:
    """Home's Heads-up (14 Nov 2026, Madhav: "aren't these notifications? ... we need a box for it ... when I click on them, only option
    I have is ask Ananta"): each notice opens a sheet with the whole story and what he can do from it."""
    out = []
    run = t.get("running") or {}
    if not run.get("ok"):
        nid = "run:" + dt.date.today().isoformat()
        title, story, checked = _down_story(t)
        out.append(K.notice(nid, K.clip(title, 10, 70), K.notice_sheet(
            title, story, nid, status=(checked[:1].upper() + checked[1:] + ".") if checked else None,
            actions=[K.act("status", "What runs, and when", K.place("proof"), "The clocks and checks behind Ananta, and when each runs.", icon="clock")],
            ask_q="Is everything running? What is down, since when, what does it affect, and do I need to do anything?")))
    nxt = clk.get("next_session")
    if clk.get("state") in ("closed", "no_session") and nxt:
        today_in = clk.get("today_india")
        hol = today_in and dt.date.fromisoformat(today_in).weekday() < 5 and clk.get("state") == "no_session"
        nid = "next:" + nxt
        tor = _toronto(nxt)
        plan = (m.get("plan") or {})
        brief = str(plan.get("brief") or "").split(" (")[0].rstrip(".").split(": ", 1)[-1]
        story = (("The market is closed today for a holiday. " if hol else "")
                 + f"The Indian market opens {IS._dw(nxt)} at 09:15 India time" + (f", which is {tor} in Toronto" if tor else "") + ". "
                 + (f"The plan for that session: {brief[:1].lower() + brief[1:]}." if brief else "The plan for that session is written the evening before."))
        out.append(K.notice(nid, ("Market holiday today. " if hol else "") + f"Next session {IS._dw(nxt).split(' ')[0]}, 09:15 India time", K.notice_sheet(
            f"Next session: {IS._dw(nxt)}", story, nid,
            actions=[K.act("plan", "See the plan", K.place("plan"), "What the managed book will do that session, and why.", icon="check"),
                     K.act("morning", "See the morning view", K.place("morning"), "The market before the open: trend, the fear gauge, what to watch.", icon="sun")],
            ask_q=f"What should I know before the session on {IS._dw(nxt)}?")))
    hs = [h for h in m.get("holdings") or [] if str(h.get("action") or "").lower() not in ("hold", "watch", "")]
    if hs:
        nid = "hs:" + str(t.get("session"))
        from collections import Counter
        cnt = Counter(str(h.get("action") or "").lower() for h in hs)
        words = {"add": "Add", "tidy": "Tidy up", "trim": "Trim", "reduce": "Reduce"}
        cards = [{"label": words.get(k, k.title()), "value": str(n), "sub": "holding" if n == 1 else "holdings"} for k, n in cnt.most_common()]
        top = sorted(hs, key=lambda h: {"reduce": 0, "trim": 1, "add": 2, "tidy": 3}.get(str(h.get("action")).lower(), 9))[:3]
        story = ("Ananta graded each of your Zerodha holdings and has a suggestion for these. They are suggestions only: nothing is bought or sold "
                 "in your real account. First in line: " + "; ".join(f"{_name(h.get('symbol'))}, {words.get(str(h.get('action')).lower(), h.get('action')).lower()}" for h in top) + ".")
        out.append(K.notice(nid, f"{len(hs)} suggestions on your holdings", K.notice_sheet(
            f"{len(hs)} suggestions on your holdings", story, nid, cards=cards,
            actions=[K.act("holdings", "See every suggestion", K.place("holdings"), "Each holding with its grade, the suggestion and why.", icon="bars")],
            ask_q="Of the suggestions on my holdings, which should I act on first, and why?")))
    return out[:3]


def _evening_at() -> str:
    """When the evening run writes the next session's plan, from the jobs themselves ('8:20 pm Toronto (06:50 IST)'), or ''."""
    try:
        from jarvis.india import schedule
        return schedule.at("com.ananta.india.evening")
    except Exception:  # noqa: BLE001
        return ""


def _lots_not_scored(clk: dict, fetch=None) -> list[tuple]:
    """The latest session's options trades that have no score on file yet: still open, or closed and waiting for the evening's score."""
    from jarvis.india import livesession as L
    if not clk.get("latest_session"):
        return []
    ot = L.options_today(clk, fetch if fetch is not None else IS._shared_fetch(clk)) or {}
    day = str(ot.get("day") or "")[:10]
    scored = {(str(r.get("date")), str(r.get("index"))) for r in IS._safe(IS._sp1_outcomes) or []
              if ((r.get("legs") or {}).get("option") or {}).get("net_rs_realistic") is not None}
    out = []
    for x in ot.get("taken") or []:
        if not day or (day, str(x.get("index"))) in scored:
            continue
        what = f"{IDX.get(x.get('index'), x.get('index'))} {'put' if x.get('option_type') == 'PE' else 'call' if x.get('option_type') == 'CE' else 'option'}"
        if IS._option_open(x, clk):
            entry = x.get("option_fill") or x.get("option_price_at_decision")
            row = K.row(what, f"Bought {IS._dw(day)}", right="Open", icon="clock", tag="trade", to=K.to_page(open_option_page(x, entry, x.get("paper_move_inr_per_lot"))))
        else:
            net = (x.get("result") or {}).get("net_inr")
            row = K.row(what, f"Closed {IS._dw(day)}", right=_rs(net) if isinstance(net, (int, float)) else "Closed", right_tone=_tone(net), icon="bars", tag="trade", to=_no_page(what))
        out.append((day, row))
    return out


def did_rows(full: bool = True, clk: dict | None = None, fetch=None) -> list[dict]:
    """Home's What Ananta did (18 Dec 2026, Madhav's yes in chat): what it did in the market and nothing else, the newest two trades (an
    options trade or a stock, open or closed) and the newest plan, each with its day under it and its result on the right. A change to the
    app itself ("Safety: When Claude is out during the exam...") stays in Activity and What's new."""
    since = (dt.date.today() - dt.timedelta(days=DAYS_BACK)).isoformat()
    trades = list(IS._safe(_lots_not_scored, clk if clk is not None else _clk(), fetch) or [])
    for r in IS._safe(IS._sp1_outcomes) or []:
        net = ((r.get("legs") or {}).get("option") or {}).get("net_rs_realistic")
        day = str(r.get("exit_day") or r.get("date") or "")[:10]          # the day it closed: one held overnight closes on the next session
        if net is None or day < since:
            continue
        what = _option_bought(r)[0]
        to = _page_or(option_trade_page, r, None) or _no_page(f"Options · {what}")
        trades.append((day, K.row(what, f"Closed {IS._dw(day)}", right=_rs(round(net)), right_tone=_tone(net), icon="down" if net < 0 else "up", tag="trade", to=to)))
    plan = None
    for day, _o, r in _events(full):
        if r.get("kind") == "stocks":
            trades.append((day, {**{k: v for k, v in r.items() if k != "kind"}, "sub": IS._dw(day)}))
        elif r.get("tag") == "note" and plan is None:
            plan = {**r, "sub": "Stocks", "right": str(r.get("sub") or "").replace(" · ", ", ") or None}
    trades.sort(key=lambda e: e[0], reverse=True)                          # a stable sort: on one day an open lot stays ahead of a closed one
    return [r for _d, r in trades[:2]] + ([plan] if plan else [])


def home(full: bool = True) -> dict:
    t, m = IS.today(full), IS.money(full)
    clk = _clk()
    mb = IS._managed()
    value, ret, start = m.get("value_inr"), (m.get("managed") or {}).get("return_pct"), mb.get("start_inr")
    plan = m.get("plan") or {}
    brief = str(plan.get("brief") or t.get("decision") or "")
    a, _, b = brief.partition(": ")
    line = (a.rstrip(".") + ".") if b else K.clip(brief, 9, 60)
    sub = (b[:1].upper() + b[1:]).rstrip(".") + "." if b else ""
    nxt = clk.get("next_session") if clk.get("state") in ("closed", "no_session") else None
    st = clk.get("state")
    label = (f"Next session · {IS._dw(nxt)}" if nxt else f"Before the open · {IS._dw(clk.get('today_india'))}" if st in ("before_open", "pre_open") and clk.get("today_india")
             else "Today · market hours" if st == "open" else "Today")
    # 12 Nov 2026, the keen outside audit (G-04): from the Indian day's turn (1:30 pm Toronto) to the evening run, Home headed this block
    # "Before the open · Thu 12 Nov" and filled it with Wednesday's plan ("No change on Wednesday"): the next plan is written only by the
    # evening run. The block now names the plan's own day; a plan for a session that has passed says so, and when the next one comes.
    fs = str(plan.get("for_session") or "")[:10]
    upcoming = str(nxt or (clk.get("today_india") if st in ("before_open", "pre_open", "open") else "") or "")[:10]
    if fs and upcoming and fs < upcoming:
        label = f"Last plan · {IS._dw(fs)}"
        at = _evening_at()
        # 12 Nov (the outside check of repair 4, N11): "The plan for Fri 13 Nov is written at 8:20 pm Toronto (06:50 IST)." was 14 words,
        # one over the block's second line for most of the day
        sub = f"Plan for {IS._dw(upcoming)}: written at {at}." if at else f"The plan for {IS._dw(upcoming)} is not written yet."
    stocks, cash = m.get("stocks_inr") or 0, m.get("cash_inr") or 0
    # 12 Nov 2026 (G-11): the options money at the options line's own value, as the total counts it, so the parts make the total
    at_value = isinstance(m.get("options_value_inr"), (int, float))
    opts = (m.get("options_value_inr") if at_value else m.get("options_inr")) or 0
    tot = (stocks + opts + cash) or 1
    out_words = _left_total() if at_value else ""          # 12 Nov (the outside check of repair 4, N4): a total that leaves a trade out says so
    pnl = (IS._safe(pnl_now, mb) or {}) if full else {}     # 14 Nov (Madhav): the stocks' and the options' profit/loss, the owner only
    n_opt = len((IS._safe(option_pnl_trades) or ([], []))[0]) if pnl else 0
    top = did_rows(full, clk)
    day = m.get("as_of_day") or mb.get("day")          # 12 Nov (G-03): the close the big number is marked at, from the book it comes from
    dwc = re.sub(r"^(\w{3}) ", r"\1, ", IS._dw(day)) if day else ""
    # 19 Nov 2026 (Madhav): the first line reads "Paper · Mon, 16 Nov · Close", with "Needs you" on its right (the app shows it when the
    # open list has something waiting, and Running otherwise)
    parts = [K.hero(f"Paper · {dwc} · Close" if day else "Paper", _rs(value), change=(f"{_rs(value - start, sign=True)} ({_pct(ret)})" if isinstance(value, (int, float)) and isinstance(start, (int, float)) and isinstance(ret, (int, float)) else _pct(ret) if ret is not None else None),
                    tone=_tone(ret), since=((f"since {IS._dw(mb.get('start_day'))}" if mb.get("start_day") else "")
                           # 12 Nov evening (repair 2's outside check, N7): a holding with no close that day is said beside the big number
                           + (f" · {len(mb['kept_old_price'])} at an older price" if mb.get("kept_old_price") else "")
                           + (f"; {out_words}" if out_words else "")) or None,
                    status={"ok": bool((t.get("running") or {}).get("ok")), "words": "Running" if (t.get("running") or {}).get("ok") else "Needs a look"}),
             K.boxes([K.paged(_index_boxes(t)),
                      K.paged([K.box("In stocks", _rs(stocks), bar=[round(stocks / tot, 3), round(opts / tot, 3)], caption=f"{mb.get('positions') or len(m.get('holdings') or [])} stocks", to=K.place("stocks")),
                               # 12 Nov (N4, N5): it said "At the line's value", a second meaning beside the Options page's own figure
                               # 13 Nov (the outside read of the merge): "1 options trade left out" is about as wide as this box's one line on a
                               # phone; the box is labelled Options, so it says what Account's and Markets' options rows say
                               K.box("Options", _rs(opts), bar=[0, round(opts / tot, 3)], caption=(_left_n() or "Since the book began") if at_value else _options_caption(t, m),
                                     to=K.place("options")),
                               # 14 Nov 2026 (Madhav: "where is the profit or loss number? We want to see how we made in stocks and options"):
                               # the hero's change split in two, each opening to its chart, its breakdown and Ask Ananta; the two add up to it
                               K.box("Stocks P&L", _rs(pnl["stocks"], sign=True), change=_pct(pnl.get("stocks_pct")) if pnl.get("stocks_pct") is not None else None,
                                     tone=_tone(pnl["stocks"]), caption=f"Since {IS._dw(pnl['start_day'])}, after costs" if pnl.get("start_day") else "After costs",
                                     to=K.place("stocks_pnl")) if pnl else None,
                               K.box("Options P&L", _rs(pnl["options"], sign=True), change=_pct(pnl.get("options_pct"), 1) if pnl.get("options_pct") is not None else None,
                                     tone=_tone(pnl["options"]), caption=(f"{n_opt} trade{'s' if n_opt != 1 else ''} since {IS._dw(pnl['start_day'])}" if pnl.get("counted")
                                                                         else "Not in the total yet"),
                                     to=K.place("options_pnl")) if pnl else None])]),
             # 14 Nov (Madhav: the boxes did not add up to the big number): the cash, the third part, said under them
             K.line(f"Plus {_rs(cash)} in cash: stocks, options and cash make {_rs(value)}.") if isinstance(value, (int, float)) and cash else None,
             # 14 Nov 2026 (Madhav: "move the two boxes up for the first section, and the next session to the second"): the boxes and the
             # cash line under the big number, then the plan card
             K.today(label, line, sub, to=K.place("plan")),
             # 19 Nov 2026 (Madhav, the Apple Developer app's cards): each item its own card with a large icon
             {"t": "needs", "title": "Needs you", "badge": True, "more": K.place("notices"), "style": "cards"},
             # 14 Nov 2026 (Madhav): the notices are a titled section, after what needs him and before what Ananta did
             K.notices(home_notices(t, m, clk), title="Heads-up"),
             # 18 Dec 2026 (Madhav: "What Ananta did in the home tab should be shown like coming up section in markets tab"): one card, thin lines
             K.rows("What Ananta did", top, more=K.tab("activity")) if top else None]
    if parts and parts[0]:
        parts[0]["needs_to"] = K.place("notices")
    return K.surface("home", "india", parts, title="Home")


# ------------------------------------------------------------------------------------------------ Markets
# 10 Dec 2026 (flag 439; Madhav in chat: "Yes please add and do necessary changes", after another app's Earnings row): what is coming up,
# from what the service already reads: the one calendar (desk.calendar_events, records india/registrations/calendar_ahead.json), the results
# board meetings ahead (desk.json results_ahead, NSE's board-meetings calendar) for his holdings and the big banks of Bank Nifty, the monthly
# Bank Nifty contract's last day (the morning view's expiry, from Kite's instruments master), and a holding's results once filed (the morning
# view's holdings lines). No "beat" or "missed": there are no analysts' estimates on file (flag 199).
BIG_BANKS = ("HDFCBANK", "ICICIBANK", "SBIN", "KOTAKBANK", "AXISBANK", "INDUSINDBK", "BANKBARODA", "PNB", "FEDERALBNK", "IDFCFIRSTB", "AUBANK", "CANBK")
EVENT_TITLE = {"rbi_policy": "RBI rate decision", "union_budget": "Union Budget"}
# 18 Dec 2026 (Madhav's photo of Coming up: "India GDP first advance e..."): the phone cuts a row's name near 22 letters and the line under it
# near 27, so a known event has a short name of its own; its day stands under it
EVENT_SHORT = ((r"\bGDP\b", "India GDP estimate"), (r"Federal Reserve|\bFOMC\b", "US Fed rate decision"), (r"inflation|\bCPI\b", "India inflation"),
               (r"\bWPI\b|wholesale price", "Wholesale prices"), (r"\bIIP\b|industrial production", "Factory output"))
ROW_TITLE, ROW_SUB = 24, 28                       # letters that fit on one line beside "In 11 days"


def _event_title(kind: str, what: str) -> str:
    if EVENT_TITLE.get(kind):
        return EVENT_TITLE[kind]
    if re.match(r"RBI\b", what):
        return "RBI rate decision"
    plain = re.sub(r"\s*\(.*?\)", "", what).strip()
    return plain if len(plain) <= ROW_TITLE else next((t for pat, t in EVENT_SHORT if re.search(pat, what, re.I)), K.clip(plain, 4, ROW_TITLE))


def _when_words(day: dt.date, today: dt.date) -> str:
    n = (day - today).days
    return "Today" if n <= 0 else "Tomorrow" if n == 1 else f"In {n} days"


def coming_up(hs: list[dict], mv: dict, today: dt.date | None = None, events: list[dict] | None = None, results: dict | None = None) -> list[dict]:
    """One row per dated thing ahead, soonest first: {date, title, sub}."""
    from jarvis.india import desk
    today = today or dt.date.today()
    out = []
    for e in (events if events is not None else (IS._safe(desk.calendar_events, 10) or [])):
        try:
            d = dt.date.fromisoformat(str(e.get("date"))[:10])
        except ValueError:
            continue
        what = str(e.get("what") or "")
        out.append({"date": d, "title": _event_title(str(e.get("kind") or ""), what),
                    "sub": f"{d:%a} {d.day} {d:%b}" + (" · options sit out" if e.get("options_line_event_day") else "")})
    held = {str(h.get("symbol") or "") for h in hs}
    ra = results if results is not None else ((IS._safe(desk.load) or {}).get("results_ahead") or {})
    for day, syms in ra.items():
        try:
            d = dt.date.fromisoformat(str(day)[:10])
        except ValueError:
            continue
        for s in syms or []:
            if s in held or s in BIG_BANKS:
                out.append({"date": d, "title": _name(s), "sub": f"{d:%a} {d.day} {d:%b} · " + ("results, held" if s in held else "bank results")})
    bn = (((mv.get("expiry") or {}).get("by_index") or {}).get("BANKNIFTY") or {})
    if bn.get("date") and bn.get("monthly"):
        try:
            d = dt.date.fromisoformat(str(bn["date"])[:10])
            out.append({"date": d, "title": "Bank Nifty expiry", "sub": f"{d:%a} {d.day} {d:%b} · monthly"})
        except ValueError:
            pass
    out = [x for x in out if x["date"] >= today]
    out.sort(key=lambda x: (x["date"], x["title"]))
    # 18 Dec 2026: "No results, order, deal or dividend filing since ..." was shown under the heading "Results filed". Only a holding's own
    # line that says it filed its results counts ("MARICO: filed its results for the quarter ... (..., Thu 17 Dec 18:27 IST)")
    filed = []
    for x in (mv.get("holdings") or []):
        hit = re.match(r"([A-Z0-9&-]+): filed .*?\bits results\b(?:[^()]*\([^()]*?(\w{3} \d{1,2} \w{3}) \d\d:\d\d IST)?", x) if isinstance(x, str) else None
        if hit:
            filed.append({"date": today, "title": _name(hit.group(1)), "sub": "Results" + (f", {hit.group(2)}" if hit.group(2) else ""), "right": "Filed"})
    return filed[:2] + out


def coming_up_part(hs: list[dict], mv: dict) -> dict | None:
    rows = coming_up(hs, mv)
    if not rows:
        return None
    today = dt.date.today()
    rs = [K.row(r["title"], r["sub"], right=r.get("right") or _when_words(r["date"], today), icon="clock") for r in rows]
    page = K.page("Coming up", [K.rows(None, rs), K.trust("From Ananta's one calendar, NSE's board-meetings calendar and Kite's contract list. "
                                                         "No beat or miss: there are no analysts' estimates on file.")],
                  ask_q="What is coming up that could move the market, and what does the options line do on those days?")
    return K.rows("Coming up", rs[:3], count=len(rs), more=K.to_page(page) if len(rs) > 3 else None, tags=["all"])


# 12 Dec 2026 (flag 460), Madhav in chat with photos of India Markets and Wealthsimple's Solana page: "From the boxed area we start changing
# it. Instead of zerodha holdings, we show top Indian indices here. And these indices should be added to the top boxes as well. And then next
# comes the live options line where we show what Ananta is keeping track on in the options line. what we watch, what we hold and what we want.
# And it keep changing. And then comes zerodha holdings. And then watchlists, only name ... upon clicking we show what it has. Next will be top
# movers from Ananta scan: List of stocks and options in trend from our watch. We will provide morning view only on the top slider below the
# search bar like we show now. No need to show in this markets page too." His answers, ~13:50 Toronto: the four boxes are Nifty 50, Sensex,
# Bank Nifty, India VIX; the list of seven adds Fin Nifty, Nifty IT, Nifty Midcap 100; Coming up at the end, after Movers. The page's order,
# and where each row goes when tapped, is written first in docs/knowledge/screen_map.json (the app change checklist, point 4).
MARKETS_CHIPS = [{"id": "all", "label": "Indices"}, {"id": "options", "label": "Options"}, {"id": "holdings", "label": "Holdings"},
                 {"id": "watchlist", "label": "Watchlists"}, {"id": "movers", "label": "Movers"}, {"id": "view", "label": "Morning view"}]
GUEST_INDEX = ("sensex", "finnifty", "niftyit", "midcap100")


def _lvl(v) -> str:
    return f"{v:,.2f}" if isinstance(v, (int, float)) else "—"


def _sgn(c) -> str | None:
    return None if not isinstance(c, (int, float)) else f"{'+' if c > 0 else '−' if c < 0 else ''}{abs(c):.2f}%"


def index_now(t: dict, clk: dict | None = None, fetch=None, q: dict | None = None) -> dict:
    """slug -> {value, change, tone, since, spark} for the seven. Nifty 50, Bank Nifty and the fear gauge come from the same read as Home's
    boxes (12 Nov, G-05: one read, one day, everywhere); the four new ones from Kite's quote, or, when the quote has rolled over and says 0
    outside market hours, from the last two daily candles. An index Kite did not answer for has a dash and no change: nothing is made up."""
    clk = clk if clk is not None else _clk()
    q = q if q is not None else (IS._safe(IX.quotes, fetch) or {})
    out: dict = {}
    for slug, key, name, _sym, _tok in IX.INDICES:
        if slug in ("nifty", "banknifty"):
            p, chg = _index_box(t, name)
            if p.get("label") == name:
                out[slug] = {"value": p.get("value") or "—", "change": chg, "tone": p.get("tone"),
                             "since": str(p.get("sub2") or "").replace(" close", " close") or None, "spark": _spark(key)}
                continue
        if slug == "vix":
            vx = _vix(t)
            if vx:
                out[slug] = {"value": vx["value"], "change": _vix_change(vx), "tone": None, "since": vx.get("when"),
                             "spark": [c for _d, c in (IS._safe(IX.closes, "vix", 30, fetch) or [])]}
                continue
        x = q.get(slug) or {}
        last, pct, since = x.get("last"), x.get("change_pct"), "Live" if clk.get("state") == "open" else None
        if isinstance(last, (int, float)) and clk.get("state") != "open" and not pct:
            c, p2, day = IS._safe(IX.day_change, slug, fetch) or (None, None, None)
            if isinstance(p2, (int, float)):
                last, pct, since = c, p2, f"{IS._dw(day)} close" if day else None
        sp = [c for _d, c in (IS._safe(IX.closes, slug, 30, fetch) or [])]
        if isinstance(last, (int, float)) and sp and clk.get("state") == "open":
            sp = sp + [last]
        out[slug] = {"value": _lvl(last), "change": _sgn(pct) if isinstance(last, (int, float)) else None,
                     "tone": None if slug == "vix" else _tone(pct), "since": since if isinstance(last, (int, float)) else None, "spark": K.thin(sp, 30)}
    return out


def index_boxes_markets(now: dict) -> list[dict]:
    """Madhav's four boxes, in his order; each opens its index page."""
    out = []
    for slug in IX.BOXES:
        x = now.get(slug) or {}
        out.append(K.box(IX.BY[slug]["name"], x.get("value") or "—", change=x.get("change"), tone=x.get("tone"),
                         # 13 Nov (repair 2's confirm checks, P2 and Q1): the gauge's box says "Last price" after the close, else its name
                         caption=("Last price" if "last price" in str(x.get("since") or "") else "India VIX") if slug == "vix" and x.get("value") not in (None, "—") else None,
                         spark=x.get("spark") or None,
                         to=K.place(slug)))
    return out


def index_rows(now: dict) -> list[dict]:
    """The seven, each with its level, the day's change and a small line (spark); a tap opens the index page."""
    rows = []
    for slug, _key, name, _sym, _tok in IX.INDICES:
        x = now.get(slug) or {}
        r = K.row(name, None, right=x.get("value") or "—", right_sub=x.get("change"), right_tone=x.get("tone"), to=K.place(slug))
        if x.get("spark"):
            r["spark"] = x["spark"]
        rows.append(r)
    return rows


def _options_next(clk: dict, open_lots: int) -> str | None:
    """When the options line decides or closes next, from its four decision times (askwords.POINTS) and the clock."""
    from jarvis.india import askwords
    from jarvis.india import livesession as L
    pts = sorted(askwords.POINTS.values())
    st = clk.get("state")
    now = dt.datetime.now(L.IST).strftime("%H:%M")
    if st in ("before_open", "pre_open") and clk.get("today_india"):
        return f"Next: decides at {pts[0]} India time"
    if st == "open":
        ahead = [p for p in pts if p > now]
        if ahead:
            return f"Next: decides at {ahead[0]} India time"
    if open_lots:
        return "Next: the open lot closes at its stop or the next open"
    ns = clk.get("next_session")
    return f"Next: decides {IS._dw(ns)}, from {pts[0]} India time" if ns else None


def options_live(clk: dict | None = None, mv: dict | None = None, fetch=None, ot: dict | None = None) -> dict | None:
    """The options line, live (Madhav: "what we watch, what we hold and what we want. And it keep changing"): Watching (the indices its
    morning plan decides on), Holding (an open lot: in, now, the paper result; a lot closed today: its result), Passed (the points where it
    took nothing), and Next in the section's small line. Read from the line's own ledger (livesession.options_today) and the morning plan
    record; nothing is invented. The header opens the Options page; a lot opens its own trade page."""
    clk = clk if clk is not None else _clk()
    mv = mv if mv is not None else (IS._safe(views.morning) or {})
    if ot is None:
        from jarvis.india import livesession as L
        ot = (IS._safe(L.options_today, clk, fetch if fetch is not None else IS._safe(IS._shared_fetch, clk)) or {}) if clk.get("latest_session") else {}
    ol = mv.get("options_line") or {}
    plan = ol.get("plan") or {}
    by = plan.get("by_index") or {}
    day = str(ot.get("day") or "")[:10]
    # the morning plan, word for word, behind Watching and Passed: what it watches and why it passes are the plan's own words
    said = str(ol.get("words") or ot.get("words") or "")
    why_page = K.page("The options line's plan", [K.points([str(v) for v in by.values()] or [K.clip(said, 22, 160)], title="This morning's plan"),
                                                  K.points(list(ot.get("passed") or []), title=f"Passed on {IS._dw(day)}" if day else "Passed") if ot.get("passed") else None,
                                                  K.trust("From the options line's own ledger and its morning plan. Paper only: one lot each.")],
                      ask_q="What is the options line watching today, and why did it pass where it passed?") if (by or said or ot.get("passed")) else None
    rows = []
    if by:
        rows.append(K.row("Watching", " and ".join(IDX.get(k, k) for k in by) + (f" · plan at {str(plan.get('made_at'))[11:16]}" if plan.get("made_at") else ""),
                          icon="eye", to=K.to_page(why_page)))
    elif said:
        rows.append(K.row("Watching", K.clip(said, 9, 60), icon="eye", to=K.to_page(why_page)))
    open_lots = 0
    scored = {(str(r.get("date")), str(r.get("index"))): r for r in (IS._safe(IS._sp1_outcomes) or [])}
    for x in ot.get("taken") or []:
        nm = f"{IDX.get(x.get('index'), x.get('index'))} {x.get('option') or 'option'}"
        entry = x.get("option_fill") or x.get("option_price_at_decision")
        if x.get("closed") and x.get("result"):
            res = x["result"]
            sc = scored.get((str(ot.get("day")), str(x.get("index"))))
            rows.append(K.row(nm, f"Closed {IS._dw(day)} · " + ("its stop" if res.get("stopped") else "by its rule"),
                              right=_rs(res.get("net_inr"), sign=True) if isinstance(res.get("net_inr"), (int, float)) else "Closed",
                              right_tone=_tone(res.get("net_inr")), icon="bars", tag="trade",
                              to=(_page_or(option_trade_page, sc, None) if sc else None) or _no_page(nm)))
            continue
        if not IS._safe(IS._option_open, x, clk):
            continue
        open_lots += 1
        mvr = x.get("paper_move_inr_per_lot")
        rows.append(K.row(nm, " · ".join(v for v in ("Holding", f"in {_rs(entry)}" if entry else "", f"now {_rs(x.get('option_price_now'))}" if x.get("option_price_now") else "") if v),
                          right=_rs(mvr, sign=True) if isinstance(mvr, (int, float)) else "Open", right_tone=_tone(mvr), icon="bars", tag="trade",
                          to=K.to_page(open_option_page(x, entry, mvr))))
    if ot.get("passed"):
        n = len(ot["passed"])
        rows.append(K.row("Passed", f"{IS._dw(day)} · {n} point{'s' if n != 1 else ''} with no trade" if day else f"{n} points with no trade",
                          icon="close", to=K.to_page(why_page)))
    if not rows:                              # no plan and no record yet: said so, never a blank section
        rows.append(K.row("Watching", "No plan on file yet", icon="eye"))
    nxt = _options_next(clk, open_lots)
    return K.rows("Options line", rows[:3], count=len(rows), sub=nxt, more=K.place("options"), tags=["all", "options"])


def watchlist_parts(wl: list[dict]) -> list[dict]:
    """Watchlists by name with their count (Madhav: "only name ... upon clicking we show what it has"); a tap opens the list."""
    if not wl:
        return [{"t": "watchnew", "tags": ["all", "watchlist"], "title": "Watchlists",
                 "words": "Make a list of stocks to keep an eye on. Search a stock and add it, or start an empty list."}]
    rows = [K.row(K.clip(w.get("name"), 5, 30), f"{len(w.get('symbols') or [])} stock{'s' if len(w.get('symbols') or []) != 1 else ''}",
                  icon="list", to=K.place(f"watchlist:{w['id']}")) for w in wl]
    page = K.page("Watchlists", [K.rows(None, rows, plain=True), {"t": "watchnew", "title": None, "words": None}],
                  ask_q="How do the stocks in my watchlists look now?")
    return [K.rows("Watchlists", rows[:3], count=len(rows), more=K.to_page(page) if len(rows) > 3 else None, tags=["all"]),
            K.rows("Watchlists", rows, count=len(rows), tags=["watchlist"]),
            {"t": "watchnew", "tags": ["watchlist"], "title": None, "words": None}]


def _qb() -> dict:
    try:
        return (json.loads((views.DATA / "manifests" / "quotebook.json").read_text()).get("quotes") or {})
    except Exception:  # noqa: BLE001
        return {}


def _tech_all() -> dict:
    try:
        return json.loads((views.DATA / "manifests" / "technicals.json").read_text())
    except Exception:  # noqa: BLE001
        return {}


def _move_why(why) -> str:
    """A mover's reason in a few whole words. 18 Dec 2026 (flag 460): the desk's "no company filing found in the fetched days" was cut to
    "no company filing found…" on every row and took Markets over its word budget on real data; the short form says the same, whole."""
    w = str(why or "").strip()
    if w.lower().startswith("no company filing found"):
        return "No filing found"
    return K.clip(w or "No reason on file", 6, 36)


def movers(mv: dict | None = None, wl: list[dict] | None = None, hs: list[dict] | None = None, desk: dict | None = None, tech: dict | None = None,
           qb: dict | None = None) -> dict:
    """Top movers from Ananta's scan (Madhav: "List of stocks and options in trend from our watch"), in four groups, each row opening its
    stock or index page: the desk's biggest liquid moves with their reason (desk.json movers, the last quote book), Ananta's practice picks
    of the day (technicals.json picks, read only), the watched stocks (his holdings, watchlists and the picks) whose averages crossed in the
    last five sessions, and the options line's direction on each index (the morning plan record). Names to look at, never advice."""
    from jarvis.india import desk as DK
    from jarvis.india import watch as W
    mv = mv if mv is not None else (IS._safe(views.morning) or {})
    desk = desk if desk is not None else (IS._safe(DK.load) or {})
    tech = tech if tech is not None else _tech_all()
    qb = qb if qb is not None else _qb()
    nm = IS._safe(W.names) or {}
    name = lambda s: K.clip(W._tidy(nm.get(s) or (qb.get(s) or {}).get("name") or s), 4, 26)          # noqa: E731
    m = desk.get("movers") or {}
    big = sorted([r for side in ("up", "down") for r in (m.get(side) or [])[:6] if r.get("symbol")], key=lambda r: -abs(r.get("chg_1d_pct") or 0))
    moves = [K.row(name(r["symbol"]), _move_why(r.get("why")), right=_sgn(r.get("chg_1d_pct")) or "—",
                   right_tone=_tone(r.get("chg_1d_pct")), to=K.place(f"stock:{r['symbol']}")) for r in big[:8]]
    why = {str(p.get("symbol")): p for p in mv.get("picks") or [] if isinstance(p, dict)}
    picks = []
    for s in [str(x) for x in tech.get("picks") or []][:8]:
        c = (qb.get(s) or {}).get("chg_1d")
        fam = str((why.get(s) or {}).get("family") or "")
        picks.append(K.row(name(s), "Practice pick" + (f" · {fam.lower()}" if fam else ""), right=_sgn(100 * c) if isinstance(c, (int, float)) else "—",
                           right_tone=_tone(c), to=K.place(f"stock:{s}")))
    watched = []
    for s in [str(h.get("symbol")) for h in hs or []] + [s for w in wl or [] for s in w.get("symbols") or []] + [str(x) for x in tech.get("picks") or []]:
        if s and s not in watched:
            watched.append(s)
    st = tech.get("stocks") or {}
    crosses = []
    for s in watched:
        for k, a, b in (("cross_20_50", "20-day", "50-day"), ("cross_50_200", "50-day", "200-day")):
            c = (st.get(s) or {}).get(k) or {}
            n = c.get("sessions_ago")
            if isinstance(n, int) and n <= 5 and c.get("direction") in ("up", "down"):
                crosses.append((n, K.row(name(s), f"{a} average {'rose above' if c['direction'] == 'up' else 'fell below'} the {b}", right="Today" if n == 0 else f"{n}d ago",
                                         right_tone="good" if c["direction"] == "up" else "bad", to=K.place(f"stock:{s}"))))
    crosses = [r for _n, r in sorted(crosses, key=lambda x: x[0])][:8]
    by = ((mv.get("options_line") or {}).get("plan") or {}).get("by_index") or {}
    opts = [K.row({"NIFTY": "Nifty 50", "BANKNIFTY": "Bank Nifty"}.get(k, k), K.clip(str(v), 8, 44), to=K.place({"NIFTY": "nifty", "BANKNIFTY": "banknifty"}.get(k, "nifty")))
            for k, v in by.items() if k in ("NIFTY", "BANKNIFTY")]
    return {"moves": moves, "picks": picks, "crosses": crosses, "options": opts, "as_of": m.get("as_of"), "picks_day": tech.get("picks_day")}


MOVERS_TRUST = ("From the desk's biggest moves among liquid stocks (the last quote book), Ananta's practice picks, the averages of the stocks you "
                "watch, and the options line's plan. Names to look at, never advice.")


def movers_parts(mo: dict) -> list[dict]:
    groups = [("Biggest moves", mo["moves"], f"liquid stocks · {IS._dw(mo['as_of'])}" if mo.get("as_of") else "liquid stocks"),
              ("Ananta's practice picks", mo["picks"], IS._dw(mo["picks_day"]) if mo.get("picks_day") else None),
              ("Crossing their averages", mo["crosses"], "stocks you watch · last 5 sessions"),
              ("Options line, by index", mo["options"], "this morning's plan")]
    full = [K.rows(t, rs, sub=s, tags=["movers"]) for t, rs, s in groups if rs]
    top = (mo["moves"] or mo["picks"] or mo["crosses"])[:3]
    if not top:
        return []
    page = K.page("Top movers", [K.rows(t, rs, sub=s) for t, rs, s in groups if rs] + [K.trust(MOVERS_TRUST)],
                  ask_q="Of today's movers from your scan, which matter for me, and why?")
    n = sum(len(rs) for _t, rs, _s in groups)
    return [K.rows("Top movers from Ananta's scan", top, count=n, more=K.to_page(page), tags=["all"])] + full + [{**K.trust(MOVERS_TRUST), "tags": ["movers"]}]


def markets(full: bool = True) -> dict:
    t, m = IS.today(full), IS.money(full)
    mv = views.morning()
    clk = _clk()
    now = index_now(t, clk)
    pages = (t.get("tiles") or [{}])[0].get("pages") or []
    when = (pages[0].get("sub2") if pages else None) or ""
    view = mv.get("view") or []
    trend = next((x for x in view if "uptrend" in x or "downtrend" in x), "")
    up = "uptrend" in trend
    breadth = re.search(r"(\d+)% of the 250 most-traded stocks are above their long-term average", trend)
    vpts = IS._view_points(view) if view else []
    pick = [x for x in vpts if re.search(r"institutions|US:|VIX|fear", x)][:3] or vpts[:3]
    hs = sorted(m.get("holdings") or [], key=lambda h: -(h.get("value_inr") or 0))
    hp = holdings_page(hs) if hs else None
    from jarvis.india import watch as W
    wl = W.lists() if full else []
    chips = [dict(c, count=len(hs) or None) if c["id"] == "holdings" else dict(c, count=len(wl) or None) if c["id"] == "watchlist" else c for c in MARKETS_CHIPS]
    ix_rows = index_rows(now)
    parts = [K.chips(chips),
             K.peek(index_boxes_markets(now), note=when, tags=["all"]),
             {**K.rows(None, [K.row("The Nifty is in an uptrend" if up else "The Nifty is not in an uptrend",
                                    (f"{round(int(breadth.group(1)) / 10)} in 10 big stocks above long-term average" if breadth else None), to=K.to_page(morning_page(mv)))], plain=True), "tags": ["all"]} if trend else None,
             # Madhav: the seven in place of the holdings, whole (his list; flag 460)
             K.rows("Indian indices", ix_rows, tags=["all"], whole=True),
             IS._safe(options_live, clk, mv) if full else None,
             K.rows("Your Zerodha holdings", [holding_row(h) for h in hs[:3]], count=len(hs), more=K.to_page(hp), tags=["all"]) if hs else None,
             K.rows("Your Zerodha holdings", [holding_row(h) for h in hs], count=len(hs), tags=["holdings"]) if hs else None]
    parts += (watchlist_parts(wl) if full else [])
    parts += IS._safe(lambda: movers_parts(movers(mv, wl, hs))) or []
    parts.append(IS._safe(coming_up_part, hs, mv))                 # 10 Dec (flag 439); 12 Dec (Madhav): at the end, after Movers
    # Madhav: "We will provide morning view only on the top slider ... No need to show in this markets page too": its cards only under its chip
    # 18 Dec 2026 (Madhav: "morning view in markets tab should also be shown like coming up section"): one card, one fact a row
    parts.append(K.rows("Morning view", [r for x in pick for r in _morning_rows(x)], sub=f"before the {mv.get('session_words') or 'last'} open",
                        more=K.to_page(morning_page(mv)), tags=["view"]) if pick else None)
    return K.surface("markets", "india", parts, title="Markets", search={"hint": "Search a stock or company", "list": "stocklist", "place": "stock:"})


def _morning_rows(x: str) -> list[dict]:
    """One line of the morning view as short rows, a name, a line and its number (18 Dec 2026, Madhav's sketch): the US markets, the fear
    gauge, and the foreign and the Indian institutions on a row each. A line of another shape keeps its own words."""
    icon, s = _view_icon(x), str(x).strip().rstrip(".").replace("\u2212", "-")
    us = re.fullmatch(r"US: (.+? [+-][\d.]+%)(?: · (.+? [+-][\d.]+%))?", s)
    if us:
        a, b = us.group(1), us.group(2)
        return [K.row("US markets", *( [a.replace("-", "\u2212"), b.replace("-", "\u2212")] if b else [None, a.replace("-", "\u2212")] ), icon=icon)]
    vix = re.fullmatch(r"(?:India VIX|Fear gauge) ([\d.]+)(?: \(([+-]?)([\d.]+)% vs usual\))?", s)
    if vix:
        pct = float(vix.group(3)) if vix.group(3) else None
        sub = None if pct is None else "About its usual" if pct == 0 else f"{vix.group(3)}% {'below' if vix.group(2) == '-' else 'above'} usual"
        return [K.row("Fear gauge", sub, right=vix.group(1), icon=icon)]
    fii = re.fullmatch(r"Foreign institutions (bought|sold) (₹[\d,.]+ cr) · domestic(?: institutions)? (bought|sold) (₹[\d,.]+ cr)", s)
    if fii:
        return [K.row("Foreign investors", fii.group(1).capitalize(), right=fii.group(2), icon=icon),
                K.row("Indian institutions", fii.group(3).capitalize(), right=fii.group(4), icon=icon)]
    return [{**_split_row(x), "icon": icon}]


def _view_icon(x: str) -> str:
    """The morning view's row icon, by what the line is about."""
    t = str(x).lower()
    return ("people" if re.search(r"institution|fii|dii", t) else "markets" if re.search(r"us:|dow|nasdaq|s&p|gift", t) else
            "moon" if re.search(r"vix|fear", t) else "bars" if re.search(r"breadth|stocks are above|sector", t) else "sun")


def options_page(full: bool = True) -> dict:
    m = IS.money(full)
    ob, op = m.get("options_book") or {}, m.get("options") or {}
    rows = [K.kvrow(IDX.get(r.get("index"), r.get("index")), _rs(r.get("rupees"), sign=True), k_sub=f"{r.get('trades')} trades", tone=_tone(r.get("rupees"))) for r in ob.get("by_index") or []]
    trades = (IS._safe(IS._sp1_outcomes) or [])[::-1]      # 12 Nov (G-01): one row per trade; a late score follows its note in the ledger
    left = _left_out()                       # 12 Nov 2026 (audit repair 4, G-01): until it is scored late, every total says what it leaves out
    parts = [K.hero("Options, set aside", _rs(ob.get("set_aside_inr")), change=_rs(ob.get("pnl_inr"), sign=True) if ob.get("pnl_inr") is not None else None, tone=_tone(ob.get("pnl_inr")),
                    since=f"over {ob.get('sessions')} sessions, on paper" + (f"; {left}" if left else "")),
             *[K.line(x) for x in options_two_windows_lines()],
             K.pricechart("OPTIONS", "The options line", kind="line", private=True),
             K.line(str(ob.get("open_words") or "")), K.kv(rows, title="By index", foot=(left[:1].upper() + left[1:] + ".") if left else None),
             # 12 Nov 2026 (G-11): how the account counts this line, in the account's own sentence (its result since the book started)
             K.line(str(m.get("options_counted"))) if m.get("options_counted") else None,
             K.rows("Trades on paper", [_with_page(r) for r in trades[:3]], count=len(trades), more=K.to_page(option_trades_page(trades)) if len(trades) > 3 else None) if trades and full else None,
             K.bars([K.bar("Sessions on record", ob.get("sessions") or 0, 20, right=f"{ob.get('sessions') or 0} of 20", note="It earns a bigger share only after 20")]),
             K.points([IS._tidy(op.get("words"))]) if op.get("words") else None,
             K.trust(str(ob.get("words") or ""))]
    return K.page("Options", parts, ask_q="How is the options line doing, and what does it decide each morning?",
                  second={"label": "Show the portfolio", "to": K.place("account")} if full else None)


# ------------------------------------------------------------------------------------------------ the account page
def twins_block() -> dict | None:
    """27 Nov 2026 (Madhav, 26 Nov 22:22: "Yes, let's set it up"; flag 290): the managed book's two twins (records india/managedtwins.py,
    marked with the nightly trials run): what Ananta's own decisions added or cost in rupees, stocks and cash only, the options lot apart."""
    try:
        t = json.loads((IS.DATA / "paper" / "managed" / "twins.json").read_text())
    except (OSError, ValueError):
        return None
    if t.get("status") != "ok" or not isinstance(t.get("decisions_vs_held_inr"), (int, float)):
        return None
    vh, vi = t["decisions_vs_held_inr"], t.get("decisions_vs_index_inr")
    rows = [K.kvrow("Against holding still", _rs(vh, sign=True), k_sub=f"held: {_rs(t.get('held_inr'))}", tone=_tone(vh))]
    if isinstance(vi, (int, float)):
        rows.append(K.kvrow("Against the index fund", _rs(vi, sign=True), k_sub=f"NIFTYBEES: {_rs(t.get('index_inr'))}", tone=_tone(vi)))
    return K.kv(rows, title="What its decisions did",
                foot=f"Stocks and cash from {IS._dw(t.get('start_day'))}, to the {IS._dw(t.get('day'))} close; options apart.")


def account(full: bool = True) -> dict:
    m = IS.money(full)
    mb = IS._managed()
    value, start = m.get("value_inr"), mb.get("start_inr")
    ret = (m.get("managed") or {}).get("return_pct")
    pc = (IS._safe(IS.portfolio_chart) or {}).get("chart") or {}
    ml = [x for x in (pc.get("managed") or []) if isinstance(x, (int, float))]
    dates = [d for d, x in zip(pc.get("dates") or [], pc.get("managed") or []) if isinstance(x, (int, float))]
    stocks, cash = m.get("stocks_inr") or 0, m.get("cash_inr") or 0
    # 12 Nov 2026 (G-11): the options money at the options line's own value, as the total counts it, so the parts make the total
    at_value = isinstance(m.get("options_value_inr"), (int, float))
    opts = (m.get("options_value_inr") if at_value else m.get("options_inr")) or 0
    tot = (stocks + opts + cash) or 1
    hs = sorted(m.get("holdings") or [], key=lambda h: -(h.get("value_inr") or 0))
    own = sorted(mb.get("holdings") or [], key=lambda x: -(x.get("value_inr") or 0))
    reps = (m.get("managed") or {}).get("replacements") or []
    clock = m.get("clock") or {}
    books = m.get("books") or []
    order = {"managed": 0, "yours": 1, "index": 2}
    label = {"managed": "The managed book", "yours": "Your holdings, as you have them", "index": "Nifty 500"}
    day = m.get("as_of_day") or mb.get("day")          # 12 Nov (G-03): the hero says which close it is marked at
    out_words = _left_total() if at_value else ""      # 12 Nov (the outside check of repair 4, N4): the total says what it leaves out
    # 12 Nov evening (repair 2's outside check, N1): from the nightly mark (about 12:45 pm Toronto) to the evening run (8:20 pm) the hero is
    # at the day's close while the chart and "How it compares" still run to the session before; each says the close it runs to
    thru = str(m.get("books_through") or "")[:10]
    lag = (f" The big number above is at the {IS._dw(day)} close; this runs to the {IS._dw(thru)} close and catches up after the evening run."
           if thru and day and thru < str(day)[:10] else "")
    chart_lag = bool(dates) and bool(day) and str(dates[-1])[:10] < str(day)[:10]
    parts = [K.hero("The managed book · on paper", _rs(value), change=(f"{_rs(value - start, sign=True)} ({_pct(ret)})" if isinstance(value, (int, float)) and isinstance(start, (int, float)) and isinstance(ret, (int, float)) else None),
                    tone=_tone(ret), since=(f"since {IS._dw(mb.get('start_day'))}" + (f", at the {IS._dw(day)} close" if day else "") + (f"; {out_words}" if out_words else ""))
                    if mb.get("start_day") else None),
             # 12 Nov evening (repair 2's outside check, N7): a holding with no close that day stays at an older price, and says so
             K.line("No close that day, so at an older price: " + ", ".join(
                 f"{_name(s)} (last marked {IS._dw(d)})" if d else _name(s) for s, d in sorted((mb.get("kept_old_price") or {}).items())) + ".")
             if mb.get("kept_old_price") else None,
             K.chart([{"values": ml, "style": "main", "color": "bronze"}], left=IS._dw(dates[0]) if dates else None, right=IS._dw(dates[-1]) if dates else None,
                     # 12 Nov 2026 (the keen audit, G-23): "One point a session" under 7 points beside "Session 6 of 60"; the first point is the start
                     caption=(f"The {IS._dw(dates[0])} close it started at, then the {len(ml) - 1} session{'s' if len(ml) != 2 else ''} since, each at its close."
                              if dates else "One point a session, at the close.")
                              + (f" The {IS._dw(day)} close joins after the evening run." if chart_lag else ""), label="The managed book's value at each close") if len(ml) > 1 else None,
             K.split([{"label": f"Stocks · {mb.get('positions') or len(hs)}", "value": _rs(stocks), "share": round(stocks / tot, 3), "shade": "ink"},
                      {"label": "Options, since the book began" if at_value else "Options, set aside", "value": _rs(opts), "share": round(opts / tot, 3), "shade": "dim"},   # N5
                      {"label": "Cash", "value": _rs(cash), "share": round(cash / tot, 3), "shade": "faint"}], title="Where it sits"),
             K.line(str(m.get("options_counted"))) if m.get("options_counted") else None,
             K.kv([K.kvrow(label.get(b.get("id"), b.get("label")), _pct(b.get("ret_pct")) if b.get("ret_pct") is not None else (b.get("words") or "—"), tone=_tone(b.get("ret_pct")), bold=(b.get("id") == "managed"))
                   for b in sorted(books, key=lambda b: order.get(b.get("id"), 9))], title="How it compares",
                  # 11 Nov 2026 (R-027, flag 93): the hero said "since Fri 30 Oct" and this foot "All from the Thu 29 Oct close" for one start
                  foot=((f"All since {IS._dw(mb.get('start_day'))}, the same start as above (counted from the {IS._dw(clock.get('since'))} close). "
                         if mb.get("start_day") and str(clock.get("since") or "") < str(mb.get("start_day")) else f"All from the {IS._dw(clock.get('since'))} close. ")
                        + f"{clock.get('words')}: too early to judge." if clock.get("since") and clock.get("words") else (m.get("books_note") or ""))
                       + (lag or (f" To the {IS._dw(thru)} close." if thru else ""))
                       # 13 Nov (repair 2's confirm check, P3): a holding of "as you have them" at an older close is said here too
                       + (f" Your holdings as you have them: {m['yours_note']}." if m.get("yours_note") else "")),
             twins_block(),                                    # 27 Nov 2026 (flag 290): what Ananta's own decisions added or cost
             K.line(str(m.get("books_options"))) if m.get("books_options") else None,            # 12 Nov (N2): the options' result in the figure
             K.line(str(m.get("books_exposure"))) if m.get("books_exposure") else None,          # 12 Nov 2026 (G-12): not equally in stocks
             # 12 Nov 2026 (audit repair 4, G-06): the book's own positions under its own total; your Zerodha holdings, as you have them, apart
             K.rows("In the managed book", [book_row(x) for x in own[:3]], count=len(own), sub=f"{len(own)} · on paper, at its own sizes",
                    more=K.to_page(book_page(own, mb.get("marks")))) if own else None,
             K.rows("Your Zerodha holdings", [holding_row(h) for h in hs[:3]], count=len(hs), sub=f"{len(hs)} · as you have them, graded", more=K.to_page(holdings_page(hs))) if hs else None,
             K.rows("Bought on paper", [K.row(_name(r.get("symbol")), f"For the {_name(r.get('for_cut'))} cut", right=_rs(r.get("value_inr")), right_sub=_pct(r.get("pnl_pct"), 1),
                                              right_tone=_tone(r.get("pnl_pct"))) for r in reps[:3]], count=len(reps)) if reps else None,
             K.rows(None, [K.row("Options", f"On paper; {_left_n()}" if _left_n() else "One lot at a time, on paper", right=_rs((m.get("options_book") or {}).get("pnl_inr"), sign=True), right_tone=_tone((m.get("options_book") or {}).get("pnl_inr")), to=K.place("options")),
                           K.row("The next session's plan", "No change" if (m.get("plan") or {}).get("no_change") else "Cuts and buys", to=K.place("plan"))], plain=True)]
    return K.page("Your account", parts, ask_q="Explain my account: the managed book, how it compares, what it holds and what happens next session.",
                  second={"label": "What changes next session?", "ask": "What will you change in my portfolio next session, and why?"})


# ------------------------------------------------------------------------------------------------ Proof, People, More
def _exam_grade(words: str) -> tuple[str | None, str | None]:
    """The weekly exam's result and day, from its own sentence. A run cut short is neither a pass nor a fail (flags 490, 491)."""
    grade = "Cut short" if re.search(r"\bCUT SHORT\b", words) else "Fail" if re.search(r"\bFAIL\b", words) else "Pass" if re.search(r"\bPASS\b", words) else None
    when = re.search(r"last run (\d{4}-\d\d-\d\d)", words)
    return grade, when.group(1) if when else None


# 18 Dec 2026, Madhav in chat with a photo of More: "the first section proof tab should only have 3 items. We will combine them and show only
# 3 instead of 6 here. They look like separate items now, they all belong to one section". Studies holds the studies and the teachers, Exams
# the weekly exam and the night test, Track record the clocks and the missed moves. The old Proof page stays for the taps that name it.
def studies_page(full: bool = True) -> dict:
    st = IS.proof(full).get("studies") or {}
    e = st.get("explain") or {}
    return K.page("Studies", [K.hero("Studies tested", f"{st['run']:,}" if isinstance(st.get("run"), int) else "—",
                                     since=f"{st.get('held_up')} held up, {st.get('conditional')} with conditions" if st.get("held_up") is not None else None),
                              K.points(e.get("points") or []) if e.get("points") else None,
                              K.rows("More on this", [K.row("Teachers", "Each YouTube claim, tested", icon="bars", tint="blue", to=K.route("/teachers"))]),
                              K.trust(f"From {e['source']}" if e.get("source") else "Tested on 2000 to 2023 only; 2024 on is kept sealed.")],
                  ask_q="Explain the versions tested: what a version is, how many held up and on what data, and what was rejected.")


def exams_page(full: bool = True) -> dict:
    ex = IS.proof(full).get("exam") or {}
    grade, day = _exam_grade(str(ex.get("words") or ""))
    e = ex.get("explain") or {}
    return K.page("Exams", [K.hero("India exam", grade or "—", tone={"Pass": "good", "Fail": "bad", "Cut short": "warn"}.get(grade),
                                   since="every week" + (f", last on {IS._dw(day)}" if day else "")),
                            K.points(e.get("points") or []) if e.get("points") else None,
                            K.rows("The other exam", [K.row("Night test", "Not built for India yet", right="Planned", icon="moon", tint="blue",
                                                            to=K.ask("When does India get its own night test, like crypto's?"))]),
                            K.trust(f"From {e['source']}" if e.get("source") else "Written from the facts on file.")],
                  ask_q="Explain the India exam: what it asks, how it is graded, what failed and what is still open.")


def _clock_bars(p: dict) -> dict:
    """Every clock: the ones still running first, each by its short name ("Your portfolio's twin", not "Your portfolio's twin against the frozen…")."""
    return K.bars([K.bar(IS._tidy(K.clip(re.split(r" \(| against ", str(x.get("name") or ""))[0], 6, 40)), x.get("done") or 0, x.get("need") or 1,
                         right=("done" if x.get("complete") else f"{x.get('done')} of {x.get('need')}"), note=x.get("finish_words") or None)
                   for x in sorted(p.get("clocks") or [], key=lambda x: bool(x.get("complete")))], title="Clocks")


def _whole_sentences(words: str, n: int = 3) -> list[str]:
    """The first n whole sentences of a card's words (the card on file is cut at a length, often in the middle of its last sentence)."""
    return [x.strip() for x in re.findall(r"[^\s].*?[.!?](?=\s+[A-Z0-9]|\s*$)", str(words or ""))][:n]


def record_page(full: bool = True) -> dict:
    p, clock = IS.proof(full), IS.money(full).get("clock") or {}
    card = [IS._tidy(x) for x in _whole_sentences((p.get("last_night") or {}).get("words"))]
    missed = (p.get("missed") or {}).get("words")
    return K.page("Track record", [K.hero("The managed book", clock.get("words") or "—", since="Nothing is judged before session 60."),
                                   _clock_bars(p) if p.get("clocks") else None,
                                   K.rows("The last session", [K.row("Missed moves", K.clip(missed, 8, 44) if missed else "The day's biggest moves", icon="eye", tint="blue", to=K.route("/missed")),
                                                               K.row("The session's card", "What happened, what we learned", icon="moon", tint="blue", to=K.route("/reconstruction"))]),
                                   K.points(card, title="From that card") if card else None],
                  ask_q="Explain every clock in detail: what each trial is testing, where it stands today, when it finishes, and what would count as a pass.")


def proof(full: bool = True) -> dict:
    p = IS.proof(full)
    m = IS.money(full)
    clock = m.get("clock") or {}
    cl = p.get("clocks") or []
    bars = [K.bar(IS._tidy(K.clip(x.get("name"), 6, 40)), x.get("done") or 0, x.get("need") or 1, right=("done" if x.get("complete") else f"{x.get('done')} of {x.get('need')}"),
                  note=x.get("finish_words") or None) for x in cl]
    st, ex = p.get("studies") or {}, p.get("exam") or {}
    grade, when = _exam_grade(str(ex.get("words") or ""))
    def explain(title, e, q):
        if not e or not e.get("points"):
            return K.ask(q)
        return K.to_page(K.page(title, [K.heading(str(e.get("title") or title)), K.points(e["points"]), K.trust(f"From {e.get('source')}" if e.get("source") else "Written from the facts on file.")], ask_q=e.get("ask") or q))
    rows = [K.row("Studies", f"{st.get('held_up')} held up, {st.get('conditional')} with conditions", right=f"{st.get('run'):,}" if isinstance(st.get("run"), int) else None, icon="flask", tint="blue",
                  to=explain("Studies", st.get("explain"), "Explain the versions tested: what a version is, how many held up and on what data, and what was rejected.")),
            K.row("India exam", f"Weekly · last run {IS._dw(when)}" if when else "Weekly", right=grade, right_tone={"Pass": "good", "Fail": "bad", "Cut short": "warn"}.get(grade), icon="exam", tint="blue",
                  to=explain("India exam", ex.get("explain"), "Explain the India exam: what it asks, how it is graded, what failed and what is still open.")),
            K.row("Night test", "Not built for India yet", right="Planned", icon="moon", tint="blue", to=K.ask("When does India get its own night test, like crypto's?"))]
    if (p.get("missed") or {}).get("words"):
        rows.append(K.row("What we missed", K.clip(p["missed"]["words"], 8, 44), icon="eye", tint="blue", to=K.route("/missed")))
    links = [K.row(K.clip(x.get("label"), 5, 30), None, to=K.route(x.get("route"))) for x in p.get("links") or [] if x.get("route") != "/missed"]
    parts = [K.hero("The managed book", clock.get("words") or "—", since="Nothing is judged before session 60."),
             K.bars(bars), K.rows("Checks", rows), K.rows(None, links, plain=True) if links else None,
             K.points([IS._tidy(p["last_night"]["words"])], title="Last night's card") if (p.get("last_night") or {}).get("words") else None]
    return K.page("Proof", parts, ask_q="Explain every clock in detail: what each trial is testing, where it stands today, when it finishes, and what would count as a pass.")


def people(full: bool = True) -> dict:
    p = IS.people(full)
    rows = [K.row(x.get("name"), K.clip(x.get("can"), 8, 46), right=K.clip(x.get("relation"), 3, 18) or None, letter=str(x.get("name") or "?")[:1]) for x in p.get("people") or []]
    parts = [K.hero("People", str(len(rows)), since="Only Madhav decides. Everyone else can ask."), K.rows(None, rows, plain=True), K.trust(str(p.get("invite") or ""))]
    return K.page("People", parts, ask_q="Who can talk to you, and what can each of them do?", second={"label": "Invite someone", "route": "/people"})


def more(full: bool = True) -> dict:
    p, m = IS.proof(full), IS.money(full)
    st, ex = p.get("studies") or {}, p.get("exam") or {}
    grade, when = _exam_grade(str(ex.get("words") or ""))
    ppl = IS.people(full).get("people") or []
    clock = (m.get("clock") or {}).get("words")
    parts = [K.identity("Paper only. It never places an order."),
             # 18 Dec 2026 (Madhav): three items, not six; each opens one page that holds what two held before. A tile's line fits about 14 letters
             K.tiles("Proof", [K.tile("Studies", f"{st.get('run'):,} tested" if isinstance(st.get("run"), int) else "—", "flask", "blue", K.place("studies")),
                               K.tile("Exams", grade if grade == "Cut short" else ", ".join(x for x in (grade, IS._dw(when).split(" ", 1)[-1] if when else None) if x) or "Weekly", "exam", "blue", K.place("exams")),
                               K.tile("Track record", re.sub(r"^Session (\d+ of \d+).*", r"Day \1", str(clock or "—")), "bars", "blue", K.place("record"))]),
             K.tiles("Trades", [K.tile("Trade history", "Options and stocks", "list", "bronze", K.place("trades")),      # 5 Dec 2026 (flag 385)
                                K.tile("Practice trades", "Research book", "bars", "bronze", K.place("practice"))]),
             K.tiles("You and others", [K.tile("People", f"{len(ppl)} on the list", "people", "violet", K.place("people")),
                                        {"t": "needs_tile", "label": "The open list", "icon": "list", "tint": "violet", "to": K.place("openlist")},
                                        K.tile("Repair board", "Your flags", "flag", "violet", K.route("/flags"))]),
             K.tiles("Settings", [{"t": "push_tile", "label": "Phone notes", "icon": "phone"},
                                  K.tile("Password", "Change it", "lock", None, K.route("/password")),
                                  K.tile("All settings", "Voice, sign-out", "person", None, K.route("/more"))])]
    return K.surface("more", "india", parts, title="More")


# ------------------------------------------------------------------------------------------------ charts behind a tap
# Madhav, 10 Nov 2026 19:09 Toronto: "the 4 objects in 2 boxes from home tab has to show their respective charts ... with more filters like
# 1D,5D,1M,3M,6M and timeframes of 5M,15M,30M,1H,4H,1D. for stocks and options in the second box, it should show their own respective graphs
# representing their historical performance with an option there to show the portfolio and ask ananta about it" and "In the markets tab, the
# boxes nifty 50, bank nifty and fear gauge should also be clickable and show their historical details". His request covers these India
# screens and the candles they draw (read from Kite, read-only, kept in memory; no new data file).
IDX_PAGES = {"nifty": ("NIFTY 50", "Nifty 50"), "banknifty": ("NIFTY BANK", "Bank Nifty"), "vix": ("INDIA VIX", "Fear gauge")}
CHART_KEYS = {"NIFTY": "NIFTY 50", "NIFTY50": "NIFTY 50", "BANKNIFTY": "NIFTY BANK", "NIFTYBANK": "NIFTY BANK", "BANK": "NIFTY BANK", "VIX": "INDIA VIX", "INDIAVIX": "INDIA VIX"}
KEY_NAME = {k: n for k, n in IDX_PAGES.values()}
KITE_TF = {"5M": "5minute", "15M": "15minute", "30M": "30minute", "1H": "60minute", "4H": "60minute", "1D": "day"}
BACK_DAYS = {"1D": 7, "5D": 12, "1W": 12, "1M": 31, "3M": 92, "6M": 183, "1Y": 372, "5Y": 1830}     # 1Y and 5Y: flag 460, 14 Dec 2026
KITE_TF["1W"] = "day"                 # weekly candles are built here from Kite's daily ones (Kite has no weekly interval)
# 14 Dec 2026 (flag 460; Madhav: the four boxes Nifty 50, Sensex, Bank Nifty, India VIX, and a list of seven): the four new index pages
from jarvis.india import indices as IX  # noqa: E402

for _s in IX.NEW:
    IDX_PAGES[_s] = (IX.BY[_s]["key"], IX.BY[_s]["name"])
    KEY_NAME[IX.BY[_s]["key"]] = IX.BY[_s]["name"]
CHART_KEYS.update({"SENSEX": "SENSEX", "FINNIFTY": "NIFTY FIN SERVICE", "NIFTYFINSERVICE": "NIFTY FIN SERVICE", "NIFTYIT": "NIFTY IT",
                   "MIDCAP100": "NIFTY MIDCAP 100", "NIFTYMIDCAP100": "NIFTY MIDCAP 100"})
CHART_SYM = {"NIFTY 50": "NIFTY", "NIFTY BANK": "BANKNIFTY", "INDIA VIX": "VIX", "SENSEX": "SENSEX", "NIFTY FIN SERVICE": "FINNIFTY",
             "NIFTY IT": "NIFTYIT", "NIFTY MIDCAP 100": "MIDCAP100"}
FEED_NOTE = "From Zerodha's feed, read-only, in India time. A description, never a rule."


def _tech() -> dict:
    try:
        return json.loads((views.DATA / "manifests" / "technicals.json").read_text()).get("indices") or {}
    except Exception:  # noqa: BLE001
        return {}


def index_candles(key: str, rng: str | None = None, tf: str | None = None, fetch=None) -> dict:
    """One index's candles for a range and timeframe (jarvis/chartkit.py). Kite's 4-hour candles are built from its hourly ones (09:15 to
    13:15, then to the close). When Kite cannot answer (signed out until the morning sign-in), the daily closes on file are drawn as a line."""
    from jarvis import chartkit as CK
    from jarvis.india import livesession as L

    r, t, ok = CK.pick("india", rng, tf)
    end = dt.datetime.now(L.IST).date()
    name = KEY_NAME[key]
    IX.register()
    day = lambda b: dt.datetime.fromtimestamp(b[0], L.IST).date()                                 # noqa: E731
    try:
        allb = L.index_bars(key, KITE_TF[t], end - dt.timedelta(days=BACK_DAYS[r]), end, fetch=fetch)
        if t == "4H":
            allb = CK.agg(allb, key=lambda b: (day(b), dt.datetime.fromtimestamp(b[0], L.IST).strftime("%H%M") >= "1315"))
        if t == "1W":                                 # 14 Dec (flag 460): a week's candle from its daily ones, counted from the range's first day
            days = allb[-CK.SESSIONS[r]:]
            bars = CK.agg(days, key=lambda b: day(b).isocalendar()[:2])
            base = CK.before(allb, days)
            if not bars:
                raise ValueError("no candles came back")
            return CK.shape(name, "india", r, t, ok, bars, tz_min=330, live=day(days[-1]) == end, note=FEED_NOTE, base=base) | (
                {"neutral": True} if key == "INDIA VIX" else {})
        if t == "1D":
            bars = allb[-CK.SESSIONS[r]:]
        else:
            keep = set(sorted({day(b) for b in allb})[-CK.SESSIONS[r]:])
            bars = [b for b in allb if day(b) in keep]
        if not bars:
            raise ValueError("no candles came back")
        base, behind = CK.before(allb, bars), None
        clk = _clk() if r == "1D" else {}
        if r == "1D":                                 # flag 564: one close for the day, as the top of the page
            base, behind = _day_base(key, bars, allb, base, clk.get("latest_session"))
        out = CK.shape(name, "india", r, t, ok, bars, tz_min=330, live=day(bars[-1]) == end, note=FEED_NOTE, base=base)
        if behind:                                    # the line under the price keeps the top's own day; which day the chart draws is said below it, whole
            _top_line(out, IS.closes_now(clk=clk).get(key), f"the chart: {IS._dw(behind)}", f"on {IS._dw(behind)}")
            out["fell_back"] = f"The chart shows {IS._dw(behind)}: Zerodha's candles of {IS._dw(clk.get('latest_session'))} are not in yet."
        elif r == "1D" and clk.get("state") not in (None, "open"):
            _end_of_day(out, IS.closes_now(clk=clk).get(key), str(day(bars[-1])))
        if key == "INDIA VIX":                        # a falling fear gauge is calmer, not a loss: no green or red on its change
            out["neutral"] = True
        return out
    except Exception as e:  # noqa: BLE001
        why = str(e)
        panel = (_tech().get(key) or {}).get("chart") or {}
        closes = list(zip(panel.get("dates") or [], panel.get("closes") or []))
        n = max(6, CK.SESSIONS[r] + 1)
        bars = [[CK.day_t(d, 15, 330), c, c, c, c] for d, c in closes[-n:] if isinstance(c, (int, float))]
        words = ("Zerodha's feed is signed out until the morning sign-in (06:40 India time)" if ("403" in why or "Login" in why or "token" in why.lower() or "paused" in why)
                 else "Zerodha's feed did not answer just now")
        out = CK.shape(name, "india", r, "1D", ok, bars, kind="line", tz_min=330, note="The daily closes on file, from Zerodha's daily candles.",
                       fell_back=words + (", so these are the daily closes on file." if bars else "; no closes on file for this one yet."))
        if len(bars) > 1:
            out["over"] = f"over the last {len(bars) - 1} sessions"
            if r != "1D" and len(bars) - 1 < CK.SESSIONS[r]:                  # "past 5 years" is not said of the closes of one
                out["since_words"] = out["over"]
        if r == "1D":
            # 25 Dec 2026 (565, S3): from 6:30 to 8:10 pm, and signed out, the page wrote the change of a week as "today" (28 Dec: -1.67% on a day that rose).
            # The line shows the closes on file; the change is the day's own, from the figure at the top, or it is not said.
            if bars:
                _top_line(out, (IS.closes_now() or {}).get(key), f"the line: the last {len(bars)} closes on file")
            else:
                out.pop("since_words", None)
        return out


def _top_line(out: dict, top: dict | None, drawn: str, own: str | None = None) -> None:
    """A one-day chart that cannot draw the day at the top of the page: the change under the price is the top's own, never the drawn line's, or it is not
    said. 25 Dec 2026 (565, S40): sent without words, the phone kept the last range he had tapped ("+9.31% past 3 months" with 1D chosen)."""
    out.pop("since_words", None)
    if top and isinstance(top.get("num"), (int, float)) and isinstance(top.get("prev"), (int, float)):
        _end_of_day(out, top, top["day"])
        out["over"] = f"{out['over']} ({drawn})"
        if own:                                               # another day is drawn: the dashed line would be the base of the day above it (S55)
            out["first"] = None
    elif own:
        out["over"] = own                                     # nothing on top to go by: the drawn line's own change, under its own words


def stock_points() -> list[tuple[str, float]]:
    """Your stocks at each close since the managed book started: the book's value less the money set aside for options and the cash, the
    cash at each close rebuilt from the book's own fills (a sale adds its value less costs, a buy takes its value and costs)."""
    try:
        rows = [json.loads(x) for x in (views.DATA / "paper" / "account" / "benchmark.jsonl").read_text().splitlines() if x.strip()]
        fills = [json.loads(x) for x in (views.DATA / "paper" / "managed" / "ledger.jsonl").read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        return []
    mb = IS._managed()
    cash_now, opts = mb.get("cash_inr"), mb.get("options_inr") or 0
    if not isinstance(cash_now, (int, float)):
        return []
    fills = [f for f in fills if f.get("filled") and isinstance(f.get("value_inr"), (int, float))]
    delta = lambda f: (f["value_inr"] - (f.get("cost_inr") or 0)) if str(f.get("side")).upper() == "SELL" else (-f["value_inr"] - (f.get("cost_inr") or 0))  # noqa: E731
    out = []
    for r in rows:
        d, v = str(r.get("day") or ""), r.get("managed_inr")
        if not d or not isinstance(v, (int, float)):
            continue
        cash = cash_now - sum(delta(f) for f in fills if str(f.get("for_session") or "") > d)
        # 12 Nov (the outside check of repair 4, N1): from G-11 a row's value holds the options line's result too ("managed_options_inr");
        # it comes out with the money set aside, or the stocks would read the options' gains (+41% where they were +3.0%)
        out.append((d, round(v - opts - float(r.get("managed_options_inr") or 0) - cash)))
    stocks_now = mb.get("stocks_inr")
    if out and isinstance(stocks_now, (int, float)) and str(mb.get("day") or "") >= out[-1][0]:
        out[-1] = (out[-1][0], stocks_now)                                           # the book's own figure for its last close
    return out


def stock_return(values: list[tuple[str, float]] | None = None) -> list[tuple[str, float]]:
    """The stocks' own return since the book started, in %, one point a close: a session's sales and buys are taken out first, so selling a
    cut stock into cash is not counted as a loss (2 Nov: ₹43,412 sold, ₹29,058 bought)."""
    vals = values if values is not None else stock_points()
    try:
        fills = [json.loads(x) for x in (views.DATA / "paper" / "managed" / "ledger.jsonl").read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        fills = []
    flow: dict[str, float] = {}
    for f in fills:
        if f.get("filled") and isinstance(f.get("value_inr"), (int, float)):
            d = str(f.get("for_session") or "")
            flow[d] = flow.get(d, 0.0) + (f["value_inr"] if str(f.get("side")).upper() == "BUY" else -f["value_inr"])
    out, g = [], 1.0
    for i, (d, v) in enumerate(vals):
        if i and vals[i - 1][1]:
            g *= (v - flow.get(d, 0.0)) / vals[i - 1][1]
        out.append((d, round(100 * (g - 1), 2)))
    return out


def option_points() -> list[tuple[str, float]]:
    """The options line at each scored session: the money set aside plus its running result on one option lot (realistic fills)."""
    o = IS._safe(views.options) or {}
    cap = o.get("capital_inr") or 50000
    rows = IS._safe(IS._sp1_outcomes) or []                  # 12 Nov (G-01): one row per trade, never counted twice
    by: dict[str, float] = {}
    for r in rows:
        net = ((r.get("legs") or {}).get("option") or {}).get("net_rs_realistic")
        if r.get("date"):
            by[str(r["date"])] = by.get(str(r["date"]), 0.0) + (net if isinstance(net, (int, float)) else 0.0)
    if not by:
        return []
    days = sorted(by)
    d0 = dt.date.fromisoformat(days[0]) - dt.timedelta(days=1)
    while d0.weekday() >= 5:                                  # 24 Nov 2026: the start point sat on Sun 25 Oct; India trades Monday to Friday
        d0 -= dt.timedelta(days=1)
    out, run = [(d0.isoformat(), float(cap))], 0.0
    for d in days:
        run += by[d]
        out.append((d, round(cap + run)))
    return out


def _known_day(r: dict) -> str:
    """The day an options trade's result was known (a trade scored late counts from the day it was scored, as the account counts it)."""
    return str(r.get("scored_at") or r.get("date") or "")[:10]


def options_two_windows() -> str | None:
    """24 Nov 2026 (Madhav, two screenshots: the Options page said +Rs 1,07,747 and the account's Options box +Rs 1,21,322): both are right,
    over two windows, and both pages now say both numbers in the same sentence, the line's own start first."""
    rows = [r for r in (IS._safe(IS._sp1_outcomes) or []) if isinstance(((r.get("legs") or {}).get("option") or {}).get("net_rs_realistic"), (int, float))]
    if not rows:
        return None
    net = lambda r: r["legs"]["option"]["net_rs_realistic"]                                   # noqa: E731
    first = min(str(r.get("date")) for r in rows)
    mb = IS._managed()
    sd = str(mb.get("start_day") or "")[:10]
    total = sum(net(r) for r in rows)
    out = f"Since the line began ({IS._dw(first)}): {_rs(total, sign=True)} over {len(rows)} trades"
    if sd and sd > first:
        counted, later = option_pnl_trades()
        before = [r for r in rows if str(r.get("date")) < sd]
        out += (f". Your account counts it from {IS._dw(sd)}, when the managed book started: {_rs(sum(net(r) for r in counted), sign=True)} over "
                f"{len(counted)} trades; the {len(before)} trade{'s' if len(before) != 1 else ''} before that made {_rs(sum(net(r) for r in before), sign=True)}")
        if later:
            out += f"; {len(later)} trade{'s' if len(later) != 1 else ''} scored after the last close join{'s' if len(later) == 1 else ''} the account at the next close"
    return out + "."


def options_two_windows_lines() -> list[str]:
    """The same two windows as short lines for the pages (27 Nov 2026, flag 282): a page's one line is at most K.MAX['page_line'] words,
    and the one long sentence broke that rule on the Options page since 24 Nov. Same numbers, same order, the line's own start first."""
    s = options_two_windows()
    if not s:
        return []
    s = s[:-1] if s.endswith(".") else s
    head, _, rest = s.partition(". Your account counts it from ")
    out = [head + "."]
    if rest:
        parts = rest.split("; ")
        out.append("Your account counts it from " + parts[0] + ".")
        out += [p[:1].upper() + p[1:] + "." for p in parts[1:]]
    return out


def option_pnl_trades(start_day: str | None = None, upto_day: str | None = None) -> tuple[list[dict], list[dict]]:
    """The options trades the account counts since the managed book started, and those decided in that window but scored after `upto_day`
    (they join the total at the next close). The same window as india/managed.py options_line: decided on or after the book's first day."""
    mb = IS._managed()
    start = str(start_day or mb.get("start_day") or "")[:10]
    upto = str(upto_day or mb.get("day") or "")[:10]
    counted, later = [], []
    for r in IS._safe(IS._sp1_outcomes) or []:
        net = ((r.get("legs") or {}).get("option") or {}).get("net_rs_realistic")
        if not start or str(r.get("date") or "") < start or not isinstance(net, (int, float)):
            continue
        (later if upto and _known_day(r) > upto else counted).append(r)
    return counted, later


def option_pnl_points() -> list[tuple[str, float]]:
    """Options profit/loss in rupees since the managed book started, one point a day a result was known (14 Nov 2026, Madhav: Home shows
    the stocks' and the options' profit/loss, each opening to its chart)."""
    mb = IS._managed()
    counted, _later = option_pnl_trades()
    if not mb.get("start_day"):
        return []
    by: dict[str, float] = {}
    for r in counted:
        by[_known_day(r)] = by.get(_known_day(r), 0.0) + r["legs"]["option"]["net_rs_realistic"]
    out, run = [(str(mb["start_day"])[:10], 0.0)], 0.0
    for d in sorted(by):
        run += by[d]
        out.append((d, round(run)))
    return out


def stock_pnl_points() -> list[tuple[str, float]]:
    """The stocks' profit/loss in rupees since the managed book started (stocks and the cash they trade from, after costs), one point a close:
    the book's value less its start and less the options line's result in that row (rows from before 12 Nov hold no options result)."""
    mb = IS._managed()
    start, sd = mb.get("start_inr"), str(mb.get("start_day") or "")[:10]
    if not isinstance(start, (int, float)) or not sd:
        return []
    try:
        rows = [json.loads(x) for x in (views.DATA / "paper" / "account" / "benchmark.jsonl").read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        rows = []
    out = []
    for r in rows:
        d, v = str(r.get("day") or "")[:10], r.get("managed_inr")
        if d >= sd and isinstance(v, (int, float)):
            out.append((d, round(v - start - float(r.get("managed_options_inr") or 0))))
    if not out or out[0][0] > sd:
        out.insert(0, (sd, 0))
    pnl = pnl_now(mb)
    if pnl.get("stocks") is not None and str(mb.get("day") or "") >= out[-1][0]:
        if out[-1][0] == str(mb.get("day"))[:10]:
            out[-1] = (out[-1][0], pnl["stocks"])                                     # the book's own figure for its last close
        else:
            out.append((str(mb.get("day"))[:10], pnl["stocks"]))
    return out


def pnl_now(mb: dict | None = None) -> dict:
    """Where the account's gain or loss since the managed book started came from: stocks (with the cash they trade from, after costs) and
    options (the options line's result as the total counts it). The two add up to the hero's change. `counted`: the options result is in the
    total (the managed book's view counts the line at its own value); when it is not, the options figure is worked out here and said apart."""
    mb = mb if mb is not None else IS._managed()
    value, start = mb.get("value_inr"), mb.get("start_inr")
    if not isinstance(value, (int, float)) or not isinstance(start, (int, float)):
        return {}
    counted = isinstance(mb.get("options_result_inr"), (int, float)) and isinstance(mb.get("options_value_inr"), (int, float))
    if counted:
        opts = round(mb["options_result_inr"])
    else:
        c, _l = option_pnl_trades()
        opts = round(sum(r["legs"]["option"]["net_rs_realistic"] for r in c))
    stocks = round(value - start - (opts if counted else 0))
    set_aside = mb.get("options_inr") or 50000
    ret = stock_return()
    return {"stocks": stocks, "options": opts, "counted": counted, "total": round(value - start), "start_day": mb.get("start_day"),
            "stocks_pct": ret[-1][1] if ret else None, "options_pct": round(100 * opts / set_aside, 1) if set_aside else None,
            "set_aside": set_aside, "costs": mb.get("costs_inr")}


def candles(name: str, rng: str | None = None, tf: str | None = None, full: bool = True, fetch=None) -> dict:
    """/india/v3/candles/<name>: NIFTY, BANKNIFTY or VIX (candles), STOCKS or OPTIONS (Madhav's history, the owner only)."""
    from jarvis import chartkit as CK
    key = str(name or "").upper().replace("%20", " ").strip()
    if key in ("STOCKS", "OPTIONS", "STOCKSPNL", "OPTIONSPNL"):
        if not full:
            raise PermissionError("This chart shows Madhav's account.")
        if key == "STOCKSPNL":                  # 14 Nov 2026 (Madhav): the stocks' profit/loss behind Home's box
            return CK.history("Stocks profit/loss", "india", stock_pnl_points(), rng, ccy="₹", tz_min=330,
                              note="Rupees made or lost on the stocks since the managed book started, after costs, one point a session at the close.")
        if key == "OPTIONSPNL":                 # 14 Nov 2026 (Madhav): the options' profit/loss behind Home's box
            return CK.history("Options profit/loss", "india", option_pnl_points(), rng, ccy="₹", tz_min=330,
                              note="Rupees made or lost on options since the managed book started, one point each day a trade's result was known, on paper.")
        if key == "STOCKS":
            return CK.history("Your stocks", "india", stock_return(), rng, ccy="%", tz_min=330,
                              note="The stocks' own return since the book started, one point a session at the close. Sales and buys are taken out, "
                                   "so selling a cut stock into cash is not a loss.")
        return CK.history("The options line", "india", option_points(), rng, ccy="₹", tz_min=330,
                          note="One point a scored session: the money set aside plus the line's result on one option lot, on paper.")
    key = CHART_KEYS.get(key.replace(" ", ""), key)
    if key not in KEY_NAME:
        # 19 Nov 2026 (Madhav: a stock's page like Zerodha's or TradingView's): any NSE stock by its Kite instrument token
        from jarvis.india import livesession as L
        from jarvis.india import watch as W
        tok = W.token(key)
        if not tok:
            raise KeyError(name)
        L.INDEX_TOKENS.setdefault(key, tok)
        KEY_NAME.setdefault(key, W._tidy(W.names().get(key, key)))
    return index_candles(key, rng, tf, fetch=fetch)


def _num(x) -> str:
    return f"{x:,.2f}" if isinstance(x, (int, float)) else "—"


def _vix(t: dict) -> dict | None:
    """The fear gauge as every surface shows it (12 Nov 2026, the keen outside audit, G-05): from the same Kite read and under the same day
    as the Nifty boxes (surfaces._index_tile), or None when that read had no value."""
    v = ((t.get("tiles") or [{}])[0] or {}).get("vix") or {}
    return v if v.get("value") else None


def _vix_change(v: dict) -> str | None:
    """The gauge's change on the day, signed, with no good or bad colour: a falling gauge is calmer, not a loss."""
    c = v.get("change_pct")
    return (("+" if c > 0 else "−" if c < 0 else "") + f"{abs(c):.1f}%") if isinstance(c, (int, float)) else None


def _last_close_row(tech: dict, p: dict) -> dict:
    """24 Dec 2026 (flag 564): the page's "Last close" is the figure at its top whenever that is a day's close (23 Dec: 25,526 on top and 25,459.95
    here, the day's last trade), and it says "not final yet" until the official close is proven (surfaces.one_close). While the market is open it is
    the newest close on file. 25 Dec (565, S14): also when the file has not read the top's day yet, so the two never name two days."""
    if p.get("day") and isinstance(p.get("num"), (int, float)):
        day, v, mark = p["day"], p["num"], IS.final_mark(p)
    else:
        day, v = str(tech.get("as_of") or "")[:10], tech.get("close")
        mark = IS.NOT_FINAL if tech.get("provisional") is True else ""
    return K.kvrow("Last close", _num(v), v_sub=(IS._dw(day) + (f", {mark}" if mark else "")) if day else None)


def _end_of_day(out: dict, top: dict | None, day: str) -> None:
    """A one-day chart after the close: its change ends at the figure on top of the page (surfaces.closes_now), under that day's own date, with "not final
    yet" until it is proven. 25 Dec 2026 (565, S1): the price was one close and the change under it the other's. The rule of flag 559 too: a market
    day by its date, never "today" (his evening is India's next day)."""
    if top and top.get("day") == day and isinstance(top.get("num"), (int, float)) and out.get("first"):
        if isinstance(top.get("prev"), (int, float)):         # the top's own base, so the two never differ (the gauge's candles start from a last trade: S27)
            out["first"] = top["prev"]
        out.update({"last": top["num"], "change": round(top["num"] - out["first"], 2), "change_pct": round(100 * (top["num"] / out["first"] - 1), 2)})
        mark = IS.final_mark(top)
    else:
        mark = ""
    out["since_words"] = f"on {IS._dw(day)}" + (f", {mark}" if mark else "")
    out["over"] = out["since_words"]


def _day_base(key: str, bars: list, allb: list, base: float | None, latest: str | None = None) -> tuple:
    """24 Dec 2026 (flag 564): a one-day chart counts its change from the previous session's official close, as the top of the page does; before,
    both ends were last trades (23 Dec: +0.05% beside +0.2%). Returns (base, behind): behind is the chart's own day when Zerodha's candles stop
    before the latest session (latest, the market clock's), else None. Where the change ends: _end_of_day."""
    import datetime as _dt
    from jarvis.india import livesession as L

    t = (_tech().get(key) or {})
    if not bars:
        return base, None
    d = _dt.datetime.fromtimestamp(bars[-1][0], L.IST).date().isoformat()
    if latest and d < str(latest)[:10]:
        return base, d
    as_of = str(t.get("as_of") or "")[:10]
    if as_of == d and isinstance(t.get("prev_close"), (int, float)):
        base = float(t["prev_close"])                       # the previous session's close as the records hold it (the top's own base)
    return base, None


def index_page(slug: str, full: bool = True) -> dict:
    """An index's page (flag 460, 14 Dec 2026: like Wealthsimple's asset page): the level and the day's change, the chart (1D 1W 1M 3M 1Y
    5Y; the app writes the chosen range's change in words under the price), the numbers in two columns, what it says, and Ask Ananta pinned.
    Nifty 50 and Bank Nifty read their numbers from the daily closes on file (technicals.json, as before); the four new indices work theirs
    out from Kite's daily candles (jarvis/india/indices.py), read-only. No Trade button: Ananta places no order."""
    key, name = IDX_PAGES[slug]
    t = IS.today(full)
    tech = _tech().get(key) or {}
    sym = CHART_SYM[key]
    pts: list = []
    if slug == "vix":
        vx = _vix(t)
        if vx:                                    # 12 Nov (G-05): the same value and day as Markets and the Nifty boxes
            hero = K.hero(name, vx["value"], change=_vix_change(vx), since=vx.get("when"))
        else:                                     # no Kite read on the tile: the day's candles, or a dash, never a number cut from a sentence
            c = IS._safe(index_candles, key, "1D", None) or {}
            last, pct = c.get("last"), c.get("change_pct")
            ok = isinstance(last, (int, float)) and not c.get("fell_back")
            hero = K.hero(name, f"{last:.2f}" if ok else "—", change=_pct(pct) if ok and isinstance(pct, (int, float)) else None,
                          since="on the day" if ok and isinstance(pct, (int, float)) else None)   # 11 Nov (board 190): it read
                          # "-5.63% the swing traders expect over 30 days", the day's change beside what the gauge means
        pts = ["The fear gauge measures how much traders expect the Nifty to swing over the next 30 days, as a yearly percentage",
               "Higher means traders expect bigger swings; lower means calm",
               {"text": "Ananta reads it before the open: a high reading makes the options line more careful", "icon": "info"}]
        lv = IS._safe(IX.levels, slug) or {}
        kv = [K.kvrow("52-week high", _num(lv.get("high_52w"))), K.kvrow("52-week low", _num(lv.get("low_52w"))),
              _last_close_row({"as_of": lv.get("as_of"), "close": lv.get("close")}, vx or {}),                # the figure at the top, with its mark (565, S27)
              K.kvrow("RSI, 14 days", f"{lv['rsi14']:.0f}" if isinstance(lv.get("rsi14"), (int, float)) else "—")] if lv else []
        src = "Candles and numbers from Zerodha's feed, read-only. A description, never a rule."
    elif slug in ("nifty", "banknifty"):
        p, chg = _index_box(t, name)
        hero = K.hero(name, p.get("value") or "—", change=chg, tone=p.get("tone"), since=str(p.get("sub2") or "") or None)
        sma = tech.get("sma") or {}
        sup, res = tech.get("support") or {}, tech.get("resistance") or {}
        kv = [K.kvrow("52-week high", _num(tech.get("high_52w"))), K.kvrow("52-week low", _num(tech.get("low_52w"))),
              K.kvrow("50-day average", _num(sma.get("50"))), K.kvrow("200-day average", _num(sma.get("200"))),
              K.kvrow("Support", _num(sup.get("swing_low") or sup.get("round"))), K.kvrow("Resistance", _num(res.get("swing_high") or res.get("round"))),
              _last_close_row(tech, p),
              K.kvrow("RSI, 14 days", f"{tech['rsi14']:.0f}" if isinstance(tech.get("rsi14"), (int, float)) else "—", v_sub=tech.get("rsi_zone"))] if tech else []
        words = re.sub(r"^NIFTY (50|BANK) ", "", str(IS.one_panel(key, tech, {key: p}).get("words") or ""))        # 565, S1: the page's one figure
        pts = [K.clip(x[:1].upper() + x[1:], 22, 160) for x in K.split_outside(r";\s+|:\s+(?=above|below)", words.rstrip(".")) if x.strip()][:4]
        src = "Candles from Zerodha's feed, read-only. Numbers from the daily closes on file. A description, never a rule."
    else:
        x = index_now(t, None, None).get(slug) or {}
        hero = K.hero(name, x.get("value") or "—", change=x.get("change"), tone=x.get("tone"), since=x.get("since"))
        lv = IS._safe(IX.levels, slug) or {}
        kv = [K.kvrow("52-week high", _num(lv.get("high_52w"))), K.kvrow("52-week low", _num(lv.get("low_52w"))),
              K.kvrow("50-day average", _num(lv.get("sma50"))), K.kvrow("200-day average", _num(lv.get("sma200"))),
              K.kvrow("Last close", _num(lv.get("close")), v_sub=IS._dw(lv["as_of"]) if lv.get("as_of") else None),
              K.kvrow("RSI, 14 days", f"{lv['rsi14']:.0f}" if isinstance(lv.get("rsi14"), (int, float)) else "—")] if lv else []
        src = ("Candles and numbers from Zerodha's daily candles, read-only. A description, never a rule." if lv else
               "Zerodha's feed did not answer just now, so the numbers are not shown. A description, never a rule.")
    parts = [hero, K.pricechart(sym, name),
             K.kv(kv, title="Numbers", cols=2) if kv else None,
             K.points(pts, title="What it says") if pts else None,
             K.trust(src)]
    return K.page(name, parts, bar_kind="close", ask_q=f"Tell me about the {name} now: its trend, its levels and what would change your view.")


def stocks_page(full: bool = True) -> dict:
    """Home's In stocks box: your stocks over time, the biggest holdings, and the whole portfolio one tap away."""
    m = IS.money(full)
    ret = stock_return()
    now = m.get("stocks_inr")
    last = ret[-1][1] if ret else None
    hs = sorted(m.get("holdings") or [], key=lambda h: -(h.get("value_inr") or 0))
    mb = IS._managed()
    own = sorted(mb.get("holdings") or [], key=lambda x: -(x.get("value_inr") or 0))
    parts = [K.hero("Your stocks · on paper", _rs(now), change=_pct(last) if last is not None else None, tone=_tone(last),
                    since=f"since {IS._dw(ret[0][0])}, sales and buys taken out" if ret else None),
             K.pricechart("STOCKS", "Your stocks", kind="line", private=True),
             # 12 Nov 2026 (audit repair 4, G-06): the book's own positions under the book's total (the real holdings were listed here)
             K.rows("In the managed book", [book_row(x) for x in own[:5]], count=len(own), sub="on paper, biggest first",
                    more=K.to_page(book_page(own, mb.get("marks")))) if own else None,
             K.rows(None, [K.row("Your Zerodha holdings", f"{len(hs)} · as you have them, graded", to=K.to_page(holdings_page(hs)))], plain=True) if hs else None,
             K.trust("Stocks only: the money set aside for options and the cash are not in this line. Paper only.")]
    return K.page("Your stocks", parts, ask_q="How are my stocks doing since the managed book started, and which holdings carry it?",
                  second={"label": "Show the portfolio", "to": K.place("account")})


def stocks_pnl_page(full: bool = True) -> dict:
    """Home's Stocks P&L box (14 Nov 2026, Madhav: "we want to see how we made in stocks and options"): the rupees made or lost on the stocks
    since the managed book started, its chart, how it is worked out from the total, and the positions."""
    mb = IS._managed()
    p = pnl_now(mb)
    own = sorted(mb.get("holdings") or [], key=lambda x: -(x.get("value_inr") or 0))
    sd = IS._dw(p.get("start_day")) if p.get("start_day") else None
    how = [K.kvrow("The book now", _rs(mb.get("value_inr"))), K.kvrow(f"It started at{' (' + sd + ')' if sd else ''}", _rs(mb.get("start_inr"))),
           K.kvrow("Options' part" if p.get("counted") else "Options (not in the total yet)", _rs(p.get("options"), sign=True), tone=_tone(p.get("options"))),
           K.kvrow("Stocks' part", _rs(p.get("stocks"), sign=True), tone=_tone(p.get("stocks")), bold=True)] if p else []
    parts = [K.hero("Stocks profit/loss · on paper", _rs(p.get("stocks"), sign=True) if p else "—",
                    change=(f"{_pct(p['stocks_pct'])} on the stocks" if p and p.get("stocks_pct") is not None else None), tone=_tone(p.get("stocks") if p else None),
                    since=(f"since {sd}, after ₹{p['costs']:,.0f} costs" if p and sd and isinstance(p.get("costs"), (int, float)) else f"since {sd}" if sd else None)),
             K.pricechart("STOCKSPNL", "Stocks profit/loss", kind="line", private=True),
             K.kv(how, title="How it is worked out", foot="The stocks' part counts the cash they trade from, so a sale into cash is no loss.") if how else None,
             K.rows("In the managed book", [book_row(x) for x in own[:5]], count=len(own), sub="on paper, biggest first; % on what was paid",
                    more=K.to_page(book_page(own, mb.get("marks")))) if own else None,
             K.trust("Paper only. The options' result is apart, on its own box.")]
    return K.page("Stocks profit/loss", parts,
                  ask_q="How much did my stocks make or lose since the managed book started? Which holdings and which trades did it, and what did costs take?",
                  second={"label": "Your stocks", "to": K.place("stocks")})


def options_pnl_page(full: bool = True) -> dict:
    """Home's Options P&L box (14 Nov 2026, Madhav): the rupees made or lost on options since the managed book started (the window the total
    counts), its chart, wins and losses, the trades, and a trade scored after the last close said apart (it joins the total at the next one)."""
    mb = IS._managed()
    p = pnl_now(mb)
    counted, later = option_pnl_trades()
    nets = [r["legs"]["option"]["net_rs_realistic"] for r in counted]
    wins, losses = [x for x in nets if x > 0], [x for x in nets if x <= 0]
    sd = IS._dw(p.get("start_day")) if p.get("start_day") else None
    trades = counted[::-1]
    kv = [K.kvrow("Trades", str(len(nets)), v_sub=f"{len(wins)} won, {len(losses)} lost"),
          K.kvrow("Won", _rs(sum(wins), sign=True), tone="good" if wins else None),
          K.kvrow("Lost", _rs(sum(losses), sign=True), tone="bad" if losses else None),
          K.kvrow("Best trade", _rs(max(nets), sign=True), tone=_tone(max(nets))), K.kvrow("Worst trade", _rs(min(nets), sign=True), tone=_tone(min(nets)))] if nets else []
    late = sum(r["legs"]["option"]["net_rs_realistic"] for r in later)
    parts = [K.hero("Options profit/loss · on paper", _rs(p.get("options"), sign=True) if p else "—",
                    change=(f"{_pct(p['options_pct'], 1)} on ₹{p['set_aside']:,.0f} set aside" if p and p.get("options_pct") is not None else None),
                    tone=_tone(p.get("options") if p else None),
                    since=(f"since {sd}, {len(nets)} trade{'s' if len(nets) != 1 else ''}" if sd else None)),
             *([K.line(x) for x in options_two_windows_lines()] or [K.line("In the total since the managed book started; the Options page counts from the line's own start.")]
               if p.get("counted") else [K.line("Worked out here: the total still counts options at the money set aside.")]),
             K.line(f"{len(later)} trade{'s' if len(later) != 1 else ''} scored after the {IS._dw(mb.get('day'))} close, {_rs(late, sign=True)}, "
                    f"join{'s' if len(later) == 1 else ''} at the next close.") if later else None,
             K.pricechart("OPTIONSPNL", "Options profit/loss", kind="line", private=True),
             K.kv(kv, title="Wins and losses") if kv else None,
             K.rows("Trades on paper", [_trade_row(r) for r in trades[:3]], count=len(trades),
                    more=K.to_page(option_trades_page(trades)) if len(trades) > 3 else None) if trades and full else None,
             K.trust("Paper only, realistic fills, one option lot a trade. Too few sessions to judge yet: graded after 20.")]
    return K.page("Options profit/loss", parts,
                  ask_q="How much did options make or lose since the managed book started? Walk me through the wins and losses and why they happened.",
                  second={"label": "The options line", "to": K.place("options")})


def _left_out() -> str:
    """The options line's trades with no result yet, in words ("1 trade left out: Fri 6 Nov Bank Nifty, not scored yet"), or "".
    12 Nov 2026 (audit repair 4, G-01; Madhav's yes of 12 Nov 01:52): the 6 Nov Bank Nifty trade is scored at the next regular open and
    marked scored late; until then no total may leave it out without saying so (the Options hero and By index said nothing)."""
    return IS._safe(IS.sp1_left_out_words) or ""


def _left_n() -> str:
    """'one trade left out', '2 trades left out', or '': Account's and Markets' options row (12 Nov 2026, the third confirm check of repair 4,
    E4: they said "one trade left out" whatever the count, beside an Options page that said 2)."""
    n = len(IS._safe(IS._sp1_unscored) or [])
    return "" if not n else "one trade left out" if n == 1 else f"{n} trades left out"


def _left_total() -> str:
    """'1 options trade left out', or '': the few words an account total carries while it leaves an options trade out (12 Nov 2026, the
    outside check of repair 4, N4: from G-11 the totals hold the options line's result, so each says what it leaves out, as Madhav
    decided for G-01). A box caption holds six words."""
    n = len(IS._safe(IS._sp1_unscored) or [])
    return f"{n} options trade{'s' if n != 1 else ''} left out" if n else ""


def _with_page(r: dict) -> dict:
    """An options trade row that opens the trade's own page (11 Dec 2026)."""
    row = _trade_row(r)
    if ((r.get("legs") or {}).get("option") or {}).get("net_rs_realistic") is not None:
        row["to"] = _page_or(option_trade_page, r, None)
        if row["to"] is None:
            row.pop("to")
    return row


def option_trades_page(rows: list[dict]) -> dict:
    return K.page("Options trades", [K.hero("Options trades", str(len(rows)), since="on paper, one option lot each"),
                                     K.rows(None, [_with_page(r) for r in rows], plain=True),
                                     K.trust("Realistic fills. A trade with no result stays in the list, marked.")],
                  ask_q="Walk me through the options line's trades: what worked, what did not, and why.")


def _option_bought(r: dict) -> tuple[str, str]:
    """('Bank Nifty put', '59,100 Nov, paid ₹23,928'). 12 Nov 2026 (the keen audit, G-23): 'Bank Nifty · short' was a bought put shown with
    no strike, expiry or premium; the line only buys an option (a call when it goes long, a put when it goes short)."""
    opt = (r.get("legs") or {}).get("option") or {}
    sym = str(opt.get("tradingsymbol") or "")
    kind = "put" if sym.endswith("PE") else "call" if sym.endswith("CE") else ("put" if r.get("dir") == -1 else "call")
    m = re.match(r"^(?:NIFTY|BANKNIFTY)\d{2}([A-Z]{3})(\d+)(?:CE|PE)$", sym)
    # 12 Nov (the outside check of repair 4, N10): a weekly contract is named by its expiry day, NIFTY26N0323300CE (3 of 14 trades)
    w = None if m else re.match(r"^(?:NIFTY|BANKNIFTY)\d{2}([1-9OND])(\d{2})(\d+)(?:CE|PE)$", sym)
    wk = {"O": "Oct", "N": "Nov", "D": "Dec", **{str(k): dt.date(2026, k, 1).strftime("%b") for k in range(1, 10)}}
    paid = opt.get("entry_realistic") * opt.get("lot") if isinstance(opt.get("entry_realistic"), (int, float)) and isinstance(opt.get("lot"), (int, float)) else None
    strike = (f"{int(m.group(2)):,} {m.group(1).title()}" if m else f"{int(w.group(3)):,}, expiring {int(w.group(2))} {wk[w.group(1)]}" if w else "")
    detail = ", ".join(x for x in (strike, (f"paid {_rs(paid)}" if paid else "")) if x)
    return f"{IDX.get(r.get('index'), r.get('index'))} {kind}", detail


def _paid(r: dict) -> str:
    opt = (r.get("legs") or {}).get("option") or {}
    ok = isinstance(opt.get("entry_realistic"), (int, float)) and isinstance(opt.get("lot"), (int, float))
    return f"paid {_rs(opt['entry_realistic'] * opt['lot'])}" if ok else ""


def _trade_row(r: dict) -> dict:
    net = ((r.get("legs") or {}).get("option") or {}).get("net_rs_realistic")
    what, _detail = _option_bought(r)                 # the strike and month are on the trade's own page; a row keeps nine words
    return K.row(f"Bought a {what}", " · ".join(x for x in (IS._dw(r.get("date")), "scored late" if r.get("scored_late") else "", _paid(r)) if x),
                 right=_rs(net, sign=True) if isinstance(net, (int, float)) else "No result",
                 right_tone=_tone(net) if isinstance(net, (int, float)) else None, icon="bars")



# ------------------------------------------------------------------------------------------------ trades on the screens
# 5 Dec 2026 (flag 385; Madhav in chat, 3 Dec evening, yes): Activity gets 'Open now' (every open options lot and managed-book position:
# entry, today's mark, paper result) and a 'Practice trades' box; More gets 'Trade history' (every options and managed-book trade from the
# first day, newest first, All / Options / Stocks, 25 more at a time) and 'Practice trades' (the research book's open and closed trades, 25
# more at a time) with an 'Analyse them with Ananta' button. Display only: no rule, trade or number changes; every figure is read from the
# file that already holds it.
PAGE_N = 25
NOT_YOURS = {"ready": False, "kind": "place", "words": "This page shows Madhav's account. A guest's own book is on the practice screens."}


def _short_day(d) -> str:
    try:
        return dt.date.fromisoformat(str(d)[:10]).strftime("%-d %b")
    except ValueError:
        return str(d or "")[:10]


@_mini
def position_page(h: dict, avg=None) -> dict:
    """A stock the managed book holds, its trade details (11 Dec 2026; Madhav: a trade in Activity "should show the trade details"):
    shares, the price in, now, the value and the result, since when, and each of its buys and sells, which open their own Trade page.
    Every figure is read from the managed book and its ledger; nothing is computed anew but the day count."""
    sym = h.get("symbol")
    nm = _name(sym)
    led = [r for r in _jsonl(IS.DATA / "paper" / "managed" / "ledger.jsonl") if r.get("filled") and r.get("symbol") == sym]
    led.sort(key=lambda r: str(r.get("for_session") or ""), reverse=True)
    buys = [str(r.get("for_session") or "")[:10] for r in led if r.get("side") == "BUY"]
    since = min(buys) if buys else None
    pct = h.get("pnl_pct")
    rows = [K.row(f"{'Bought' if r.get('side') == 'BUY' else 'Sold'} {r.get('qty')} shares", IS._dw(str(r.get("for_session") or "")[:10]),
                  right=_rs(r.get("value_inr")), icon="up" if r.get("side") == "BUY" else "down", to=_page_or(managed_trade_page, r, None))
            for r in led[:10]]
    rows = [{k: v for k, v in x.items() if not (k == "to" and v is None)} for x in rows]
    return K.page("Position", [K.hero(f"{nm} · held", _pct(pct, 1) if isinstance(pct, (int, float)) else _rs(h.get("value_inr")), tone=_tone(pct),
                                      since="the managed book, on paper"),
                               K.kv([K.kvrow("Shares", str(h.get("qty")) if h.get("qty") is not None else "—"),
                                     K.kvrow("In", _rs(avg) if avg else "—"), K.kvrow("Now", _rs(h.get("last")) if h.get("last") else "—"),
                                     K.kvrow("Value", _rs(h.get("value_inr")) if h.get("value_inr") is not None else "—"),
                                     K.kvrow("Result", _pct(pct, 1) if isinstance(pct, (int, float)) else "—", tone=_tone(pct), bold=True),
                                     K.kvrow("Held since", IS._dw(since) if since else "—")]),
                               K.rows("Its trades", rows, plain=True) if rows else None,
                               _actions([_act("See the stock", None, "bars", K.place(f"stock:{sym}")),
                                         _act("Why do we hold it?", None, "ask",
                                              K.ask(f"In plain words, why does the managed book hold {nm}, and what would make it sell?"))]),
                               K.trust("Paper only: the managed book, not your Zerodha account.")],
                  ask_q=f"How is {nm} doing in the managed book, and why is it held?")


def _closes_when(x: dict) -> str:
    """When an open lot closes, by its own exit (18 Dec 2026, flag 497: the page said "at its stop or at the next open" for every trade)."""
    e = str(x.get("exit") or "").upper()
    return {"NEXTOPEN": "We hold it to the next open, or until its stop is hit.", "T1130": "We close it at 11:30 am in India.", "T1515": "We close it at 3:15 pm in India.",
            "ORSTOP": "We close it at 3:15 pm in India, or sooner if its stop is hit.", "ATRSTOP": "We close it at 3:15 pm in India, or sooner if its stop is hit.",
            "TRAIL": "We close it at 3:15 pm in India, or sooner if its stop is hit."}.get(e, "We close it by the rule it was bought with.")


@_mini
def open_option_page(x: dict, entry, mv) -> dict:
    """An options lot still open today, its own page (10 Dec 2026). Every figure is read from the session's record."""
    nm = f"{IDX.get(x.get('index'), x.get('index'))} {x.get('option') or 'option'}"
    return K.page("Options trade", [K.hero(f"Open · {nm}", _rs(mv, sign=True) if isinstance(mv, (int, float)) else "Open", tone=_tone(mv),
                                           since="one lot, on paper, marked now"),
                                    K.kv([K.kvrow("In", _rs(entry) if entry else "—"), K.kvrow("Now", _rs(x.get("option_price_now")) if x.get("option_price_now") else "—"),
                                          K.kvrow("Lot", "1")]),
                                    _said([_closes_when(x)], title="What's next"),
                                    _actions([_act("Why did we take it?", None, "ask", K.ask(f"In plain words, why did the options line buy the {nm} today?")),
                                              _act("All options trades", None, "list", K.place("options"))]),
                                    K.trust("Paper only: no real money is involved.")],
                  ask_q=f"Tell me about the open options trade, the {nm}: why, and how it is doing now.")


def open_now_rows(clk: dict | None = None, fetch=None, managed: dict | None = None) -> list[dict]:
    """Every open options lot (the latest session's, marked now) and every managed-book position, each with its entry, today's mark and paper
    result. One row each; the options lot opens its own trade page, a position its trade details (Position) since 10-11 Dec; never the options
    line or the holdings (12 Dec, flag 457)."""
    out = []
    clk = clk if clk is not None else _clk()
    try:
        from jarvis.india import livesession

        ot = livesession.options_today(clk, fetch if fetch is not None else IS._shared_fetch(clk)) if clk else {}
        for x in [y for y in (ot.get("taken") or []) if IS._option_open(y, clk)]:
            entry = x.get("option_fill") or x.get("option_price_at_decision")
            mv = x.get("paper_move_inr_per_lot")
            out.append(K.row(f"{IDX.get(x.get('index'), x.get('index'))} {x.get('option') or 'option'}",
                             " · ".join(v for v in (f"In {_rs(entry)}" if entry else "", f"now {_rs(x.get('option_price_now'))}" if x.get("option_price_now") else "", "1 lot") if v),
                             right=_rs(mv, sign=True) if isinstance(mv, (int, float)) else "Open", right_tone=_tone(mv), icon="bars", tag="trade",
                             to=K.to_page(open_option_page(x, entry, mv))) | {"kind": "options"})
    except Exception:  # noqa: BLE001  the stocks still show
        pass
    mb = managed if managed is not None else IS._managed()
    avg = {r.get("symbol"): r.get("avg") for r in ((IS.money(True).get("managed") or {}).get("replacements") or [])} if managed is None else {}
    for h in sorted(mb.get("holdings") or [], key=lambda h: -(h.get("value_inr") or 0)):
        sym = h.get("symbol")
        a = h.get("avg") or avg.get(sym)
        out.append(K.row(_name(sym), " · ".join(v for v in (f"In {_rs(a)}" if a else "", f"now {_rs(h.get('last'))}" if h.get("last") else "", f"{h.get('qty')} shares" if h.get("qty") else "") if v),
                         right=_pct(h.get("pnl_pct"), 1) if isinstance(h.get("pnl_pct"), (int, float)) else _rs(h.get("value_inr")),
                         right_tone=_tone(h.get("pnl_pct")), icon="up" if (h.get("pnl_pct") or 0) >= 0 else "down", tag="trade",
                         to=_page_or(lambda hh: position_page(hh, a), h, None) or _no_page(f"{_name(sym)}, held")) | {"kind": "stocks"})
    return out


def _page_or(build, r: dict, fallback: dict | None) -> dict | None:
    """The trade's own page; one odd record falls back (since 12 Dec, flag 457, to _no_page, never the options line or the holdings) and
    never empties Trade history."""
    try:
        return K.to_page(build(r))
    except Exception:  # noqa: BLE001
        return fallback


@_mini
def _no_page_page(what: str) -> dict:
    return K.page("Trade", [K.hero(what, "—", since="on paper"),
                            K.line("This trade's full page could not be built from its record."),
                            _actions([_act("Ask about this trade", None, "ask",
                                           K.ask(f"Tell me about this paper trade, {what}: why it was taken and how it ended."))]),
                            K.trust("Paper only: no real money is involved.")],
                  ask_q=f"Tell me about this paper trade, {what}: why it was taken and how it ended.")


def _no_page(what: str) -> dict:
    """12 Dec 2026 (flag 457; Madhav, 11 Dec: tapping a trade showed the options line page and the Zerodha holdings, "how can I know about
    the trade then?"): a trade row whose own page cannot be built still opens a trade page, with Ask, never a line or holdings page."""
    return K.to_page(_no_page_page(what))


def _history(full: bool = True) -> list[tuple]:
    """Every options and managed-book trade from the first day, newest first: (day, order, row). Options rows are tagged 'options', the
    managed book's 'stocks', so the chips filter them."""
    ev = []
    for r in IS._safe(IS._sp1_outcomes) or []:
        net = ((r.get("legs") or {}).get("option") or {}).get("net_rs_realistic")
        if net is None:
            continue
        row = _trade_row(r)
        row.update({"tag": "options", "kind": "options", "to": _page_or(option_trade_page, r, None) or _no_page(row.get("title") or "an options trade")})
        ev.append((str(r.get("date") or ""), 1, row))
    for r in _jsonl(IS.DATA / "paper" / "managed" / "ledger.jsonl"):
        if not r.get("filled"):
            continue
        day = str(r.get("for_session") or "")[:10]
        side = "Bought" if r.get("side") == "BUY" else "Sold"
        ev.append((day, 0, K.row(f"{side} {_name(r.get('symbol'))}", " · ".join(v for v in (IS._dw(day), f"{r.get('qty')} at {_rs(r.get('price'))}" if r.get("qty") else "", "managed") if v),
                                 right=_rs(r.get("value_inr")), icon="up" if r.get("side") == "BUY" else "down", tag="stocks",
                                 to=_page_or(managed_trade_page, r, None) or _no_page(f"{side} {_name(r.get('symbol'))}"))
                                 | {"kind": "stocks"}))
    ev.sort(key=lambda e: (e[0], e[1]), reverse=True)
    return ev


def _more_link(base: str, n: int, total: int, label: str) -> dict | None:
    return K.link(f"{min(PAGE_N, total - n)} more {label}", K.place(f"{base}:{n + PAGE_N}")) if total > n else None


def trades_page(full: bool = True, n: int = PAGE_N) -> dict:
    if not full:
        return {**NOT_YOURS, "name": "trades"}
    ev = _history(full)
    shown = ev[:n]
    parts = [K.chips([{"id": "all", "label": "All"}, {"id": "options", "label": "Options"}, {"id": "stocks", "label": "Stocks"}]),
             K.rows(f"Newest first · {len(shown)} of {len(ev)}", [r for _d, _o, r in shown], tags=None) if shown else K.line("No trade yet."),
             _more_link("trades", n, len(ev), "trades"),
             K.trust("Paper only. The options line's trades and the managed book's buys and sells, from the first day.")]
    return K.surface("trades", "india", [p for p in parts if p], title="Trade history", ask_q="Go through my trade history: what worked, what did not, and why?")


def _practice_raw() -> list[tuple]:
    """The research book's practice trades, open and closed, newest first: (day, 'open' or 'closed', the trade)."""
    ev = [(str(p.get("since") or p.get("signal_date") or ""), "open", p) for p in views.open_positions()]
    ev += [(str(c.get("exit_date") or ""), "closed", c) for c in views.closed_trades(10 ** 6)]
    ev.sort(key=lambda e: e[0], reverse=True)
    return ev


@_mini
def practice_trade_page(kind: str, p: dict) -> dict:
    """One practice trade, its own page (10 Dec 2026). The research book's, not his money."""
    nm = _name(p.get("coin"))
    camp = views.CAMPAIGN.get(p.get("campaign"), p.get("campaign"))
    if kind == "open":
        hero = K.hero(f"Open · {nm}", _pct(p.get("pnl_pct"), 1), tone=_tone(p.get("pnl_pct")), since="the research book, not your money")
        kv = [K.kvrow("Since", _short_day(p.get("since"))), K.kvrow("Campaign", str(camp or "—"))]
    else:
        hero = K.hero(f"Closed · {nm}", _rs(p.get("net_usd"), sign=True), tone=_tone(p.get("net_usd")), since="the research book, not your money")
        kv = [K.kvrow("Closed", _short_day(p.get("exit_date"))), K.kvrow("Campaign", str(camp or "—")),
              K.kvrow("How it ended", str(p.get("why") or "—").replace("exit: ", ""))]
    return K.page("Practice trade", [hero, K.kv(kv), K.trust("Practice only: the research book, not your money.")],
                  ask_q=f"Tell me about the practice trade in {nm}: why it was taken and what it taught.")


def _practice_row(kind: str, p: dict) -> dict:
    camp = views.CAMPAIGN.get(p.get("campaign"), p.get("campaign"))
    to = K.to_page(practice_trade_page(kind, p))
    if kind == "open":
        return K.row(_name(p.get("coin")), " · ".join(v for v in (f"Open since {_short_day(p.get('since'))}", camp) if v),
                     right=_pct(p.get("pnl_pct"), 1), right_tone=_tone(p.get("pnl_pct")), icon="bars", tag="open", to=to) | {"kind": "practice"}
    why = str(p.get("why") or "").replace("exit: ", "")
    return K.row(_name(p.get("coin")), " · ".join(v for v in (f"Closed {_short_day(p.get('exit_date'))}", camp, why) if v),
                 right=_rs(p.get("net_usd"), sign=True), right_tone=_tone(p.get("net_usd")), icon="check", tag="closed", to=to) | {"kind": "practice"}


ANALYSE_Q = ("Analyse the research book's practice trades: which rules are working against the random picks, what the closed trades "
             "taught, and what you would change. Practice trades only, not my money.")


def practice_page(full: bool = True, n: int = PAGE_N) -> dict:
    if not full:
        return {**NOT_YOURS, "name": "practice"}
    ev = _practice_raw()
    shown = [_practice_row(k, p) for _d, k, p in ev[:n]]
    n_open = sum(1 for _d, k, _p in ev if k == "open")
    parts = [K.rows("Ask Ananta", [_act("Analyse them with Ananta", "Which rules work, and what to change", "ask", K.ask(ANALYSE_Q))], tags=["all", "open", "closed"]),
             K.chips([{"id": "all", "label": "All"}, {"id": "open", "label": "Open"}, {"id": "closed", "label": "Closed"}]),
             K.rows(f"{n_open} open · {len(ev) - n_open} closed", shown) if shown else K.line("No practice trade yet."),
             _more_link("practice", n, len(ev), "trades"),
             K.trust("The research book's practice trades of ₹50,000 each, to test Ananta's rules. Not your money.")]
    return K.surface("practice", "india", [p for p in parts if p], title="Practice trades", ask_q=ANALYSE_Q)


def paged_place(name: str):
    """'trades:50' and 'practice:75': the next 25 (the service's /v3/place/<name>:<n>)."""
    base, _, n = name.partition(":")
    fn = {"trades": trades_page, "practice": practice_page}.get(base)
    if fn is None or not n.isdigit():
        return None
    k = max(PAGE_N, min(int(n), 5000))
    return lambda full=True: fn(full, k)


PLACES = {"home": home, "markets": markets, "activity": activity, "more": more, "account": account, "proof": proof, "studies": studies_page, "exams": exams_page, "record": record_page,
          "plan": lambda full=True: plan_page(IS.money(full), IS.today(full)),
          "holdings": lambda full=True: holdings_page(sorted(IS.money(full).get("holdings") or [], key=lambda h: -(h.get("value_inr") or 0))),
          "options": options_page, "people": people, "morning": lambda full=True: morning_page(), "stocks": stocks_page,
          "stocks_pnl": stocks_pnl_page, "options_pnl": options_pnl_page,          # 14 Nov 2026 (Madhav): Home's two profit/loss boxes
          "nifty": lambda full=True: index_page("nifty", full), "banknifty": lambda full=True: index_page("banknifty", full),
          "vix": lambda full=True: index_page("vix", full),
          "trades": trades_page, "practice": practice_page}        # 5 Dec 2026 (flag 385): Trade history and Practice trades
# 14 Dec 2026 (flag 460): the four new index pages (Sensex, Fin Nifty, Nifty IT, Nifty Midcap 100)
for _s in GUEST_INDEX:
    PLACES[_s] = (lambda slug: (lambda full=True: index_page(slug, full)))(_s)


# 12 Nov 2026 (the keen audit, G-51): a guest was refused seven pages by name and got the rest (the options record, Proof, More, the people
# list, the morning view). The list now says what a guest MAY open, the three index pages, so a new page is closed to guests by default.
GUEST_PLACES = ("nifty", "banknifty", "vix") + GUEST_INDEX          # 14 Dec (flag 460): the new index pages are public numbers too


def _guest(name):
    def f(full: bool = True):
        if not full and name not in GUEST_PLACES:
            return {"ready": False, "kind": "place", "name": name, "words": "This page shows Madhav's account. A guest's own book is on the practice screens."}
        return PLACES[name](full=full)
    return f


for _n in PLACES:
    views.ROUTES[f"place/{_n}"] = _guest(_n)
