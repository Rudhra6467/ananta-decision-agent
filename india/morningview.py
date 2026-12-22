"""The morning view (Madhav, 23 Oct 2026, 20:23 Toronto): before every Indian open, a clean view of the day — what happened overnight, what the
market looks like, what Ananta is doing today, our chances said honestly, what to watch — and a scorecard of yesterday's predictions against what
happened, so the next view knows what to change.

  python -m india.morningview build [YYYY-MM-DD]   the facts and the plain lines for the next session -> paper/morningview/<session>.json (+ latest.json)
  python -m india.morningview show

Madhav: "See what's good in the day to trade, what are the possibilities, positives, analyse their chances ... give me a clean market view for the day
and our chances ... so Ananta can help me by already loading in the start of the morning. It stays alert too that way." And: "verify your review with
Ananta review and predictions ... compare its predictions, reviews with performance and notify it what to change for the next session."

Three layers, kept apart so each can be judged:
  1. FACTS (this module, by rule, no model): every number names its file; a missing source says missing.
  2. WORDS (scripts/india_morningview.py, agent side): a trader's morning note written from the facts by the model, then checked by a second, separate
     reviewer call that corrects it against the facts and writes its own scenario odds to the forecast ledger as "reviewer" - a prediction with a
     deadline, scored the same way as Ananta's rule forecast, so the two can be compared on the record.
  3. SCORECARD (here, from the ledgers): yesterday's forecast against the close, the reviewer against the rule against the coin flip, yesterday's
     picks' first day, the options line - and the lessons that go into the next morning's prompt. Nothing here changes a rule: a rule change is a
     draft on the proving steps (india/reconstruct.py); the lessons only change what the writer is told.
Paper only. Nothing here calls the broker or reads sealed data. "Chances" are always given beside their baseline (the coin flip, chance, the market).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from collections import Counter
from pathlib import Path

from india import paths

RULES = "morningview-v2-2026-11-09"      # v2: holdings first, GIFT Nifty, the options line's plan, the one calendar; the fixed odds and the open-interest line are gone
REG = Path(__file__).parent / "registrations"
PAGE = REG / "morningview.md"
REF_POLICY = "hold_20d"
FAMILY = {"BRK": "breakout", "PULL": "pullback", "REV": "reversal", "CTL": "random pick"}
FAMILY_WHY = {"BRK": "broke above its one-month high on heavy volume", "PULL": "a strong stock resting at its one-month average", "REV": "sold too hard, due a bounce"}
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def _data() -> Path:
    return paths.data_dir()


def _paper() -> Path:
    return _data() / "paper"


def _dir() -> Path:
    d = _paper() / "morningview"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _load(p: Path, default=None):
    try:
        return json.loads(p.read_text())
    except (OSError, ValueError):
        return default


def _jsonl(p: Path) -> list[dict]:
    try:
        return [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    except (OSError, ValueError):
        return []


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def _dw(d) -> str:
    try:
        return dt.date.fromisoformat(str(d)[:10]).strftime("%-d %b")
    except (TypeError, ValueError):
        return str(d or "")


def _pct(x, nd=1) -> str:
    return "n/a" if x is None else f"{100 * float(x):+.{nd}f}%"


def _move(x, nd=1) -> str:
    """A day's move: 'unchanged' when it rounds to nothing (the note of 18 Dec said "-0.0%")."""
    return "unchanged" if x is not None and abs(100 * float(x)) < 0.5 / 10 ** nd else _pct(x, nd)


def _said_day(d) -> str:
    """A day said by its name, 'Fri 18 Dec', from an ISO day or NSE's own form (18-Dec-2026); '' when it cannot be read."""
    for form in ("%Y-%m-%d", "%d-%b-%Y"):
        try:
            x = dt.datetime.strptime(str(d or "")[:11 if form[1] == "d" else 10], form)
            return f"{x:%a} {x.day} {x:%b}"
        except ValueError:
            continue
    return ""


def flow_words(fl: dict) -> str:
    """What the institutions did, with the day it was (22 Dec 2026, flag 551: the line said "Yesterday" for Friday's figures on a Monday, and
    for the day before a holiday; the model that rewrote it had dropped the word, so nobody saw it)."""
    fl = {k: x for k, x in fl.items() if isinstance(x.get("net_crore"), (int, float))}          # a figure NSE did not give is left out, never "₹0"
    if not fl:
        return ""
    said = {k: f"{k} {'bought' if x['net_crore'] >= 0 else 'sold'} ₹{abs(x['net_crore']):,.0f} crore" for k, x in fl.items()}
    days = {k: _said_day(x.get("date")) for k, x in fl.items()}
    if len(set(days.values())) == 1:
        day = next(iter(days.values()))
        return (f"On {day} " if day else "On the last day NSE has published, ") + " and ".join(said.values()) + "."
    out = " and ".join(v + (f" ({days[k]})" if days[k] else " (NSE gave no day)") for k, v in said.items()) + "."
    return out[:1].upper() + out[1:]


SUGGESTS = {"ADD": "add to {}", "TIDY": "tidy up {} (too small to matter)"}


def suggest_words(x: dict) -> str:
    a = str(x.get("action") or "")
    return SUGGESTS.get(a.upper(), a.lower() + " {}").format(x.get("symbol"))


# ------------------------------------------------------------------------------------------------------------------------------ sections

# 21 Nov 2026 (the variable map, india/variablemap.py; Madhav's yes to "the sizing changes and others we found"): last night's Nasdaq is the
# strongest outside force on the Nifty's day (6-7% of its daily movement explained, t 8 in both periods; oil, the rupee, the dollar and US
# rates under 1% each). After a Nasdaq move of 1% or more the Nifty moved the same way the next day 67% (2007-2017) and 69% (2018-2023) of
# the time, by about +0.4 to +0.6% after a rise and -0.4 to -0.6% after a fall.
US_LEAN = {"move": 0.01, "same_way_in": 2, "of": 3, "avg_pct": 0.5, "source": "india/variablemap.py, 20 Nov 2026 (2007-2023)"}


def overnight(plan: dict, session: str | None = None) -> dict:
    """What moved while India slept: the US close (Tiingo, fresh), India's own last close, the fear gauge, yesterday's institutional flows."""
    out = {"status": "ok", "us": {}, "india": {}, "flows": {}, "notes": []}
    p = _data() / "silver" / "us" / "us_close.parquet"
    try:
        import pandas as pd
        df = pd.read_parquet(p)
        for sym, name in (("SPY", "S&P 500"), ("QQQ", "Nasdaq 100")):
            rows = df[df["symbol"] == sym].sort_values("date")
            if len(rows):
                r = rows.iloc[-1]
                prev2 = rows.iloc[-2] if len(rows) > 1 else None
                out["us"][name] = {"date": str(r["date"]), "close": float(r["close"]), "ret": float(r["ret"]) if r["ret"] == r["ret"] else None,
                                   "two_day": (float(r["close"]) / float(rows.iloc[-3]["close"]) - 1) if len(rows) > 2 else None}
    except Exception as e:  # noqa: BLE001
        out["notes"].append(f"US close missing: {e.__class__.__name__}")
    nq = (out["us"].get("Nasdaq 100") or {}).get("ret")
    if nq is not None and abs(nq) >= US_LEAN["move"]:
        out["us_lean"] = {"nasdaq_ret": nq, **{k: v for k, v in US_LEAN.items() if k != "move"},
                          "words": (f"The Nasdaq moved {100 * nq:+.1f}%. On 2007-2023, after a Nasdaq move of 1% or more the Nifty went the same way "
                                    f"the next day about {US_LEAN['same_way_in']} times in {US_LEAN['of']}, by about {US_LEAN['avg_pct']}% on average: "
                                    "a lean, not a forecast.")}
    ov = plan.get("overnight") or {}
    for k, name in (("NIFTY 50", "Nifty"), ("NIFTY BANK", "Bank Nifty"), ("INDIA VIX", "fear gauge")):
        v = ov.get(k)
        if v:
            out["india"][name] = {"date": v.get("date"), "close": v.get("close"), "d1": v.get("d1"), "vs_sma50": v.get("vs_sma50"), "vs_sma200": v.get("vs_sma200")}
    # 26 Oct: the day plan for Mon 26 Oct was written on Fri 23 Oct at 19:00, before that day's index close arrived, so the view said "Nifty
    # 22,688 (-0.5%)" (the 22 Oct close) while the 23 Oct close was 22,600. The newest close is now read at build time and its date is kept.
    try:
        from india import technicals
        fresh = technicals.latest_index(["NIFTY 50", "NIFTY BANK", "INDIA VIX"])
    except Exception as e:  # noqa: BLE001  the plan's rows stand, and the note says why
        fresh = {}
        out["notes"].append(f"newest index close not read: {e.__class__.__name__}")
    for k, name in (("NIFTY 50", "Nifty"), ("NIFTY BANK", "Bank Nifty"), ("INDIA VIX", "fear gauge")):
        f, have = fresh.get(k), out["india"].get(name) or {}
        if f and session and str(f.get("date")) >= str(session):    # a pre-open view never shows the session's own close (a rebuild after the close, 26 Oct)
            continue
        if f and str(f.get("date")) > str(have.get("date") or ""):
            if have:
                out["notes"].append(f"{name}: the day plan had the {have.get('date')} close; the newest is {f['date']}")
            out["india"][name] = {**f, "plan_close": have.get("close"), "plan_date": have.get("date")}
        elif f and have and str(f.get("date")) == str(have.get("date")):
            # flag 429 (14 Dec 2026): the plan's row for the same day never carried flag 351's mark, so the note said a same-afternoon close
            # as final four mornings running (8, 9, 10 and 11 Dec closes). 22 Dec (flag 550): the number and its mark come from the same reading,
            # the file's own. When the official close came after the plan was written, the plan's last trade had stood there without a mark.
            moved = have.get("close") is not None and abs(float(have["close"]) - float(f["close"])) >= 0.005
            if moved:
                out["notes"].append(f"{name}: the day plan had {float(have['close']):,.2f} for the {f['date']} close, the day's last trade; it is {float(f['close']):,.2f}")
            out["india"][name] = {**f, **({"plan_close": have.get("close"), "plan_date": have.get("date")} if moved else {})}
    day_candle(out, session)                     # flag 528 (21 Dec 2026)
    try:    # flag 351 (8 Dec 2026): a close Zerodha changed after it was first read is named, not silently replaced
        from india import technicals
        ch = technicals.close_changes()
        if ch:
            out["close_changes"] = ch
    except Exception as e:  # noqa: BLE001
        out["notes"].append(f"close changes not read: {e.__class__.__name__}")
    fd = ov.get("FII_DII") or {}
    for k, name in (("FII/FPI", "foreign institutions"), ("DII", "domestic institutions")):
        v = fd.get(k)
        if v:
            out["flows"][name] = {"date": v.get("date"), "net_crore": v.get("net_crore")}
    # FRED series arrive days late: kept only when fresh enough to mean something this morning
    for k, name in (("BRENT_SPOT_EUROPE", "Brent crude"), ("USDINR", "rupee per dollar"), ("US10Y", "US 10-year yield")):
        v = ov.get(k) or {}
        try:
            age = (dt.date.today() - dt.date.fromisoformat(str(v.get("date")))).days
        except (TypeError, ValueError):
            age = 99
        if age <= 3:
            out["us"][name] = {"date": v.get("date"), "close": v.get("value"), "ret": v.get("change") if v.get("unit") == "return" else None}
    if not out["us"] and not out["india"]:
        out["status"] = "missing"
    gap = since_last_session(session, (out["india"].get("Nifty") or {}).get("date"))     # flag 252: a holiday is no session, not missing data
    if gap:
        out["since_last_session"] = gap
    return out


def sp1_overnight(session: str | None) -> tuple[dict, str | None]:
    """The options line's own reading of the previous close for `session` (paper/sp1/plans/<session>.json, written about 07:31 IST from
    Zerodha's day candle, before this view is built): ({'NIFTY': {...}, 'BANKNIFTY': {...}}, made_at), or ({}, None)."""
    if not session:
        return {}, None
    pl = _load(_paper() / "sp1" / "plans" / f"{session}.json", {}) or {}
    return (pl.get("overnight") or {}), pl.get("made_at")


def day_candle(out: dict, session: str | None, read=None) -> None:
    """21 Dec 2026 (flag 528; Madhav in chat 21 Dec: 'Yes to all, we will use that and do that'). The daily index file is fetched at 15:50 IST,
    and its close for that day is the last trade; Zerodha's day candle carries the exchange's close, which can differ (18 Dec: 25,808.10 in
    the file, 25,728.55 in the candle). Over a weekend no fetch replaces it, so Monday's note said 25,808 while the options line, which reads
    the day candle at 07:31 IST, used 25,728.55. The note now gives the close the options line used for the same day, says when the file
    differed, and marks it final (the day candle is the exchange's own close). One close, the same in the note and the line."""
    from india.readmodel import gap_on
    sp1, made_at = (read or sp1_overnight)(session)
    for key, name in (("NIFTY", "Nifty"), ("BANKNIFTY", "Bank Nifty")):
        o, have = sp1.get(key) or {}, out.get("india", {}).get(name)
        if not have or o.get("prev_close") is None or str(o.get("prev_date")) != str(have.get("date")):
            continue
        new, old = float(o["prev_close"]), float(have.get("close") or 0)
        if have.get("provisional") is False:                 # 22 Dec 2026 (flag 550): an official close on file is never replaced by an older reading
            if old > 0 and abs(new - old) >= 0.005:
                out.setdefault("notes", []).append(f"{name}: the options line read {new:,.2f} at {made_at}, before the official {have.get('date')} close of {old:,.2f} was on file")
            continue
        # flag 550 (22 Dec 2026): the line's number proves the close only when it moved away from the last trade on file, or the file's own is final
        have["provisional"] = bool(have.get("provisional")) and abs(new - old) < 0.005
        have["close_source"] = f"Zerodha's day candle, as the options line read it at {made_at}"
        if old <= 0 or abs(new - old) < 0.005:
            continue
        prev2 = old / (1 + have["d1"]) if have.get("d1") is not None else None
        have.update({"close": new, "d1": (new / prev2 - 1) if prev2 else None, "file_close": old,
                     **{k: gap_on(have[k], old, new, n) for k, n in (("vs_sma50", 50), ("vs_sma200", 200)) if have.get(k) is not None}})
        out.setdefault("notes", []).append(f"{name}: the {have.get('date')} close in the daily file was {old:,.2f} (the last trade, fetched that "
                                           f"afternoon); Zerodha's day candle, read by the options line at {made_at}, says {new:,.2f}; the note "
                                           f"uses the day candle")


OPTION_INDICES = (("NIFTY", "Nifty"), ("BANKNIFTY", "Bank Nifty"))     # the two the options line trades


def live_expiries(session: str, ins=None) -> dict | None:
    """27 Nov 2026 (pre-live T6, flag 294): the view said 'next options expiry 29 Dec' while Nifty's weekly contract expires Tue 1 Dec. The
    history calendar (silver/fo_calendar, built from the bhavcopy) stopped being refreshed on 16 Oct, so it no longer holds the new weeklies.
    The next expiry of each index the options line trades is now read from Kite's instruments master (the same file the options line picks
    its contracts from, optpaper.instruments), each index named on its own. None when the master cannot be read (the old calendar is used)."""
    try:
        if ins is None:
            from india import optpaper
            ins = optpaper.instruments()
        d0 = dt.date.fromisoformat(session)
        by, today = {}, []
        for sym, _ in OPTION_INDICES:
            ds = sorted({dt.date.fromisoformat(str(x)[:10]) for x in ins[ins["name"] == sym]["expiry"].dropna().unique()})
            if d0 in ds:
                today.append(sym)
            later = [d for d in ds if d > d0]
            if later:
                e = later[0]
                monthly = not any(d.year == e.year and d.month == e.month and d > e for d in ds)
                by[sym] = {"date": str(e), "monthly": monthly}
        if not by and not today:
            return None
        nxt = None
        if by:
            e = min(v["date"] for v in by.values())
            syms = sorted(k for k, v in by.items() if v["date"] == e)
            nxt = {"date": e, "symbols": syms, "monthly": all(by[k]["monthly"] for k in syms)}
        return {"today": today, "next": nxt, "by_index": by, "source": "Kite instruments master"}
    except Exception:  # noqa: BLE001  the history calendar answers instead
        return None


def since_last_session(session: str | None, last: str | None, hol: set | None = None) -> dict | None:
    """25 Nov 2026 (flag 252): the view took no view, saying 'the Nifty, fear gauge and flows on file stop at Monday 23 Nov, so Tuesday's
    session is missing', but Tue 24 Nov was an NSE holiday: nothing was missing. The weekdays between the last close on file and the session
    are now named as holidays (no session) or as missing sessions, so the facts say plainly whether the data is complete."""
    if not session or not last:
        return None
    try:
        d0, d1 = dt.date.fromisoformat(str(last)[:10]), dt.date.fromisoformat(str(session)[:10])
        if hol is None:
            from india import dayplan
            hol = dayplan.holidays(refresh=False)
    except Exception:  # noqa: BLE001
        return None
    holidays_, missing = [], []
    d = d0 + dt.timedelta(days=1)
    while d < d1:
        if d.weekday() < 5:
            (holidays_ if d in hol else missing).append(str(d))
        d += dt.timedelta(days=1)
    if not holidays_ and not missing:
        return None
    _dw = lambda x: dt.date.fromisoformat(str(x)[:10]).strftime("%a %-d %b")      # noqa: E731  the weekday says why a day had no session
    if missing:
        words = (f"The closes on file stop at {_dw(str(d0))}; {', '.join(_dw(x) for x in missing)} {'was a session' if len(missing) == 1 else 'were sessions'}, "
                 "so the data is a session behind.")
    else:
        words = (f"{', '.join(_dw(x) for x in holidays_)} {'was an NSE holiday' if len(holidays_) == 1 else 'were NSE holidays'} (no trading), "
                 f"so {_dw(str(d0))}'s closes are the latest there are: nothing is missing.")
    return {"last_session": str(d0), "holidays": holidays_, "missing_sessions": missing, "complete": not missing, "words": words}


def gaps_on_prev(m: dict, o: dict) -> tuple[float | None, float | None, str | None]:
    """21 Dec 2026 (flag 531, Madhav: 'make sure to check for dependencies'): the setup gave the revised close beside the distances, and the
    market's words, worked out from the first read. They go with the close the options line read for the same day; else with the read model's
    revised close; else they stay as decided. The read model's own nifty_vs_sma50/200 are not touched (the money split reads them)."""
    from india.readmodel import gap_on, market_words
    v50, v200, old = m.get("nifty_vs_sma50"), m.get("nifty_vs_sma200"), m.get("nifty_close")
    same = o.get("prev_close") is not None and str(o.get("prev_date")) == str(m.get("data_through"))
    now = float(o["prev_close"]) if same else m.get("close_final")
    if old is None or now is None or abs(float(now) - float(old)) < 0.005:
        return v50, v200, m.get("words")
    v50, v200 = gap_on(v50, float(old), float(now), 50), gap_on(v200, float(old), float(now), 200)
    return v50, v200, market_words(v50, v200, m.get("breadth_200d_liquid"))


def setup(session: str, plan: dict, rm: dict) -> dict:
    m = rm.get("market") or {}
    fc = plan.get("forecast") or {}
    # flag 528 (21 Dec 2026): the day label is set from the same close the options line used (its day-candle read at 07:31 IST)
    prev = ((sp1_overnight(session)[0].get("NIFTY") or {}).get("prev_close")
            or (plan.get("overnight") or {}).get("NIFTY 50", {}).get("close") or m.get("nifty_close"))
    v50, v200, m_words = gaps_on_prev(m, (sp1_overnight(session)[0].get("NIFTY") or {}))
    band = 0.003
    exp = live_expiries(session)
    try:
        if exp is not None:
            raise StopIteration          # the live instruments master answered; the history calendar below is only the fallback
        exp = {"today": [], "next": None}
        import pandas as pd
        df = pd.read_parquet(_data() / "silver" / "fo_calendar" / "expiries.parquet")
        df["expiry"] = pd.to_datetime(df["expiry"]).dt.date
        d0 = dt.date.fromisoformat(session)
        idx = df[(df["instrument"] == "OPTIDX") & (df["symbol"].isin(["NIFTY", "BANKNIFTY", "FINNIFTY", "MIDCPNIFTY"]))]
        exp["today"] = sorted(set(idx[idx["expiry"] == d0]["symbol"]))
        nxt = idx[idx["expiry"] > d0].sort_values("expiry")
        if len(nxt):
            e = nxt.iloc[0]["expiry"]
            exp["next"] = {"date": str(e), "symbols": sorted(set(nxt[nxt["expiry"] == e]["symbol"])), "monthly": bool(nxt.iloc[0]["is_monthly_last"])}
    except StopIteration:
        pass
    except Exception as e:  # noqa: BLE001
        exp["note"] = f"expiry calendar missing: {e.__class__.__name__}"
    events = {"scheduled_today": False, "recent": []}
    try:
        from india import scenario
        events["scheduled_today"] = dt.date.fromisoformat(session) in scenario.scheduled_dates()
    except Exception:  # noqa: BLE001
        pass
    try:
        import pandas as pd
        ev = pd.read_parquet(_data() / "silver" / "events" / "events.parquet", columns=["event_id", "title", "category", "first_tradable_session"])
        ev["fts"] = pd.to_datetime(ev["first_tradable_session"]).dt.date
        d0 = dt.date.fromisoformat(session)
        rows = ev[(ev["fts"] >= d0 - dt.timedelta(days=4)) & (ev["fts"] <= d0)].sort_values("fts")
        events["recent"] = [{"title": r.title, "category": r.category, "session": str(r.fts)} for r in rows.itertuples()][-5:]
    except Exception:  # noqa: BLE001
        pass
    try:                                   # 9 Nov 2026: the one calendar (india/calendar_ahead.py), the same rows the voice reads
        from india import calendar_ahead
        events["calendar"] = calendar_ahead.for_session(session)
    except Exception:  # noqa: BLE001
        pass
    return {"status": "ok" if m else "missing", "trend_state": m.get("trend_state"), "nifty_prev_close": prev, "nifty_vs_sma50": v50, "nifty_vs_sma200": v200,
            "breadth_200d": m.get("breadth_200d_liquid"), "breadth_50d": m.get("breadth_50d_liquid"), "vix": m.get("vix_close"), "vix_vs_sma50": m.get("vix_vs_sma50"),
            "scenarios": {"bull": fc.get("bull"), "bear": fc.get("bear"), "neutral": fc.get("neutral")}, "scenario_text": plan.get("scenarios_text") or {},
            "scenario_levels": {"up_above": round(prev * (1 + band), 0) if prev else None, "down_below": round(prev * (1 - band), 0) if prev else None,
                                # the day's forecast was written with these lines, so they stay; the close they came from is named (26 Oct)
                                "set_from_date": (plan.get("overnight") or {}).get("NIFTY 50", {}).get("date"), "set_from_close": prev},
            "forecast_basis": "climatology: how often Nifty closed up, down or flat on 2005-2023 sessions (no skill claimed)", "forecast_id": plan.get("forecast_id"),
            "limits": plan.get("limits") or [], "expiry": exp, "events": events, "market_words": m_words}


def _today_ist() -> str:
    return dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date().isoformat()


def _options_words(mb: dict) -> str:
    """The account's options part in the morning view's words (12 Nov 2026, G-11: at the options line's own value). 12 Nov (the outside
    check of repair 4, N4): when the total leaves a trade out, the words say so, as Madhav decided every total does (G-01)."""
    if not isinstance(mb.get("options_value_inr"), (int, float)):
        return f"₹{mb.get('options_inr') or 0:,.0f} set aside for options"
    left = mb.get("options_left_out") or []
    lo, nt, res = len(left), int(mb.get("options_trades") or 0), float(mb.get("options_result_inr") or 0)
    # 12 Nov (the confirm check of repair 4, C4): "until scored" promised a score that an expired option can never have
    today = _today_ist()
    gone = sum(1 for x in left if isinstance(x, dict) and x.get("expiry") and today > str(x["expiry"]))
    # 12 Nov (the third confirm check of repair 4, E5): with one option expired and one still trading, "2 left out until scored" promised
    # the expired one a score; each is said for what it is
    tail = ((", never scored: its option expired" if lo == 1 else ", never scored: their options expired") if gone == lo else
            " until scored" if not gone else
            f": {lo - gone} until scored, {gone} never scored, {'its option' if gone == 1 else 'their options'} expired")
    return (f"₹{mb['options_value_inr']:,.0f} in options at the options line's own value (₹{mb.get('options_inr') or 0:,.0f} set aside and "
            f"{'+' if res >= 0 else '−'}₹{abs(res):,.0f} from {nt} trade{'s' if nt != 1 else ''} since the book began"
            + (f"; {lo} options trade{'s' if lo != 1 else ''} left out" + tail if lo else "")
            + ")")


def plan_today(session: str, rm: dict) -> dict:
    """What Ananta does today: the picks it buys at the open (decided last night), the options line's state, and what it suggests on the holdings."""
    day = rm.get("data_through")
    d = _load(_paper() / "decisions" / f"{day}.json", {}) or {}
    picks = [{"symbol": x.get("symbol"), "family": FAMILY.get(x.get("campaign"), x.get("campaign")), "why": FAMILY_WHY.get(x.get("campaign"), ""), "last": x.get("close"), "rank": x.get("liq_rank")}
             for x in d.get("signals", []) if x.get("campaign") != "CTL"]
    n_ctl = sum(1 for x in d.get("signals", []) if x.get("campaign") == "CTL")
    by = Counter(p["family"] for p in picks)
    signed_in = False
    try:
        from india import kite
        signed_in = kite._read_token() is not None
    except Exception:  # noqa: BLE001
        pass
    sp1 = [x for x in _jsonl(_paper() / "sp1" / "decisions.jsonl") if str(x.get("date")) == session]
    sp1_plan = next((x for x in sp1 if x.get("kind") == "plan"), None)
    opt = {"signed_in": signed_in, "plan_written": sp1_plan is not None,
           "words": ("The options line decides between 09:15 and 10:15 Indian time: a Nifty or Bank Nifty option, one lot, only if the opening move clears the option's cost." if signed_in or sp1_plan
                     else "The options line cannot trade today: the morning sign-in to Zerodha is missing, so it has no live prices.")}
    # 9 Nov 2026 (Madhav: "yes, lets complete", the readiness review's fix 2): the line's own plan for this open was written at 07:30 IST and
    # nothing read it. It is said here: what it does for each way the market can open, the inputs it was planned with, and any that were stale.
    try:
        from india import sp1plan
        gf = _load(_data() / "manifests" / "premarket_gift.json", {}) or {}
        ind = {"NIFTY": gf.get("change_pct")} if gf.get("change_pct") is not None and str(gf.get("taken_at") or "")[:10] == session else None
        pw = sp1plan.words(sp1plan.load(session), ind)
        if pw.get("ready"):
            rows = " ".join(r["words"] for r in (pw.get("row") or {}).values())
            opt.update({"plan": {k: pw.get(k) for k in ("made_at", "by_index", "inputs", "missing", "row", "short")},
                        "words": pw["words"] + (f" Going by GIFT Nifty at 08:30: {rows}" if rows else "")})
    except Exception as e:  # noqa: BLE001  the general sentence stands
        opt["plan_note"] = f"the plan could not be read: {e.__class__.__name__}"
    av = _load(_paper() / "allocation_view.json", {}) or {}
    sug = [{"symbol": s.get("symbol"), "action": s.get("action"), "why": s.get("why")} for s in (av.get("suggestions") or [])[:4]]
    mb = _load(_paper() / "managed" / "view.json", {}) or {}          # 30 Oct (Madhav's yes): the managed book's plan for this session
    # 12 Nov 2026, the keen outside audit (G-08): the morning view passed on the folded-away account twin's words ("Rs 167,641 on paper ...
    # in 13 stocks"), and its writer spoke them as the paper account, while Home's paper account is the managed book (Rs 1,64,725, 11
    # stocks). The twin was folded into the managed book on 3 Nov: the paper account here is the managed book's, at the close it is marked at.
    # 12 Nov 2026 (G-11, Madhav's yes of 12 Nov 01:52): the options money at the options line's own value, the sentence beside it
    opt_words = _options_words(mb)
    # 13 Nov (the outside read of repair 4's replay): a holding left at an older price is said here too, as Home and Account say it
    old = len(mb.get("kept_old_price") or {})
    account_words = ((f"The paper account (the managed book): ₹{mb['value_inr']:,.0f} at the {_dw(mb.get('day'))} close"
                      + (f" ({old} holding{'s' if old != 1 else ''} at an older price)" if old else "") + ": "
                      f"₹{mb.get('stocks_inr') or 0:,.0f} in {mb.get('positions')} stocks, {opt_words}, "
                      f"₹{mb.get('cash_inr') or 0:,.0f} cash"
                      + (f"; {mb['return_pct']:+.2f}% since {_dw(mb.get('start_day'))}." if isinstance(mb.get("return_pct"), (int, float)) else "."))
                     if isinstance(mb.get("value_inr"), (int, float)) else "The managed book, the paper account, has no value yet.")
    mp = mb.get("plan") or {}
    managed = ({"for_session": mp.get("for_session"), "brief": mp.get("brief"), "words": mp.get("words"), "no_change": mp.get("no_change"),
                "cuts": [x.get("symbol") for x in mp.get("cuts") or []], "buys": [{"symbol": b.get("symbol"), "for_cut": b.get("for_cut"), "inr": b.get("inr")} for b in mp.get("buys") or []],
                "clock": (mb.get("clock") or {}).get("words"), "book_words": mb.get("words")}
               if mp and not mp.get("error") and mp.get("for_session") == session else
               {"for_session": session, "brief": ("The managed book has no plan for this session" + (f": {mp['error']}" if mp.get("error") else "") + ".") if mb else "The managed book has not started yet."})
    return {"status": "ok" if d else "missing", "decided_on": day, "picks": picks, "picks_by_family": dict(by), "random_picks": n_ctl, "options_line": opt,
            "holdings_suggestions": sug, "allocation_headline": av.get("headline"), "account_words": account_words, "moves_today": [m.get("why") for m in (av.get("moves") or [])][:2],
            "managed_book": managed}


def scorecard(rm: dict) -> dict:
    """Predictions against what happened, on the record: the rule forecast, the reviewer's forecast and the coin flip; the daily call; the picks'
    first day; the options line. The honest 'our chances'."""
    rows = _jsonl(_paper() / "forecasts.jsonl")
    fcs = {r["forecast_id"]: r for r in rows if r.get("kind") == "forecast"}
    from india import forecast as _fc     # flag 530 (21 Dec 2026): each score as it stands after any revision of the close behind it
    scores = list(_fc.latest_scores(rows).values())
    revised = sum(1 for s in scores if s.get("kind") == "score_revision")
    rec = {"rule": {"n": 0, "hits": 0, "brier": []}, "reviewer": {"n": 0, "hits": 0, "brier": []}, "chronos": {"n": 0, "hits": 0, "brier": []},
           "shadow": {"n": 0, "hits": 0, "brier": []}, "coin_flip_brier": []}
    for s in scores:
        f = fcs.get(s.get("ref")) or {}
        who = _who(f)
        if who == "chronos" and not (f.get("subject") == "NIFTY 50" and int(f.get("horizon_sessions") or 0) == 1):
            continue                       # the scorecard compares like with like: Nifty 50, next session (the other Chronos rows stay in the ledger)
        rec[who]["n"] += 1
        rec[who]["hits"] += 1 if s.get("hit") else 0
        if s.get("brier") is not None:
            rec[who]["brier"].append(float(s["brier"]))
        if s.get("brier_coin_flip") is not None and who == "rule":
            rec["coin_flip_brier"].append(float(s["brier_coin_flip"]))
    for k in ("rule", "reviewer", "chronos", "shadow"):
        b = rec[k].pop("brier")
        rec[k]["brier_mean"] = round(sum(b) / len(b), 3) if b else None
    cf = rec.pop("coin_flip_brier")
    rec["coin_flip_brier_mean"] = round(sum(cf) / len(cf), 3) if cf else None
    c = rm.get("call") or {}
    call = {"scored": c.get("scored", 0), "hits": c.get("hits", 0), "coin_flip_hits": c.get("null_hits", 0)}
    marks = {}
    for m in _jsonl(_paper() / "marks.jsonl"):
        if m.get("book") == "exec" and m.get("policy") == REF_POLICY:
            marks[m["campaign"]] = m
    book = {FAMILY.get(k, k): {"closed": v.get("closed", 0), "open": v.get("open", 0), "realised_inr": round(v.get("realised_inr") or 0), "win_rate": v.get("win_rate")} for k, v in marks.items()}
    sp1 = (rm.get("sp1") or {}).get("book") or {}
    st = _load(REG / "evidence_staircase.json", {}) or {}
    # 30 Oct: the win rate over closed trades alone misled both the writer and the shadow trader ("0% win rate on 38 closed trades") when every close
    # so far was a stop by construction; the book's own words (bookstats.split) say how the closes happened and whether any trade reached its hold
    note = None
    try:
        from india import bookstats as _bs
        stt = _load(_paper() / "state.json", {}) or {}
        note = _bs.split(_bs.trade_rows(stt, REF_POLICY)).get("words")
    except Exception:  # noqa: BLE001
        pass
    return {"forecasts": rec, "daily_call": call, "stock_book": book, "stock_book_note": note, "options_sessions": sp1.get("sessions") or 0, "staircase_words": st.get("words"),
            # flag 530: how many of these scores stand corrected because Zerodha revised the close behind them (said, so a count that fell is explained)
            "scores_revised": revised,
            "scores_revised_words": (f"{revised} of these forecast scores were corrected after Zerodha revised an index close" if revised else None),
            "words": _chances_words(rec, call, book, sp1.get("sessions") or 0)}


def _who(f: dict) -> str:
    """Who wrote a forecast: the morning-view reviewer, the Hugging Face Chronos model (25 Oct 2026), or Ananta's rule (the day plan)."""
    b = str(f.get("basis", ""))
    return "reviewer" if b.startswith("reviewer") else ("chronos" if b.startswith("chronos") else ("shadow" if b.startswith("shadow") else "rule"))


def _chances_words(rec: dict, call: dict, book: dict, opt_sessions: int) -> str:
    """3 Nov 2026 (Madhav: "Yes for all", the Map's change 5): one daily call instead of five forecasters. The morning view speaks only
    the daily call's record; the rule forecast, the reviewer, Chronos (stopped 3 Nov, 0 of 5) and the shadow trader (its own trial to
    26 Nov) keep their rows in the forecast ledger and the scorecard (Proof), but are no longer spoken here."""
    # 24 Nov 2026 (Madhav, in the app, flag 236): the daily call is off the morning view (right 7 of 22 against 13 for a coin flip); it is
    # still recorded and scored (paper/calls.jsonl, the scorecard's daily_call) until its 60-call read, but no longer spoken here.
    bits = []
    closed = sum(b.get("closed", 0) for b in book.values())
    if closed:
        net = sum(b.get("realised_inr", 0) for b in book.values())
        bits.append(f"the research book has closed {closed} practice trades for {'+' if net >= 0 else '−'}₹{abs(net):,.0f} net")
    if opt_sessions:                       # none on file means it could not be read: the line has traded on paper since 26 Oct
        bits.append(f"the options line has {opt_sessions} session{'s' if opt_sessions != 1 else ''} on record")
    if not bits:
        bits = ["the practice record could not be read this morning"]
    return "; ".join(bits)[0].upper() + "; ".join(bits)[1:] + ". No rule has proved itself yet, so every chance here is a chance, not an edge."


def yesterday(rm: dict) -> dict:
    """What happened against what was predicted, for the last session on record: the lesson the next view carries."""
    day = rm.get("data_through")
    rows = _jsonl(_paper() / "forecasts.jsonl")
    fcs = [r for r in rows if r.get("kind") == "forecast" and r.get("session") == day]
    from india import forecast as _fc     # flag 530 (21 Dec 2026): the score as it stands after any revision of the close behind it
    scores = _fc.latest_scores(rows)
    preds = []
    for f in fcs:
        s = scores.get(f["forecast_id"]) or {}
        top = max((f.get("scenarios") or {}).items(), key=lambda kv: kv[1])[0] if f.get("scenarios") else None
        preds.append({"who": _who(f), "favoured": top, "p": (f.get("scenarios") or {}).get(top),
                      "outcome": s.get("outcome"), "hit": s.get("hit"), "basis": str(f.get("basis", ""))[:120]})
    m = rm.get("market") or {}
    c = rm.get("call") or {}
    from india import dailycall as _dc    # flag 530: the call's score as it stands after any revision
    call_score = _dc.latest_scores(_jsonl(_paper() / "calls.jsonl")).get((day, 1))
    st = _load(_paper() / "state.json", {}) or {}
    first_day = []
    for t in (st.get("trades") or {}).values():
        if t.get("book") == "exec" and t.get("policy") == REF_POLICY and t.get("entry_date") == day and t.get("campaign") != "CTL" and t.get("entry_adj") and t.get("last_close_adj"):
            first_day.append({"symbol": t["symbol"], "ret": round(t["last_close_adj"] / t["entry_adj"] - 1, 4)})
    avg = round(sum(x["ret"] for x in first_day) / len(first_day), 4) if first_day else None
    rx = rm.get("reconstruction") or {}
    sp1 = rm.get("sp1") or {}
    les = []
    for p in preds:
        if p.get("hit") is False:
            les.append(f"The {p['who']} forecast favoured '{p['favoured']}' and the session closed '{p['outcome']}': wrong.")
        elif p.get("hit"):
            les.append(f"The {p['who']} forecast favoured '{p['favoured']}' and was right.")
    # 24 Nov 2026 (flag 236): the call's score stays in "call" below, but is no longer a lesson the morning view speaks
    if avg is not None:
        les.append(f"The research book's {len(first_day)} practice buys at that open averaged {_pct(avg)} by the close.")
    if sp1.get("status") == "lost":
        les.append("The options line had no session: the morning sign-in was missing.")
    return {"session": day, "nifty_move": m.get("nifty_ret1") if m.get("nifty_ret1") is not None else None, "predictions": preds, "call": {"call": c.get("call"), "right": (call_score.get("score") or 0) > 0 if call_score else None},
            "picks_first_day": {"n": len(first_day), "avg_ret": avg, "best": sorted(first_day, key=lambda x: -x["ret"])[:3], "worst": sorted(first_day, key=lambda x: x["ret"])[:3]},
            "options_line": sp1.get("status"), "review_headline": rx.get("headline"), "lessons": les}


def lessons_for_writer(sc: dict, y: dict) -> list[str]:
    """What the next morning's writer is told to change, from the record (never a rule change: those are drafts on the proving steps)."""
    out = []
    r = sc["forecasts"]["rule"]
    if r["n"] >= 3 and r["hits"] <= r["n"] / 2:
        out.append("Do not lean on the direction forecast: it has no record of being right. Give the odds with the coin flip beside them.")
    # 24 Nov 2026 (Madhav, flag 236): the daily call is off the morning view; it is still recorded and scored in the background
    out.append("Do not mention the daily call (the up-or-down call): it is off the morning view since 24 Nov and only recorded in the background.")
    if sc.get("options_sessions", 0) == 0:
        out.append("The options line has no record: describe what it would do, never what it will earn.")
    out += [x for x in y.get("lessons", []) if "wrong" in x]
    out.append("Every number comes from the facts; nothing is advice; paper only.")
    return out


# ------------------------------------------------------------------------------------------------------------------------------ kind of market

# 15 Dec 2026 (flag 453; Madhav's "Yes to all" of Fri 11 Dec, flag 452): the morning view says today's kind of market, read exactly as the regime
# map's method (india/registrations/regime_map_v1.md) at the last close before the session, and the options line's 2017-2023 history in that kind
# of market from the map's results (regime_map_results_v1.json). BACKGROUND ONLY: nothing reads this block to set a size, a pause, a gate or a call.
KM_MAP = REG / "regime_map_results_v1.json"
KM_VIX, KM_BREADTH, KM_MIN_DAYS = (15.5, 20.0), (0.49, 0.76), 40          # the method's cut points and its "too few to say" bar
KM_LINES = (("SP1 options line: Nifty", "Nifty"), ("SP1 options line: Bank Nifty", "Bank Nifty"))
KM_NOTE = "2017-2023 history, background only, changes no size, pause or call"
KM_RULE = ("regime_map_v1.md: trend = the Nifty 50's last close against its own 50- and 200-session averages (up above both, down below both, else mixed); "
           "India VIX band low under 15.5, mid 15.5 to 20.0, high over 20.0; breadth = the share of the liquid 250 above their own 200-day average "
           "(weak under 49%, middle 49% to 76%, strong over 76%)")
KM_WORDS = {"trend": {"up": "uptrend", "mixed": "no clear trend", "down": "downtrend"},
            "vix": {"low": "calm", "mid": "middling fear", "high": "nervous"},
            "breadth": {"strong": "broad", "middle": "middling breadth", "weak": "weak breadth"}}
KM_BREADTH_HOW = ("the paper engine's share of its liquid 250 above their 200-day average (the decision's context, breadth200_liq); a stock with "
                  "126 to 199 sessions is measured on the sessions it has, where the map left such a stock out")


def km_trend(vs50, vs200) -> str | None:
    """Up: above both averages; down: below both; mixed: anything else (equal counts as mixed, as in the map). None when either is missing."""
    if vs50 is None or vs200 is None:
        return None
    if vs50 > 0 and vs200 > 0:
        return "up"
    if vs50 < 0 and vs200 < 0:
        return "down"
    return "mixed"


def km_vix(close) -> str | None:
    if close is None:
        return None
    return "low" if close < KM_VIX[0] else ("mid" if close <= KM_VIX[1] else "high")


def km_breadth(share) -> str | None:
    if share is None:
        return None
    return "weak" if share < KM_BREADTH[0] else ("middle" if share <= KM_BREADTH[1] else "strong")


def km_history(state: str | None, rmap: dict | None) -> list[dict]:
    """The options line's cell for this state in the regime map, per index: days, the line, random, against random (bp a trade), the map's band."""
    if not state or not rmap:
        return []
    out = []
    for key, name in KM_LINES:
        ln = (rmap.get("lines") or {}).get(key) or {}
        c = (ln.get("cells") or {}).get(state) or {}
        days = int(c.get("days") or 0)
        row = {"index": name, "days": days, "line_bp": c.get("line"), "random_bp": c.get("random"), "vs_random_bp": c.get("vs_random"),
               "band": c.get("band"), "p_worse": c.get("p_worse"), "unit": ln.get("unit"), "years": ln.get("years")}
        if days < KM_MIN_DAYS or c.get("vs_random") is None:
            row["read"] = "too few days to say"
        elif (c.get("p_worse") or 0) < 0.05:
            row["read"] = "behind random"          # the map's own one-sided test: clearly worse than random
        elif (c.get("p_worse") or 0) > 0.95:
            row["read"] = "ahead of random"        # the same test the other way: clearly not worse
        else:
            row["read"] = "about level with random"
        out.append(row)
    return out


def _km_history_words(hist: list[dict], state: str | None = None) -> str:
    if not hist:
        return "The regime map's history could not be read." if state else "No history is looked up without a kind of market."
    def bp(r):
        return f"{r['vs_random_bp']:+.1f} bp a trade against random over {r['days']} days" if r["read"] != "too few days to say" else f"{r['days']} days"
    reads = {r["read"] for r in hist}
    if len(reads) == 1 and "too few days to say" not in reads:
        return (f"On 2017-2023 history the options line was {hist[0]['read']} in this kind of market ("
                + "; ".join(f"{r['index']} {bp(r)}" for r in hist) + ").")
    return ("On 2017-2023 history, in this kind of market the options line was "
            + " and ".join(f"{r['read']} on {'the ' if r['index'] == 'Nifty' else ''}{r['index']} ({bp(r)})" for r in hist) + ".")


def kind_of_market(overnight: dict, setup: dict, data_through: str | None, session: str | None, rmap: dict | None = None) -> dict:
    """Today's kind of market (trend x India VIX band x breadth) at the last close before the session, each input with its value, date and source;
    a missing input says missing and is never filled in; then the options line's history in that state. Background only."""
    ind = (overnight or {}).get("india") or {}
    n, v = ind.get("Nifty") or {}, ind.get("fear gauge") or {}
    try:                                   # the file technicals.latest_index reads (named only: this block reads no index itself)
        from india import technicals
        src_index = str(technicals._day_file()) + " (newest close, sealed purpose paper_context)"
    except Exception:  # noqa: BLE001
        src_index = "the daily index file (newest close, sealed purpose paper_context)"
    src_plan = str(_paper() / "dayplans" / f"{session}.json") + " (the day plan's overnight row)"
    ref = str(n.get("date"))[:10] if n.get("date") else None
    missing: list[str] = []

    def when_ok(name: str, d) -> bool:
        d = str(d)[:10] if d else None
        if d is None:
            missing.append(f"{name}: no date on file")
            return False
        if session and d >= str(session):
            missing.append(f"{name}: the close on file ({d}) is not before the session")
            return False
        if ref and d != ref:
            missing.append(f"{name}: on file for the {d} close, not the {ref} close")
            return False
        return True

    t_val = km_trend(n.get("vs_sma50"), n.get("vs_sma200")) if n else None
    if not n:
        missing.append("trend: no Nifty close on file")
    elif t_val is None:
        missing.append("trend: the Nifty's 50- or 200-session average is missing")
    elif not when_ok("trend", n.get("date")):
        t_val = None
    trend = {"value": t_val, "nifty_close": n.get("close"), "vs_sma50": n.get("vs_sma50"), "vs_sma200": n.get("vs_sma200"), "date": n.get("date"),
             "provisional": bool(n.get("provisional")), "source": (src_index if "plan_close" in n else src_plan) if n else None}
    vx_val = km_vix(v.get("close")) if v else None
    if vx_val is None:
        missing.append("India VIX: no close on file")
    elif not when_ok("India VIX", v.get("date")):
        vx_val = None
    vix = {"value": vx_val, "close": v.get("close"), "date": v.get("date"), "provisional": bool(v.get("provisional")),
           "source": (src_index if "plan_close" in v else src_plan) if v else None}
    sh = (setup or {}).get("breadth_200d")
    b_val = km_breadth(sh)
    if b_val is None:
        missing.append("breadth: no share on file")
    elif not when_ok("breadth", data_through):
        b_val = None
    breadth = {"value": b_val, "share": sh, "date": data_through, "how": KM_BREADTH_HOW,
               "source": str(_paper() / "decisions" / f"{data_through}.json") + " (context breadth200_liq, via readmodel/latest.json)" if data_through else None}
    state = f"{t_val} | {vx_val} | {b_val}" if t_val and vx_val and b_val else None
    if rmap is None:
        rmap = _load(KM_MAP, {}) or {}
    hist = km_history(state, rmap)
    if state and not rmap:
        missing.append("the regime map's results could not be read")
    parts = [KM_WORDS["trend"].get(t_val) or "trend missing", KM_WORDS["vix"].get(vx_val) or "fear gauge missing",
             KM_WORDS["breadth"].get(b_val) or "breadth missing"]
    when = f" (at the {_dw(ref)} close)" if ref and state else (f" ({missing[0].split(': ', 1)[-1]})" if missing and not state else "")
    words = f"Today's market: {', '.join(parts)}{when}. " + _km_history_words(hist, state) + " Background only: it changes no size, pause or call."
    return {"status": "ok" if state and hist else "missing", "session": session, "as_of": ref if state else None, "state": state,
            "trend": trend, "vix": vix, "breadth": breadth, "missing": missing, "rule": KM_RULE,
            "history": {"note": KM_NOTE, "source": f"india/registrations/regime_map_results_v1.json ({rmap.get('map')}, made {rmap.get('made_at')})" if rmap else None,
                        "min_days": KM_MIN_DAYS, "read_rule": "behind random when the map's p worse is under 0.05, ahead when over 0.95, else about level; under 40 days too few to say",
                        "lines": hist},
            "words": words}


# ------------------------------------------------------------------------------------------------------------------------------ plain lines

def premarket_inputs() -> dict:
    """The two free inputs added on 30 Oct 2026 (india.premarket, run before this build): the index option chain's end-of-day shape (PCR,
    max pain, the open-interest walls; F03 found no edge in them, so context only) and the F&O ban list for the session."""
    ch = _load(_data() / "manifests" / "premarket_chain.json", {}) or {}
    bn = _load(_data() / "manifests" / "fo_ban.json", {}) or {}
    rs = _load(_data() / "manifests" / "results_today.json", {}) or {}
    return {"results_today": {k: rs.get(k) for k in ("session", "results_today", "results_published_since_close", "held_with_results_today", "held_with_results_published", "words")},
            "option_chain": {k: {kk: v.get(kk) for kk in ("nearest_expiry", "pcr_oi", "max_pain", "call_walls", "put_walls", "words")} for k, v in (ch.get("indices") or {}).items()},
            "option_chain_day": ch.get("day"), "option_chain_note": ch.get("note"),
            "ban_list": {"symbols": bn.get("symbols"), "words": bn.get("words"), "fetched_at": bn.get("fetched_at")},
            "gift": _load(_data() / "manifests" / "premarket_gift.json", {}) or {}}


def blind_spots(us_date: str, gift: dict | None = None) -> str:
    """What the morning view cannot see before the open, said every day."""
    us = f"the US close on file is for {us_date}" if us_date else "no US close is on file"
    if gift and gift.get("words"):
        return (f"What Ananta cannot see: {us}; the only overnight read is GIFT Nifty above (no live Asian markets); "
                "crude, the dollar and the rupee readings lag several days. At 09:09 IST the pre-open's matched prices are sent to your phone.")
    why = f" ({gift['error']})" if gift and gift.get("error") else ""
    return (f"What Ananta cannot see: {us}; GIFT Nifty could not be read this morning{why} and there is no live Asian feed, so anything that moved "
            "overnight shows first in the 09:09 IST pre-open read; crude, the dollar and the rupee readings lag several days.")


def lines(f: dict) -> dict:
    """The view in plain words, by rule, so the morning exists even without a model. Four short parts and a watch list."""
    ov, s, p, sc, y = f["overnight"], f["setup"], f["plan"], f["scorecard"], f["yesterday"]
    view = []
    us = ov.get("us") or {}
    if us.get("S&P 500"):
        sp, nq = us["S&P 500"], us.get("Nasdaq 100") or {}
        fmt = lambda r: "flat" if r is not None and abs(r) < 0.0005 else _pct(r)   # noqa: E731
        view.append(f"US: the S&P 500 closed {fmt(sp.get('ret'))} ({_dw(sp.get('date'))})" + (f", the Nasdaq {fmt(nq.get('ret'))}" if nq else "") + ".")
        if ov.get("us_lean"):
            view.append(ov["us_lean"]["words"])
    from india.technicals import NOT_FINAL
    ind = ov.get("india") or {}
    n = ind.get("Nifty") or {}
    if n:
        tr = {"above_both": ", in an uptrend:", "below_both": ", in a downtrend:", "mixed": ", with no clear trend:"}.get(s.get("trend_state"), ":")
        prov = f" ({NOT_FINAL})" if n.get("provisional") else ""
        view.append(f"Nifty closed at {n['close']:,.0f} on {_dw(n.get('date'))}{prov} ({_move(n.get('d1'))}){tr} {_pct(n.get('vs_sma50'))} against its ten-week average, {_pct(n.get('vs_sma200'))} against its long-term average"
                    + (f"; {100 * s['breadth_200d']:.0f}% of the 250 most-traded stocks are above their long-term average." if s.get("breadth_200d") is not None else "."))
    for ch in ov.get("close_changes") or []:     # flag 351
        view.append(ch["words"])
    if (ov.get("since_last_session") or {}).get("words"):
        view.append(ov["since_last_session"]["words"])
    v = ind.get("fear gauge") or {}
    if v:
        view.append(f"The fear gauge is at {v['close']}{f' ({NOT_FINAL})' if v.get('provisional') else ''}, {_pct(v.get('vs_sma50'), 0)} against its ten-week average" + (" — options are pricing more movement than usual." if (v.get("vs_sma50") or 0) > 0.15 else "."))
    km = (f.get("kind_of_market") or {}).get("words")     # 15 Dec 2026 (flag 453): background only, said as the fact block gives it
    if km:
        view.append(km)
    fl = ov.get("flows") or {}
    if fl:
        view += [x for x in [flow_words(fl)] if x]
    pm = f.get("premarket") or {}
    gift = pm.get("gift") or {}
    if gift.get("words") and str(gift.get("taken_at") or "")[:10] == str(f.get("session")):
        view.append(gift["words"])
    # 9 Nov 2026 (the strip list): "Odds for today: up 40%, down 33%, flat 27%" was the same sentence every morning (the 2005-2023 base
    # rates); it is gone from the view. The base rates stay in the facts as the baseline every forecast is scored against.
    hold = list((f.get("holdings_news") or {}).get("lines") or [])
    plan = []
    picks = p.get("picks") or []
    if picks:
        by = p.get("picks_by_family") or {}
        plan.append(f"Ananta's research book makes {len(picks)} practice buy{'s' if len(picks) != 1 else ''} at the open ({', '.join(f'{v} {k}{'s' if v != 1 else ''}' for k, v in by.items())}): " + ", ".join(x["symbol"] for x in picks[:8]) + (" and more" if len(picks) > 8 else "") + ". Practice trades, not your money: a rule must prove itself before it buys for your account.")
    else:
        plan.append("Ananta's research book has no new practice buy at this open.")
    plan.append((p.get("options_line") or {}).get("words", ""))
    if p.get("moves_today"):
        plan.append("Your money: " + p["moves_today"][0] + ".")
    if p.get("holdings_suggestions"):
        plan.append("On your holdings it suggests: " + "; ".join(suggest_words(x) for x in p["holdings_suggestions"][:3]) + ".")
    mb = p.get("managed_book") or {}          # 30 Oct: the managed book acts on those suggestions on paper and buys replacements
    if mb.get("brief"):
        plan.append("The managed book (your holdings with the cuts replaced, on paper): " + mb["brief"])
    # 9 Nov 2026 (Madhav: "adjust itself ... without sticking to old decisions"): a plan written from the last close is older than anything a
    # company filed after it. When a name in today's managed-book plan has filed since, that is said beside the plan; the rule itself is unchanged.
    named = set(mb.get("cuts") or []) | {b.get("symbol") for b in mb.get("buys") or []}
    late = sorted(r["symbol"] for r in (f.get("holdings_news") or {}).get("rows") or [] if r.get("symbol") in named)
    if late:
        plan.append(f"Newer than that plan: {', '.join(late)} {'has' if len(late) == 1 else 'have'} filed since the close it was written from (see your holdings above). "
                    "The managed book's rules do not read filings, so its plan did not take this in.")
    chances = [sc.get("words", "")]
    watch = []
    ex = s.get("expiry") or {}
    if ex.get("today"):
        said = [dict(OPTION_INDICES).get(k, k) for k in ex["today"]]
        watch.append(f"Expiry day for {' and '.join([', '.join(said[:-1]), said[-1]] if len(said) > 1 else said)} options: moves can be sharp in the last hour.")
    if ex.get("by_index"):            # flag 294: each index the options line trades, named on its own
        idx_names = dict(OPTION_INDICES)
        parts = [f"{idx_names[k]} {_dw(v['date'])} ({'monthly' if v.get('monthly') else 'weekly'})" for k, v in ex["by_index"].items()
                 if k not in (ex.get("today") or [])]
        if parts:
            watch.append("Next options expiry: " + ", ".join(parts) + ".")
    elif ex.get("next") and not ex.get("today"):
        watch.append(f"Next options expiry: {_dw(ex['next']['date'])} ({', '.join(ex['next']['symbols'][:3])}{', monthly' if ex['next'].get('monthly') else ''}).")
    cal = (s.get("events") or {}).get("calendar") or {}
    for e in cal.get("during") or []:
        watch.append("Today: " + e["words"])
    for e in cal.get("first_session_for") or []:
        watch.append("Out since the last close, and today is the first session to trade it: " + e["words"].split(";")[0] + ".")
    for e in cal.get("after_close") or []:
        watch.append("After today's close: " + e["words"])
    if (s.get("events") or {}).get("scheduled_today") and not cal.get("during"):
        watch.append("A scheduled event (policy, budget or results) falls today: the first hour can move on it.")
    for e in ((s.get("events") or {}).get("recent") or [])[-2:]:
        watch.append(f"Recent event: {e['title']} ({_dw(e['session'])}).")
    if cal.get("next") and not (cal.get("during") or cal.get("after_close")):
        watch.append("Next on the calendar: " + cal["next"]["words"])
    lv = s.get("scenario_levels") or {}
    if lv.get("up_above"):
        stale_lines = n.get("plan_date") and lv.get("set_from_date") and str(lv["set_from_date"]) < str(n.get("date"))
        moved_lines = (not stale_lines and n.get("plan_close") is not None and lv.get("set_from_close") is not None and not n.get("provisional")
                       and str(lv.get("set_from_date")) == str(n.get("date")) and abs(float(lv["set_from_close"]) - float(n["close"])) >= 1)
        watch.append(f"The lines that decide the day's label: above {lv['up_above']:,.0f} is an up day, below {lv['down_below']:,.0f} a down day"
                     + (f" (set when the day's forecast was written, from the {_dw(lv['set_from_date'])} close of {lv['set_from_close']:,.0f}, not the newer {_dw(n.get('date'))} close)." if stale_lines
                        else f" (set when the day's forecast was written, from the day's last trade of {lv['set_from_close']:,.0f}, before the official close of {n['close']:,.0f})." if moved_lines else "."))
    # 9 Nov 2026 (the strip list): the open-interest line (puts/calls open, max pain, the walls) is gone from the view: F03 found no edge
    # in it and it read as a signal. The numbers stay in the facts (premarket.option_chain) for a question about them.
    rt = pm.get("results_today") or {}
    if rt.get("results_today"):
        names = rt["results_today"]
        held = rt.get("held_with_results_today") or []
        watch.append(f"Results today: {', '.join(names[:8])}{' and more' if len(names) > 8 else ''}" + (f" - held in the practice book or your account: {', '.join(held)}" if held else "") + ". A results day can gap either way; no rule in the practice book reads results yet.")
    if rt.get("held_with_results_published"):
        # 2 Nov independent audit: "held names" read as Madhav's stocks; these are the practice book's open trades plus the account copy
        watch.append(f"Results came out after the last close for names held in the practice book or your account: {', '.join(rt['held_with_results_published'][:8])}.")
    bl = (pm.get("ban_list") or {}).get("symbols")
    if bl:
        watch.append(f"F&O ban list today: {', '.join(bl[:8])} (no new futures or options positions in these; the cash book is not affected).")
    elif bl == []:
        watch.append("F&O ban list today: empty.")
    # 3 Nov (outside trader grade): the view must say what it cannot see overnight (no GIFT Nifty, a day-old US close, lagging crude and rupee)
    us_d = max((str(v.get("date") or "") for v in (ov.get("us") or {}).values()), default="")
    watch.append(blind_spots(us_d, gift if str(gift.get("taken_at") or "")[:10] == str(f.get("session")) else None))
    watch.append("Guardrails: a 5% loss stops the day; 22% below the peak pauses new buys.")
    yest = []
    if y.get("lessons"):
        yest = y["lessons"][:4]
    nifty_line = next((x for x in view if x.startswith("Nifty closed")), view[0] if view else "No market reading yet.")
    return {"holdings": hold, "view": view, "plan": plan, "chances": chances, "watch": watch, "yesterday": yest,
            "headline": nifty_line + " " + (plan[0] if plan else "")}


# ------------------------------------------------------------------------------------------------------------------------------ build

def next_session(after: str | None = None) -> str:
    from india import dayplan
    d = dt.date.fromisoformat(after) + dt.timedelta(days=1) if after else None
    return dayplan.next_session(d).isoformat()


def refresh_note(words: str | None, f: dict) -> str | None:
    """26 Oct: the written note is kept across a rebuild, so after the index closes arrived it still named the day plan's older numbers (the fear
    gauge 15.73 beside 16.86; Nifty 22,688 beside 22,600). The model does not rewrite it; only the stale figures are replaced, by rule, when the
    view now holds a newer close for that name (the plan's older close is recorded in the view as plan_close)."""
    if not words:
        return words
    ind = (f.get("overnight") or {}).get("india") or {}
    v, n = ind.get("fear gauge") or {}, ind.get("Nifty") or {}
    out = words
    if v.get("plan_close") is not None and v.get("close") is not None and v["plan_close"] != v["close"]:
        old, new = f"{v['plan_close']:g}", f"{v['close']:g}"
        pct = v.get("vs_sma50")
        out = re.sub(rf"(fear gauge \(expected swing size\) is ){re.escape(old)}, \d+% (above|below)",
                     lambda m: f"{m.group(1)}{new}, " + (f"{abs(pct) * 100:.0f}% {'above' if pct >= 0 else 'below'}" if pct is not None else f"{m.group(0).split(', ', 1)[1]}"), out)
        out = re.sub(rf"(fear gauge ){re.escape(old)}\b", rf"\g<1>{new}", out)
    if n.get("plan_close") is not None and n.get("close") is not None and round(n["plan_close"]) != round(n["close"]):
        out = out.replace(f"latest close in my data is {n['plan_close']:,.0f}", f"latest close in my data is {n['close']:,.0f} ({_dw(n.get('date'))})")
    return out


def build(session: str | None = None) -> dict:
    rm = _load(_data() / "readmodel" / "latest.json", {}) or {}
    session = session or rm.get("next_session") or next_session(rm.get("data_through"))
    plan = _load(_paper() / "dayplans" / f"{session}.json", {}) or {}
    f = {"rules": RULES, "session": session, "built_at": _now(), "data_through": rm.get("data_through"), "paper": True,
         "overnight": overnight(plan, session), "setup": setup(session, plan, rm), "plan": plan_today(session, rm), "scorecard": scorecard(rm), "yesterday": yesterday(rm)}
    f["lessons_for_writer"] = lessons_for_writer(f["scorecard"], f["yesterday"])
    f["premarket"] = premarket_inputs()   # 30 Oct (Phase 4.1): the option chain's end-of-day shape and the F&O ban list, context only
    try:                                  # 9 Nov 2026 (fix 3, holdings first): what each stock in the account has filed since the last close
        from india import desk
        f["holdings_news"] = desk.holdings_news()
    except Exception as e:  # noqa: BLE001
        f["holdings_news"] = {"lines": [], "note": f"the holdings' filings could not be read: {e.__class__.__name__}"}
    fg = ((f["overnight"].get("india") or {}).get("fear gauge")) or {}
    if fg.get("close") is not None and fg.get("date") and str(fg["date"]) > str(f.get("data_through") or ""):      # the setup's VIX is never older than the view's
        f["setup"]["vix"], f["setup"]["vix_vs_sma50"] = fg["close"], fg.get("vs_sma50")
    try:                                  # 15 Dec 2026 (flag 453): today's kind of market and the options line's history in it, background only
        f["kind_of_market"] = kind_of_market(f["overnight"], f["setup"], f.get("data_through"), session)
    except Exception as e:  # noqa: BLE001  said, never filled in
        f["kind_of_market"] = {"status": "missing", "missing": [f"the block could not be built: {e.__class__.__name__}"], "words": None, "history": {"note": KM_NOTE}}
    f["lines"] = lines(f)
    f["sources"] = {"dayplan": str(_paper() / "dayplans" / f"{session}.json"), "us_close": str(_data() / "silver" / "us" / "us_close.parquet"), "readmodel": str(_data() / "readmodel" / "latest.json"),
                    "forecasts": str(_paper() / "forecasts.jsonl"), "regime_map": str(KM_MAP), "decisions": str(_paper() / "decisions" / f"{rm.get('data_through')}.json")}
    prev = _load(_dir() / f"{session}.json", {}) or {}
    for k in ("words", "review", "reviewer_scenarios", "words_at", "opening"):     # the model's words and the opening update survive a rebuild
        if prev.get(k) is not None:
            f[k] = refresh_note(prev[k], f) if k in ("words", "review") and isinstance(prev[k], str) else prev[k]
    p = _dir() / f"{session}.json"
    p.write_text(json.dumps(f, indent=1, default=str))
    (_dir() / "latest.json").write_text(json.dumps(f, indent=1, default=str))
    page(f)
    return f


def page(f: dict) -> str:
    L = [f"# Morning view, session {_dw(f['session'])} (built {f['built_at'][:16]}Z)", "", f["lines"]["headline"], ""]
    for title, key in (("Your holdings since the last close", "holdings"), ("The view", "view"), ("What Ananta is doing today", "plan"), ("Our chances, honestly", "chances"), ("Watch today", "watch"), ("Yesterday's scorecard", "yesterday")):
        L += [f"## {title}"] + [f"- {x}" for x in f["lines"].get(key) or ["- nothing to say"]] + [""]
    if f.get("words"):
        L += ["## Ananta's note", f["words"], ""]
    if f.get("review"):
        L += ["## Second opinion (the reviewer)", f["review"], ""]
    PAGE.parent.mkdir(parents=True, exist_ok=True)
    PAGE.write_text("\n".join(L))
    return PAGE.read_text()


def show() -> None:
    f = _load(_dir() / "latest.json", {}) or {}
    print(page(f) if f else "no morning view yet: run `python -m india.morningview build`")


def main(argv: list[str]) -> int:
    if (argv[0] if argv else "show") != "build":
        show()
        return 0
    from india import dayplan as _dp
    arg = argv[1] if len(argv) > 1 else None
    if arg is None and _dp.own_morning() is None:
        # 9 Nov 2026: Monday's view was built on Saturday, Sunday and Monday (three phone notes, facts two days old). One build, on the
        # session's own morning; the scheduled job runs every day and says so here on the other days. A named session still builds.
        print(f"morning view: not built; the view for {_dp.next_session()} is built on its own morning in India (today there is {_dp.ist_today()})")
        return 0
    if arg is None:                          # flag 550: the last chance before the note for the official close; nothing is asked when it is on file
        from india import technicals
        print("closes:", technicals.official_first(), flush=True)
    try:
        f = build(arg)
    except Exception:  # noqa: BLE001
        # 22 Dec 2026 (flag 551): the job stops at a failed step, and then nobody told the phone. The script that comes next finds no facts for
        # today's session, says so on the phone and ends the job as failed.
        import traceback
        traceback.print_exc()
        print("morning view: the facts could not be built; the note's script tells the phone")
        return 0
    print(f["lines"]["headline"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
