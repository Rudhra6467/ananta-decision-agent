"""Today's India session as it is right now: the clock, the live index, today's own decisions, today's plan at the open.

Why (Madhav, 2 Nov 2026, "these are huge mistakes ... make sure these things don't repeat again"): at 16:38 IST on Monday the Ask said
"Monday's session is happening" an hour after the close, said it had "no record" of what the options line decided although the decisions had
been written at 09:15-09:45 IST, and said it could not see the live market although the read-only Kite connection reads it. The opening update
at 11:20 IST said "no record" too. The facts only carried the nightly read model, so anything that happened today was invisible.

This module reads today directly:
  clock        India time and Toronto time, whether today is a session, before/open/closed, the latest session that has started, and how
               Madhav's Toronto 'today'/'yesterday' maps onto Indian sessions
  index_now    Nifty, Bank Nifty and India VIX from Kite (read-only GET /quote/ohlc), cached for 60 seconds
  options      today's decisions from the options line's own ledger (paper/sp1/decisions.jsonl), with the option's price now
  holdings     Madhav's holdings as he has them (frozen.json, Money's 'As you have it') moved by today's prices
  managed      today's managed-book plan against today's opening prices (fills are booked by the 19:00 Toronto job)
  data_timing  when each kind of data lands

Read-only: Kite is used through the records repo's GET-only client (india.kite), quotes only; nothing here places, changes or cancels anything.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import sys
import threading
import time
from pathlib import Path
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")
TOR = ZoneInfo("America/Toronto")
DATA = Path(os.getenv("ANANTA_INDIA_DATA", os.path.expanduser("~/ananta_data/india")))
RECORDS = Path(os.getenv("ANANTA_RECORDS", os.path.expanduser("~/code/ananta-records")))
INDEX = {"NIFTY 50": "NSE:NIFTY 50", "NIFTY BANK": "NSE:NIFTY BANK", "INDIA VIX": "NSE:INDIA VIX"}
_CACHE: dict = {}
_LOCK = threading.Lock()
TTL_S = 60


def _holidays() -> set:
    try:
        from jarvis.india import answerguide
        return set(answerguide._holidays())
    except Exception:  # noqa: BLE001
        return set()


def is_session(d: dt.date, hol: set | None = None) -> bool:
    hol = _holidays() if hol is None else hol
    return d.weekday() < 5 and d not in hol and d.isoformat() not in hol


def prev_session(d: dt.date, hol: set | None = None) -> dt.date:
    hol = _holidays() if hol is None else hol
    x = d - dt.timedelta(days=1)
    while not is_session(x, hol):
        x -= dt.timedelta(days=1)
    return x


def _dw(d: dt.date) -> str:
    return d.strftime("%A %-d %b") + (f" {d.year}" if d.year != dt.date.today().year else "")


def clock(data_through: str | None, now: dt.datetime | None = None) -> dict:
    """Where the NSE day stands. data_through is the newest finished day in the nightly data (the read model)."""
    now = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    ist, tor = now.astimezone(IST), now.astimezone(TOR)
    hol = _holidays()
    today = ist.date()
    session_day = is_session(today, hol)
    minute = ist.hour * 60 + ist.minute
    if not session_day:
        state = "no_session"
    elif minute < 9 * 60:
        state = "before_open"
    elif minute < 9 * 60 + 15:
        state = "pre_open"            # NSE's pre-open order collection, 09:00-09:08, matching to 09:15
    elif minute < 15 * 60 + 30:
        state = "open"
    else:
        state = "closed"
    # the latest session that has started: today once 09:15 has passed on a session day, else the previous session
    latest = today if (session_day and state in ("open", "closed")) else prev_session(today, hol)
    nxt = today if (session_day and state in ("before_open", "pre_open")) else None
    if nxt is None:
        nxt = today + dt.timedelta(days=1)
        while not is_session(nxt, hol):
            nxt += dt.timedelta(days=1)
    through = str(data_through or "")[:10]
    latest_in_nightly = bool(through) and through >= latest.isoformat()
    said = {"no_session": f"there is no NSE session today ({_dw(today)} is a weekend or exchange holiday)",
            "before_open": "today's NSE session has not started; it opens at 09:15 IST (pre-open from 09:00)",
            "pre_open": "NSE is in its pre-open (09:00-09:15 IST); trading starts at 09:15",
            "open": "today's NSE session is OPEN now (09:15 to 15:30 IST)",
            "closed": "today's NSE session has CLOSED (it closed at 15:30 IST)"}[state]
    if state in ("before_open", "pre_open"):
        to_open = 9 * 60 + 15 - minute
        said += f" ({to_open // 60} h {to_open % 60} min from now)" if to_open >= 60 else f" ({to_open} min from now)"
    if state == "closed":
        mins = minute - (15 * 60 + 30)
        said += f", {mins // 60} h {mins % 60} min ago" if mins >= 60 else f", {mins} min ago"
    tor_words = tor.strftime("%A %-d %b, %-I:%M %p").replace("AM", "am").replace("PM", "pm")
    ist_words = ist.strftime("%A %-d %b, %H:%M")
    tail = (f"{_dw(latest)}, today in India ({'still trading' if state == 'open' else 'finished'})" if latest == today else _dw(latest))
    rel = (f"Madhav is in Toronto ({tor_words}). When he says 'today', 'yesterday', 'this morning' or 'the market' about India, he means the "
           f"latest Indian session that has started: {tail}. Never answer with an older session without saying why.")
    tor_day = tor.date()
    if tor_day == latest and latest != today:
        # 2 Nov round (13:30 Toronto = 00:00 IST Tuesday): it is past midnight in India but still that afternoon/evening in Toronto, so his
        # 'today' is the session that just finished and 'tomorrow' is the next one
        rel = (f"Madhav is in Toronto ({tor_words}). It is already {_dw(today)} in India, but for him 'today' and 'the market today' still mean "
               f"{_dw(latest)}'s session, which has finished; 'tomorrow' means {_dw(nxt)} (opens 09:15 IST). Never answer with an older session "
               "without saying why.")
    elif session_day and state in ("before_open", "pre_open"):
        rel += (f" Today's session ({_dw(today)}) has not started yet: 'today' and 'now' are about what is coming at 09:15 IST "
                f"(the plan, the levels to watch, what happened overnight), and the last finished session is {_dw(latest)}.")
    special = None
    if not session_day and today.isoformat() in MUHURAT_IST:          # 8 Nov 2026 audit: the Muhurat hour's prints were called "Friday's close"
        pre, o, c = MUHURAT_IST[today.isoformat()]
        om, cm = int(o[:2]) * 60 + int(o[3:]), int(c[:2]) * 60 + int(c[3:])
        phase = "ahead" if minute < om else ("on" if minute < cm else "over")
        special = {"name": "Muhurat", "day": today.isoformat(), "day_words": _dw(today), "open": o, "close": c, "phase": phase,
                   "words": f"{_dw(today)}'s special one-hour Muhurat session ({o} to {c} IST) is " + {"ahead": "still ahead", "on": "on now", "over": "over"}[phase]
                            + f"; the last regular session is {_dw(latest)} and the next opens {_dw(nxt)} 09:15 IST. Ananta's paper books and the options line trade regular "
                            "sessions only. Any Kite price from today is a Muhurat-hour print, never 'the close' of the last regular session."}
        said += f"; {special['words'].split(';')[0]}"
    # 27 Nov 2026 (flag 229, audit 23 Nov S2): with Tue 24 Nov an NSE holiday, five answers put the next picks, call or reconstruction card on
    # the holiday ("08:00 IST tomorrow"), and one put the options review a day late. 'Tomorrow' is the next SESSION, and the morning jobs
    # (the options plan 07:30, the practice picks, the daily call and the reconstruction 08:00, the morning view 08:30 IST) do their work only on
    # a session's own morning: on a weekend or holiday they say "no session" and write nothing. One date for both, from the NSE calendar.
    run_day = today if (session_day and minute < 8 * 60) else nxt
    if run_day == today and not (session_day and minute < 8 * 60):       # between 08:00 and 09:15 IST today's run is done: the next is the next session
        run_day = today + dt.timedelta(days=1)
        while not is_session(run_day, hol):
            run_day += dt.timedelta(days=1)
    run_at = dt.datetime.combine(run_day, dt.time(8, 0), IST).astimezone(TOR)
    run_tor = run_at.strftime("%-I:%M %p").replace("AM", "am").replace("PM", "pm") + " Toronto, " + _dw(run_at.date())
    gap, x = [], today
    while x < nxt:                       # every day from today up to the next session that has no session (today itself only when it has none)
        if not is_session(x, hol):
            gap.append(_dw(x) + (" (weekend)" if x.weekday() >= 5 else " (NSE holiday)"))
        x += dt.timedelta(days=1)
    if "'tomorrow' means" not in rel:
        rel += (f" 'Tomorrow', 'the next session' and 'the next open' mean {_dw(nxt)}, the next NSE session (weekends and NSE holidays are "
                "skipped), never simply the next calendar day; say the day by name ('the next session, " + _dw(nxt) + "').")
    if gap:
        rel += f" No session before it: {', '.join(gap)}; nothing is decided, picked or scored on those days."
    rel += (f" The morning jobs (the options plan 07:30, the practice book's picks, the daily call and the reconstruction card 08:00, the morning "
            f"view 08:30 IST) run only on a session's own morning: the next run is 08:00 IST on {_dw(run_day)} ({run_tor}); never put them on a "
            "day with no session.")
    return {"ts": now.timestamp(), "ist_now": ist_words + " IST", "toronto_now": tor_words, "today_india": today.isoformat(), "today_is_session": session_day, "state": state,
            "special_session": special,
            "latest_session": latest.isoformat(), "latest_session_words": _dw(latest), "next_session": nxt.isoformat(), "next_session_words": _dw(nxt),
            "nightly_data_through": through or None, "latest_session_in_nightly_data": latest_in_nightly,
            "next_morning_run": run_day.isoformat(), "next_morning_run_words": f"08:00 IST on {_dw(run_day)} ({run_tor})", "no_session_before_next": gap,
            "words": f"It is {ist_words} in India ({tor_words} in Toronto): {said}.",
            "relative_days": rel}


def _sched_at(label: str) -> str:
    from jarvis.india import schedule
    return schedule.at(label)


def data_timing(clk: dict) -> str:
    """Independent audit, 2 Nov: the hand-written version had the picks and the day file at 7 pm (they land at 9:30 pm and 12:45 pm).
    Now read from the launchd jobs, so it is right in every season."""
    from jarvis.india import schedule
    return schedule.day_words()


def _kite():
    if str(RECORDS) not in sys.path:
        sys.path.append(str(RECORDS))
    from india import kite          # the records repo's GET-only client; it never prints or returns the token
    return kite.Kite(rate_per_s=5.0)


# 10 Nov 2026 (Madhav: the Home and Markets boxes open charts with ranges and timeframes): Kite's instrument tokens for the three indices
# (NSE, segment INDICES; the same ones india.kite_index reads from the instruments file).
INDEX_TOKENS = {"NIFTY 50": 256265, "NIFTY BANK": 260105, "INDIA VIX": 264969}
_BARS: dict = {}


def index_bars(key: str, interval: str, start: dt.date, end: dt.date, fetch=None) -> list[list]:
    """Candles [epoch seconds, open, high, low, close] for one index from Kite's historical API (GET only, through the records repo's
    read-only client), kept 60 s when the window reaches today and an hour otherwise. Raises when Kite cannot answer (signed out, no network)."""
    tok = INDEX_TOKENS[key]
    ck = (tok, interval, str(start), str(end))
    hit = _BARS.get(ck)
    ttl = 60 if end >= dt.datetime.now(IST).date() else 3600
    if hit and time.time() - hit[0] < ttl:
        return hit[1]
    if paused():
        raise PricesPaused(PAUSED_WORDS)
    try:
        raw = fetch(tok, interval, start, end) if fetch else _kite().historical(tok, interval, start, end)
    except Exception as exc:  # noqa: BLE001
        if _note_refusal(exc):
            raise PricesPaused(PAUSED_WORDS) from exc
        raise
    rows = []
    for c in raw or []:
        t = c[0] if isinstance(c[0], dt.datetime) else dt.datetime.strptime(str(c[0]), "%Y-%m-%dT%H:%M:%S%z")
        rows.append([int(t.timestamp()), float(c[1]), float(c[2]), float(c[3]), float(c[4])])
    _BARS[ck] = (time.time(), rows)
    while len(_BARS) > 64:
        _BARS.pop(next(iter(_BARS)))
    try:                                          # 15 Nov 2026 (audit repair 6, G-22): a thin last quarter-hour is noticed, never drawn as fact
        for day, frm in thin_close(rows).items():
            record_thin_close(key, day, frm)
    except Exception:  # noqa: BLE001  noticing never stops a chart
        pass
    return rows


THIN_FILE = DATA / "manifests" / "thin_close.jsonl"


def thin_close(rows: list[list], min_minutes: int = 10) -> dict[str, str]:
    """15 Nov 2026 (audit repair 6, G-22): the Nifty and Bank Nifty day charts held one price from 15:15 and then jumped to the official close in
    the last bar (the feed's thin prints at the close; nothing noticed). Per IST day: the time a one-price run of at least `min_minutes`
    after 15:10 began, when the day's last bar then differs from it. Measured in minutes, so 1- and 5-minute bars alike (the outside check of
    repair 6, find 5: the day charts use 5-minute bars, and a count of eight flat bars could never be met)."""
    by: dict[str, list] = {}
    for r in rows:
        t = dt.datetime.fromtimestamp(r[0], IST)
        if (t.hour, t.minute) >= (15, 10):
            by.setdefault(t.strftime("%Y-%m-%d"), []).append((t, r[4]))
    out = {}
    for day, bars in by.items():
        if len(bars) < 3:
            continue
        body, last = bars[:-1], bars[-1]
        step = (body[-1][0] - body[-2][0]).total_seconds() / 60
        i = len(body) - 1
        while i > 0 and body[i - 1][1] == body[-1][1]:
            i -= 1
        held = (body[-1][0] - body[i][0]).total_seconds() / 60 + step
        if i < len(body) - 1 and held >= min_minutes and last[1] != body[-1][1]:
            out[day] = body[i][0].strftime("%H:%M")
    return out


def record_thin_close(key: str, day: str, frm: str, path: Path | None = None) -> None:
    path = path or THIN_FILE
    seen = [json.loads(x) for x in path.read_text().splitlines() if x.strip()] if path.exists() else []
    if any(x.get("index") == key and x.get("day") == day for x in seen):
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps({"index": key, "day": day, "flat_from": frm, "seen_at": int(time.time())}) + "\n")


# 18 Dec 2026 (flag 447): in the last part of Zerodha's day, before its 06:00 IST reset, it refuses every read with "no permission" (10 Nov, 15 Nov,
# 11, 12 and 14 Dec, all between 05:26 and 05:56 IST: 222 refused reads on file, each screen asking again and again). On such a refusal the app stops
# asking for a minute and says the prices are paused until the sign-in. Only a refusal of that kind, in that window; any other failure is said as before.
PAUSE_S = 60
PAUSE_WINDOW = (5 * 60, 6 * 60 + 40)                         # 05:00 IST to the 06:40 IST sign-in
PAUSED_WORDS = "live prices are paused until the 06:40 IST sign-in"
_PAUSE = {"until": 0.0}


class PricesPaused(RuntimeError):
    """Zerodha is refusing reads before its daily reset; the app waits a minute before it asks again."""


def _in_pause_window(now: float) -> bool:
    t = dt.datetime.fromtimestamp(now, IST)
    return PAUSE_WINDOW[0] <= t.hour * 60 + t.minute < PAUSE_WINDOW[1]


def _no_permission(exc: Exception) -> bool:
    r = getattr(exc, "response", None)
    try:
        return getattr(r, "status_code", None) == 403 and str(r.json().get("error_type")) == "PermissionException"
    except (ValueError, AttributeError):
        return False


def paused(now: float | None = None) -> bool:
    return (now or time.time()) < _PAUSE["until"]


def _note_refusal(exc: Exception, now: float | None = None) -> bool:
    """True, and the asking stops for PAUSE_S, when Zerodha refused with no permission in the window before its reset."""
    now = now or time.time()
    if not (_no_permission(exc) and _in_pause_window(now)):
        return False
    _PAUSE["until"] = now + PAUSE_S
    return True


def quotes(symbols: list[str], fetch=None) -> dict:
    """GET /quote/ohlc for up to 500 instruments (e.g. 'NSE:NIFTY 50', 'NSE:TCS', 'NFO:...'): last price, open, high, low and the previous
    close. Cached for TTL_S; a failure returns {'error': ...} and is never raised into an answer."""
    syms = sorted({s for s in symbols if s})
    if not syms:
        return {}
    key = tuple(syms)
    with _LOCK:
        hit = _CACHE.get(key)
        if hit and time.time() - hit[0] < TTL_S:
            return hit[1]
    if paused():                                              # flag 447: not asked again for a minute
        return {"error": PAUSED_WORDS, "paused": True, "rows": {}, "at": time.time()}
    try:
        raw = fetch(syms) if fetch else _kite().get("/quote/ohlc", params={"i": syms[:500]})
        out = {s: {"last": v.get("last_price"), "open": (v.get("ohlc") or {}).get("open"), "high": (v.get("ohlc") or {}).get("high"),
                   "low": (v.get("ohlc") or {}).get("low"), "prev_close": (v.get("ohlc") or {}).get("close")} for s, v in (raw or {}).items()}
        out = {"rows": out, "at": time.time()}
    except Exception as exc:  # noqa: BLE001
        if _note_refusal(exc):
            return {"error": PAUSED_WORDS, "paused": True, "rows": {}, "at": time.time()}
        out = {"error": f"{type(exc).__name__}: {str(exc)[:120]}", "rows": {}, "at": time.time()}
    with _LOCK:
        _CACHE[key] = (time.time(), out)
    return out


def _pct(a, b):
    return round(100 * (a / b - 1), 2) if isinstance(a, (int, float)) and isinstance(b, (int, float)) and b else None


_GIFT: dict = {}
GIFT_TTL_S = 120


def gift_now(clk: dict, nifty_close: float | None = None, k=None, now: dt.datetime | None = None) -> dict | None:
    """GIFT Nifty against its own level at the last NSE close (9 Nov 2026; Madhav: "yes, lets complete", the readiness review's fix 1). The
    calculation has one owner, the records repo's india/giftnifty.py; this reads it with the same GET-only client as the quotes. It says
    something only about an open still to come, so it is None while the market is open. Cached for two minutes; a failure is an 'error'."""
    if clk.get("state") == "open" or (k is None and os.getenv("PYTEST_CURRENT_TEST")):       # a test never reaches Zerodha for this
        return None
    key = (clk.get("latest_session"), clk.get("state"))
    hit = _GIFT.get(key)
    if hit and k is None and time.time() - hit[0] < GIFT_TTL_S:
        return hit[1]
    try:
        if str(RECORDS) not in sys.path:
            sys.path.append(str(RECORDS))
        from india import giftnifty
        if k is None:
            from india import kite as _k
            if _k._read_token() is None:          # the token file's own expiry: no call, no sign-in attempt, no phone nudge
                return {"error": "no Zerodha sign-in right now"}
        out = giftnifty.read(k or _kite(), clk.get("latest_session"), nifty_close, now)
    except Exception as exc:  # noqa: BLE001
        out = {"error": f"{type(exc).__name__}: {str(exc)[:100]}"}
    if out.get("words"):
        out["for_session"] = clk.get("today_india") if clk.get("state") in ("before_open", "pre_open") else clk.get("next_session")
    if k is None:
        _GIFT.clear()
        _GIFT[key] = (time.time(), out)
    return out


def options_plan(clk: dict, indicated: dict | None = None) -> dict | None:
    """The options line's own plan for today's 09:15 open, in words (records india/sp1plan.py, the one owner): what it does for each way the
    market can open, the inputs it was planned with and any that were stale. From the 07:30 IST plan until the line's last decision point at
    10:15 IST; None at other times or when no plan is written. indicated: {"NIFTY": pct, "BANKNIFTY": pct} names the row an indicated gap points to."""
    if clk.get("state") not in ("before_open", "pre_open", "open") or dt.datetime.fromtimestamp(clk.get("ts", time.time()), IST).strftime("%H:%M") > "10:15":
        return None
    try:
        if str(RECORDS) not in sys.path:
            sys.path.append(str(RECORDS))
        from india import sp1plan
        p = DATA / "paper" / "sp1" / "plans" / f"{clk.get('today_india')}.json"
        w = sp1plan.words(json.loads(p.read_text()), indicated)
        return w if w.get("ready") else None
    except Exception:  # noqa: BLE001  no plan file yet, or it could not be read
        return None


def _kind(clk: dict, fetched_at: float) -> tuple[str, str]:
    """What a Kite price is at this moment: live, pre-open, today's close or the last session's close."""
    ts = fetched_at if abs(fetched_at - clk.get("ts", fetched_at)) < 300 else clk["ts"]     # a replayed moment keeps its own time
    at = dt.datetime.fromtimestamp(ts, IST).strftime("%H:%M IST")
    if clk["state"] == "open":
        return at, f"live at {at}"
    if clk["state"] == "pre_open":
        return at, f"in the pre-open at {at} (indicative; trading starts 09:15 IST)"
    if clk["latest_session"] == clk["today_india"]:
        return at, "at today's close (Kite's closing price; the official NSE file lands later the same day)"
    sp = clk.get("special_session")
    if sp and sp.get("phase") != "ahead":      # 8 Nov 2026 audit: a Kite price on a Muhurat day is that hour's print, not the last close
        return at, f"a print from {sp['day_words']}'s Muhurat hour ({sp['open']}-{sp['close']} IST, a special one-hour session), not {clk['latest_session_words']}'s close"
    return at, f"at the close of {clk['latest_session_words']}, the last session (the next opens {clk['next_session_words']} 09:15 IST)"


def stocks_now(clk: dict, symbols: list[str], fetch=None) -> dict:
    """Independent audit, 2 Nov: 'what is Cipla at now?' gave Friday's close all Monday, because the stock lookup read only the nightly
    quotebook. This is the stock's Kite price now (or at the latest session's close), read-only, for the stocks the question names."""
    syms = [s for s in symbols if s][:20]
    if not syms:
        return {}
    q = quotes([f"NSE:{s}" for s in syms], fetch)
    if q.get("error"):
        if q.get("paused"):
            return {"error": q["error"], "paused": True, "words": f"Say that {PAUSED_WORDS} (Zerodha's daily reset); quote the nightly close with its date."}
        return {"error": q["error"], "words": "I could not reach today's stock prices from Kite just now; quote the nightly close with its date and say so."}
    at, kind = _kind(clk, q["at"])
    rows, parts = {}, []
    for s in syms:
        r = (q.get("rows") or {}).get(f"NSE:{s}") or {}
        if r.get("last") is None:
            continue
        ch = _pct(r["last"], r.get("prev_close"))
        rows[s] = {**r, "change_pct": ch}
        rng = f"; day's range {r['low']:,.2f}-{r['high']:,.2f}" if r.get("low") and r.get("high") else ""
        parts.append(f"{s} Rs {r['last']:,.2f}" + (f" ({ch:+.2f}% on the previous close Rs {r['prev_close']:,.2f}{rng})" if ch is not None else ""))
    if not parts:
        return {"words": None}
    return {"as_of": at, "kind": kind, "rows": rows,
            "words": f"{clk['latest_session_words']}, {kind}: " + "; ".join(parts) + ". This is newer than the nightly 'closed ... on' lines; lead with it."}


def _close_parts(rows: dict) -> list[str]:
    return [f"{ {'NIFTY 50': 'Nifty', 'NIFTY BANK': 'Bank Nifty', 'INDIA VIX': 'India VIX'}[n] } {r['last']:,.2f}"
            + (f" ({r['change_pct']:+.2f}% on the previous close {r['prev_close']:,.2f})" if r["change_pct"] is not None else "") for n, r in rows.items()]


def _zerodhas_figure_stays(fb: dict, q: dict, clk: dict) -> dict:
    """25 Dec 2026 (flag 564; 565, S30): at 1:30 pm in Toronto, midnight in India before a day without a session (every Friday, the eve of a holiday), the
    figure of the day went back from Zerodha's to the day's last trade on file, 17 to 80 points away on four of ten such days. Until the official close is
    proven Zerodha's own figure stays, its change counted from the close on file before it: the figure he saw at noon. Not on a Muhurat day, whose price
    is the special hour's."""
    if clk.get("special_session"):
        return fb
    from jarvis.india import surfaces as IS
    tech, day, rows, kept = IS.tech_file(), clk.get("latest_session"), dict(fb.get("rows") or {}), False
    for name, sym in INDEX.items():
        r, z = rows.get(name), ((q.get("rows") or {}).get(sym) or {}).get("last")
        state = IS.gauge_state(day) if name == "INDIA VIX" else IS.close_state(name, day, tech)
        if r and state == "not_final" and isinstance(z, (int, float)) and isinstance(r.get("prev_close"), (int, float)):
            rows[name], kept = {**r, "last": z, "change_pct": _pct(z, r["prev_close"])}, True
    if not kept:
        return fb
    return {**fb, "rows": rows, "zerodhas_figure": True, "kind": f"at the close of {clk['latest_session_words']}, the last regular session (Zerodha's figure; the next session opens {clk['next_session_words']} 09:15 IST)",
            "words": f"{clk['latest_session_words']}, at the close, the last regular session: " + "; ".join(_close_parts(rows)) + "."}


def _closing_bars(clk: dict) -> dict | None:
    """Independent audit, 2 Nov: Zerodha's sign-in lapses at 06:00 IST and the automatic sign-in ran at 07:10 IST, so from 7:30 to 8:40 pm Toronto
    (winter) live prices failed. It runs at 06:05 IST from 2 Nov; this still covers a failed sign-in. Outside the session the closing bars already on disk (manifests/technicals.json, from Kite's index bars after the
    close) give the same closes, so say those, with their date."""
    if clk["state"] == "open":
        return None
    try:
        idx = json.loads((DATA / "manifests" / "technicals.json").read_text()).get("indices") or {}
    except Exception:  # noqa: BLE001
        return None
    rows = {}
    for name in INDEX:
        r = idx.get(name) or {}
        if r.get("close") is None or r.get("as_of") != clk["latest_session"]:
            continue
        rows[name] = {"last": r["close"], "prev_close": r.get("prev_close"), "open": None, "high": None, "low": None,
                      "change_pct": _pct(r["close"], r.get("prev_close")), "from_open_pct": None}
    if "NIFTY 50" not in rows:
        return None
    try:                                     # the VIX close is in the read model (NSE's file), not in the index bars; one owner for the close
        rm = json.loads((DATA / "readmodel" / "latest.json").read_text())
        from jarvis.india import views                     # 25 Dec 2026 (565, S10): the gauge as Zerodha gives it now, not its first figure
        v = views.vix_close(rm)
        if v and v["day"] == clk["latest_session"]:
            rows["INDIA VIX"] = {"last": v["close"], "prev_close": v.get("prev"), "open": None, "high": None, "low": None, "change_pct": _pct(v["close"], v.get("prev")), "from_open_pct": None}
    except Exception:  # noqa: BLE001
        pass
    parts = _close_parts(rows)
    return {"live": False, "as_of": None, "kind": f"at the close of {clk['latest_session_words']} (from the closing bars on file; Zerodha's live feed is "
            "signed out until the morning sign-in)", "rows": rows,
            "words": f"{clk['latest_session_words']}, at the close (from the closing bars on file; the live feed is signed out until the morning sign-in, "
                     "so the day's open, high and low are not in this line): " + "; ".join(parts) + "."}


def _say_final(out: dict, clk: dict) -> dict:
    """24 Dec 2026 (flag 564): at the close of a day the index line says which close is not final yet (the day's last trade, before the official
    close is proven, surfaces.proven_close), as Home's boxes do; before, the voice said 25,263.65 as the close while the page said it was not."""
    # 25 Dec 2026 (565, round 2): before_open stood here too, so from 1:30 pm in Toronto the voice gave the day's figure without the mark Home had beside it
    if clk.get("state") in ("open", "pre_open") and not out.get("rows_are_closing_bars"):
        return out
    try:
        from jarvis.india import surfaces as IS
        tech = IS.tech_file()
        day = clk.get("latest_session")
        said = {k: IS.close_state(k, day, tech) for k in ("NIFTY 50", "NIFTY BANK") if k in (out.get("rows") or {})}
        if "INDIA VIX" in (out.get("rows") or {}):
            said["INDIA VIX"] = IS.gauge_state(day)
        call = {"NIFTY 50": "Nifty", "NIFTY BANK": "Bank Nifty", "INDIA VIX": "India VIX"}
        names, blind = [call[k] for k, s in said.items() if s == "not_final"], [call[k] for k, s in said.items() if s == "unchecked"]
        listed = lambda x: x[0] if len(x) == 1 else ", ".join(x[:-1]) + " and " + x[-1]          # noqa: E731
    except Exception:  # noqa: BLE001  never in the way of the prices themselves
        return out
    if names and out.get("words"):
        both = listed(names)
        # 25 Dec 2026 (565, S1): "the day's last trade" was said of Zerodha's own figure too, which is not that; only the closing bars on file are
        what = "the day's last trade" if out.get("rows_are_closing_bars") and not out.get("zerodhas_figure") else "Zerodha's figure"
        out["words"] = (out["words"].rstrip() + f" {both}'s close{' is' if len(names) == 1 else 's are'} not final yet: {what}, "
                        "before the official close is confirmed.")
        out["not_final"] = names
    if blind and out.get("words"):
        out["words"] = out["words"].rstrip() + f" I could not check whether {listed(blind)}'s close{' is' if len(blind) == 1 else 's are'} the official one."
        out["not_checked"] = blind
    return out


_LAST_READ: dict = {"day": None, "rows": {}}       # Zerodha's figures of the latest session as this service last read them after its close


def _remember(q: dict, clk: dict) -> None:
    """25 Dec 2026 (flag 564; 565, S44): every trading day at 6:30 pm in Toronto, when Zerodha pauses until the sign-in, the figure went back to the day's
    last trade and returned after 8 pm. What Zerodha said of that day after its close is kept while this service runs (after a restart: as before)."""
    if clk.get("state") in ("open", "pre_open") or clk.get("special_session"):
        return
    got = {s: {"last": r["last"]} for s, r in (q.get("rows") or {}).items() if isinstance((r or {}).get("last"), (int, float))}
    if got:
        _LAST_READ.update(day=clk.get("latest_session"), rows=got)


def index_now(clk: dict, fetch=None) -> dict:
    # 2 Nov round: before the open (and on a day with no session) Kite still gives the latest session's close, high and low; only the label
    # changes ("no live prices" before the open made Ananta say it had no high or low for the day that had just finished)
    q = quotes(list(INDEX.values()), fetch)
    if q.get("error"):
        fb = _closing_bars(clk)
        if fb and _LAST_READ["day"] and _LAST_READ["day"] == clk.get("latest_session"):
            kept = _zerodhas_figure_stays(fb, _LAST_READ, clk)
            if kept.get("zerodhas_figure"):
                why = PAUSED_WORDS if q.get("paused") else "Zerodha's live feed is signed out until the morning sign-in"
                kept = {**kept, "words": f"{kept['words']} This is the figure Zerodha gave after the close; {why}.", "kind": f"{kept['kind']}, as last read; {why}"}
                return _say_final(kept | {"error": q["error"], "rows_are_closing_bars": True, **({"paused": True} if q.get("paused") else {})}, clk)
        if fb and q.get("paused"):                            # flag 447: what it is, not "signed out"
            fb["words"] = fb["words"].replace("the live feed is signed out until the morning sign-in", f"{PAUSED_WORDS}, Zerodha's daily reset")
            fb["kind"] = f"at the close of {clk['latest_session_words']} (from the closing bars on file; {PAUSED_WORDS})"
            return _say_final(fb | {"error": q["error"], "paused": True, "rows_are_closing_bars": True}, clk)
        if fb:
            return _say_final(fb | {"error": q["error"], "rows_are_closing_bars": True}, clk)
        if q.get("paused"):
            return {"live": False, "error": q["error"], "paused": True, "words": f"{PAUSED_WORDS[0].upper() + PAUSED_WORDS[1:]} (Zerodha's daily reset); say so, do not guess."}
        return {"live": False, "error": q["error"], "words": "I could not reach the live prices from Kite just now (" + q["error"][:60] + "); say so, do not guess."}
    _remember(q, clk)
    # 10 Nov 2026 (found while building the redesign): after midnight IST, before the next open, Kite rolls the day over and gives the last
    # close against itself (Nifty "0 (0.0%)" on Today, and "flat" in the voice); the closing bars on file have the real day change, as on a holiday
    flat = clk["state"] in ("before_open", "pre_open") and all(
        isinstance((q["rows"].get(s) or {}).get("last"), (int, float)) and abs((q["rows"][s]["last"] or 0) - ((q["rows"][s].get("prev_close") or 0))) < 0.005
        for s in (INDEX["NIFTY 50"], INDEX["NIFTY BANK"]))
    if clk["state"] == "no_session" or flat:
        # 8 Nov 2026 (the outside audit): on a weekend or holiday Kite's row is the last close against itself (0.0%), or, on a Muhurat day,
        # the special hour's print; neither is "the close of the last session". The closing bars on file are, with their own day change.
        fb = _closing_bars(clk)
        if fb:
            fb["kind"] = f"at the close of {clk['latest_session_words']}, the last regular session (the closing bars on file; the next session opens {clk['next_session_words']} 09:15 IST)"
            fb["words"] = f"{clk['latest_session_words']}, at the close, the last regular session: " + fb["words"].split("in this line): ", 1)[-1]
            fb = _zerodhas_figure_stays(fb, q, clk)
            sp = clk.get("special_session")
            if sp:
                prints = []
                for name, sym in INDEX.items():
                    r = q["rows"].get(sym) or {}
                    if r.get("last") is None:
                        continue
                    label = {"NIFTY 50": "Nifty", "NIFTY BANK": "Bank Nifty", "INDIA VIX": "India VIX"}[name]
                    prev = (fb["rows"].get(name) or {}).get("last") or r.get("prev_close")     # the close on file is the owner of "Friday's close"
                    ch = _pct(r["last"], prev)
                    prints.append(f"{label} {r['last']:,.2f}" + (f" ({'+' if ch >= 0 else ''}{ch:.2f}% on {clk['latest_session_words']}'s close {prev:,.2f})" if ch is not None else ""))
                fb["special_session"] = {"name": sp["name"], "day": sp["day"], "phase": sp["phase"], "rows": {n: q["rows"].get(s) for n, s in INDEX.items() if q["rows"].get(s)},
                                         "words": f"{sp['day_words']}'s Muhurat hour ({sp['open']}-{sp['close']} IST, {sp['phase']}): " + ("; ".join(prints) + "." if prints else "no print yet.")
                                                  + f" These are Muhurat-hour prints, not {clk['latest_session_words']}'s close; the paper books did not trade in it."}
                fb["words"] += " " + fb["special_session"]["words"]
            return _say_final(fb | {"rows_are_closing_bars": True}, clk)
    rows = {}
    for name, sym in INDEX.items():
        r = q["rows"].get(sym) or {}
        if r.get("last") is None:
            continue
        rows[name] = {**r, "change_pct": _pct(r["last"], r.get("prev_close")), "from_open_pct": _pct(r["last"], r.get("open"))}
    at, kind = _kind(clk, q["at"])
    parts = []
    for name, r in rows.items():
        label = {"NIFTY 50": "Nifty", "NIFTY BANK": "Bank Nifty", "INDIA VIX": "India VIX"}[name]
        ch = r.get("change_pct")
        # 2 Nov moment harness: one turn said 23,440 and the next 23,441 for 23,440.80; give the one rounded figure to say
        say = f", say {round(r['last']):,}" if label != "India VIX" else ""
        parts.append(f"{label} {r['last']:,.2f}{say}" + (f" ({'+' if ch >= 0 else ''}{ch:.2f}% on the previous close {r['prev_close']:,.2f}; opened {r['open']:,.2f})" if ch is not None else ""))
    return _say_final({"live": clk["state"] == "open", "as_of": at, "kind": kind, "rows": rows,
                       "words": f"{clk['latest_session_words']}, {kind}: " + "; ".join(parts) + "." if parts else "No index prices came back from Kite."}, clk)


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    except Exception:  # noqa: BLE001
        return []


EXIT_WORDS = {"NEXTOPEN": "closing at the next session's open", "T1130": "closing at 11:30 IST", "T1515": "closing at 15:15 IST",
              # 5 Nov 2026 (Madhav's chat): "ATRSTOP" was said as a code, and a trade its stop had already closed was described as still open
              "ATRSTOP": "with a stop half a day's average range against it, else closing at 15:15 IST",
              "ORSTOP": "with a stop at the far side of the opening range, else closing at 15:15 IST",
              "TRAIL": "with a trailing stop, else closing at 15:15 IST"}


def _scored(day: str) -> dict:
    """The options line's own scoring of a session (paper/sp1/outcomes.jsonl, written at 17:30 IST): how each trade actually ended."""
    out = {}
    for r in _jsonl(DATA / "paper" / "sp1" / "outcomes.jsonl"):
        k = (r.get("index"), r.get("point"))
        # 12 Nov (G-01): a trade scored late has its note and then its score in the append-only ledger; the score is the one said
        if r.get("date") == day and (k not in out or "index_proxy" in r or "index_proxy" not in out[k]):
            out[k] = r
    return out


def _intrinsic(x: dict, level) -> float | None:
    """An option's value on exercise from the index level: a call max(level - strike, 0), a put max(strike - level, 0); None when unknown."""
    try:
        k, lvl, typ = float(x.get("strike")), float(level), str(x.get("option_type") or "").upper()
    except (TypeError, ValueError):
        return None
    return max(lvl - k, 0.0) if typ == "CE" else max(k - lvl, 0.0) if typ == "PE" else None


def _paper_fill(x: dict, day: str, bar) -> float | None:
    """3 Dec 2026 (flag 153: one price per option trade): the options line's paper fill for an option it took, the open of the minute after
    the decision (the decision row's fill_next_bar, minutes after 09:15 IST). It is the same price the scorer counts the result from
    (records india/sp1paper.py, entry_realistic), read here from the recorder's own minute candles (bronze/kite_1m_fo/<expiry>/<symbol>.jsonl.gz),
    so an open lot is said at one price before and after scoring. None until the recorder has that minute (it fetches after the close)."""
    sym = str(x.get("option_symbol") or "").split(":", 1)[-1]
    if not sym or not x.get("expiry") or bar is None:
        return None
    try:
        import gzip

        with gzip.open(DATA / "bronze" / "kite_1m_fo" / str(x["expiry"]) / f"{sym}.jsonl.gz", "rt") as fh:
            lines = fh.read().splitlines()
        at = (dt.datetime.combine(dt.date.fromisoformat(day), dt.time(9, 15)) + dt.timedelta(minutes=int(bar))).strftime("%Y-%m-%dT%H:%M")
    except Exception:  # noqa: BLE001  no file, no minute: the quote stays, labelled as a quote
        return None
    for line in reversed(lines):
        try:
            candles = json.loads(line).get("candles") or []
        except (ValueError, AttributeError):
            continue
        for c in candles:
            if str(c[0]).startswith(at) and c[1]:
                return float(c[1])
    return None


def options_today(clk: dict, fetch=None, path: Path | None = None) -> dict:
    """The options line's decisions for the latest session, straight from its ledger, with the chosen option's price now."""
    day = clk["latest_session"]
    rows = [r for r in _jsonl(path or DATA / "paper" / "sp1" / "decisions.jsonl") if r.get("date") == day]
    plan = next((r for r in rows if r.get("kind") == "plan"), None)
    dec = [r for r in rows if r.get("kind") == "decision"]
    if not dec:
        if clk["state"] in ("open", "closed") and clk["latest_session"] == clk["today_india"]:
            w = (f"The options line has a plan for today (made {str(plan.get('made_at'))[11:16]} IST) but no decision is in its ledger yet."
                 if plan else "The options line has no plan and no decision in its ledger for today: it did not run; say so.")
        else:
            w = f"No options decisions in the ledger for {clk['latest_session_words']}."
        return {"day": day, "decisions": [], "taken": [], "words": w}
    taken, passed = [], []
    for r in dec:
        ch = r.get("choice")
        t = str(r.get("decided_at") or "")[11:16]
        if ch:
            opt = ((r.get("contracts") or {}).get("option") or {})
            qd = r.get("quotes_at_decision") or {}
            osym = f"NFO:{opt.get('tradingsymbol')}" if opt.get("tradingsymbol") else None
            taken.append({"index": r.get("index"), "point": r.get("point"), "at": t, "direction": "long" if ch.get("dir", 1) > 0 else "short",
                          "exit": ch.get("exit"), "exit_words": EXIT_WORDS.get(str(ch.get("exit")), str(ch.get("exit"))), "index_level": r.get("entry_estimate"),
                          "option": (f"{opt.get('strike'):.0f} {opt.get('type')}" if opt.get("strike") else None), "option_symbol": osym,
                          "option_price_at_decision": qd.get(osym) if osym else None, "lot": opt.get("lot"), "expiry": opt.get("expiry"),
                          "strike": opt.get("strike"), "option_type": opt.get("type")})
            # 3 Dec 2026 (flag 153): the paper fill, the one price the trade is counted from, once the recorder has its minute
            fill = _paper_fill(taken[-1], day, r.get("fill_next_bar"))
            if fill is not None:
                taken[-1]["option_fill"] = fill
        else:
            passed.append(f"{ {'NIFTY': 'Nifty', 'BANKNIFTY': 'Bank Nifty'}.get(r.get('index'), r.get('index')) } at {t}")
    idx_sym = {"NIFTY": "NSE:NIFTY 50", "BANKNIFTY": "NSE:NIFTY BANK"}
    if taken:
        q = quotes([x["option_symbol"] for x in taken if x["option_symbol"]] + sorted({idx_sym[x["index"]] for x in taken if x["index"] in idx_sym}), fetch)
        rows = q.get("rows") or {}
        for x in taken:
            now = (rows.get(x["option_symbol"]) or {}).get("last") if x["option_symbol"] else None
            lvl = (rows.get(idx_sym.get(x["index"], "")) or {}).get("last")
            # 1 Dec 2026 (flag 168, the builder's register R-015; Madhav's yes in the app, 16 Nov: display and marks only): an open option was
            # marked at Zerodha's last price (Rs 91.15) below what it is worth on exercise from the index (about Rs 141), and the screen said
            # the paper loss as fact. An open option is never marked below its intrinsic value; the words say which price the mark used.
            iv = _intrinsic(x, lvl)
            if now is not None and iv is not None and now < iv:
                x["quote_now"], now = now, round(iv, 2)
                x["marked_how"] = (f"marked at Rs {now:,.2f}, its value on exercise from the index at {lvl:,.0f}, because Zerodha's last price "
                                   f"(Rs {x['quote_now']:,.2f}) was below it")
            elif now is not None:
                x["marked_how"] = f"marked at Zerodha's last price, Rs {now:,.2f}"
            x["option_price_now"] = now
            base = x.get("option_fill") or x["option_price_at_decision"]          # 3 Dec (flag 153): from the fill once it is known
            if now is not None and base and x["lot"]:
                x["paper_move_inr_per_lot"] = round((now - base) * x["lot"])
            # 2 Nov moment harness: the model said "both indexes are up since entry" while Bank Nifty was below its entry; say it here, in code
            if lvl is not None and x["index_level"]:
                pts = lvl - x["index_level"]
                x["index_now"], x["index_since_entry_pts"] = lvl, round(pts)
                x["index_since_entry_words"] = (f"the index is {abs(pts):,.0f} points {'above' if pts >= 0 else 'below'} where it was taken"
                                                f" ({lvl:,.0f} against {x['index_level']:,.0f}), which is {'for' if (pts >= 0) == (x['direction'] == 'long') else 'against'} the trade")
    name = {"NIFTY": "Nifty", "BANKNIFTY": "Bank Nifty"}
    # 5 Nov 2026 (Madhav's chat at 10:44 Toronto): the Bank Nifty short had been closed by its stop at 11:30 IST (option sold near Rs 577, about
    # Rs -7,253 after costs), but Ananta said "the option is at Rs 478 now, about Rs -8,782 on paper", marking a closed trade at the close.
    # Once the line has scored the session, a trade's real ending is said, not today's price.
    scored = _scored(day) if path is None else {}
    for x in taken:
        sc = scored.get((x["index"], x["point"]))
        if not sc:
            continue
        opt0 = (sc.get("legs") or {}).get("option") or {}
        no_price = bool(sc.get("index_proxy")) and bool(opt0.get("note")) and opt0.get("net_rs_realistic") is None
        if (sc.get("note") and not sc.get("index_proxy")) or no_price:
            # 9 Nov 2026 (the readiness review): the 6 Nov Bank Nifty trade was to close at the next session's open; the next session was the
            # Muhurat hour, which the line's study leaves out, so the scorer wrote "not defined" and the trade has no result. Said, not hidden.
            # 12 Nov 2026 (G-01, Madhav's yes of 12 Nov 01:52): it is scored at the next regular open, marked scored late, and included.
            # 12 Nov (the second confirm check of repair 4, C4 and D1): once its option has expired it can never be scored, and a trade
            # scored with no price for its option is left out and tried again too
            from jarvis.india import surfaces as _sf

            exp = _sf._sp1_expiries().get((str(day), str(x.get("index"))))
            x["unscored_never"] = bool(exp) and _sf._today_ist() > exp
            # 12 Nov (the third confirm check of repair 4, E2): a trade noted because its own day's minute bars were short was given the
            # special-session reason
            why = ("Kite had no price for its option at the exit" if no_price else
                   "its own day's minute bars were not complete on Kite" if str(sc.get("note") or "").startswith("the day's minute bars are not complete") else
                   "its exit was the next session's open and that session was a special one the line's study leaves out")
            x["unscored"] = (f"it has no result on the record and never will: {why}, and its option expired on {_sf._dw(exp)} before it could "
                             "be scored, so the options line's totals leave it out and say so" if x["unscored_never"] else
                             f"it has no result on the record yet: {why}; by Madhav's decision of 12 Nov it is scored again while its option "
                             "trades and marked scored late, and until then the options line's totals leave it out and say so")
            continue
        ip, opt = sc.get("index_proxy") or {}, ((sc.get("legs") or {}).get("option") or {})
        x["closed"] = bool(ip.get("stopped")) or str(x.get("exit")).upper() != "NEXTOPEN"
        if x["closed"]:
            x["result"] = {"stopped": bool(ip.get("stopped")), "option_entry": opt.get("entry_realistic"), "option_exit": opt.get("exit"),
                           "net_inr": round(opt["net_rs_realistic"]) if opt.get("net_rs_realistic") is not None else None,
                           "index_net_bps": ip.get("net_bps"), "how": opt.get("exit_rule"), "scored_late": bool(sc.get("scored_late"))}
            for k in ("paper_move_inr_per_lot", "option_price_now", "index_since_entry_words"):
                x.pop(k, None)
    tw = []
    for x in taken:
        s = f"{name.get(x['index'], x['index'])} {x['direction']} at {x['at']} IST (index near {x['index_level']:,.0f}"
        res = x.get("result")
        if x["option"]:
            # 9 Nov 2026 (the strip list): one option trade was said with two entry prices (Rs 752.80, the quote when it decided, in the 10:20
            # note; Rs 797.60, the next minute's fill, in the score). One price at a time: the quote until the day is scored, labelled as a
            # quote; after that only the fill the result is counted from.
            # 3 Dec 2026 (flag 153): once the recorder has the next minute, that fill is the one price, before scoring as after
            s += (f"; the {x['option']} option" if res or not (x.get("option_fill") or x["option_price_at_decision"]) else
                  f"; the {x['option']} option, bought near Rs {x['option_fill']:,.2f} at the next minute's paper fill (the price its result is counted from)"
                  if x.get("option_fill") else
                  f"; the {x['option']} option, quoted near Rs {x['option_price_at_decision']} when it decided (its paper fill is the next minute's price, said once the recorder has it after the close)")
        s += f"), {x['exit_words']}"
        if res:
            s += ("; it is CLOSED: " + ("its stop was hit" if res["stopped"] else "it closed by its rule")
                  + (f", the option sold near Rs {res['option_exit']:,.2f} (bought near Rs {res['option_entry']:,.2f} at the next minute's fill)"
                     if res.get("option_exit") and res.get("option_entry") else "")
                  + (f", a paper result of about Rs {res['net_inr']:+,} for the lot after costs" if res.get("net_inr") is not None else "")
                  + ("; it was scored late, at the next regular open (its next open fell on a special session)" if res.get("scored_late") else "")
                  + "; say it as a closed trade with this result, never today's option price")
        if x.get("unscored"):
            s += "; " + x["unscored"]
        elif x.get("paper_move_inr_per_lot") is not None:
            s += (f"; the option is {x.get('marked_how') or 'at Rs ' + str(x['option_price_now'])} now, about Rs {x['paper_move_inr_per_lot']:+,} a lot"
                  f" on paper ({'in profit' if x['paper_move_inr_per_lot'] > 0 else 'in loss' if x['paper_move_inr_per_lot'] < 0 else 'flat'} on that "
                  "mark; a mark, not a result, until the trade closes)")
        if x.get("index_since_entry_words"):
            s += f"; {x['index_since_entry_words']}"
        tw.append(s)
    words = (f"The options line on {clk['latest_session_words']} decided at {len(dec)} points: " + ("took " + "; ".join(tw) if tw else "took nothing")
             + (f"; passed on {', '.join(passed)}" if passed else "") + ". Paper only; one lot each.")
    return {"day": day, "decisions": len(dec), "taken": taken, "passed": passed, "words": words}


def _frozen_positions() -> list[dict]:
    """Madhav's holdings as they stood when the twin opened, never traded (paper/account/frozen.json): the Money screen's 'As you have it'."""
    try:
        z = json.loads((DATA / "paper" / "account" / "frozen.json").read_text())
    except Exception:  # noqa: BLE001
        return []
    pos = z.get("positions") or {}
    return [{"symbol": s, "qty": v.get("qty")} for s, v in pos.items()] if isinstance(pos, dict) else list(pos)


def holdings_today(clk: dict, positions: list[dict], fetch=None) -> dict:
    """Madhav's holdings as he has them (the frozen copy, the Money screen's 'As you have it'), moved by today's prices."""
    if not positions or clk["state"] == "pre_open":
        return {"words": None}
    q = quotes([f"NSE:{p['symbol']}" for p in positions if p.get("symbol")], fetch)
    if q.get("error"):
        return {"error": q["error"], "words": "I could not reach today's prices for the holdings just now."}
    move, base, rows = 0.0, 0.0, []
    for p in positions:
        r = (q.get("rows") or {}).get(f"NSE:{p.get('symbol')}") or {}
        if r.get("last") is None or not r.get("prev_close") or not p.get("qty"):
            continue
        d = p["qty"] * (r["last"] - r["prev_close"])
        move += d
        base += p["qty"] * r["prev_close"]
        rows.append({"symbol": p["symbol"], "change_pct": _pct(r["last"], r["prev_close"]), "move_inr": round(d)})
    if not rows:
        return {"words": None}
    rows.sort(key=lambda x: x["move_inr"])
    pct = 100 * move / base if base else 0
    up = [f"{x['symbol']} {x['change_pct']:+.1f}%" for x in rows[::-1][:3] if x["move_inr"] > 0]
    dn = [f"{x['symbol']} {x['change_pct']:+.1f}%" for x in rows[:3] if x["move_inr"] < 0]
    when = ("so far today" if clk["state"] == "open" else "today" if clk["latest_session"] == clk["today_india"] else f"on {clk['latest_session_words']}")
    sp = clk.get("special_session")
    # 10 Nov 2026: before the next open Kite's day has rolled over and every holding shows 0.0%; the quotebook has the last session's move
    rolled = clk["state"] in ("before_open", "pre_open") and bool(rows) and all(abs(x.get("change_pct") or 0) < 0.005 for x in rows)
    if clk["state"] == "no_session" or rolled:
        # 8 Nov 2026 (the outside audit): on a Muhurat day Kite's move is the Muhurat hour's against Friday's close, and on a plain weekend
        # it is 0.0%; the last regular session's own move comes from the quotebook's day change, and is what "on Friday" means
        qb = _quotebook_day_move(positions)
        if qb:
            out = {"move_inr": qb["move_inr"], "move_pct": qb["move_pct"], "rows": qb["rows"],
                   "words": f"Your holdings as you have them (the 'As you have it' book on Money, not the twin) were {'up' if qb['move_inr'] >= 0 else 'down'} about Rs {abs(qb['move_inr']):,.0f} "
                            f"({qb['move_pct']:+.2f}%) on {clk['latest_session_words']}, the last regular session (from the closing prices on file)"
                            + (f"; best {', '.join(qb['up'])}" if qb["up"] else "") + (f"; worst {', '.join(qb['dn'])}" if qb["dn"] else "") + "."}
            if sp:
                out["special_session"] = {"move_inr": round(move), "move_pct": round(pct, 2), "rows": rows}
                out["words"] += (f" In {sp['day_words']}'s Muhurat hour they moved {'+' if move >= 0 else '-'}Rs {abs(move):,.0f} ({pct:+.2f}%) against that close; "
                                 "a one-hour special session, nothing traded by the paper books.")
            return out
    return {"move_inr": round(move), "move_pct": round(pct, 2), "rows": rows,
            "words": f"Your holdings as you have them (the 'As you have it' book on Money, not the twin) are {'up' if move >= 0 else 'down'} about Rs {abs(move):,.0f} ({pct:+.2f}%) {when}"
                     + (f"; best {', '.join(up)}" if up else "") + (f"; worst {', '.join(dn)}" if dn else "") + "."}


def _quotebook_day_move(positions: list[dict]) -> dict | None:
    """The holdings' move on the last regular session, from the quotebook's closes and day changes (manifests/quotebook.json)."""
    try:
        qs = json.loads((DATA / "manifests" / "quotebook.json").read_text()).get("quotes") or {}
    except Exception:  # noqa: BLE001
        return None
    move, base, rows = 0.0, 0.0, []
    for p in positions:
        r = qs.get(str(p.get("symbol") or "")) or {}
        c, d1 = r.get("close"), r.get("chg_1d")
        if not isinstance(c, (int, float)) or not isinstance(d1, (int, float)) or not p.get("qty") or d1 <= -1:
            continue
        prev = c / (1 + d1)
        d = p["qty"] * (c - prev)
        move += d
        base += p["qty"] * prev
        rows.append({"symbol": p["symbol"], "change_pct": round(100 * d1, 2), "move_inr": round(d)})
    if not rows:
        return None
    rows.sort(key=lambda x: x["move_inr"])
    pct = 100 * move / base if base else 0
    return {"move_inr": round(move), "move_pct": round(pct, 2), "rows": rows,
            "up": [f"{x['symbol']} {x['change_pct']:+.1f}%" for x in rows[::-1][:3] if x["move_inr"] > 0],
            "dn": [f"{x['symbol']} {x['change_pct']:+.1f}%" for x in rows[:3] if x["move_inr"] < 0]}


def managed_today(clk: dict, plan: dict, fetch=None) -> dict:
    """Today's managed-book plan against today's opening prices. The fills themselves are booked by the 19:00 Toronto job from the official day file."""
    if plan and clk.get("state") in ("before_open", "pre_open") and plan.get("for_session") == clk.get("next_session"):
        # 11 Nov 2026 (R-016, the 3 Nov audit): from the evening run that writes the next plan until the open this said nothing, so "what
        # is the managed book doing" fell back to older facts. Before the open it is the plan itself, with no opening prices yet.
        buys = [b for b in plan.get("buys") or [] if b.get("symbol")]
        cuts = [c for c in plan.get("cuts") or [] if c.get("symbol")]
        pairs = "; ".join(f"{b.get('for_cut')} -> {b['symbol']}" for b in buys if b.get("for_cut"))
        head = f"The managed book's plan for {clk.get('next_session_words')}, written by the evening run at {_sched_at('com.ananta.india.evening')}: "
        return {"pairs": pairs, "before_open": True,
                "words": head + (f"{len(cuts)} cuts and {len(buys)} buys at the 09:15 IST open" + (f", each buy replacing a cut ({pairs})" if pairs else "")
                                 + "; a buy that opens more than 2% above its last close is skipped." if cuts or buys else "no change at the open.")}
    if not plan or plan.get("for_session") != clk["latest_session"]:
        return {"words": None}
    buys = [b for b in plan.get("buys") or [] if b.get("symbol")]
    cuts = [c for c in plan.get("cuts") or [] if c.get("symbol")]
    if not buys and not cuts:                      # flag 422 (7 Dec): '0 cuts and 0 buys ... replacing a cut ()' said plainly
        return {"buys_opening": [], "buys_skipped_by_rule": [], "pairs": "",
                "words": f"The managed book's plan for {clk['latest_session_words']}: no cuts and no buys today, so the book is unchanged at the open."}
    q = quotes([f"NSE:{x['symbol']}" for x in buys + cuts], fetch)
    if q.get("error"):
        return {"words": "The managed book's plan for today is written; I could not reach today's opening prices just now."}
    pairs = "; ".join(f"{b.get('for_cut')} -> {b['symbol']}" for b in buys if b.get("for_cut"))
    skip, ok = [], []
    for b in buys:
        r = (q.get("rows") or {}).get(f"NSE:{b['symbol']}") or {}
        g = _pct(r.get("open"), r.get("prev_close"))
        if g is None:
            continue
        (skip if g > 2.0 else ok).append(f"{b['symbol']} opened {g:+.1f}%")
    return {"buys_opening": ok, "buys_skipped_by_rule": skip,
            "pairs": pairs,
            "words": (f"The managed book's plan for {clk['latest_session_words']}: {len(cuts)} cuts and {len(buys)} buys at the open" + (f", each buy replacing a cut ({pairs})" if pairs else "") + ". At today's opening prices "
                      + (f"these buys stay in ({'; '.join(ok)})" if ok else "no buy stays in")
                      + (f" and these are skipped by the 2% rule ({'; '.join(skip)})" if skip else "")
                      + f". The fills are booked from the official NSE day file by the evening run at {_sched_at('com.ananta.india.evening')}, so the book's result arrives then.")}


# 7 Nov 2026 (Ananta asked Madhav for it): the special sessions NSE has announced, by date, in plain words
MUHURAT_IST = {"2026-11-08": ("14:05", "14:20", "15:30")}      # pre-open, normal market open and close (NSE circulars CMTR76941 / FAOP76940, 19 Oct 2026)


def _muhurat_words(day: str) -> str:
    from jarvis.india import schedule as _sch

    pre, o, c = MUHURAT_IST[day]
    d = dt.date.fromisoformat(day)
    return (f"the special Muhurat session: pre-open {pre}, normal market {o} to {c} IST, {_sch.toronto_of(o, d)} to {_sch.toronto_of(c, d)} Toronto; "
            "Ananta's paper books and the options line trade regular sessions only, so it watches and records")


MUHURAT = MUHURAT_IST

def holidays_ahead(clk: dict, days: int = 45) -> dict:
    """Independent audit, 2 Nov: Ananta said "the facts hold no holiday calendar" although NSE's holiday master is on disk. The NSE cash-market
    holidays in the next weeks, from manifests/nse_holidays.json; an asterisk in NSE's text means a special (Muhurat) session is announced later."""
    from jarvis.india import answerguide

    d = answerguide.holiday_rows(DATA / "manifests")
    if not d:
        return {"words": "The NSE holiday list could not be read."}
    start = dt.date.fromisoformat(clk["today_india"])
    rows = []
    for x in d:
        day, desc = x["date"], x["what"]
        if start <= day <= start + dt.timedelta(days=days):
            note = ((" (" + _muhurat_words(day.isoformat()) + ")") if day.isoformat() in MUHURAT_IST else
                    " (NSE will announce a special Muhurat trading session; the time comes in its circular)") if desc.endswith("*") else ""
            rows.append({"date": day.isoformat(), "what": desc.rstrip("*").strip(), "words": f"{_dw(day)}: {desc.rstrip('*').strip()}{note}"
                         + (" (a weekend anyway)" if day.weekday() >= 5 else "")})
    return {"rows": rows, "words": ("NSE holidays in the next weeks (cash market): " + "; ".join(r["words"] for r in rows) + ".") if rows
            else f"No NSE holiday in the next {days} days."}


PRACTICE_POLICY = "hold_20d"     # the one exit the read model shows per campaign (records india/readmodel.py REF_POLICY)


def practice_today(clk: dict, fetch=None, path: Path | None = None) -> dict:
    """Independent audit, 2 Nov: after the close Ananta could not say how the practice book did today, because the paper engine books the session
    only at 08:00 IST the next morning. This prices it with Kite now: the open trades by today's move, and the picks that were bought at today's
    open (every chosen signal fills at the open, fixed size) from the open to now. Paper only; the random control picks (CTL) are left out."""
    if clk["state"] in ("pre_open",):
        return {"words": None}
    try:
        st = json.loads((path or DATA / "paper" / "state.json").read_text())
    except Exception:  # noqa: BLE001
        return {"words": None}
    day = clk["latest_session"]
    if clk["state"] == "before_open" and clk.get("today_is_session"):
        # 11 Nov 2026 (R-016): once the 08:00 IST run has booked the last session, its trades are no longer "today's" and the new picks are
        # dated that session, so this said nothing until the open. Say what the booking left: the open trades and the picks for the open.
        exec_t = [t for t in (st.get("trades") or {}).values() if t.get("book") == "exec" and t.get("policy") == PRACTICE_POLICY and t.get("campaign") != "CTL"]
        if exec_t and any(str(t.get("last_date") or "") >= day for t in exec_t):
            open_n = sum(1 for t in exec_t if t.get("status") == "open")
            new = []
            for key, meta in sorted((st.get("decisions") or {}).items()):
                if meta.get("status") == "pending" and key >= day:
                    try:
                        body = json.loads(((path.parent if path else DATA / "paper") / "decisions" / f"{key}.json").read_text())
                    except Exception:  # noqa: BLE001
                        continue
                    new += [str(x.get("symbol")) for x in body.get("signals") or [] if x.get("campaign") != "CTL" and x.get("symbol")]
            new = list(dict.fromkeys(new))
            return {"held": open_n, "picks_next": new, "before_open": True,
                    "words": (f"The practice book's {clk['latest_session_words']} session is booked (at {_sched_at('com.ananta.india.paper')}): "
                              f"{open_n} trades open. " + (f"The picks for {clk['next_session_words']}, bought at the 09:15 IST open: {', '.join(new)}."
                                                         if new else f"No new picks for {clk['next_session_words']}."))}
    trades = [t for t in (st.get("trades") or {}).values() if t.get("book") == "exec" and t.get("policy") == PRACTICE_POLICY
              and t.get("status") == "open" and t.get("campaign") != "CTL" and str(t.get("last_date") or "") < day]
    sizes = sorted(t.get("notional") or 0 for t in trades if t.get("notional"))
    size = sizes[len(sizes) // 2] if sizes else 50000.0
    picks = []
    for key, meta in sorted((st.get("decisions") or {}).items()):
        if meta.get("status") == "pending" and key < day:
            try:
                body = json.loads(((path.parent if path else DATA / "paper") / "decisions" / f"{key}.json").read_text())
            except Exception:  # noqa: BLE001
                continue
            picks += [{"symbol": s.get("symbol"), "campaign": s.get("campaign"), "decided_on": key} for s in body.get("signals") or [] if s.get("campaign") != "CTL"]
    if not trades and not picks:
        return {"words": None}
    q = quotes([f"NSE:{t['symbol']}" for t in trades if t.get("symbol")] + [f"NSE:{p['symbol']}" for p in picks if p.get("symbol")], fetch)
    if q.get("error"):
        return {"error": q["error"], "words": "I could not reach today's prices for the practice book just now."}
    rows = q.get("rows") or {}
    held_move = held_base = 0.0
    n_held = 0
    for t in trades:
        r = rows.get(f"NSE:{t.get('symbol')}") or {}
        if r.get("last") is None or not r.get("prev_close") or not t.get("entry_adj"):
            continue
        value = (t.get("notional") or size) * (t.get("last_close_adj") or t["entry_adj"]) / t["entry_adj"]
        held_move += value * (r["last"] / r["prev_close"] - 1)
        held_base += value
        n_held += 1
    new_move, filled = 0.0, []
    for p in picks:
        r = rows.get(f"NSE:{p.get('symbol')}") or {}
        if r.get("last") is None or not r.get("open"):
            continue
        mv = size * (r["last"] / r["open"] - 1)
        new_move += mv
        filled.append({**p, "open": r["open"], "last": r["last"], "move_inr": round(mv), "change_pct": _pct(r["last"], r["open"])})
    if not n_held and not filled:
        return {"words": None}
    filled.sort(key=lambda x: x["move_inr"])
    when = "so far today" if clk["state"] == "open" else ("today" if day == clk["today_india"] else f"on {clk['latest_session_words']}")
    total = held_move + new_move
    w = (f"The practice book (paper, Rs {size:,.0f} a trade) is {'up' if total >= 0 else 'down'} about Rs {abs(total):,.0f} {when} on Kite's prices: "
         f"its {n_held} open trades from earlier sessions" + (f" with a price today (of {len(trades)}; the rest had no Kite price)" if n_held < len(trades) else "")
         + f" moved Rs {held_move:+,.0f} ({100 * held_move / held_base:+.2f}%)" if held_base else
         f"The practice book (paper, Rs {size:,.0f} a trade) is {'up' if total >= 0 else 'down'} about Rs {abs(total):,.0f} {when} on Kite's prices")
    if filled:
        uniq = list({x["symbol"]: x for x in filled}.values())          # one stock picked by two rules is one name here
        uniq.sort(key=lambda x: x["move_inr"])
        best = [f"{x['symbol']} {x['change_pct']:+.1f}%" for x in uniq[::-1][:2] if x["move_inr"] > 0]
        worst = [f"{x['symbol']} {x['change_pct']:+.1f}%" for x in uniq[:2] if x["move_inr"] < 0]
        w += (f"; the {len(filled)} picks bought at the open (decided on {_dw(dt.date.fromisoformat(filled[0]['decided_on']))}) are Rs {new_move:+,.0f} since the open"
              + (f", best {', '.join(best)}" if best else "") + (f", worst {', '.join(worst)}" if worst else ""))
        if n_held:
            # flag 233 (audit 23 Nov, IA79): "its 141 open trades ... which counts the 4 new ones" double counted Rs -5,411; they are apart
            w += f" (the {len(filled)} picks are not among the {n_held} trades from earlier sessions; the two moves add to the total)"
    w += f". The engine books it officially at {_sched_at('com.ananta.india.paper')}; the random control picks are left out."
    return {"held": n_held, "held_move_inr": round(held_move), "picks_filled": filled, "picks_move_inr": round(new_move), "size_inr": size, "words": w}


def today(rm: dict | None = None, now: dt.datetime | None = None, fetch=None, positions: list | None = None, plan: dict | None = None) -> dict:
    """Everything above in one block, for the Ask's facts, the opening update and /v3/live."""
    if rm is None:
        from jarvis.india import views
        rm = views.readmodel()
    clk = clock(rm.get("data_through"), now)
    if positions is None or plan is None:
        try:
            from jarvis.india import surfaces
            # independent audit, 2 Nov: this read the twin's positions (view.json) but called them "your stocks"; the Money screen's "As you have
            # it" is the frozen holdings, so read those here and say which book it is
            positions = _frozen_positions() if positions is None else positions
            plan = (surfaces._managed().get("plan") or {}) if plan is None else plan
        except Exception:  # noqa: BLE001
            positions, plan = positions or [], plan or {}
    out = {"clock": clk, "data_timing": data_timing(clk), "index_now": index_now(clk, fetch), "options_today": options_today(clk, fetch),
           "holdings_today": holdings_today(clk, positions, fetch), "managed_today": managed_today(clk, plan, fetch),
           "practice_today": practice_today(clk, fetch), "holidays_ahead": holidays_ahead(clk)}
    try:                                    # 5 Nov 2026 (Madhav: yes): the 09:08 IST pre-open read, until an hour after the open
        from jarvis.india import preopen
        po = preopen.today(clk)
        if po:
            out["preopen"] = po
    except Exception:  # noqa: BLE001
        pass
    # 9 Nov 2026 (Madhav: "yes, lets complete"): see the open before it happens. Until the 09:09 pre-open read exists, GIFT Nifty is the
    # indicated gap; either one names the row of the options line's plan it points to.
    indicated = None
    if out.get("preopen"):
        ix = out["preopen"].get("indexes") or {}
        indicated = {k2: (ix.get(n2) or {}).get("chg_pct") for k2, n2 in (("NIFTY", "NIFTY 50"), ("BANKNIFTY", "NIFTY BANK")) if (ix.get(n2) or {}).get("chg_pct") is not None}
    elif clk["state"] != "open":
        nrow = (out["index_now"].get("rows") or {}).get("NIFTY 50") or {}
        if fetch is not None:
            g = None
        elif nrow.get("last") is None:        # the index quotes did not come back: Zerodha is not reachable, so GIFT Nifty is not asked for either
            g = {"error": "Zerodha could not be reached"}
        else:
            g = gift_now(clk, nrow.get("prev_close") if clk["state"] == "pre_open" else nrow.get("last"))
        if g and g.get("words"):
            out["gift"] = g
            if clk["state"] in ("before_open", "pre_open"):
                indicated = {"NIFTY": g["change_pct"]}
        elif g and g.get("error"):
            out["gift"] = {"error": g["error"], "words": None}
    op = options_plan(clk, indicated)
    if op:
        out["options_plan"] = op
    out["words"] = " ".join(x for x in (clk["words"], (out.get("preopen") or {}).get("words"), (out.get("gift") or {}).get("words"),
                                        (out.get("options_plan") or {}).get("short") if not out["options_today"].get("decisions") else None,
                                        out["index_now"].get("words"), out["options_today"].get("words"),
                                        out["holdings_today"].get("words"), out["practice_today"].get("words"), out["managed_today"].get("words")) if x)
    out["how_to_say_it"] = ("This block is the truth about today. For any question about today, now, this morning, 'yesterday' (from Toronto) or "
                            "'the market', answer about clock.latest_session using index_now, options_today, holdings_today and managed_today. "
                            "Never say a session is open after 15:30 IST or not yet open after 09:15 IST; never say there is 'no record' of what the "
                            "options line decided when options_today lists decisions; never say you cannot see today's prices when index_now has rows. "
                            "Breadth, the research book and the reconstruction are on nightly_data_through: say that date when you use them. "
                            "'What did we do / what did you do' means all of Ananta's own books: the options line (options_today), the managed book "
                            "(managed_today: what it sold and what it bought in its place, and when its fills are booked) and the practice book; never "
                            "only one of them. A question about the managed book names its pairs (sold -> bought) and where each stands today. Before "
                            "the open, say how long until 09:15 IST. Before the open, 'how will it open' is answered from preopen (after 09:09 IST) "
                            "or gift (GIFT Nifty against its own level at the last close): an indication, said with its time; and what the options "
                            "line will do at that open is options_plan (its own written plan, with its inputs and any that were stale), never a guess. "
                            "preopen.recheck says what changed since the 08:30 morning view: when it says changed, lead with the change, not the view.")
    return out



# ---- the answer guard (2 Nov 2026): every answer is checked against today's block before it is spoken -------------------------------------

SAYS_OPEN = re.compile(r"\b(?:session|market|trading)\s+(?:is|'s)\s+(?:still\s+)?(?:happening|going on|open|underway|in progress|live|running)\b"
                       r"|\b(?:is|are)\s+still\s+(?:open|trading|going on|happening)\b|\bhas(?:n't| not)\s+(?:closed|finished|ended)\b|\bno close yet\b"
                       r"|\bclose\s+(?:arrives|comes|lands)\b[^.]{0,40}\bafter 15:30\b|\bwhile the market (?:is|was) still open\b(?![^.]{0,40}\bearlier\b)", re.I)
SAYS_NOT_OPENED = re.compile(r"\b(?:has(?:n't| not)|did(?:n't| not))\s+(?:opened|started)\b|\bnot (?:yet )?open(?:ed)?\b", re.I)
SAYS_OPEN_BEFORE = re.compile(r"\b(?:market|session)\s+is\s+(?:open|trading)\b|\bhas opened\b|\bso far today\b", re.I)
SAYS_NO_RECORD = re.compile(r"\bno record of what\b|\b(?:don't|do not|haven't|have not)\s+(?:got |have )?(?:a |any )?record of (?:what|the options)"
                            r"|\bno record of (?:either|the options line|its decision)|\b(?:can't|cannot) tell (?:you )?what the options line", re.I)
# 2 Nov (Madhav-style round): "nothing intraday" / "daily closing data" are true of the studies and the indicator panel, so they are not claims
# about today's prices; only a claim that today's or the live session's prices cannot be seen is caught
SAYS_NO_PRICES = re.compile(r"\b(?:can't|cannot|can not|don't|do not|unable to)\s+(?:see|have|get|access|tell you)\s+(?:the\s+)?(?:any\s+)?(?:live|today's|current|real-time)\s+"
                            r"(?:prices?|market|session|numbers?|feed|level)|\b(?:can't|cannot)\s+see\s+where\s+the\s+(?:nifty|market|index)\b"
                            r"|\bno live (?:prices|feed)\b|\b(?:session|market) is invisible\b|\bno (?:monday|tuesday|wednesday|thursday|friday|today's) prices\b"
                            r"|\b(?:can't|cannot) tell you how (?:monday|tuesday|wednesday|thursday|friday|today)'?s? market went\b", re.I)
TODAY_Q = re.compile(r"\b(?:today|now|right now|yesterday|this morning|tonight|what happened|how did (?:the )?market|market (?:today|now)|how is (?:it|the market) going)\b", re.I)
# Words that put an answer in today's session even when it names an older day as the base ("+1.2% on Friday's close, as of 11:30 IST").
TODAY_MARK = re.compile(r"\b(?:right now|this (?:morning|afternoon|session)|as of \d{1,2}:\d{2}|at \d{1,2}:\d{2}\s*ist)\b", re.I)
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def check(answer: str, live: dict | None, question: str = "") -> list[str]:
    """What the answer says that today's block contradicts. Empty = fine."""
    if not answer or not isinstance(live, dict) or "clock" not in live:
        return []
    clk, out = live["clock"], []
    state = clk.get("state")
    if state == "closed" and SAYS_OPEN.search(answer):
        out.append(f"It said the session is still going, but {clk['words']}")
    if state == "open" and SAYS_NOT_OPENED.search(answer):
        out.append(f"It said the session has not opened, but {clk['words']}")
    if state in ("before_open", "pre_open", "no_session") and SAYS_OPEN_BEFORE.search(answer):
        out.append(f"It spoke as if a session were trading, but {clk['words']}")
    if (live.get("options_today") or {}).get("decisions") and SAYS_NO_RECORD.search(answer):
        out.append("It said it has no record of the options line's decisions, but options_today lists them: " + live["options_today"]["words"])
    if ((live.get("index_now") or {}).get("rows")) and SAYS_NO_PRICES.search(answer):
        out.append("It said it cannot see today's prices, but index_now has them: " + live["index_now"]["words"])
    # independent audit, 2 Nov: this check slept from IST midnight to the open (13:30-22:45 Toronto in winter), when Madhav mostly talks and his
    # "today" still means the session India just finished; it now also runs then
    try:
        tor_day_is_latest = dt.datetime.fromtimestamp(clk["ts"], TOR).date().isoformat() == clk.get("latest_session")
    except Exception:  # noqa: BLE001
        tor_day_is_latest = False
    today_is_latest = ((clk.get("latest_session") == clk.get("today_india") and state in ("open", "closed"))
                       or (state in ("before_open", "pre_open", "no_session") and tor_day_is_latest))
    if question and TODAY_Q.search(question) and today_is_latest:
        latest_wd = clk.get("latest_session_words", "").split(" ")[0].lower()
        low = answer.lower()
        try:                                       # only the sessions BEFORE today count as "an older session" ("tomorrow, Tuesday" is fine)
            lt = dt.date.fromisoformat(clk["latest_session"])
            before = {(lt - dt.timedelta(days=k)).strftime("%A").lower() for k in range(1, 5)} - {latest_wd}
        except Exception:  # noqa: BLE001
            before = set(WEEKDAYS) - {latest_wd}
        older = [w for w in WEEKDAYS if w in before and re.search(rf"\b{w}\b", low)]
        # "+1.2% on Friday's close, live as of 11:30 IST" IS about today: Friday is only the base (moment harness, 2 Nov)
        try:
            day_tag = re.search(rf"\b{lt.day}\s+{lt.strftime('%b').lower()}", low)
        except Exception:  # noqa: BLE001
            day_tag = None
        if older and latest_wd not in low and "today" not in low and not TODAY_MARK.search(low) and not day_tag:
            out.append(f"He asked about today; it answered about {older[0].title()} and never about today, {clk['latest_session_words']}.")
    return out


DAY_RECAP_Q = re.compile(r"\bwhat (?:happened|did (?:we|you|ananta) do)\b|\bhow did (?:the )?(?:market|nifty|we|ananta|it|today) (?:do|go|close)\b", re.I)


def name_the_day(answer: str, live: dict | None, question: str = "") -> str:
    """Flag 226 (the never-again replay, night of 21 and 23 Nov): "Hey Ananta, what happened today in the market and what did we do?" was
    answered with the right figures but never said which day: 'today' meant Monday 2 Nov and the answer named neither. A day recap names its
    session. In code, free: when the question asks what happened and the answer names neither the session's weekday nor its date, the day
    is put at the front ("Sir, on Monday 2 Nov, the Nifty closed ...")."""
    a = str(answer or "")
    if not a.strip() or not question or not DAY_RECAP_Q.search(question) or not isinstance(live, dict) or "clock" not in live:
        return a
    if re.search(r"\b(?:yesterday|last (?:week|session|month)|this week|on (?:" + "|".join(WEEKDAYS) + r")|\d{1,2} (?:oct|nov|dec|jan))\b", question, re.I):
        return a                                   # he named another day: the latest session is not the one to put in front
    clk = live["clock"]
    try:
        lt = dt.date.fromisoformat(str(clk.get("latest_session"))[:10])
    except (TypeError, ValueError):
        return a
    low = a.lower()
    if re.search(rf"\b{lt.strftime('%A').lower()}\b", low) or re.search(rf"\b{lt.day}\s+{lt.strftime('%b').lower()}", low):
        return a
    words = clk.get("latest_session_words") or _dw(lt)
    m = re.match(r"(\s*(?:yes,?\s+|no,?\s+)?sir,\s+)(\S)", a, re.I)
    if m and m.group(2).islower():
        return f"{m.group(1)}on {words}, {a[m.end(1):]}"
    return f"{words}: {a.lstrip()}"


def correction_note(problems: list[str], live: dict) -> str:
    return ("CORRECTION (your draft answer was wrong and was not shown): " + " ".join(problems)
            + " Answer the question again from FACTS.today_live first. Today's block in short: " + str(live.get("words") or "")[:1500])


def scrub(answer: str, live: dict) -> str:
    """Last resort when a re-answer is still wrong: drop the sentences that contradict today and put the right fact in their place, only the
    fact that was contradicted (2 Nov round: a whole status block in front of a good answer read as a data dump)."""
    sents = re.split(r"(?<=[.!?])\s+", str(answer or ""))
    pats = {"clock": (SAYS_OPEN, SAYS_NOT_OPENED, SAYS_OPEN_BEFORE), "options": (SAYS_NO_RECORD,), "index": (SAYS_NO_PRICES,)}
    hit, keep = set(), []
    for s in sents:
        which = [k for k, ps in pats.items() if any(p.search(s) for p in ps)]
        hit.update(which)
        if not which:
            keep.append(s)
    if not hit:
        return str(answer or "")
    lead = []
    if "clock" in hit:                     # 8 Nov audit: the full clock line read as a data dump in front of an RBI answer; one plain sentence
        clk = live.get("clock") or {}
        st = clk.get("state")
        lead.append({"no_session": f"There is no NSE session today, sir; the last was {clk.get('latest_session_words')} and the next opens {clk.get('next_session_words')} at 09:15 IST.",
                     "open": "The NSE session is open now, sir (09:15 to 15:30 IST).",
                     "closed": f"Today's NSE session has closed, sir (15:30 IST); the next opens {clk.get('next_session_words')} at 09:15 IST.",
                     "before_open": "Today's NSE session has not started yet, sir; it opens at 09:15 IST.",
                     "pre_open": "NSE is in its pre-open, sir; trading starts at 09:15 IST."}.get(st) or clk.get("words"))
    if "index" in hit:
        lead.append((live.get("index_now") or {}).get("words"))
    if "options" in hit:
        lead.append((live.get("options_today") or {}).get("words"))
    return (" ".join(x for x in lead if x) + " " + " ".join(keep)).strip()
