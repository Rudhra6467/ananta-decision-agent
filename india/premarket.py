"""The pre-market inputs (Phase 4.1 of the 29 Oct 2026 plan): what a trader's morning routine needs, what Ananta has, what is free to add,
what has no free source; and the two free inputs added here.

  python -m india.premarket chain [day]     the index option chain's end-of-day shape for the last session: put-call ratio, max pain, the biggest
                                            open-interest strikes (the "walls") of the nearest expiry -> manifests/premarket_chain.json
  python -m india.premarket ban             the F&O ban list for the next session from NSE (free) -> bronze/fo_secban/<date>.csv, manifests/fo_ban.json
  python -m india.premarket gaps            the input gap table -> manifests/premarket_inputs.json and registrations/premarket_inputs.md
  python -m india.premarket all             the three, in that order (the evening chain)

The chain read goes through india.sealed.read_chain (purpose chain_brief, one live day, nothing scored). Free sources only (Madhav, 29 Oct).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sys
from pathlib import Path

from india import paths

REG_DIR = Path(__file__).resolve().parent / "registrations"
BAN_URL = "https://nsearchives.nseindia.com/content/fo/fo_secban.csv"


def _man() -> Path:
    p = paths.manifest_dir()
    p.mkdir(parents=True, exist_ok=True)
    return p


def _last_session() -> str | None:
    rm = paths.data_dir() / "readmodel" / "latest.json"
    try:
        return json.loads(rm.read_text()).get("data_through")
    except (OSError, ValueError):
        return None


def chain(day: str | None = None) -> dict:
    from india import sealed
    import pandas as pd
    day = day or _last_session()
    out = {"day": day, "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "indices": {}}
    if not day:
        out["status"] = "no last session"
        return out
    try:
        df = sealed.read_chain("chain_brief", day)
    except Exception as e:  # noqa: BLE001
        out["status"] = f"unavailable: {type(e).__name__}: {str(e)[:120]}"
        (_man() / "premarket_chain.json").write_text(json.dumps(out, indent=1, default=str))
        return out
    if not len(df):
        out["status"] = "no rows"
        (_man() / "premarket_chain.json").write_text(json.dumps(out, indent=1, default=str))
        return out
    df["expiry"] = pd.to_datetime(df["expiry"]).dt.date
    for sym, g in df.groupby("symbol"):
        exps = sorted(e for e in g["expiry"].unique() if e >= dt.date.fromisoformat(day))
        if not exps:
            continue
        near = g[g["expiry"] == exps[0]]
        ce, pe = near[near["opt_type"] == "CE"], near[near["opt_type"] == "PE"]
        oi_c, oi_p = float(ce["open_interest"].sum()), float(pe["open_interest"].sum())
        pcr = oi_p / oi_c if oi_c > 0 else None
        spot = float(near["underlying"].dropna().iloc[0]) if near["underlying"].notna().any() else None
        # max pain: the strike where the total intrinsic value of all open options is smallest
        strikes = sorted(near["strike"].unique())
        pain = {}
        c_oi = ce.groupby("strike")["open_interest"].sum()
        p_oi = pe.groupby("strike")["open_interest"].sum()
        for k in strikes:
            pain[k] = sum(max(k - s, 0) * c_oi.get(s, 0) for s in c_oi.index) + sum(max(s - k, 0) * p_oi.get(s, 0) for s in p_oi.index)
        max_pain = min(pain, key=pain.get) if pain else None
        walls_c = c_oi.sort_values(ascending=False).head(3)
        walls_p = p_oi.sort_values(ascending=False).head(3)
        out["indices"][sym] = {"nearest_expiry": str(exps[0]), "spot_underlying": spot, "pcr_oi": round(pcr, 3) if pcr else None, "max_pain": max_pain,
                               "call_walls": [{"strike": float(k), "oi": int(v)} for k, v in walls_c.items()], "put_walls": [{"strike": float(k), "oi": int(v)} for k, v in walls_p.items()],
                               "total_oi": {"calls": int(oi_c), "puts": int(oi_p)},
                               "words": (f"{sym}: nearest expiry {exps[0]}; put-call ratio {pcr:.2f} ({'more puts than calls open' if pcr and pcr > 1 else 'more calls than puts open'}); "
                                         f"max pain {max_pain:,.0f}; biggest call wall {walls_c.index[0]:,.0f}, biggest put wall {walls_p.index[0]:,.0f}" if pcr else f"{sym}: no open interest read")}
    out["status"] = "ok"
    out["note"] = ("end-of-day open interest of the last session; F03 found PCR extremes and the max-pain pin had no edge (OPPOSITE / REJECTED), so these "
                   "are context, never a signal")
    (_man() / "premarket_chain.json").write_text(json.dumps(out, indent=1, default=str))
    return out


def ban_day(header: str) -> str | None:
    """23 Dec 2026: the trade date in NSE's header ('Securities in Ban For Trade Date 23-DEC-2026:'). The last eleven characters were
    taken before, and the header ends with a colon, so the words said '3-DEC-2026:' for 23 December: a wrong day beside a right list."""
    m = re.search(r"(\d{1,2}-[A-Za-z]{3}-\d{4})", header or "")
    return m.group(1).upper() if m else None


def ban() -> dict:
    from india import nse
    f = nse.Fetcher(rate_s=1.0)
    status, body, _secs = f.get(BAN_URL)
    out = {"fetched_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "status": status, "source": BAN_URL}
    if status != 200 or not body:
        out["symbols"], out["words"] = None, f"the F&O ban list could not be fetched (HTTP {status})"
        (_man() / "fo_ban.json").write_text(json.dumps(out, indent=1))
        return out
    text = body.decode("utf-8", errors="replace")
    today = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date().isoformat()
    d = paths.bronze("fo_secban")
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{today}.csv").write_text(text)
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    syms = []
    for ln in lines[1:]:   # first line is a header like "Securities in Ban For Trade Date 30-OCT-2026"
        parts = [x.strip() for x in ln.split(",")]
        sym = parts[-1] if parts else ""
        if sym and sym.upper() == sym and not sym.startswith("SYMBOL"):
            syms.append(sym)
    out["header"] = lines[0] if lines else ""
    out["symbols"] = syms
    out["words"] = (f"F&O ban list ({ban_day(out['header']) or today}): " + ", ".join(syms)) if syms else "no stock in the F&O ban list"
    (_man() / "fo_ban.json").write_text(json.dumps(out, indent=1))
    return out


MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"
DATE_RE = re.compile(rf"(\d{{1,2}})(?:st|nd|rd|th)?\s*(?:day of\s*)?({MONTHS})[,\s]+(\d{{4}})|({MONTHS})\s+(\d{{1,2}})(?:st|nd|rd|th)?[,\s]+(\d{{4}})", re.I)


def _dates_in(text: str) -> list[dt.date]:
    out = []
    for m in DATE_RE.finditer(text):
        try:
            if m.group(1):
                out.append(dt.datetime.strptime(f"{m.group(1)} {m.group(2)} {m.group(3)}", "%d %B %Y").date())
            else:
                out.append(dt.datetime.strptime(f"{m.group(5)} {m.group(4)} {m.group(6)}", "%d %B %Y").date())
        except ValueError:
            continue
    return out


def results(session: str | None = None) -> dict:
    """Which stocks have results today (Madhav, 30 Oct: the per-stock 'results today' flag): from the last three days of raw NSE announcements
    (bronze/announce_api), (a) a board meeting scheduled on the session to consider financial results, (b) results published since the last
    close (an 'Outcome of Board Meeting' with financial results). Names in the practice book or the account twin are flagged first."""
    import glob
    import gzip
    session_d = dt.date.fromisoformat(session) if session else None
    if session_d is None:
        try:
            session_d = dt.date.fromisoformat(json.loads((paths.data_dir() / "readmodel" / "latest.json").read_text()).get("next_session"))
        except Exception:  # noqa: BLE001
            session_d = dt.date.today()
    files = sorted(glob.glob(str(paths.bronze("announce_api") / "*" / "*.json.gz")))[-10:]   # intimations come days ahead
    try:
        through = json.loads((paths.data_dir() / "readmodel" / "latest.json").read_text()).get("data_through")
    except Exception:  # noqa: BLE001
        through = None
    since_close = f"{through} 15:30" if through else "0000"   # results count as "published since the close" only after the last session's close
    today_meet, published = {}, {}
    for f in files:
        try:
            rows = json.loads(gzip.open(f).read())
        except (OSError, ValueError):
            continue
        for x in rows:
            sym, desc, text = x.get("symbol") or "", x.get("desc") or "", (x.get("attchmntText") or "")
            low = text.lower()
            if "financial result" not in low and "financial results" not in low:
                continue
            if desc == "Outcome of Board Meeting" or ("outcome" in low and "result" in low and "enclos" in low):
                when = x.get("an_dt") or ""
                try:
                    when_iso = dt.datetime.strptime(when, "%d-%b-%Y %H:%M:%S").strftime("%Y-%m-%d %H:%M")
                except ValueError:
                    when_iso = ""
                if when_iso >= since_close:
                    published[sym] = when_iso
            elif "board" in low and ("scheduled" in low or "will be held" in low or "to be held" in low or "intimat" in low):
                if session_d in _dates_in(text):
                    today_meet[sym] = (x.get("an_dt") or "")[:20]
    held = set()
    try:
        st = json.loads((paths.data_dir() / "paper" / "state.json").read_text())
        held |= {t.get("symbol") for t in st.get("trades", {}).values() if t.get("status") == "open"}
    except Exception:  # noqa: BLE001
        pass
    try:
        held |= set(json.loads((paths.data_dir() / "paper" / "account" / "state.json").read_text()).get("positions") or {})
    except Exception:  # noqa: BLE001
        pass
    # 8 Nov 2026 (the outside audit): the morning view said "no results board meeting today" for 9 Nov while the desk's calendar named six.
    # One owner for the results calendar: NSE's board-meetings calendar the desk fetches (manifests/desk.json results_ahead), joined here.
    try:
        cal = (json.loads((_man() / "desk.json").read_text()).get("results_ahead") or {}).get(session_d.isoformat()) or []
        for sym in cal:
            today_meet.setdefault(sym, "NSE board-meetings calendar")
    except Exception:  # noqa: BLE001
        pass
    meet = sorted(today_meet)
    pub = sorted(published)
    out = {"session": session_d.isoformat(), "built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "files": [Path(f).name for f in files],
           "results_today": meet, "results_published_since_close": pub,
           "held_with_results_today": sorted(s for s in meet if s in held), "held_with_results_published": sorted(s for s in pub if s in held),
           "words": ((f"Results today: {len(meet)} companies" + (f", including names held on paper or in your account: {', '.join(sorted(s for s in meet if s in held))}" if any(s in held for s in meet) else "") + ". ")
                     if meet else "No company in the announcements has a results board meeting today. ")
                    + (f"Results published since the last close: {len(pub)}" + (f", including names held on paper or in your account: {', '.join(sorted(s for s in pub if s in held))}" if any(s in held for s in pub) else "") + "." if pub else "")}
    (_man() / "results_today.json").write_text(json.dumps(out, indent=1))
    return out


def announcements() -> dict:
    """The last few days' company announcements fetched again, weekends and this morning included, before the results flag and the holdings
    lines read them (9 Nov 2026, the readiness review's fix 3)."""
    from india import announce
    return announce.fetch_recent()


def last_regular_session(today: dt.date | None = None, hol: set | None = None) -> dt.date:
    """The last regular NSE session before today in India, from the calendar itself (weekdays that are not exchange holidays), so the read
    does not depend on how far the nightly build has got."""
    from india import dayplan
    hol = dayplan.holidays(refresh=False) if hol is None else hol
    d = (today or dayplan.ist_today()) - dt.timedelta(days=1)
    while d.weekday() >= 5 or d in hol:
        d -= dt.timedelta(days=1)
    return d


def gift() -> dict:
    """GIFT Nifty against its own level at the last NSE close, for the morning view (9 Nov 2026, the readiness review's fix 1). Read with
    the morning sign-in to Zerodha; when that is missing the file says so and the view says GIFT Nifty could not be read."""
    from india import giftnifty, kite
    try:
        k = kite.Kite() if kite._read_token() is not None else None        # the file's own expiry only: no sign-in attempt, no phone nudge
    except Exception:  # noqa: BLE001
        k = None
    if k is None:
        out = {"symbol": giftnifty.SYMBOL, "taken_at": dt.datetime.now(giftnifty.IST).isoformat(timespec="seconds"), "error": "no Zerodha sign-in this morning", "words": None}
    else:
        last = last_regular_session()
        close = None
        try:        # before the pre-open the Nifty's last price is its last close
            close = float(k.get("/quote/ohlc", params={"i": ["NSE:NIFTY 50"]})["NSE:NIFTY 50"]["last_price"])
        except Exception:  # noqa: BLE001  the change is still said; only the indicated level is left out
            close = None
        out = giftnifty.read(k, last.isoformat(), close)
    (_man() / "premarket_gift.json").write_text(json.dumps(out, indent=1))
    return {**out, "status": out.get("words") or f"GIFT Nifty not read: {out.get('error')}"}


def calendar() -> dict:
    """The one calendar of dated events ahead, rebuilt for the morning view and the voice (india/calendar_ahead.py)."""
    from india import calendar_ahead
    out = calendar_ahead.build()
    return {"status": f"calendar: {len(out['events'])} events ahead" + (f", next {out['events'][0]['what']} on {out['events'][0]['day_words']}" if out["events"] else "")}


def gaps() -> dict:
    """The routine against the inputs Ananta has, read from the manifests as they stand."""
    dc = {}
    try:
        dc = json.loads((_man() / "datacheck.json").read_text())
    except (OSError, ValueError):
        pass
    fresh = {r.get("input"): r for r in (dc.get("freshness") or [])}
    ch = {}
    try:
        ch = json.loads((_man() / "premarket_chain.json").read_text())
    except (OSError, ValueError):
        pass
    bn = {}
    try:
        bn = json.loads((_man() / "fo_ban.json").read_text())
    except (OSError, ValueError):
        pass

    def st(name: str) -> str:
        r = fresh.get(name) or {}
        return f"{'fresh' if r.get('ok') else 'stale'} ({r.get('as_of')})" if r else "not checked"

    rows = [
        {"input": "US close (S&P 500, Nasdaq, 10-year yield)", "have": "yes", "source": "FRED / us_close, nightly", "status": st("market context: SP500"), "decision": "in the brief"},
        {"input": "Asian markets at 08:30 IST (Nikkei, Hang Seng, Kospi)", "have": "no", "source": "no free intraday feed; previous closes only (stooq)", "status": "-", "decision": "left out: a stale close adds little; revisit if a free feed appears"},
        {"input": "GIFT Nifty", "have": "yes (added 9 Nov)", "source": "Zerodha quotes and one-minute bars for NSEIX:GIFT NIFTY, with the morning sign-in", "status": "read at 08:30 and 09:09 IST",
         "decision": "in the brief as the indicated gap, read against its own level at the last NSE close; nothing trades on it"},
        {"input": "Crude and the dollar", "have": "yes, lagged", "source": "FRED (Brent 2 days, dollar index and rupee about 6 days)", "status": st("market context: DCOILBRENTEU"), "decision": "in the context with its lag said; same-day rupee from the RBI reference rate"},
        {"input": "Institutions' flows (FII/DII)", "have": "yes", "source": "NSE daily, evening", "status": st("market context: flows"), "decision": "in the brief"},
        {"input": "India VIX", "have": "yes", "source": "Kite index day file, evening", "status": st("market context: india_vix"), "decision": "in the brief"},
        {"input": "Option chain: PCR, max pain, OI walls", "have": "yes (added 30 Oct)", "source": "NSE F&O file, end of the last session, through the sealed firewall (chain_brief)", "status": ch.get("status", "not built"), "decision": "in the brief as context only (F03: no edge in PCR extremes or the pin)"},
        {"input": "Live option chain before the open", "have": "no", "source": "Kite quotes exist only from 09:15 (the recorder)", "status": "-", "decision": "left out before the open; the options line reads live quotes from 09:15"},
        {"input": "Results calendar and announcements", "have": "yes (flag added 30 Oct)", "source": "NSE announcements (bronze daily): board meetings scheduled for the session to consider results, and results published since the close", "status": st("announcements"), "decision": "in the brief: results today and results published, held names first (manifests/results_today.json)"},
        {"input": "F&O ban list", "have": "yes (added 30 Oct)", "source": "NSE fo_secban.csv, free, each evening for the next session", "status": (bn.get("words") or "not fetched")[:80], "decision": "in the brief; the paper book should not enter a banned name's F&O (it trades cash only, so a note)"},
        {"input": "Pre-open indicative (09:00-09:08 IST)", "have": "yes (5 Nov; sent to the phone from 9 Nov)", "source": "Zerodha index quotes at 09:09 IST: on 6 and 9 Nov they matched the official open", "status": "read at 09:09 IST",
         "decision": "sent to the phone with what changed since the 08:30 view and the options line's plan for that open"},
        {"input": "Yesterday's practice book and the scorecard", "have": "yes", "source": "marks, forecasts ledger, daily call", "status": "ok", "decision": "in the brief ('our chances, honestly')"},
        {"input": "The holdings' grades and the allocation", "have": "yes", "source": "allocation ledger (autonomous)", "status": "ok", "decision": "in the brief"},
        {"input": "Which findings apply today", "have": "partly", "source": "the read model's indicator knowledge and the one map", "status": "ok", "decision": "the brief names the filters in force; per-pick 'which rule' is the decision journal"},
    ]
    out = {"built_at": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), "rows": rows,
           "summary": {"have": sum(1 for r in rows if r["have"].startswith("yes")), "partly": sum(1 for r in rows if r["have"] == "partly"), "missing": sum(1 for r in rows if r["have"] == "no")}}
    (_man() / "premarket_inputs.json").write_text(json.dumps(out, indent=1))
    L = ["# The pre-market inputs: the routine against what Ananta has (Phase 4.1, generated by india.premarket)", "",
         f"As of {out['built_at'][:16]}Z. Free sources and proxies only (Madhav, 29 Oct 2026). Have {out['summary']['have']}, partly {out['summary']['partly']}, missing {out['summary']['missing']}.", "",
         "| input | have | source | status | decision |", "|---|---|---|---|---|"]
    L += [f"| {r['input']} | {r['have']} | {r['source']} | {r['status']} | {r['decision']} |" for r in rows]
    (REG_DIR / "premarket_inputs.md").write_text("\n".join(L) + "\n")
    return out


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "gaps"
    if cmd == "chain":
        print(json.dumps(chain(sys.argv[2] if len(sys.argv) > 2 else None), indent=1, default=str))
    elif cmd == "ban":
        print(json.dumps(ban(), indent=1))
    elif cmd == "gaps":
        print(json.dumps(gaps()["summary"], indent=1))
    elif cmd == "results":
        print(json.dumps(results(sys.argv[2] if len(sys.argv) > 2 else None), indent=1))
    elif cmd == "all":
        for fn in (chain, ban, announcements, results, gift, calendar, gaps):
            try:
                r = fn()
                print(fn.__name__, (r.get("status") or r.get("words") or r.get("summary")))
            except Exception as e:  # noqa: BLE001
                print(fn.__name__, "failed:", type(e).__name__, str(e)[:120])
